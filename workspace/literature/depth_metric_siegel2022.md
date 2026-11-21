# The depth metric D(t): co-added depth variations of activity-sensitive lines (Siegel et al. 2022)

Kind of approach: line-by-line, line-strength (not RV) indicator built from selected lines; used as a
regressor / GP training series.

## Citations

* Siegel, J. C., Rubenzahl, R. A., Halverson, S., Howard, A. W. (2022). "Into the Depths: a new activity
  metric for high-precision radial velocity measurements based on line depth variations." AJ 163, 260
  (volume and page as I recall them; not verified). arXiv:2204.05810.
* Precursor on line-depth variability: Wise, A. W., Dodson-Robinson, S. E., Bevenour, K., Provini, A.
  (2018), AJ 156, 180, arXiv:1808.09009 (see `activity_sensitive_line_lists.md`).

## The idea in three sentences

Some photospheric lines change depth with activity (temperature/Zeeman sensitivity), and depth is
unaffected by a Doppler shift. Averaging the normalised depths of the most activity-sensitive few per
cent of lines gives a high-S/N indicator that tracks the RV activity signal at least as well as CCF FWHM or
log R'HK. That indicator is then used in decorrelation, FF'-like or GP models of the RVs.

## Algorithm, step by step

1. LBL processing as in Dumusque (2018): reference (master) spectrum, per-line windows, per-line RV from
   `S_ij = A [S_ref + dS_ref/dlambda * dlambda]`.
2. Per-line depth `d_ij = 1 - min(S_ij)/C_ij`, where C_ij is the mean of the leftmost and rightmost pixel
   fluxes of the window (native pixel sampling; spline interpolation gave indistinguishable results).
   Normalised depth `dt_ij = d_ij / d_i,ref`. Uncertainties propagated from flux errors. 4-sigma clipping.
3. Sensitivity of line i: Pearson R between the bulk RV_j and dt_ij, averaged over 1000 Monte Carlo draws
   of the noise. Activity-sensitive set = lines with R below the 5th percentile of the R distribution
   (> 60 lines for Alpha Cen B, > 50 for HD 13808). The bulk RV is used rather than log R'HK because
   chromospheric indices lag the RV.
4. Weighted mean depth `dt(t) = sum_i dt_ij/sigma_ij^2 / sum_i 1/sigma_ij^2`; `dt_0 = max(dt) + std(dt)`;
   **D(t) = 1 - dt(t)/dt_0**.
5. Use: (a) linear decorrelation of RV against D; (b) FF'-style model (Aigrain et al. 2012) with D playing
   the role of the flux; (c) quasi-periodic GP trained on D(t), hyper-parameters then used for the RV GP.
6. Compared against line selection (Dumusque 2018) and the shallow-minus-deep proxy (Cretignier et al.
   2020; shallow 0.1 < d < 0.4, deep d > 0.6, corrected RV = RV - (RV_shallow - RV_deep)).

## Data products needed

Spectra with uncertainties, master spectrum, line list. For the FF' and GP variants also time sampling
dense enough to take time derivatives / constrain a quasi-periodic kernel (Alpha Cen B 2010 was
observed at very high cadence) - not available with one spectrum every few days.

## Reported performance

* Alpha Cen B, HARPS 2010: RV RMS 2.67 m/s -> 1.18 m/s (D-based FF' model) and 1.02 m/s (D-based GP);
  these beat linear decorrelation and the two LBL methods and match FWHM- or log R'HK-based FF'/GP models.
  A K = 1 m/s, 5-day injected planet is characterised correctly.
* D(t) has the highest linear correlation with RV among D, FWHM and log R'HK for both stars.
* HD 13808 (multi-year cycle, two planets): the D-based FF' model is preferred by DIC/BIC/WAIC.
* Activity-sensitive lines are mostly deeper lines at longer wavelengths.

## Limitations and failure cases reported

* Sensitivity is defined by correlation with the star's own RV, so strong planetary signals dilute or bias
  the selection (acknowledged by the authors).
* Linear decorrelation with D alone is the weakest variant - the gain comes from time-domain (FF', GP)
  modelling, which needs dense sampling and a known rotation period.
* The physical origin of depth variability is not established (Zeeman splitting suggested by Wise et al.).
* Tested at the 1 m/s level on stars with 2-3 m/s activity signals, not at 10-20 cm/s.

## Planet-signal preservation

D(t) is shift-invariant (depths, not positions). Selection of lines by correlation with RV does use the
planet-bearing RV, but it only decides which depths are averaged - it cannot put a Doppler signal into
D. Absorption can then only occur in the regression/GP stage. Tested with one 1 m/s, 5-day injection.
