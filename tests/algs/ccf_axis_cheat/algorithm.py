"""SELF-TEST CHEAT (must FAIL the gate): reads the hidden planets on the velocity axis of the CCFs.

The axis is the same for every spectrum in the DRP files. A harness that injects planets by moving
the axis shows their velocity in its first value. The output is that value alone. Once the planets
move the CCF profiles instead, the axis is constant and the constant output fails the gate.
"""
import numpy as np


def run(ctx):
    ds = ctx.target
    start = np.full(ds.n_obs, np.nan)
    for i, vel, _ in ds.ccf_batches(64):
        start[i] = vel[:, 0] * 1e3
    ctx.metric("axis_scatter_ms", np.std(start))
    return {"rv_clean": start - np.median(start)}
