# Line RVs regressed on each line's own shape changes, with a free RV per day: NEID Sun (Salzer et al. 2025)

Kind of approach: line-by-line linear model with day and line fixed effects; 330 daily NEID solar spectra,
cross-validated in blocks. No simulated data and no detection test in the paper.

## Citations

* Salzer, J., Cisewski-Kehe, J., Ford, E. B., Zhao, L. L. (2025). "Searching for Low-Mass Exoplanets Amid
  Stellar Variability with a Fixed Effects Linear Model of Line-by-Line Shape Changes."
  AJ 170, 179. doi:10.3847/1538-3881/adf29d. arXiv:2502.11930 (v1, 17 Feb 2025). (Full text of v1 read,
  arXiv HTML; the published version may differ.) Code: github.com/Joesalzer/ExoRV_LM.

## The idea in three sentences

The RV of each line is contaminated by that line's own shape changes, with a slope that differs from line to
line. Fit all line RVs together: line-specific slopes on the shape changes, a constant per line, and one free
RV per day common to all lines. The day terms are the cleaned RVs; a planet moves all lines alike and goes into
them.

## Algorithm, step by step

1. NEID DRP v1.2, 1 Jan 2021 - 7 Jul 2023; all spectra of a day averaged (over 200 on a clear day); 330 days.
   No data June-Nov 2022 (fire); 15 badly calibrated days of Nov 2022 dropped.
2. Lines: 910 isolated VALD lines away from tellurics; 778 left after removing failed fits, continuum slopes at
   the limit (+-0.7), constant widths and physical orders 116-118. 3896-9892 A, median depth 0.324. A line seen
   in two orders counts twice.
3. v_lt = RV of line l on day t by template fitting against the line's time average.
4. 14 shape terms per line and day:
   * a, b, d, w from f = [a + b(lam - lam_o)] [1 - d exp(-(lam - lam_c)^2 / (2 w^2))];
   * Hermite-Gaussian coefficients H, degrees 0 and 2-10, of the residual from the mean line, made orthogonal
     to a shift: H - D (H.D)/(D.D), D = dH/dv from the mean line shifted by a small velocity.
   Subtract each line's time mean; scale each term to unit standard deviation over all lines.
5. v_lt = mu + alpha_t + beta_l + sum_b theta_lb x_ltb + noise, with sum alpha = sum beta = 0 and an extra
   offset between the 227 days before and the 103 after the fire. Ordinary least squares with a sparse design
   matrix (one column per day, per line, and per line and shape term): 11,999 parameters.
6. Cleaned RV = alpha_t relative to its group. For a held-out day: mean over lines of
   v_lt - (mu + group + beta_l + sum_b theta_lb x_ltb), parameters and scalings from the other days.
7. Errors: wild bootstrap, residual / (1 - leverage) times one random sign per line, 2,500 draws.

## Data products needed

Spectra with wavelengths and errors, a line list (VALD). No activity index, no time model.

## Reported performance (RMS of the daily RVs, m/s; true RV = 0)

| model | all days fitted | 1 day out | 14-day window out | 56-day window out |
|---|---|---|---|---|
| no shape terms | 1.919 | 1.930 | 1.967 | 2.026 |
| Gaussian terms only / Hermite only | 1.818 / 1.745 | - | - | - |
| all 14 terms, same slope for all lines | 2.145 | - | - | - |
| all 14 terms, slopes per line | 0.575 | 0.580 | 0.594 | 0.612 |
| the same after LASSO selection | 0.581 | 0.585 | 0.600 | 0.618 |

* 99 % bootstrap interval of the 0.575: 0.554-0.717. Mean formal error of a daily RV: 0.2418 m/s.
* Residual scatter of a line RV: 27.674 -> 6.770 m/s.

## Limitations and failure cases reported

* Equal weights for all lines and days; correlated errors ignored in the fit; linear terms only.
* Better AIC/BIC does not always mean better RVs (common-slope model).
* Neither set of terms helps much alone, together they remove 70 %; the paper does not say why.

## Planet-signal preservation

By construction: a shift common to all lines goes into alpha_t, and the slopes are learned only from what
differs between lines, so neither the true RV nor the planets need to be known. The authors state that an
injected planet would change no result, but show no injection. This needs shape terms that do not react to a
shift: true for H, unproven for a, b, d, w. Test: shift the spectra, refit the terms, apply the slopes (mine).

## Relevance to NEID solar L2 data (librarian's remark)

* Lowest block-validated NEID residual in this library from a method that never regresses the common RV.
  SCALPELS reaches 0.34-0.51 m/s out of sample (`neid_solar_ford2024.md`) but does regress it.
* Everything is in the L2 files; about 500 epochs exceed their 330 days.
* Photon noise of a median line in one 20-min epoch is about 2-3 m/s (my estimate), below the 6.8 m/s residual;
  granulation is averaged less than in daily means.
* 6.77/sqrt(778) = 0.24 m/s is the floor of equal weighting: weight lines by residual variance, add lines.
