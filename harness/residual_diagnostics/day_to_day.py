"""From day to day: what the remaining changes of the RV follow."""
import numpy as np

from harness.residual_diagnostics import pearson, robust_sigma

TITLE = "From day to day: what the remaining RV changes follow"
ABOUT = ("For all pairs of epochs 0.5 to 5 days apart: the change of the RV against the change of each quantity. "
         "Slow variations nearly cancel in such pairs, so a correlation points to a short-term signal that is still "
         "uncorrected: rotating active regions (activity indicators), the time of day (hour angle), the atmosphere "
         "(airmass, water vapour) or the calibration (drift). Changes beyond 5 robust standard deviations count as 5.")
KEYS = ["fwhm", "bisector", "ca_hk", "h_alpha", "blue_minus_red", "comb_blue_minus_red", "hour_angle", "solar_airmass",
        "water_vapour", "drift"]


def compute(ep):
    i, j = np.triu_indices(ep.n, 1)
    lag = ep.t[j] - ep.t[i]
    m = (lag > 0.5) & (lag < 5.0)
    i, j = i[m], j[m]
    dc, dp = ep.corrected[j] - ep.corrected[i], ep.pipeline[j] - ep.pipeline[i]
    rows = []
    for key in KEYS:
        cv = ep.covariate(key)
        if cv is None:
            continue
        dx = cv[1][j] - cv[1][i]
        ok = np.isfinite(dx)
        if ok.any():                                             # one bad header value must not decide the result
            lim = 5 * robust_sigma(dx[ok])
            dx = np.clip(dx, -lim, lim) if lim > 0 else dx
        if ok.sum() < 10 or np.std(dx[ok]) == 0:
            continue
        rows.append([f"change of {cv[0]}", pearson(dx, dc), pearson(dx, dp)])
    n = int(np.unique(np.concatenate([i, j])).size)
    return {"header": ["quantity", "Pearson r (corrected)", "Pearson r (pipeline)"], "rows": rows,
            "note": f"{i.size} pairs of {n} epochs, each epoch in several pairs: |r| above "
                    f"{3.0 / np.sqrt(max(n, 1)):.2f} is roughly 3 sigma from zero."}
