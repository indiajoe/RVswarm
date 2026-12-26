"""Offline checks of the spending-cap / out-of-credit paths and of Batches API records (fake API
client; nothing is billed). Everything happens in a scratch directory."""
from _common import SMALL_SWARM, check, finish, setup

tmp = setup("budget")

import json                                      # noqa: E402
import os                                        # noqa: E402
import time                                      # noqa: E402
import types                                     # noqa: E402
from pathlib import Path                         # noqa: E402

os.environ["RVSWARM_STATE_DIR"] = str(tmp / "state")
os.environ["RVSWARM_SWARM_OVERLAY"] = SMALL_SWARM
os.environ["RVSWARM_MOCK_LLM"] = "1"            # no real client is built; a fake one is put in below

import anthropic                                 # noqa: E402
try:
    import httpx2 as httpx                       # what anthropic 2.x is built on
except ImportError:
    import httpx
from swarm import llm as L                       # noqa: E402
from swarm import cycle as C                     # noqa: E402


def api_error(cls, status, message):
    req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    body = {"type": "error", "error": {"type": "invalid_request_error", "message": message}}
    return cls(f"Error code: {status} - {body}", response=httpx.Response(status, request=req), body=body)


CREDIT = "Your credit balance is too low to access the Anthropic API. Please go to Plans & Billing to upgrade or purchase credits."

# 1. the test swarm's overlay merges into the full configuration
cfg = C.load_cfg()
check("overlay: its cap of 1 USD replaces all three limits",
      [cfg["budget"][k] for k in ("usd_per_cycle", "usd_per_month", "usd_total")] == [1, 1, 1], cfg["budget"])
check("overlay: one implementation at a time, other api keys kept",
      cfg["api"]["max_concurrency"] == 1 and cfg["api"]["use_batches"] is True
      and "max_retries" in cfg["api"] and "batch_poll_seconds" in cfg["api"], cfg["api"])
check("price table has the fallback models", {"claude-fable-5-1", "claude-opus-5"} <= set(cfg["pricing"]))

# 2. recognising the out-of-credit refusal
check("credit error recognised", L._out_of_credit(api_error(anthropic.BadRequestError, 400, CREDIT)))
check("other 400 not taken for a credit error",
      not L._out_of_credit(api_error(anthropic.BadRequestError, 400, "messages: text content blocks must be non-empty")))
check("AccountExhausted is a BudgetExceeded (phases re-raise it)", issubclass(L.AccountExhausted, L.BudgetExceeded))

llm = L.LLM(cfg, tmp / "state")
llm.mock = None
llm.cycle = 1


class FakeStream:
    def __init__(self, exc):
        self.exc = exc

    def __enter__(self):
        raise self.exc

    def __exit__(self, *a):
        return False


llm.client = types.SimpleNamespace(beta=types.SimpleNamespace(messages=types.SimpleNamespace(
    stream=lambda **kw: FakeStream(api_error(anthropic.BadRequestError, 400, CREDIT)))))
try:
    llm.call("review", "system", "user", tag="c001_review:P01#0")
    check("live call: out of credit raises AccountExhausted", False, "no exception")
except L.AccountExhausted as e:
    check("live call: out of credit raises AccountExhausted", "credit balance" in str(e))

# 2b. an API that does not answer: a request is tried 8 times over about 40 minutes, then ApiUnavailable,
#     which the phases pass on (llm.transient) instead of recording failed work, and `loop` waits out
req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
tries, slept, real_time = [], [], L.time


class NoSleep:
    def __getattr__(self, name):
        return getattr(real_time, name)

    def sleep(self, s):
        slept.append(s)


llm.client = types.SimpleNamespace(beta=types.SimpleNamespace(messages=types.SimpleNamespace(
    stream=lambda **kw: tries.append(1) or FakeStream(anthropic.APIConnectionError(request=req)))))
L.time = NoSleep()
try:
    llm.call("review", "system", "user", tag="c001_review:P01#0")
    got = "no exception"
except L.ApiUnavailable as e:
    got = str(e)
L.time = real_time
check("live call: no connection through 8 tries (40 minutes of waits) raises ApiUnavailable",
      "c001_review:P01#0 failed after repeated retries" in got and len(tries) == 8 and sum(slept) == 2420,
      (got, len(tries), sum(slept)))
cases = [("ApiUnavailable", L.ApiUnavailable("x"), True),
         ("no connection", anthropic.APIConnectionError(request=req), True),
         ("a time-out", anthropic.APITimeoutError(request=req), True),
         ("500", api_error(anthropic.InternalServerError, 500, "internal error"), True),
         ("529 overloaded", api_error(anthropic.OverloadedError, 529, "Overloaded"), True),
         ("429 rate limit", api_error(anthropic.RateLimitError, 429, "rate limited"), True),
         ("400 out of credit", api_error(anthropic.BadRequestError, 400, CREDIT), False),
         ("401 bad key", api_error(anthropic.AuthenticationError, 401, "invalid x-api-key"), False),
         ("a budget limit", L.BudgetExceeded("usd_total reached"), False),
         ("a programming error", KeyError("x"), False)]
wrong = [name for name, e, want in cases if L.transient(e) != want]
check("transient: outages, overloads and rate limits pass by themselves; credit, credentials, limits and bugs do not",
      not wrong, wrong)

# 3. a batch resumed after a stop in its live retries is not written to the ledger twice
usage = types.SimpleNamespace(input_tokens=1000, output_tokens=2000, cache_read_input_tokens=0,
                              cache_creation_input_tokens=0, cache_creation=None, server_tool_use=None)


def message(text):
    return types.SimpleNamespace(model="claude-fable-5-2", usage=usage, stop_reason="end_turn",
                                 content=[types.SimpleNamespace(type="text", text=text)])


results = [types.SimpleNamespace(custom_id="r0000", result=types.SimpleNamespace(type="succeeded", message=message("A"))),
           types.SimpleNamespace(custom_id="r0001", result=types.SimpleNamespace(type="succeeded", message=message("B"))),
           types.SimpleNamespace(custom_id="r0002", result=types.SimpleNamespace(type="errored"))]
created = []
batches = types.SimpleNamespace(
    create=lambda requests: created.append(len(requests)) or types.SimpleNamespace(id="batch_1"),
    retrieve=lambda bid: types.SimpleNamespace(processing_status="ended"),
    results=lambda bid: iter(results))
llm.client = types.SimpleNamespace(messages=types.SimpleNamespace(batches=batches))
ledger_file = tmp / "state" / "ledger.jsonl"
rows = lambda: [l for l in ledger_file.read_text().splitlines() if l.strip()] if ledger_file.exists() else []
before = len(rows())
items = {"P01": "u1", "P03": "u2", "P05": "u3"}
reqs = {k: {"role": "propose", "system": "system", "user": u, "schema": None, "tag": f"c001_propose:{k}"}
        for k, u in items.items()}


def stop(*a, **k):
    raise L.AccountExhausted("the API refused c001_propose:P05#live: credit balance too low")


llm.call = stop
try:
    llm._batch(reqs, "c001_propose")
    check("batch: stop during the live retry propagates", False, "no exception")
except L.AccountExhausted:
    check("batch: stop during the live retry propagates", True)
rec = tmp / "state" / "batches" / "c001_propose.json"
check("batch: two results priced once, record kept for the resume",
      len(rows()) - before == 2 and rec.exists() and json.loads(rec.read_text()).get("ledgered") is True)
llm.call = lambda role, system, user, schema=None, tag="", **kw: "C (live)"
out = llm._batch(reqs, "c001_propose")[0]
check("batch: resume returns all three, submits nothing new, adds no ledger rows",
      out == {"P01": "A", "P03": "B", "P05": "C (live)"} and created == [3] and len(rows()) - before == 2,
      f"out={out} created={created} new_rows={len(rows()) - before}")
check("batch: record closed after the resume", not rec.exists() and rec.with_suffix(".done.json").exists())
check("batch: the record names each request's role and ledger tag",
      json.loads(rec.with_suffix(".done.json").read_text()).get("tags", {}).get("r0002") == "c001_propose:P05"
      and json.loads(rec.with_suffix(".done.json").read_text()).get("roles", {}).get("r0002") == "propose")

# 3b. a batch resumed after the requests changed (a PRIORITY file added, a setting changed in between):
#     the new requests go to a supplementary batch; a reply no longer wanted is billed, so it is priced
done = lambda cid, text: types.SimpleNamespace(custom_id=cid, result=types.SimpleNamespace(type="succeeded",
                                                                                           message=message(text)))
by_batch = {"batch_old": [done("r0000", "P01 reply"), done("r0001", "P03 reply")],
            "batch_more": [done("r0000", "H01 reply")]}
sent = []
llm.client = types.SimpleNamespace(messages=types.SimpleNamespace(batches=types.SimpleNamespace(
    create=lambda requests: sent.append([r["custom_id"] for r in requests]) or types.SimpleNamespace(id="batch_more"),
    retrieve=lambda bid: types.SimpleNamespace(processing_status="ended"),
    results=lambda bid: iter(by_batch[bid]))))
rec = tmp / "state" / "batches" / "c001_reproduce.json"
rec.write_text(json.dumps({"batch_id": "batch_old", "ids": {"r0000": "P01", "r0001": "P03"},   # as written
                           "created": time.time()}))                                         # before 2026-11-27
reqs = {k: {"role": "reproduce", "system": "system", "user": "u", "schema": None, "tag": f"c001_reproduce:{k}"}
        for k in ("P03", "H01")}
before = len(rows())
out = llm._batch(reqs, "c001_reproduce")[0]
check("resumed batch: a request asked for since the stop goes to a supplementary batch",
      out == {"P03": "P03 reply", "H01": "H01 reply"} and sent == [["r0000"]], f"out={out} sent={sent}")
tags = sorted(json.loads(r)["tag"] for r in rows()[before:])
check("resumed batch: the reply no longer wanted is priced as well",
      tags == ["c001_reproduce:H01", "c001_reproduce:P01", "c001_reproduce:P03"], tags)
check("resumed batch: both records closed",
      not rec.exists() and rec.with_suffix(".done.json").exists()
      and (rec.parent / "c001_reproduce_more.done.json").exists(), sorted(p.name for p in rec.parent.iterdir()))

# 3c. with a single request left, a batch sent before the stop is still resumed, not bypassed live
by_batch["batch_two"] = [done("r0000", "M1 reply"), done("r0001", "M2 reply")]
rec = tmp / "state" / "batches" / "c001_moderate.json"
rec.write_text(json.dumps({"batch_id": "batch_two", "ids": {"r0000": "M1", "r0001": "M2"}, "created": time.time()}))
llm.call = lambda role, system, user, schema=None, tag="", **kw: "live reply"
out = llm.call_many("moderate", "system", {"M1": "u"}, phase_tag="c001_moderate")
check("resumed batch with one request left: the reply comes from the batch",
      out == {"M1": "M1 reply"} and len(sent) == 1 and not rec.exists(), f"out={out} sent={sent}")

# 4. a model missing from the price table is counted at the dearest listed rates
usd = llm.ledger.add("claude-unlisted-9", types.SimpleNamespace(input_tokens=1_000_000, output_tokens=0), "review", "x", 1)
check("unlisted model priced at the dearest input rate (10 USD/MTok)", abs(usd - 10.0) < 1e-9, usd)

# 5. the orchestrator stops with exit code 2 and says what to do
logged = []
C.log = lambda m: logged.append(m)
for exc, want in ((L.AccountExhausted("the API refused c001_implement:P01#t3: credit balance too low"), "add credit"),
                  (L.BudgetExceeded("usd_per_cycle reached: spent $180.40 of $180"), SMALL_SWARM)):
    class Dummy:
        def run(self, only=None, _e=exc):
            raise _e
    C.Cycle = Dummy
    try:
        C._run_or_loop(types.SimpleNamespace(cmd="run", only=None))
        check(f"stop message for {type(exc).__name__}", False, "no exit")
    except SystemExit as se:
        check(f"stop message for {type(exc).__name__}: exit 2, says '{want}'", se.code == 2 and want in logged[-1], logged[-1:])

print("--- which phases go through the Message Batches API")
llm, sent = L.LLM(cfg, tmp / "batch_state"), []
llm.mock = None
llm._batch = lambda reqs, tag: (sent.append("batch"), ({k: "x" for k in reqs}, {}))[1]
llm._live_many = lambda reqs: (sent.append("live"), ({k: "x" for k in reqs}, {}))[1]
llm.call_many("critique", "s", {"a": "u", "b": "u"}, phase_tag="c001_critique")
llm.call_many("classify", "s", {"a": "u", "b": "u"}, phase_tag="c001_classify")
rec = llm._record_file("c002_classify")
rec.parent.mkdir(parents=True, exist_ok=True)
rec.write_text("{}")
llm.call_many("classify", "s", {"a": "u"}, phase_tag="c002_classify")
check("reviews are batched, the cheap classification is not, unless its batch was sent before a stop",
      sent == ["batch", "live", "batch"], sent)

print("--- a tool loop ends before its conversation outgrows the context window")


class Reader:
    """A toolset whose every call returns 50,000 characters."""
    definitions = staticmethod(lambda: [])
    execute = staticmethod(lambda name, inp: ("x" * 50000, False))


def tool_loop(obeys):
    """LLM.agent with a model that reads five files a turn, for ever or until it is asked to finish."""
    llm = L.LLM(cfg, tmp / "loop_state")
    llm.mock, seen = None, []

    def live(params, role, tag):
        chars = sum(len(m["content"]) if isinstance(m["content"], str) else sum(len(b.get("content") or b.get("text", ""))
                    for b in m["content"] if isinstance(b, dict)) for m in params["messages"])
        if chars / 3 > 1_000_000:                                      # what the API does
            raise api_error(anthropic.BadRequestError, 400, f"prompt is too long: {chars // 3} tokens > 1000000 maximum")
        last = params["messages"][-1]["content"]
        seen.append([b for b in last if isinstance(b, dict)] if isinstance(last, list) else [])
        asked = any("Finish now" in b.get("text", "") for b in seen[-1])
        usage = types.SimpleNamespace(input_tokens=2, cache_read_input_tokens=chars // 3 - 2, cache_creation_input_tokens=0,
                                      output_tokens=0)
        if obeys and asked:
            return types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text="done")], stop_reason="end_turn", usage=usage)
        return types.SimpleNamespace(content=[types.SimpleNamespace(type="tool_use", id=str(i), name="read_file", input={})
                                              for i in range(5)], stop_reason="tool_use", usage=usage)

    llm._live = live
    try:
        return llm.agent("toolsmith", "system", "user", Reader(), 60, tag="t"), seen
    except anthropic.BadRequestError as e:
        return e, seen


out, seen = tool_loop(obeys=False)
notes = [b["text"] for turn in seen for b in turn if b.get("type") == "text"]
check("a model that reads on for ever: no error; asked once to read less and once to finish",
      out == "" and [("Read only what you still need" in n, "Finish now" in n) for n in notes[:2]] == [(True, False), (False, True)]
      and sum("nearly full (about" in n for n in notes) == 1, (out, notes))
sizes = [max(len(b["content"]) for b in turn if b.get("type") == "tool_result") for turn in seen if turn]
check("... long results are cut only once the conversation is nearly full", sizes[0] == 50000 and 8000 <= sizes[-1] < 8100, sizes)
out, seen = tool_loop(obeys=True)
check("a model that finishes when asked ends its session itself", out == "done", out)

finish(tmp)
