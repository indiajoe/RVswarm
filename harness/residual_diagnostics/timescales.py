"""On which timescales the residuals vary: the structure function. Periods and amplitudes left in the RVs are not
shown, by decision of the human scientists (2026-12-26): they would help an algorithm to suppress signals."""
import numpy as np

TITLE = "Where in time the residual variation sits"
ABOUT = ("The structure function, sqrt(mean squared difference / 2) over pairs of epochs separated by the given "
         "lag. White noise gives the same value at every lag; a value rising with lag means slow (red) "
         "structure, and the lag where it rises tells the timescale. The first row compares single spectra of "
         "the same day (the other rows: daily means).")

# day by day up to 8 days: a calibration error of each day is there in full after 1 day, solar changes grow over days
LAGS = [("1 d", 0.5, 1.5), ("2 d", 1.5, 2.5), ("3 d", 2.5, 3.5), ("4-5 d", 3.5, 5.5), ("6-8 d", 5.5, 8.5),
        ("9-15 d", 8.5, 15.5), ("16-40 d", 15.5, 40.5), ("41-120 d", 40.5, 120.5), ("121-400 d", 120.5, 400.5),
        ("401-2000 d", 400.5, 2000.5)]


def compute(ep):
    t, c, p = ep.t, ep.corrected, ep.pipeline
    i, j = np.triu_indices(ep.n, 1)
    lag = np.abs(t[j] - t[i])
    dc, dp = c[j] - c[i], p[j] - p[i]
    ok = np.isfinite(dc) & np.isfinite(dp)
    sc, sp = ep.same_day_differences()
    sf = [["same day", int(sc.size)] + [float(np.sqrt(np.mean(x ** 2) / 2)) if x.size >= 10 else None for x in (sc, sp)]]
    for label, lo, hi in LAGS:
        m = ok & (lag >= lo) & (lag < hi)
        k = int(m.sum())
        sf.append([label, k,
                   float(np.sqrt(np.mean(dc[m] ** 2) / 2)) if k >= 10 else None,
                   float(np.sqrt(np.mean(dp[m] ** 2) / 2)) if k >= 10 else None])
    return {"header": ["lag between epochs", "pairs", "corrected (m/s)", "pipeline (m/s)"], "rows": sf}
