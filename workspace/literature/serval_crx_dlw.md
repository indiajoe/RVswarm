# Chromatic index (CRX) and differential line width (dLW) from template-matching residuals (SERVAL)

Kind of approach: spectrum-level indicators from least-squares template matching; wavelength dependence of
RV as an activity diagnostic.

## Citation

* Zechmeister, M., Reiners, A., Amado, P. J., Azzaro, M., Bauer, F. F., Bejar, V. J. S., et al. (2018).
  "Spectrum radial velocity analyser (SERVAL). High-precision radial velocities and two alternative
  spectral indicators." A&A 609, A12. arXiv:1710.10114.

## The idea in three sentences

A planet shifts all wavelengths by the same velocity, whereas a spot's RV effect depends on the
spot-photosphere contrast and hence on wavelength; the slope of per-order RV against log-wavelength (the
chromatic index) is therefore a planet-free activity diagnostic. Likewise, the residuals of a
template-matching fit, projected on the template's second derivative, measure a change of line width
without building a CCF. Both come for free from a least-squares RV code.

## Algorithm, step by step

1. Template: co-add all spectra of the star (B-spline regression in the stellar frame with iterative
   kappa-sigma clipping, kappa = 5, <= 3 iterations).
2. Per order o: least-squares fit of the observed spectrum with the shifted template times a low-order
   polynomial -> RV v(o) and error.
3. Mean RV: weighted mean over orders.
4. **Chromatic index**: fit `v(o) = alpha + beta ln(lambda_o)`; beta is the CRX (units m/s per Np, i.e. per
   factor e in wavelength). Re-parametrised as `v(o) = v + beta ln(lambda_o / lambda_v)`.
5. **dLW**: correlate the fit residuals with the second derivative of the template; for Gaussian lines
   `dLW = sigma * Delta sigma` (m^2/s^2), a width-change measure analogous to the CCF FWHM. Per order, then
   averaged.
6. Diagnostic use: an RV-CRX (anti-)correlation flags activity; subtracting the fitted slope times CRX is
   the simplest correction.

## Data products needed

Per-order RVs with errors (`ds.order_rv`, `ds.order_weight` exist for NEID, about 77 orders with CCFs) or
spectra for one's own template matching; second-derivative projection needs spectra.

## Reported performance

* HARPS data: RV precision at the 1 m/s level (code validation).
* CARMENES VIS, active M dwarf YZ CMi: clear RV-CRX anti-correlation; the authors call the chromatic index
  an excellent tool at 700-900 nm to identify "and perhaps even correct for" activity-induced RVs.
* dLW behaves as an alternative to FWHM.
* No corrected-RMS figure for solar-type stars in this paper.

## Limitations and failure cases reported / known

* Chromaticity is strong for spot-dominated, rapidly rotating M dwarfs. For the Sun the RV is dominated by
  suppression of convective blueshift in faculae, whose chromatic signature is weaker and tangled with the
  fact that line depths and line density (hence formation heights) change with wavelength (my remark,
  consistent with the depth/formation-temperature papers in this library).
* CRX is also produced by instrumental and atmospheric effects: differential extinction across the solar
  disc, colour-dependent drift, telluric residuals - all present in NEID solar data per DATA_DESCRIPTION.
* Template co-adding can ring when the barycentric velocity coverage is small; the authors offer
  penalised splines for that case. The solar frame shift is only about +-0.5 km/s over the year, so this
  caveat applies to solar data.
* Per-order RVs are noisy: CRX precision is limited by the lever arm in ln(lambda).

## Planet-signal preservation

CRX is a slope of per-order RVs: an achromatic shift changes the intercept only, so CRX is planet-free.
dLW comes from the second-derivative projection, orthogonal to the first-derivative (shift) term for
symmetric lines. One or two regressors: negligible absorption capacity.

## Librarian's remark

A cheap generalisation available in our data: instead of a single slope, PCA of the centred per-order RV
matrix `order_rv - weighted mean over orders` (the per-order analogue of YARARA V2's LBL PCA; see
`yarara.md`) yields several planet-free chromatic regressors. This is a suggestion, not a published result.

## Newer cards (added 2026-12-23)

* The chromatic index across 215 M dwarfs and the gain from subtracting it:
  `chromaticity_carmenes_jeffers2025.md`.
