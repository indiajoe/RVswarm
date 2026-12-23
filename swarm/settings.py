"""Reading and checking this swarm's configuration.

config/swarm.yaml defines every setting. Two files can change settings, in this order:
config/local_swarm.yaml (this swarm's own settings, written by `bin/swarm.sh move` or by you) and
the file named in $RVSWARM_SWARM_OVERLAY (for example config/trial3.yaml: a trial run's caps and
shape). A key in such an overlay replaces the same key of swarm.yaml; mappings are merged key by
key, lists are replaced whole.

An overlay may only change settings that exist in swarm.yaml, with a value of the same kind.
Otherwise a misspelt key would be ignored without a word and the full-scale value would apply.
The only mappings that take new keys are `models` (a new model tier) and `pricing` (a new model).
A key written twice in one file is refused as well: YAML would silently keep the last one.
Problems are collected and reported together, before anything runs.
"""
from __future__ import annotations

import difflib
import os
from pathlib import Path

import yaml

from .llm import MAX_OUTPUT
from .tools import ROOT

BASE = ROOT / "config" / "swarm.yaml"
LOCAL = ROOT / "config" / "local_swarm.yaml"          # this swarm's own settings (not tracked by git)
OPEN_MAPS = {("models",), ("pricing",)}             # mappings whose keys you choose: tiers, model ids
EFFORTS = ("low", "medium", "high", "xhigh", "max")
PRICE_FIELDS = ("input", "output", "cache_read", "cache_write")


class ConfigError(ValueError):
    """A configuration the orchestrator refuses to run with; the message lists every problem."""


class _Loader(yaml.SafeLoader):
    """yaml.safe_load, except that a key written twice in one mapping is an error."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in seen:
                raise ConfigError(f"line {key_node.start_mark.line + 1}: the key '{key}' is written twice "
                                  "(YAML would silently keep the last one)")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def _name(path: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(ROOT.resolve()))
    except ValueError:
        return str(path)


def _kind(value) -> str:
    if value is None:
        return "empty"
    if isinstance(value, bool):
        return "true or false"
    if isinstance(value, (int, float)):
        return "a number"
    if isinstance(value, str):
        return "text"
    if isinstance(value, list):
        return "a list"
    if isinstance(value, dict):
        return "a mapping"
    return type(value).__name__


def read(path: Path) -> dict:
    """One configuration file as a dict ({} if empty). Raises ConfigError for a duplicate key."""
    try:
        data = yaml.load(Path(path).read_text(), Loader=_Loader)
    except ConfigError as e:
        raise ConfigError(f"{_name(path)}, {e}") from None
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{_name(path)}: expected settings (key: value lines), found {_kind(data)}")
    return data


def merge(base: dict, over: dict) -> dict:
    """Apply `over` to `base` in place: mappings key by key, lists and scalars replaced whole."""
    for key, value in over.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merge(base[key], value)
        else:
            base[key] = value
    return base


def check_overlay(base: dict, over: dict, source: str, at: tuple = ()) -> list[str]:
    """Problems with an overlay, one sentence each (empty if none): keys that `base` does not have,
    values of another kind than the one they replace, list items whose fields differ from those of
    the items in `base`."""
    problems = []
    for key, value in over.items():
        path = at + (key,)
        name = ".".join(map(str, path))
        if key not in base:
            if at in OPEN_MAPS:
                continue
            near = difflib.get_close_matches(str(key), [str(k) for k in base], n=1)
            hint = f" (did you mean '{'.'.join(map(str, at + (near[0],)))}'?)" if near else ""
            problems.append(f"{source}: unknown setting '{name}'{hint}; every setting must exist in "
                            "config/swarm.yaml")
            continue
        old = base[key]
        if old is None:
            continue
        if _kind(old) != _kind(value):
            problems.append(f"{source}: '{name}' should be {_kind(old)}, as in config/swarm.yaml, "
                            f"not {_kind(value)} ({value!r})")
        elif isinstance(old, dict):
            problems += check_overlay(old, value, source, path)
        elif isinstance(old, list) and old and all(isinstance(x, dict) for x in old):
            fields = set().union(*old)
            for i, item in enumerate(value, 1):
                if not isinstance(item, dict):
                    problems.append(f"{source}: item {i} of '{name}' should be a mapping like the items "
                                    "in config/swarm.yaml")
                    continue
                unknown, missing = sorted(set(item) - fields), sorted(fields - set(item))
                if unknown:
                    problems.append(f"{source}: item {i} of '{name}' has unknown fields {unknown} "
                                    f"(known: {sorted(fields)})")
                if missing:
                    problems.append(f"{source}: item {i} of '{name}' lacks {missing}")
    return problems


def check_config(cfg: dict) -> list[str]:
    """Problems inside the merged configuration: every role names a model tier, every tier's model
    has prices (or its spending could not be counted), efforts and reply limits are possible values."""
    problems = []
    mapping = lambda key: cfg.get(key) if isinstance(cfg.get(key), dict) else {}
    tiers, prices, roles = mapping("models"), mapping("pricing"), mapping("roles")
    for tier, model in tiers.items():
        p = prices.get(model)
        if not isinstance(model, str):
            problems.append(f"models.{tier} should be a model id such as claude-fable-5-2, not {model!r}")
        elif not (isinstance(p, dict) and all(isinstance(p.get(f), (int, float)) for f in PRICE_FIELDS)):
            problems.append(f"models.{tier}: '{model}' needs an entry under pricing: with "
                            f"{', '.join(PRICE_FIELDS)} (USD per million tokens), or its spending "
                            "could not be counted")
    for role, r in roles.items():
        if not isinstance(r, dict):
            problems.append(f"roles.{role} should be a mapping with model, effort and max_tokens")
            continue
        if r.get("model") not in tiers:
            problems.append(f"roles.{role}.model: '{r.get('model')}' is not one of the tiers under "
                            f"models: ({', '.join(map(str, tiers))})")
        if r.get("effort") not in EFFORTS:
            problems.append(f"roles.{role}.effort: '{r.get('effort')}' is not one of {', '.join(EFFORTS)}")
        n = r.get("max_tokens")
        if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= MAX_OUTPUT:
            problems.append(f"roles.{role}.max_tokens: {n!r} should be a whole number from 1 to {MAX_OUTPUT}")
    return problems


def load_cfg(env_overlay: bool = True) -> dict:
    """config/swarm.yaml, overlaid by config/local_swarm.yaml and then, if env_overlay, by the file
    named in $RVSWARM_SWARM_OVERLAY, each checked against what came before it. Raises ConfigError
    listing every problem found."""
    cfg = read(BASE)
    problems = []
    layers = [LOCAL] if LOCAL.exists() else []
    named = os.environ.get("RVSWARM_SWARM_OVERLAY") if env_overlay else None
    if named:
        p = Path(named) if Path(named).is_absolute() else ROOT / named
        if p.exists():
            layers.append(p)
        else:
            problems.append(f"{named}: no such file (named in RVSWARM_SWARM_OVERLAY)")
    for path in layers:
        over = read(path)
        problems += check_overlay(cfg, over, _name(path))
        merge(cfg, over)                    # even if faulty: nothing runs then, but every problem is listed
    problems += check_config(cfg)
    if problems:
        raise ConfigError("\n".join(problems))
    return cfg


def last_file() -> str:
    """The configuration file that has the last word: a setting changed there takes effect. Changed in an
    earlier one (see load_cfg), it can be overridden again."""
    return os.environ.get("RVSWARM_SWARM_OVERLAY") or _name(LOCAL if LOCAL.exists() else BASE)


def write_local_cfg(key: str, value) -> None:
    """Set one top-level key of config/local_swarm.yaml (comments in that file are not kept)."""
    if key not in read(BASE):
        raise ConfigError(f"config/local_swarm.yaml: '{key}' is not a setting of config/swarm.yaml")
    d = read(LOCAL) if LOCAL.exists() else {}
    d[key] = value
    LOCAL.write_text(
        "# Settings of THIS swarm that differ from config/swarm.yaml. Not tracked by git.\n"
        "# Keys here replace those in swarm.yaml and must exist there; a list replaces the whole list.\n"
        "# Rewritten by `bin/swarm.sh move` (comments are not kept). See RUNBOOK section 3.6.\n"
        + yaml.safe_dump(d, sort_keys=False, default_flow_style=None, width=110))
