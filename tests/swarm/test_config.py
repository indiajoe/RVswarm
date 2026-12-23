"""Offline checks of swarm/settings.py, the reading of config/swarm.yaml and its overlays: an overlay
may only change settings that exist in swarm.yaml, with values of the same kind; roles, model tiers,
prices and limits must fit together; a key written twice is refused; every overlay in config/ is
valid; and every setting in swarm.yaml is read somewhere in swarm/. Also that the curated literature
library, as large as it is now, reaches the proposers without being cut off."""
from _common import REPO, check, finish, setup

tmp = setup("config")

import ast                                         # noqa: E402
import os                                          # noqa: E402
import subprocess                                  # noqa: E402
import sys                                         # noqa: E402

from swarm import settings as S                    # noqa: E402

S.LOCAL = tmp / "local_swarm.yaml"                 # this swarm's own local_swarm.yaml is not read
base = S.read(S.BASE)


def problems_with(text: str, local: str | None = None) -> str:
    """The ConfigError message for an overlay with this text ('' if it loads)."""
    over = tmp / "overlay.yaml"
    over.write_text(text)
    os.environ["RVSWARM_SWARM_OVERLAY"] = str(over)
    if local is not None:
        S.LOCAL.write_text(local)
    try:
        S.load_cfg()
        return ""
    except S.ConfigError as e:
        return str(e)
    finally:
        S.LOCAL.unlink(missing_ok=True)


print("--- the configurations in the repository")
os.environ.pop("RVSWARM_SWARM_OVERLAY", None)
try:
    cfg = S.load_cfg()
    err = ""
except S.ConfigError as e:
    cfg, err = None, str(e)
check("config/swarm.yaml loads and passes its own checks", cfg is not None, err)
for p in sorted((REPO / "config").glob("*.yaml")) + [REPO / "tests" / "swarm" / "small_swarm.yaml"]:
    if p.name in ("swarm.yaml", "harness.yaml"):
        continue
    os.environ["RVSWARM_SWARM_OVERLAY"] = str(p)
    try:
        S.load_cfg()
        err = ""
    except S.ConfigError as e:
        err = str(e)
    check(f"overlay {p.relative_to(REPO)} is valid", not err, err)

print("--- overlays may only change existing settings, with values of the same kind")
msg = problems_with("cycle:\n  select_per_cyle: 5\n")
check("a misspelt nested key is refused, with a suggestion",
      "unknown setting 'cycle.select_per_cyle'" in msg and "did you mean 'cycle.select_per_cycle'" in msg, msg)
msg = problems_with("budgets:\n  usd_total: 5\n")
check("a misspelt top-level key is refused, with a suggestion",
      "unknown setting 'budgets'" in msg and "did you mean 'budget'" in msg, msg)
msg = problems_with("api:\n  use_batches: 'no'\n")
check("text where swarm.yaml has true/false is refused", "'api.use_batches' should be true or false" in msg, msg)
msg = problems_with("cycle: 5\n")
check("a number where swarm.yaml has a mapping is refused", "'cycle' should be a mapping" in msg, msg)
check("a whole number may replace a decimal and vice versa",
      problems_with("cycle:\n  optimise_min_core_hours: 2.5\n  max_family_share: 1\n") == "")
msg = problems_with("proposer_slots:\n  - {id: P01, persona: x, knowledge: none, view: spectra, colour: red}\n"
                    "  - {id: P02, persona: y}\n")
check("proposer slots with unknown or missing fields are refused",
      "item 1 of 'proposer_slots' has unknown fields ['colour']" in msg
      and "item 2 of 'proposer_slots' lacks ['knowledge', 'view']" in msg, msg)
check("a shorter list replaces the whole list",
      problems_with("skeptics: [skeptic_physics]\nbootstrap_reproductions: []\n") == "")
msg = problems_with("cycle:\n  select_per_cyle: 5\n", local="scope:\n  allowd_uses: [ccf]\n")
check("config/local_swarm.yaml is checked too, and all problems are reported together",
      "local_swarm.yaml: unknown setting 'scope.allowd_uses'" in msg and "cycle.select_per_cyle" in msg
      and len(msg.splitlines()) == 2, msg)
msg = problems_with("cycle:\n  debate_rounds: 2\n  debate_rounds: 3\n")
check("a key written twice in one file is refused, with its line", "line 3: the key 'debate_rounds' is written twice" in msg, msg)
os.environ["RVSWARM_SWARM_OVERLAY"] = str(tmp / "no_such_overlay.yaml")
try:
    S.load_cfg()
    msg = ""
except S.ConfigError as e:
    msg = str(e)
check("a missing overlay file is refused", "no such file (named in RVSWARM_SWARM_OVERLAY)" in msg, msg)

print("--- roles, model tiers, prices and limits fit together")
check("a new model tier may be added and used by a role",
      problems_with("models:\n  cheap: claude-sonnet-5-5\nroles:\n  performance: {model: cheap}\n") == "")
msg = problems_with("roles:\n  toolsmith: {model: engineers}\n")
check("a role naming a tier that does not exist is refused", "roles.toolsmith.model: 'engineers' is not one of the tiers" in msg, msg)
msg = problems_with("models:\n  implementer: claude-fable-9\n")
check("a model without prices is refused (its spending could not be counted)",
      "models.implementer: 'claude-fable-9' needs an entry under pricing" in msg, msg)
check("a new model with prices is accepted",
      problems_with("models:\n  implementer: claude-new-1\npricing:\n  claude-new-1: "
                    "{input: 1.0, output: 5.0, cache_read: 0.1, cache_write: 1.25, cache_write_1h: 2.0}\n") == "")
msg = problems_with("roles:\n  review: {effort: extreme}\n")
check("an effort that does not exist is refused", "roles.review.effort: 'extreme' is not one of" in msg, msg)
msg = problems_with("roles:\n  review: {max_tokens: 200000}\n")
check("a reply limit above the models' maximum is refused", "roles.review.max_tokens: 200000 should be a whole number" in msg, msg)

print("--- config/local_swarm.yaml as `bin/swarm.sh move` writes it")
os.environ.pop("RVSWARM_SWARM_OVERLAY", None)
S.write_local_cfg("proposer_slots", base["proposer_slots"][:2])
try:
    n = len(S.load_cfg()["proposer_slots"])
except S.ConfigError as e:
    n = str(e)
check("write_local_cfg writes a panel that loads", n == 2, n)
try:
    S.write_local_cfg("proposer_slot", [])
    refused = False
except S.ConfigError:
    refused = True
check("write_local_cfg refuses a key that is not a setting", refused)
S.LOCAL.unlink(missing_ok=True)

print("--- every setting in config/swarm.yaml is read somewhere in swarm/")
literals = set()
for f in (REPO / "swarm").glob("*.py"):
    for node in ast.walk(ast.parse(f.read_text())):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            literals.add(node.value)


def paths(d, at=()):
    for k, v in d.items():
        yield at + (k,)
        if isinstance(v, dict) and at + (k,) not in S.OPEN_MAPS:
            yield from paths(v, at + (k,))


unread = [".".join(p) for p in paths(base) if p[:-1] not in S.OPEN_MAPS and p[-1] not in literals]
check("no setting in swarm.yaml is unknown to the code (a misspelt or forgotten one would be ignored)",
      not unread, unread)

print("--- the literature library fits the lengths at which `Cycle.library` cuts it off")
from swarm import cycle as C                       # noqa: E402  (only reads workspace/literature)
cards = {p.name: p.read_text().strip() for p in (REPO / "workspace" / "literature").glob("*.md")}
index = cards.pop("INDEX.md")
full, half_a, half_b = (C.Cycle.library(None, k) for k in ("full", "A", "B"))
cut = [n for n, t in cards.items() if t not in full or (t in half_a) == (t in half_b)]
check(f"proposers with the whole library get the index and all {len(cards)} cards uncut, the others every second card",
      index in full and not cut and "(truncated)" not in full + half_a + half_b, (len(index), len(full), cut[:5]))

print("--- the command line reports configuration problems instead of a traceback")
bad = tmp / "bad.yaml"
bad.write_text("cycle:\n  select_per_cyle: 5\n")
env = dict(os.environ, RVSWARM_SWARM_OVERLAY=str(bad), RVSWARM_MOCK_LLM="1")
r = subprocess.run([sys.executable, "-m", "swarm.cycle", "status"], cwd=REPO, env=env,
                   capture_output=True, text=True, timeout=600)
check("`swarm.cycle status` with a misspelt overlay key: exit 1, a plain message, no traceback",
      r.returncode == 1 and "Configuration problem; nothing was run" in r.stderr
      and "select_per_cyle" in r.stderr and "Traceback" not in r.stderr, (r.returncode, r.stderr[-800:]))

finish(tmp)
