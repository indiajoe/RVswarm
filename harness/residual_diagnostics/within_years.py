"""Scatter and correlations once the slow change over the years is taken out."""
import numpy as np

from harness.residual_diagnostics import pearson, spearman
from harness.residual_diagnostics.conditions import KEYS

TITLE = "Within calendar years: scatter and correlations without the slow change"
ABOUT = ("The mean of each calendar year is first subtracted from the RVs and from each quantity, so that the slow "
         "change over the years (activity cycle, instrument) does not dominate. Comparing the two RMS rows shows "
         "how much of the scatter is slow. The RMS that is scored is that of all epochs, without this subtraction.")
MIN_PER_YEAR = 3          # epochs of a year with fewer are left out: their mean would be mostly their own noise


def compute(ep):
    year = np.floor(ep.decimal_year).astype(int)
    keep = np.isin(year, [y for y in np.unique(year) if np.count_nonzero(year == y) >= MIN_PER_YEAR])

    def within(x):
        x = np.where(keep & np.isfinite(x), x, np.nan)
        for y in np.unique(year[keep]):
            m = year == y
            if np.isfinite(x[m]).any():
                x[m] -= np.nanmean(x[m])
        return x

    c, p = within(ep.corrected), within(ep.pipeline)
    rms = lambda x: float(np.nanstd(x))
    rows = []
    for key in KEYS:
        cv = ep.covariate(key)
        if cv is None:
            continue
        label, x = cv
        x = within(x)
        if np.isfinite(x).sum() < 10 or np.nanstd(x) == 0:
            continue
        rows.append([label, pearson(x, c), spearman(x, c), pearson(x, p)])
    n = int(np.isfinite(c).sum())
    return [
        {"header": ["scatter (m/s)", "corrected", "pipeline"],
         "rows": [["RMS, all epochs", rms(ep.corrected), rms(ep.pipeline)],
                  ["RMS after subtracting each year's mean", rms(c), rms(p)]]},
        {"header": ["quantity, each year's mean subtracted", "Pearson r (corrected)", "Spearman rho (corrected)",
                    "Pearson r (pipeline)"],
         "rows": rows,
         "note": f"{n} epochs: |r| above {3.0 / np.sqrt(max(n, 1)):.2f} is about 3 sigma from zero for uncorrelated noise."},
    ]
