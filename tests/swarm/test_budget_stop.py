"""Offline checks of the spending-cap / out-of-credit paths and of Batches API records (fake API
client; nothing is billed). Everything happens in a scratch directory."""
from _common import SMALL_SWARM, check, finish, setup

tmp = setup("budget")

import json                                      # noqa: E402
import os                                        # noqa: E402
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

finish(tmp)
