# PCA of spectra with the Doppler direction removed: Davis et al. 2017 and Doppler-constrained PCA (DCPCA)

Kind of approach: spectrum-level (or CCF-level) data-driven basis, with the pure-shift direction projected
out before the PCA; scores used as activity indicators.

## Citations

* Davis, A. B., Cisewski, J., Dumusque, X., Fischer, D. A., Ford, E. B. (2017). "Insights on the Spectral
  Signatures of Stellar Activity and Planets from PCA." ApJ 846, 59. arXiv:1708.00491.
* Jones, D. E., Stenning, D. C., Ford, E. B., Wolpert, R. L., Loredo, T. J., Gilbertson, C., Dumusque, X.
  (2017, arXiv; published 2022). "Improving Exoplanet Detection Power: Multivariate Gaussian Process Models
  for Stellar Activity." Annals of Applied Statistics 16, 652 (2022; journal reference taken
  from citations in later papers). arXiv:1711.01318.
* Gilbertson, C., Ford, E. B., Jones, D. E., Stenning, D. C. (2020). "Toward Extremely Precise Radial
  Velocities. II. A Tool for Using Multivariate Gaussian Processes to Model Stellar Activity." ApJ 905, 155
  (not read; cited by Ford et al. 2024 for DCPCA).
* CCF-level application to NEID solar data: Ford et al. (2024), arXiv:2408.13318, section 5.3.2.

## The idea in three sentences

To first order a Doppler shift z changes a spectrum by `z * df/dln(lambda)`, a single known direction w in
pixel space. Remove from every (template-subtracted) spectrum its component along w, and run PCA on what
is left: the principal components then describe only non-Doppler variability, and their scores are
activity indicators that contain no shift. The component along w is the apparent RV, which is then modelled
jointly with the scores (linear regression, or a multivariate GP sharing one latent process).

## Algorithm, step by step

1. Align spectra to a common frame (barycentric + any large known motion), interpolate on a common grid,
   normalise; template f = mean spectrum; Y = matrix of residual spectra (n epochs x p pixels).
2. Doppler direction `w_i = f'(lambda_i)`, `f' = df/dln(lambda)`.
3. Apparent RV score of each epoch = projection of its residual on w (times c / |w|^2).
4. Deflate: `Y~ = Y - Y w w^T / (w^T w)`.
5. PCA of Y~; keep the leading scores (Davis et al.: for simulated single-spot spectra 1-4 components
   capture nearly all variation; at realistic resolution and S/N only 1-2 scores are measurable).
6. (Jones et al.) Model [RV score, PC scores] with a multivariate GP: each series is a linear combination
   of one latent GP and its derivatives (after Rajpaul et al. 2015); choose which terms to include by
   maximising planet-detection power in simulations.
7. (Ford et al. 2024, CCF variant) Steps 1-5 on daily CCFs instead of spectra, then linear regression of
   RV on the scores; number of scores chosen at the start of the plateau of residual RMS.

## Data products needed

Spectra (or CCFs) on a common grid, a template and its derivative. Timing only for the GP stage, which
needs sampling dense relative to the rotation period.

## Reported performance

* Davis et al. (2017), SOAP 2.0 simulations: activity produces line-shape variability distinct from a
  Doppler shift in PCA space; the paper quantifies the resolution and S/N needed.
* Jones et al.: simulated spots; the selected multivariate GP model with DCPCA indicators lowers the
  planet-detection threshold relative to simpler activity models (numbers not transcribed by me).
* NEID solar daily means (Ford et al. 2024): 2.11 -> 1.30 m/s in-sample; out-of-sample 1.34 / 1.32 m/s with
  5 scores and 1.31 / 1.21 m/s with 10; a long plateau in the number of scores (no over-fitting up to
  several dozen); clearly worse than SCALPELS (0.28 m/s) on the same data.

## Limitations and failure cases reported

* Developed and tuned on SOAP 2.0 simulations (spots/faculae only, no granulation, no instrument).
* PCA ranks by variance, not by relevance to RV; the leading components of real data are often
  instrumental or telluric.
* The first-order Taylor expansion requires good alignment; corrections needed for real observations are
  relegated to an appendix of Jones et al.
* On real NEID data the linear DCPCA regression leaves 1.2-1.3 m/s, about the level of FWHM/BIS-type
  information; Ford et al. note DCPCA and Gauss-Hermite features converge to the same prediction once enough
  features are kept, because both are linear functionals of the CCF.

## Planet-signal preservation

Structural: the indicators are computed after projecting out the shift direction, so they are blind to a
planet to first order (second-order terms scale as (shift / line width)^2 - negligible for sub-m/s
planets, but the +-0.5 km/s annual and 100 m/s/h diurnal motions of the solar frame must be removed
before the expansion). Regression/GP stages can absorb planet signal only through time-domain collinearity.

## Librarian's remark

Why does SCALPELS (ACF-based) beat DCPCA (derivative-projection-based) by a factor of four on the same NEID
CCFs, when both are "shift-invariant CCF shape + linear regression"? Ford et al. do not explain it. One
candidate explanation is that the ACF is quadratic in the CCF, and that 10 SCALPELS features in-sample
versus 5-10 out-of-sample DCPCA features are not like-for-like comparisons (SCALPELS out-of-sample is
0.43-0.51 m/s). This is an open question, flagged in INDEX.md.

## Newer cards (added 2026-12-23)

* The same removal of the Doppler direction on eight years of HARPS-N solar CCFs, with a thousand planets
  injected into the CCFs: `harpsn_sun_ccf_distortions_klein2024.md`.
* SVD with each epoch weighted by the time it stands for: `hilbert_schmidt_spectra_tao2026.md`.
* A version for single lines, bisector components fitted next to a free shift, with a 9 cm/s injection:
  `sun_line_shape_regressors_2019_2024.md`.
