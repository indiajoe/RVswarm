"""All Claude API traffic goes through this module.

* `LLM.call`       one request -> text (streamed, so long outputs never time out)
* `LLM.call_many`  many independent requests of one role; Message Batches API when enabled
* `LLM.call_set`   a few independent requests of different roles (the reviews of one implementation);
                   Message Batches API when enabled, even for a single request
* `LLM.agent`      a tool-using loop (implementers, the toolsmith, literature review)

Every response is priced into state/ledger.jsonl and checked against the budget.
Set RVSWARM_MOCK_LLM=1 to exercise the orchestration offline with canned replies.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anthropic

FALLBACK_BETA = "server-side-fallback-2026-07-01"
FALLBACK_MODELS = ("claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-6", "claude-opus-5-5", "claude-opus-5",
                   "claude-sonnet-5-6", "claude-sonnet-5-5")
# How Opus 5.6 and Sonnet 5.6 can end a reply that was to follow a JSON schema (as a success, HTTP 200):
# the reply breaks the schema and may be cut off. It is never used; asking again can succeed.
SCHEMA_FAILED = "schema_enforcement_failed"
# Output limit of every model in config/swarm.yaml on the Messages API (models overview, checked
# 2026-11-22). Only the tokens produced are billed, so a cut-off reply is retried at this limit.
MAX_OUTPUT = 128000


class BudgetExceeded(RuntimeError):
    pass


class AccountExhausted(BudgetExceeded):
    """The API refused a request because the account has no credit left or reached a spend limit
    set in the Console. A BudgetExceeded, so every phase stops on it and work in progress (an
    implementation, say) is resumed instead of being recorded as failed."""


class Refused(RuntimeError):
    pass


class ApiUnavailable(RuntimeError):
    """One request failed through all its retries (about 40 minutes): the API could not be reached, was
    overloaded or failing on its side, or kept rate-limiting. Nothing is billed for a failed request."""


def transient(e: BaseException) -> bool:
    """A failure of the API that passes by itself: ApiUnavailable, or what the SDK raises when the
    service cannot be reached (connection errors, time-outs), rate-limits, or fails on its side (5xx,
    overloaded). Phases pass these on instead of recording the work as failed, so that the work resumes
    later; `loop` waits and tries again."""
    return (isinstance(e, (ApiUnavailable, anthropic.APIConnectionError, anthropic.RateLimitError))
            or (isinstance(e, anthropic.APIStatusError) and e.status_code >= 500))


def _out_of_credit(e: anthropic.APIStatusError) -> bool:
    # HTTP 400 "Your credit balance is too low to access the Anthropic API. ..."
    text = f"{e} {getattr(e, 'api_message', '') or ''}".lower()
    return e.status_code in (400, 402, 403) and ("credit balance" in text or "usage limit" in text)


class Ledger:
    def __init__(self, path: Path, pricing: dict, budget: dict):
        self.path, self.pricing, self.budget = Path(path), pricing, budget
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def _rows(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(l) for l in self.path.read_text().splitlines() if l.strip()]

    def add(self, model: str, usage, role: str, tag: str, cycle: int, batch: bool = False) -> float:
        g = lambda k: int(getattr(usage, k, 0) or 0)
        p = self.pricing.get(model)
        if not isinstance(p, dict):
            # a model missing from the price table (a server-side fallback, say) is priced at the
            # dearest listed rates, so that the spending cap never undercounts
            listed = [v for v in self.pricing.values() if isinstance(v, dict)]
            p = {k: max(float(v.get(k, 0)) for v in listed)
                 for k in ("input", "output", "cache_read", "cache_write", "cache_write_1h")}
        cc = getattr(usage, "cache_creation", None)          # split of cache writes by lifetime
        w1h = int(getattr(cc, "ephemeral_1h_input_tokens", 0) or 0) if cc is not None else 0
        w1h = min(w1h, g("cache_creation_input_tokens"))
        usd = (g("input_tokens") * p["input"] + g("output_tokens") * p["output"]
               + g("cache_read_input_tokens") * p["cache_read"]
               + (g("cache_creation_input_tokens") - w1h) * p["cache_write"]
               + w1h * p.get("cache_write_1h", 1.6 * p["cache_write"])) / 1e6
        if batch:
            usd *= 0.5
        stu = getattr(usage, "server_tool_use", None)
        searches = int(getattr(stu, "web_search_requests", 0) or 0) if stu is not None else 0
        usd += searches * float(self.pricing.get("web_search_per_1000", 10.0)) / 1000.0
        row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "cycle": cycle, "role": role, "tag": tag,
               "model": model, "in": g("input_tokens"), "out": g("output_tokens"),
               "cache_read": g("cache_read_input_tokens"),
               "cache_write": g("cache_creation_input_tokens"), "cache_write_1h": w1h, "web_searches": searches, "usd": round(usd, 5), "batch": batch}
        with self._lock, open(self.path, "a") as fh:
            fh.write(json.dumps(row) + "\n")
        return usd

    def spent(self, cycle: int | None = None) -> dict:
        rows = self._rows()
        month = time.strftime("%Y-%m")
        return {"total": sum(r["usd"] for r in rows),
                "month": sum(r["usd"] for r in rows if r["t"].startswith(month)),
                "cycle": sum(r["usd"] for r in rows if r["cycle"] == cycle)}

    def check(self, cycle: int) -> None:
        s = self.spent(cycle)
        for key, lim in (("cycle", "usd_per_cycle"), ("month", "usd_per_month"), ("total", "usd_total")):
            if s[key] >= self.budget[lim]:
                raise BudgetExceeded(f"{lim} reached: spent ${s[key]:.2f} of ${self.budget[lim]}")


# A tool loop whose conversation outgrows the model's context window is refused, and its session is lost (the
# toolsmith of cycle 8, 2026-12-24, after 37 turns). Shares of `api.context_tokens` at which LLM.agent asks the model
# to read less; asks it to finish, and cuts the results of its tools to CONTEXT_CUT characters; ends the session.
CONTEXT_WARN, CONTEXT_FULL, CONTEXT_END = 0.70, 0.85, 0.95
CONTEXT_CUT = 8000


def _conversation_tokens(msg) -> int:
    """Size of the conversation up to and including this reply."""
    return sum(int(getattr(msg.usage, k, 0) or 0) for k in ("input_tokens", "cache_read_input_tokens",
                                                            "cache_creation_input_tokens", "output_tokens"))


def _text(msg) -> str:
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()


class LLM:
    def __init__(self, cfg: dict, state_dir: Path):
        self.cfg = cfg
        self.state = Path(state_dir)
        self.ledger = Ledger(self.state / "ledger.jsonl", cfg["pricing"], cfg["budget"])
        self.cycle = 0
        self.mock = None
        if os.environ.get("RVSWARM_MOCK_LLM"):
            from . import mock
            self.mock = mock
            self.client = None
        else:
            self.client = anthropic.Anthropic(max_retries=cfg["api"]["max_retries"], timeout=1800.0)

    # ------------------------------------------------------------------ request building
    def _role(self, role: str) -> tuple[str, dict]:
        r = self.cfg["roles"][role]
        return self.cfg["models"][r["model"]], r

    def _params(self, role: str, system: str, user, schema: dict | None, tools=None,
                cache: dict | None = None) -> dict:
        model, r = self._role(role)
        oc: dict = {"effort": r["effort"]}
        if schema is not None:
            oc["format"] = {"type": "json_schema", "schema": schema}
        p = {"model": model, "max_tokens": r["max_tokens"], "output_config": oc,
             "system": [{"type": "text", "text": system, "cache_control": cache or {"type": "ephemeral"}}],
             "messages": user if isinstance(user, list) else [{"role": "user", "content": user}]}
        if tools:
            p["tools"] = tools
        return p

    def _live(self, params: dict, role: str, tag: str):
        """One streamed request with typed error handling; returns the final message."""
        self.ledger.check(self.cycle)
        kw = dict(params)
        if self.cfg["api"]["refusal_fallbacks"] and kw["model"] in FALLBACK_MODELS:
            kw["betas"] = [FALLBACK_BETA]
            kw["fallbacks"] = "default"
        for attempt in range(8):
            try:
                with self.client.beta.messages.stream(**kw) as stream:
                    msg = stream.get_final_message()
                break
            except anthropic.RateLimitError as e:
                wait = float(e.response.headers.get("retry-after", 0) or 0) or min(600, 30 * 2 ** attempt)
                print(f"  rate limited ({tag}); sleeping {wait:.0f}s", flush=True)
                time.sleep(wait)
            except anthropic.APIStatusError as e:
                if _out_of_credit(e):
                    raise AccountExhausted(f"the API refused {tag}: {e}") from e
                if e.status_code >= 500 or e.status_code == 409:
                    time.sleep(min(600, 20 * 2 ** attempt))
                else:
                    raise
            except (anthropic.APIConnectionError, anthropic.APITimeoutError):
                time.sleep(min(600, 20 * 2 ** attempt))
        else:
            raise ApiUnavailable(f"request {tag} failed after repeated retries")
        self.ledger.add(msg.model, msg.usage, role, tag, self.cycle)
        if msg.stop_reason == "refusal":
            cat = getattr(getattr(msg, "stop_details", None), "category", None)
            raise Refused(f"{tag}: request declined (category={cat})")
        return msg

    # ------------------------------------------------------------------ single calls
    def call(self, role: str, system: str, user: str, schema: dict | None = None, tag: str = "",
             max_tokens: int | None = None):
        """Returns text, or the parsed object when `schema` is given. A reply cut off at the role's
        limit, or one that breaks the schema, is asked for once more at the models' maximum
        (`max_tokens` sets the first limit)."""
        if self.mock:
            return self.mock.respond(role, user, schema, tag)
        params = self._params(role, system, user, schema)
        if max_tokens:
            params["max_tokens"] = max_tokens
        msg = self._live(params, role, tag)
        if msg.stop_reason == SCHEMA_FAILED or (msg.stop_reason == "max_tokens" and params["max_tokens"] < MAX_OUTPUT):
            params["max_tokens"] = MAX_OUTPUT
            msg = self._live(params, role, tag + "#retry")
        if msg.stop_reason == SCHEMA_FAILED:
            raise ValueError(f"{tag}: no reply that follows the schema")
        return self._finish(_text(msg), schema, tag)

    @staticmethod
    def _finish(text: str, schema, tag: str):
        if schema is None:
            return text
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            m = re.search(r"\{.*\}", text, re.S)
            if m:
                return json.loads(m.group(0))
            raise ValueError(f"{tag}: model did not return JSON")

    def call_many(self, role: str, system: str, items: dict[str, str], schema: dict | None = None,
                  phase_tag: str = "") -> dict:
        """items: {key: user_prompt}. Returns {key: text-or-object}; failed keys are omitted."""
        if not items:
            return {}
        if self.mock:
            return {k: self.mock.respond(role, u, schema, k) for k, u in items.items()}
        reqs = {k: {"role": role, "system": system, "user": u, "schema": schema, "tag": f"{phase_tag}:{k}"}
                for k, u in items.items()}
        # a batch sent for this phase before a stop is resumed, however many requests remain
        wait = len(items) > 1 and role not in (self.cfg["api"].get("live_roles") or [])
        if self.cfg["api"]["use_batches"] and (wait or self._record_file(phase_tag).exists()):
            return self._batch(reqs, phase_tag)[0]
        return self._live_many(reqs)[0]

    def call_set(self, reqs: dict[str, dict], batch_tag: str, batch: bool = True) -> dict:
        """Independent single calls that may differ in role: {key: {role, system, user, schema, tag}}
        (`tag` names the call in the ledger, as for `call`). Through the Message Batches API at half
        price when `batch` and `api.use_batches` are both on -- even a single request; otherwise live
        and side by side. -> {key: text-or-object}. A request that fails for good (declined, or no
        JSON where a schema was given) raises, as `call` does."""
        if self.mock:
            return {k: self.mock.respond(r["role"], r["user"], r.get("schema"), r["tag"]) for k, r in reqs.items()}
        if batch and self.cfg["api"]["use_batches"]:
            out, errors = self._batch(reqs, batch_tag)
        else:
            out, errors = self._live_many(reqs)
        for k in reqs:
            if k not in out:
                raise errors.get(k) or RuntimeError(f"{reqs[k]['tag']}: no reply")
        return out

    def _live_many(self, reqs: dict[str, dict]) -> tuple[dict, dict]:
        """Live, side by side. -> ({key: reply}, {key: error}) for requests declined or without JSON."""
        out, errors = {}, {}

        def one(kv):
            k, r = kv
            try:
                return k, self.call(r["role"], r["system"], r["user"], r.get("schema"), tag=r["tag"]), None
            except (Refused, ValueError) as e:
                print(f"  {r['tag']} skipped: {e}", flush=True)
                return k, None, e

        with ThreadPoolExecutor(self.cfg["api"]["max_concurrency"]) as ex:
            for k, v, e in ex.map(one, reqs.items()):
                if e is None:
                    out[k] = v
                else:
                    errors[k] = e
        return out, errors

    def _record_file(self, phase_tag: str) -> Path:
        """Where the Batches API job sent under `phase_tag` is recorded until its replies are used."""
        return self.state / "batches" / (re.sub(r"[^A-Za-z0-9_.-]", "_", phase_tag) + ".json")

    def _batch(self, reqs: dict[str, dict], phase_tag: str) -> tuple[dict, dict]:
        """reqs: {key: {role, system, user, schema, tag}}. Submit once, remember the batch id on disk
        under `phase_tag`, poll until done (resumable). -> ({key: reply}, {key: error}): requests the
        batch did not answer usably are redone live; errors are those of the live retry.

        A batch resumed after a stop can lack requests that are asked for only now (a PRIORITY file
        added in between, say): they go to a supplementary batch, recorded under `phase_tag` + "_more".
        Replies to requests no longer asked for are not used, but they are billed, so they are
        priced into the ledger all the same."""
        self.ledger.check(self.cycle)
        rec_file = self._record_file(phase_tag)
        rec_file.parent.mkdir(parents=True, exist_ok=True)
        if rec_file.exists():
            rec = json.loads(rec_file.read_text())
        else:
            ids = {f"r{i:04d}": k for i, k in enumerate(reqs)}
            breqs = [{"custom_id": cid, "params": self._params(reqs[k]["role"], reqs[k]["system"], reqs[k]["user"],
                                                                reqs[k].get("schema"))}
                     for cid, k in ids.items()]
            try:
                b = self.client.messages.batches.create(requests=breqs)
            except anthropic.APIStatusError as e:
                if _out_of_credit(e):
                    raise AccountExhausted(f"the API refused batch {phase_tag}: {e}") from e
                raise
            # roles and tags: for the ledger rows of replies that are no longer wanted when resumed
            rec = {"batch_id": b.id, "ids": ids, "created": time.time(),
                   "roles": {cid: reqs[k]["role"] for cid, k in ids.items()},
                   "tags": {cid: reqs[k]["tag"] for cid, k in ids.items()}}
            rec_file.write_text(json.dumps(rec))
            print(f"  batch {b.id} submitted for {phase_tag} ({len(breqs)} requests)", flush=True)
        ids = rec["ids"]
        missing = [k for k in reqs if k not in set(ids.values())]        # asked for after the stop
        deadline = rec["created"] + self.cfg["api"]["batch_max_wait_hours"] * 3600
        while True:
            b = self.client.messages.batches.retrieve(rec["batch_id"])
            if b.processing_status == "ended":
                break
            if time.time() > deadline:
                raise RuntimeError(f"batch {rec['batch_id']} did not finish in time; re-run to resume")
            time.sleep(self.cfg["api"]["batch_poll_seconds"])
        # A run stopped during the live retries below (at the spending cap, say) reads these results
        # again when it resumes; they are written to the ledger only the first time.
        already = rec.get("ledgered", False)
        out, errors, redo, cut = {}, {}, [], set()
        first = next(iter(reqs.values()))
        for res in list(self.client.messages.batches.results(rec["batch_id"])):
            k = ids.get(res.custom_id)
            r = reqs.get(k)                          # None: no longer asked for
            if res.result.type != "succeeded":
                if r is not None:
                    redo.append(k)
                continue
            msg = res.result.message
            if not already:
                role = r["role"] if r else rec.get("roles", {}).get(res.custom_id, first["role"])
                tag = r["tag"] if r else rec.get("tags", {}).get(res.custom_id, f"{phase_tag}:{k}")
                self.ledger.add(msg.model, msg.usage, role, tag, self.cycle, batch=True)
            if r is None:
                continue
            if msg.stop_reason in ("refusal", "max_tokens", SCHEMA_FAILED):
                redo.append(k)
                if msg.stop_reason == "max_tokens":
                    cut.add(k)
                continue
            try:
                out[k] = self._finish(_text(msg), r.get("schema"), k)
            except ValueError:
                redo.append(k)
        if not already:
            rec["ledgered"] = True
            rec_file.write_text(json.dumps(rec))
        for k in redo:                                   # live retry (with fallbacks, larger limit)
            r = reqs[k]
            try:
                out[k] = self.call(r["role"], r["system"], r["user"], r.get("schema"), tag=r["tag"] + "#live",
                                   max_tokens=MAX_OUTPUT if k in cut else None)
            except (Refused, ValueError) as e:
                print(f"  {r['tag']} skipped: {e}", flush=True)
                errors[k] = e
        if missing:
            # Sent only after the live retries: a run stopped during those finds this batch's record
            # when it resumes and has sent no supplementary batch yet, so none is sent twice.
            print(f"  batch {rec['batch_id']} ({phase_tag}) lacks {len(missing)} request(s) asked for since "
                  "it was submitted; sending them in a supplementary batch", flush=True)
            more, more_errors = self._batch({k: reqs[k] for k in missing}, phase_tag + "_more")
            out.update(more)
            errors.update(more_errors)
        rec_file.rename(rec_file.with_suffix(".done.json"))
        return out, errors

    # ------------------------------------------------------------------ tool-using agent
    def agent(self, role: str, system: str, user: str, toolset, max_turns: int, tag: str = "",
              server_tools: list | None = None) -> str:
        """Run a tool loop until the model stops calling tools, or its conversation is nearly full. Returns its
        final text."""
        if self.mock:
            return self.mock.agent(role, user, toolset, tag)
        tools = list(toolset.definitions()) + list(server_tools or [])
        messages = [{"role": "user", "content": user}]
        final = ""
        # Tool loops wait on local test runs that can outlast the 5-minute cache, after which
        # the whole transcript is written again at full price. The 1-hour cache costs 1.6x
        # per write but survives those waits. (Same lifetime on the system block: a longer
        # lifetime may not follow a shorter one in a request.)
        cache = {"type": "ephemeral"}
        if self.cfg["api"].get("agent_cache_ttl", "1h") == "1h":
            cache = {"type": "ephemeral", "ttl": "1h"}
        window, told = int(self.cfg["api"].get("context_tokens", 1_000_000)), 0
        for turn in range(max_turns):
            params = self._params(role, system, messages, None, tools, cache)
            params["cache_control"] = cache                       # cache the growing transcript
            msg = self._live(params, role, f"{tag}#t{turn}")
            messages.append({"role": "assistant", "content": msg.content})
            final = _text(msg) or final
            calls = [b for b in msg.content if b.type == "tool_use"]
            if msg.stop_reason == "pause_turn":
                continue
            if calls:
                results, size = [], _conversation_tokens(msg)
                for c in calls:
                    if msg.stop_reason == "max_tokens":
                        body, err = ("This tool call was cut off by the output limit and was NOT executed. "
                                     "Write large files in several smaller calls (write_file, then "
                                     "append_file)."), True
                    else:
                        body, err = toolset.execute(c.name, c.input)
                    results.append({"type": "tool_result", "tool_use_id": c.id, "content": body[:60000],
                                    "is_error": err})
                chars = sum(len(r["content"]) for r in results)              # code has about 3 characters per token
                full = size + chars // 2 > CONTEXT_FULL * window
                for r in results:
                    if full and len(r["content"]) > CONTEXT_CUT:
                        r["content"] = (r["content"][:CONTEXT_CUT // 2] + "\n... (cut: this conversation is nearly "
                                        "full) ...\n" + r["content"][-CONTEXT_CUT // 2:])
                size += sum(len(r["content"]) for r in results) // 2
                if size > CONTEXT_END * window:
                    print(f"  {tag}: session ended after {turn + 1} turns: its conversation has reached about {size:,} "
                          f"of {window:,} tokens", flush=True)
                    break
                if turn == max_turns - 3:
                    results.append({"type": "text", "text": "You have 2 turns left. Finish now: make sure "
                                    "every required file is written, then stop calling tools."})
                elif full and told < 2:
                    told = 2
                    results.append({"type": "text", "text": f"This conversation is nearly full (about {size:,} of "
                                    f"{window:,} tokens); long tool results are cut from now on. Finish now: complete "
                                    "and test what you have begun, make sure every required file is written, then stop "
                                    "calling tools."})
                elif size > CONTEXT_WARN * window and told < 1:
                    told = 1
                    results.append({"type": "text", "text": f"This conversation has used about {size:,} of its "
                                    f"{window:,} tokens. Read only what you still need, by line range, and complete "
                                    "what you have begun rather than starting anything new."})
                messages.append({"role": "user", "content": results})
                continue
            if msg.stop_reason == "max_tokens":
                messages.append({"role": "user", "content": "Your message was cut off. Continue from where "
                                                             "you stopped."})
                continue
            break
        return final
