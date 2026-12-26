"""How similar the corrected RVs are to those of the best other algorithms."""
import numpy as np

from harness.residual_diagnostics import pearson

TITLE = "Similarity to the best algorithms"
ABOUT = ("Your corrected RVs against those of the best algorithm of each other approach family (full stage, gate "
         "passed) and of the hand-written baselines, on the same epochs. A high correlation within years means that "
         "what is left is common to both methods: the Sun, the instrument or the RV both start from. A low one means "
         "that it is specific to the method; then averaging the two would lower the scatter (last column).")


def compute(ep):
    rows, others = [], list(ep.others)
    comb = ep.covariate("comb_mean")
    if others and comb is not None:
        others.append(("mean of the comb-calibrated orders", "no correction", comb[1]))
    for name, family, x in others:
        ok = np.isfinite(x) & np.isfinite(ep.corrected)
        if ok.sum() < 10 or np.std(x[ok]) == 0:
            continue
        a, b = ep.corrected[ok] - ep.corrected[ok].mean(), x[ok] - x[ok].mean()
        rows.append([f"{name} ({family})", float(np.std(b)), pearson(a, b),
                     pearson(ep.within_years(ep.corrected), ep.within_years(x)), float(np.std((a + b) / 2))])
    return {"header": ["algorithm (family)", "its RMS (m/s)", "Pearson r with yours",
                       "Pearson r, each year's mean subtracted", "RMS of the average of both (m/s)"],
            "rows": rows,
            "note": f"RMS of your corrected RVs: {np.std(ep.corrected):.3g} m/s." if rows else
                    "No other algorithm has passed the full stage yet."}
