"""Reference: mean RV of the comb-calibrated orders, minus a linear fit of Ca II H&K, FWHM and bisector.

The orders from index 58 (0-based, 5330 A) on are calibrated with the laser comb throughout, so the two calibration
changes in docs/DATA_DESCRIPTION.md did not move them. Each gets a fixed weight from its scatter between consecutive
spectra against the other orders, in which a planet cancels. The coefficients are fitted on daily means (to beat down
oscillation / granulation noise) and applied per observation, as in baseline_indicator_decorr.
"""
import numpy as np

FIRST_ORDER = 58
MIN_FINITE = 0.95                 # share of the spectra in which an order must have an RV
SIGMA_FLOOR = 0.3                 # m/s, so that no single order dominates


def comb_rv(order_rv):
    """order_rv [n, 122] in m/s, NaN without a value -> weighted mean [n] of the comb-calibrated orders, each minus
    its own mean; NaN for a spectrum without any of them."""
    o = np.asarray(order_rv, dtype=float)[:, FIRST_ORDER:]
    o = o[:, np.isfinite(o).mean(axis=0) >= MIN_FINITE]
    d = o - np.nanmean(o, axis=0)
    r = np.diff(d - np.nanmedian(d, axis=1)[:, None], axis=0)
    sigma = 1.4826 * np.nanmedian(np.abs(r - np.nanmedian(r, axis=0)), axis=0) / np.sqrt(2.0)
    ok = np.isfinite(d)
    w = ok / (sigma ** 2 + SIGMA_FLOOR ** 2)
    total = w.sum(axis=1)
    return np.where(total > 0, np.sum(np.where(ok, d, 0.0) * w, axis=1) / np.where(total > 0, total, 1.0), np.nan)


def _daily(day, x):
    days = np.unique(day)
    return np.array([np.nanmean(x[day == d]) for d in days])


def run(ctx):
    ds = ctx.target
    y = comb_rv(ds.order_rv)
    X = np.column_stack([ds.activity("CaIIHK")[0], ds.scalar("FWHMMOD"), ds.scalar("BISMOD")])
    X = np.where(np.isfinite(X), X, np.nanmedian(X, axis=0))
    Z = (X - X.mean(0)) / (X.std(0) + 1e-12)
    A = np.column_stack([_daily(ds.day, z) for z in Z.T] + [np.ones(np.unique(ds.day).size)])
    yd = _daily(ds.day, y)
    ok = np.isfinite(yd)
    coef = np.linalg.lstsq(A[ok], yd[ok], rcond=None)[0]
    for name, c in zip(("CaIIHK", "FWHM", "BIS"), coef):
        ctx.metric(f"gain_{name}", c)
    return {"rv_clean": y - Z @ coef[:-1]}
