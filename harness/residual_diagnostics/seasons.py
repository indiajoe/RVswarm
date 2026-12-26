"""Residuals grouped by season, calendar year and calibration period."""
import numpy as np

TITLE = "Residuals by season, year and calibration period"
ABOUT = ("First table: mean and RMS of the RVs per meteorological season (all years together). A seasonal pattern "
         "in the mean points to something that follows the Earth's orbit (barycentric frame, line widths through the "
         "Sun's apparent rotation, tellurics). Second table: RMS of the RVs in each calendar year, next to the "
         "yearly means of the activity index and the line width, which follow the activity cycle or show changes of "
         "the instrument. Third table: RMS in each calibration period (split at the two documented changes of the "
         "wavelength calibration). The mean RVs of years and periods are not published.")


def _row(label, m, ep):
    n = int(m.sum())
    if n < 3:
        return [label, n, None, None, None, None]
    c, p = ep.corrected[m], ep.pipeline[m]
    return [label, n, float(np.mean(c)), float(np.std(c)), float(np.mean(p)), float(np.std(p))]


def _relative(x, scale=None):
    """x minus its mean over all epochs, in units of its standard deviation or times `scale`; None if x is None."""
    if x is None or not np.isfinite(x).any():
        return None
    d, s = x - np.nanmean(x), np.nanstd(x)
    return d * scale if scale else (d / s if s > 0 else None)


def compute(ep):
    d = ep.day_of_year
    seasons = [("Dec-Feb", (d >= 335) | (d < 60)), ("Mar-May", (d >= 60) & (d < 152)),
               ("Jun-Aug", (d >= 152) & (d < 244)), ("Sep-Nov", (d >= 244) & (d < 335))]
    year = np.floor(ep.decimal_year).astype(int)
    columns = [_relative(ep.activity("CaIIHK")), _relative(ep.scalar("FWHMMOD"), 1e3)]
    yearly = []
    for y in np.unique(year):
        m = year == y
        if m.sum() < 3:
            yearly.append([str(y), int(m.sum())] + [None] * 4)
            continue
        yearly.append([str(y), int(m.sum()), float(np.std(ep.corrected[m])), float(np.std(ep.pipeline[m]))]
                      + [None if x is None or not np.isfinite(x[m]).any() else float(np.nanmean(x[m])) for x in columns])
    periods = []
    for k, label in enumerate(("until summer 2022", "until winter 2024/25", "since then")):
        m = ep.period == k
        rms = [float(np.std(x[m])) for x in (ep.corrected, ep.pipeline)] if m.sum() >= 3 else [None, None]
        periods.append([label, int(m.sum())] + rms)
    return [
        {"header": ["season", "n", "corrected mean (m/s)", "corrected RMS (m/s)",
                    "pipeline mean (m/s)", "pipeline RMS (m/s)"],
         "rows": [_row(label, m, ep) for label, m in seasons],
         "note": "Means are relative to the mean over all scored epochs. Groups with fewer than 3 epochs show '-'."},
        {"header": ["year", "n", "corrected RMS (m/s)", "pipeline RMS (m/s)", "Ca II H&K (std. dev. from the mean)",
                    "CCF FWHM (m/s from the mean)"],
         "rows": yearly,
         "note": "RMS about the year's own mean."},
        {"header": ["calibration period", "n", "corrected RMS (m/s)", "pipeline RMS (m/s)"], "rows": periods,
         "note": "RMS about the period's own mean."},
    ]
