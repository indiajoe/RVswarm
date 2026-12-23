# Activity signal versus line depth; shallow-minus-deep RV as an activity proxy (Cretignier et al. 2020)

Kind of approach: line-by-line RVs grouped by a physical line property (depth as a stand-in for formation
height); differential RV proxy.

## Citation

* Cretignier, M., Dumusque, X., Allart, R., Pepe, F., Lovis, C. (2020). "Measuring precise radial velocities
  on individual spectral lines. II. Dependance of stellar activity signal on line depth." A&A 633, A76.
  arXiv:1912.05192.

## The idea in three sentences

Convective blueshift is larger for lines formed deep in the photosphere (shallow lines) than for strong
lines formed high up, so when magnetic regions inhibit convection the apparent redshift is larger for
shallow lines. Measured line by line on Alpha Cen B, the activity RV amplitude indeed scales with inverse
line depth. The difference between the RV of shallow lines and the RV of deep lines is therefore an
activity proxy that contains no planetary signal, and can be regressed out.

## Algorithm, step by step

1. LBL RVs as in Dumusque (2018) (see `lbl_dumusque2018.md`), with a revised window definition per line
   (their Appendix A) instead of a fixed 16 pixels.
2. Remove lines contaminated by tellurics: test each line's RV against the barycentric Earth velocity
   over the year (their section 3.1).
3. Classify lines by morphology (their Appendix C): blended / unblended and symmetric / asymmetric.
   Anti-correlated lines turn out to be mostly strong, asymmetric and blended.
4. Per-line activity sensitivity: slope and Pearson R of RV_i(t) against the mean RV_m(t) during the active
   2010 season; "correlated" = R > 0.3 at 2 sigma. Activity semi-amplitude of line i = slope x K of RV_m.
5. Result: for symmetric, unblended, correlated lines the semi-amplitude follows
   `K_CB [m/s] = 3.3 + 1.4/d + 0.40/d^2` (d = normalised line depth; Alpha Cen B only).
6. Mitigation A (selection): average only strong lines (d > 0.5).
7. Mitigation B (differential proxy): proxy(t; d0) = RV_shallow(<d0) - RV_deep(>d0). Fit a scaled copy
   of the proxy to every line's RV_i(t), subtract, then take the weighted mean. Several thresholds
   (e.g. d0 = 0.50 and 0.38) give several proxies that are fitted together.

## Data products needed

Spectra (flux, variance, wavelength, blaze), a line list with depths measured on the master spectrum,
telluric information or a way of flagging telluric-affected lines.

## Reported performance (Alpha Cen B, HARPS, 2010 season)

* At least 89 % of lines with reliable RVs correlate with the activity signal.
* RMS of RV_m from symmetric-unblended lines: 3.12 m/s; shallow (d < 0.5) subset 4.36 m/s; strong
  (d > 0.5) subset 2.86 m/s. Shallow lines carry an activity signal 1.5 times stronger.
* One differential proxy (d0 = 0.5): 3.12 -> 1.42 m/s (factor 2.2). Two proxies (0.50, 0.38): 0.84 m/s.
  Abstract: mitigation "down to about 0.8-0.9 m/s".

## Limitations and failure cases reported

* Shallow lines have poor RV precision, so removing them barely changes the mean RV (2.86 vs 3.12 m/s):
  selection alone is weak; the differential proxy is what works.
* The depth law is calibrated on one K1 dwarf in one active season; the authors expect the same form with
  a different scale for other stars (convective velocities in the Sun are about twice those of Alpha Cen B).
* Blends and asymmetric lines behave differently (some anti-correlate) and must be excluded or treated
  separately.
* Depth is an imperfect proxy of formation height (see `formation_temperature_rv.md`).
* Only inhibition of convective blueshift is addressed; the spot/facula flux effect has a different
  line-to-line pattern.

## Planet-signal preservation

The proxy is a difference of two RVs measured on the same spectrum, so a Doppler shift cancels exactly:
the regressor is planet-free by construction. Regressing it out can still remove planet signal through
chance correlation in time, but with one or two regressors this is small. Photon noise of the proxy is
added to the corrected RV (scaled by the fitted coefficient) - with noisy shallow lines this can be the
limiting cost at the 10-20 cm/s level (my remark).

## Newer cards (added 2026-12-23)

* On the HARPS-N Sun, RVs of whole lines (template matching) showed no dependence on line depth; only the
  positions of the line bottoms did (`convective_blueshift_plages_meunier2024.md`).
* Spot contrast is a second possible cause of lines that move the opposite way
  (`anticorrelated_line_families_larue2025.md`).
