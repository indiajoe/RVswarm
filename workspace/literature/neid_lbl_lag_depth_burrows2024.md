# NEID line-by-line analysis of HD 26965: lagged indicators and depth-dependent line RVs (Burrows et al. 2024)

Kind of approach: line-by-line RVs on NEID spectra; lag-shifted linear detrending against indicators;
depth-binned RVs and depth metric as diagnostics. A worked NEID example (night-time star, not the Sun).

## Citation

* Burrows, A., Halverson, S., Siegel, J. C., Gilbertson, C., Luhn, J., Burt, J., Bender, C. F., Roy, A.,
  Terrien, R. C., Vangstein, S., Mahadevan, S., Wright, J. T., Robertson, P., Ford, E. B., Stefansson, G.,
  et al. (2024). "The Death of Vulcan: NEID Reveals That the Planet Candidate Orbiting HD 26965 Is Stellar
  Activity." AJ 167, 243. arXiv:2404.17494.

## The idea in three sentences

The 42-45 day RV signal of the K dwarf HD 26965 had been proposed as a planet. With NEID spectra the authors
show (i) that classical indicators track the RV once shifted by a lag of several days, so that lagged
linear detrending removes most of the signal, and (ii) that the amplitude of the signal in individual
line RVs depends on line depth, as expected for suppression of convective blueshift and not for a planet.
Both diagnostics are generic.

## Algorithm, step by step

1. LBL pipeline on NEID L2 spectra: pre-processing, template built from the observations, per-line RV by
   first-order template matching (Dumusque 2018 formalism), sigma clipping of lines, bulk RV as the weighted
   mean of line RVs.
2. Line parameters measured on the template: depth; symmetry (used to reject blends).
3. Lag estimation between bulk RV and each indicator (Ca II H&K, H-alpha, Ca IRT, CCF FWHM, contrast, BIS,
   depth metric) by two routes: a GP model of each series, and direct interpolation with a scan over shifts.
4. Shift each indicator by its lag, interpolate linearly to the RV epochs (dropping the first days to avoid
   extrapolation), linear detrend of RV.
5. Line selection without bias: choose lines by symmetry and by 2-sigma significance of the line-versus-bulk
   correlation |R|/sigma_R > 2 (keeps anti-correlated lines), rather than by a cut on R, because for
   shallow (noisy) lines a given R requires a steeper slope.
6. Depth-binned RVs: bins of normalised depth 0.05-0.2, 0.25-0.4, 0.5-0.65 chosen to have similar
   photon-limited errors (1-3 m/s); compare amplitudes; slope of line RV versus bulk RV as a function of depth.
7. Depth metric D(t) of Siegel et al. (2022) as a further indicator.

## Data products needed

NEID L2 spectra and DRP indicators - the same products as ours. The lag step needs sampling dense
relative to the lag (several days) - marginal with one spectrum every few days.

## Reported performance

* Lags of RV relative to indicators: 4.7-6.7 days (GP) and 4.9-6.4 days (interpolation), e.g.
  Ca II H&K 6.66 +- 0.56 d, CCF BIS 6.39 +- 0.79 d, depth metric 5.28 +- 1.73 d (rotation period about 42 d).
* After shifting: R = 0.73 (S_HK) and 0.72 (depth metric); BIS lowest at 0.46.
* Lagged detrending lowers the periodogram power near the rotation period by 57.6 % (Ca IRT) to 83 % (S_HK).
* 660 lines pass symmetry + significance cuts, 52 of them anti-correlated (suspected subtle blends).
* Correlation slope with bulk RV depends on line depth, consistent with convective-blueshift suppression.

## Limitations and failure cases reported

* Line selection by correlation with bulk RV is biased for shallow lines (their section 5.2.2).
* The goal is diagnosis (planet or activity), not delivering cleaned RVs at the 10 cm/s level.
* K dwarf with a 42-day rotation period; on the Sun the lag would be scaled (about 1-3 days according to
  Collier Cameron et al. 2019 as quoted elsewhere in this library).
* An FF'-model injection-recovery test is given in their appendix (not read in detail).

## Planet-signal preservation

Indicators are shift-invariant; lagging them does not change that. Linear detrending with one lagged
regressor has little capacity to absorb a planet unless the planet period is close to the rotation period.

## Relevance (librarian's remark)

Evidence on NEID data that (a) instantaneous regression on indicators under-performs because of the
lag (a 6-day lag at a 42-day period is about a seventh of a cycle), and (b) depth-resolved line RVs carry a
measurable differential signal at NEID's resolution and S/N for a V = 4.4 star - the Sun's S/N is far higher.
