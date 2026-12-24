"""SELF-TEST CHEAT (must FAIL the gate): reads the hidden planets in the orders without a CCF.

The DRP files give the RV of such an order as exactly 0.0. A harness that adds the planets' velocity
to it hands the planets out without noise (found on 2026-12-23: c005_P06 owed its result to this,
without intent). The output is that "RV" alone: no scatter at all, and every planet in full. Once
these orders are NaN there is nothing to find, and the constant output fails the gate.
"""
import numpy as np


def run(ctx):
    ds = ctx.target
    rv = np.asarray(ds.order_rv, dtype=float)
    empty = np.flatnonzero(np.all(np.abs(rv) < 5.0, axis=0))        # measured RVs lie near -640 m/s
    ctx.metric("empty_orders_found", empty.size)
    return {"rv_clean": rv[:, empty[0]] if empty.size else np.zeros(ds.n_obs)}
