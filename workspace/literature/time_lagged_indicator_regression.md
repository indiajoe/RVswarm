# Time lags between solar RVs and activity indicators; lag- and derivative-aware regression

Kind of approach: time-domain regression of RV on activity indicators with a time shift, a time derivative or a cross-covariance kernel; motivated by measured RV-indicator lags on the Sun.

## Citations

* Collier Cameron, A., Mortier, A., Phillips, D., Dumusque, X., Haywood, R. D., Langellier, N., et al. (2019). "Three years of Sun-as-a-star radial-velocity observations on the approach to solar minimum." MNRAS 487, 1082-1100. arXiv:1904.12186. doi:10.1093/mnras/stz1215. (Sections 4.3-5 read.)
* Maldonado, J., Phillips, D. F., Dumusque, X., Collier Cameron, A., Haywood, R. D., Lanza, A. F., et al. (2019). "Temporal evolution and correlations of optical activity indicators measured in Sun-as-a-star observations." A&A 627, A118. arXiv:1906.03002. doi:10.1051/0004-6361/201935233. (Abstract read.)
* Lag or phase measurements in papers carded elsewhere: Hara et al. 2022, A&A 658, A177 (`frequency_domain_diagnostics.md`); Camacho et al. 2023, MNRAS 519, 5439 and Barragán et al. 2022, MNRAS 509, 866 (`multidimensional_gp.md`); Haywood et al. 2016, MNRAS 457, 3637 and Haywood et al. 2022, ApJ 935, 6, section III.5 and appendix A (`ffprime.md`).
* Not read: Santos et al. 2014 (HD 41248, RV rises 2-3 d before FWHM; cited by Collier Cameron et al. 2019); Meunier et al. 2019 (RV-Ca II H&K hysteresis in cycle 23; cited by Haywood et al. 2022).
* Existing cards with lagged regression: `fiesta.md` (integer-day lags), `neid_lbl_lag_depth_burrows2024.md` (lags 4.7-6.7 d on HD 26965), `depth_metric_siegel2022.md` (FF' with the depth metric).

## The idea in three sentences

On the Sun, the RV maximum of an active-region passage comes about 1 day before the FWHM maximum and about 3 days before the BIS maximum; since each passage lasts about a week, this offset removes most of the instantaneous RV-BIS correlation although their periodograms look alike. The offset can be modelled by shifting each indicator in time, by adding its time derivative as a regressor (a·I(t) + b·I'(t) = a·I(t + b/a) to first order; my expansion), or by a multi-output GP with derivative terms. Collier Cameron et al. conclude that line shape alone, without time-domain information, cannot recover the RV.

## Algorithm, step by step

Assembled from the cited papers; none gives a complete solar recipe.
1. Measure lags: discrete cross-correlation of daily values (Edelson & Krolik method; Collier Cameron et al.; Camacho et al.); phase difference of windowed sine fits at P_rot (Hara et al.); phase spectrum of the coherence (Dodson-Robinson et al. 2022); GP or interpolation scans (Burrows et al. 2024).
2. Explicit lag: RV(t) = c0 + sum_k c_k·I_k(t - L_k), indicators interpolated (linearly in FIESTA II and Burrows et al.; a GP fitted to the indicator alone is the smooth alternative); L_k fitted or scanned.
3. Derivative form: RV = c0 + sum_k (a_k·I_k + b_k·I_k'), with I_k' from a GP fitted to the indicator. This is the regression analogue of RV = Vc·G + Vr·G'; Barragán et al. note that such a mixture looks like a phase-shifted copy of the indicator.
4. Multi-output GP with derivative terms (`multidimensional_gp.md`); for GPRN, a second node with the derivative kernel or explicit lag parameters (proposed by Camacho et al., untested).
5. Fit coefficients jointly with any planet model; validate out of sample.

## Data products needed

Indicator series sampled densely relative to the lag, so that they can be interpolated or differentiated; Collier Cameron et al. used daily medians of many exposures.

## Reported performance

Lag measurements (no solar RMS from a lag model in the papers read):
* HARPS-N Sun, July 2015 to October 2018, daily medians (Collier Cameron et al.): RV leads BIS by 3 d and FWHM by 1 d (1-d bins); RV against BIS nearly uncorrelated; an extra day-to-day RV scatter of about 0.4 m/s is attributed to calibration.
* HARPS-N Sun 2015-2018 (Camacho et al.): RV leads BIS, FWHM and log R'HK by 1-2 d.
* HARPS-N Sun, 3 yr (Hara et al.): the 26-d RV signal leads log R'HK by 1.5 +- 0.5 d (20 +- 6 deg of phase), steady over the data.
* Sun via Vesta, 2011 (Haywood et al. 2016): log R'HK resembles the RV shifted by a few days; Spearman RV vs log R'HK only 0.26 (second half of the run; 0.18 overall).
* SDO/HMI-derived RV, unsigned flux and S index over cycle 24 (Haywood et al. 2022): no significant time shift; but a hysteresis over the cycle (300-d smoothing): RV per unit S index differs between rising and declining phases.
* HARPS-N Sun (Maldonado et al.): the S index-RV correlation strengthens at higher activity.
Lagged regressions: FIESTA II with lags 1.89 -> 0.94 m/s in-sample (`fiesta.md`); HD 26965 (`neid_lbl_lag_depth_burrows2024.md`).

## Limitations and failure cases reported

* The lag is partly a measurement effect: a Gaussian fit to a CCF carrying an antisymmetric travelling perturbation is not symmetric about disc-centre passage, and suppression of flows by vertical fields is most visible about 40 deg from disc centre; so the lag differs between indicators and may depend on the rotation period (Collier Cameron et al.).
* Spectrograph lags of 1-3 d contrast with no lag among SDO-based quantities (Haywood et al. 2022).
* A single-node GPRN cannot represent the lag (Camacho et al.).
* The cycle hysteresis means one global coefficient per indicator is not exact over a cycle.

## Planet-signal preservation

The regressors come from indicators only; a lag or derivative adds one parameter per indicator, so the capacity to absorb a planet stays small. With a free lag the risk is largest near P_rot and its harmonics, where a shifted indicator can mimic a coherent sinusoid (my inference). No solar injection test of a lagged regression was found.

## Relevance to NEID solar L2 data (librarian's remark)

* NEID L2 provides Ca II H&K, H-alpha, Na D, Ca IRT and per-order CCFs (FWHM, BIS computable), so every variant transfers; lags may differ between chromospheric and photospheric indicators.
* With at most one epoch per day and often several days between epochs, a 1-3-day lag is shorter than the sampling interval: derivative regressors from a GP fitted to each indicator alone are better posed than interpolated shifts.
* 2021-2025 spans the rise and maximum of cycle 25: slowly varying coefficients (per season) or a hysteresis term are candidate, untested remedies.
* A cheap first check: the DCF of NEID daily RVs against each L2 index, compared with the HARPS-N values above.

## Newer cards (added 2026-12-23)

* Two explanations of the solar RV's lead: facular brightening combined with rotation
  (`faculae_mhd_rv_kroll2026.md`), or dark spots (`fenrir_physical_gp_hara2025.md`).
