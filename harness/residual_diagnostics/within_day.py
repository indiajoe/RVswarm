"""Within a day: how the RVs and the activity indicators change with airmass."""
import numpy as np

TITLE = "Within a day: dependence on airmass"
ABOUT = ("From days with at least two spectra: the change per unit of airmass, after the day's mean is subtracted from "
         "both. The Sun changes little within a day, so a slope comes mainly from the atmosphere. For the indicators it "
         "says how much an uncorrected indicator would carry of it into an algorithm that uses it; their rows are "
         "the same in every report.")
KEYS = ["blue_minus_red", "comb_blue_minus_red", "fwhm", "bisector", "ca_hk", "h_alpha"]


def compute(ep):
    s = ep.singles()
    air = s.covariate("solar_airmass")
    if air is None:
        return {"header": ["quantity", "change per unit airmass", "t-value"], "rows": [], "note": "No airmass in the data."}
    x, rows, used = air[1], [], (0, 0)
    for label, y in [("corrected RV (m/s)", s.corrected), ("pipeline RV (m/s)", s.pipeline)] + [
            cv for cv in map(s.covariate, KEYS) if cv is not None]:
        dx, dy = [], []
        for d in ep._days:
            i = np.flatnonzero((ep._day == d) & np.isfinite(x) & np.isfinite(y))
            if i.size >= 2:
                dx.append(x[i] - x[i].mean())
                dy.append(y[i] - y[i].mean())
        dof = sum(v.size for v in dx) - len(dx) - 1
        if dof < 8:
            continue
        a, b = np.concatenate(dx), np.concatenate(dy)
        sxx = float(np.sum(a * a))
        if sxx == 0 or np.std(b) == 0:
            continue
        k = float(np.sum(a * b)) / sxx
        rows.append([label, k, k / float(np.sqrt(np.sum((b - k * a) ** 2) / dof / sxx))])
        used = (len(dx), a.size)
    return {"header": ["quantity", "change per unit airmass", "t-value"], "rows": rows,
            "note": f"{used[1]} spectra on {used[0]} days."}
