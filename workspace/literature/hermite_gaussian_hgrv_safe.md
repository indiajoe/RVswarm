# Hermite-Gaussian line decomposition: HGRV (shift as psi_1), SAFE (everything else as an F-test), DCGHA

Kind of approach: line-level (or CCF-level) fixed orthogonal basis; the Doppler shift lives in one basis
function, shape changes in the others.

## Citations

* Holzer, P. H., Cisewski-Kehe, J., Fischer, D., Zhao, L. (2021). "A Hermite-Gaussian based exoplanet radial
  velocity estimation method." Annals of Applied Statistics 15, 527. arXiv:2005.14083. (Journal reference
  taken from citations in later papers; arXiv title: "A Hermite-Gaussian Based Radial Velocity Estimation
  Method".)
* Holzer, P. H., Cisewski-Kehe, J., Zhao, L., Ford, E. B., Gilbertson, C., Fischer, D. A. (2021). "A Stellar
  Activity F-statistic for Exoplanet Surveys (SAFE)." AJ 161, 272. doi:10.3847/1538-3881/abf5e0.
  arXiv:2104.04887.
* CCF-level variant "DCGHA": Ford et al. (2024), arXiv:2408.13318, section 5.3.4.

## The idea in three sentences

For a Gaussian absorption line, the flux difference produced by a small Doppler shift is proportional to
the first Hermite-Gaussian function psi_1 centred on the line with the line's width, so RV estimation
becomes a linear regression of the difference spectrum on a sum of psi_1 terms (HGRV). Whatever remains
in the difference spectrum that projects on the other low-order Hermite-Gaussian functions (degrees
0, 2, 3, 4, 5: depth, width, asymmetry changes) is not a shift. SAFE tests, with an F-statistic, whether
those extra terms are jointly non-zero - an activity detector per spectrum with a known null distribution.

## Algorithm, step by step

HGRV:
1. Template: smooth, high-S/N estimate of the stellar spectrum from all observations.
2. Absorption-feature finder (AFF) on the template -> wavelength windows; fit each feature with a Gaussian
   (centre mu_i, width sigma_i, depth).
3. Difference flux = observed (interpolated to template wavelengths) - template. Regress it on the single
   regressor `sum_i c_i psi_1(x; mu_i, sigma_i)` with c_i fixed by each line's depth and width
   (heteroskedastic weights). The coefficient is proportional to the RV.

SAFE:
4. Relax Gaussianity: for each feature, simulate a 10 m/s shift of the template and project the resulting
   difference on psi_0..psi_5 -> an empirical Doppler pattern Doppdiff_i(x) (approximately the derivative).
5. Feature fit uses a sum of three Gaussians (feature + neighbours) with a free local continuum (0.9-1.1);
   reject features with non-convergence, extreme sigma, or continuum outside 0.98-1.02 (about 45 % survive).
6. Full model for epoch t:
   `Diff_t(x) = b1 * Doppdiff(x) + sum_{d in {0,2,3,4,5}} b_d * G_d(x) + noise`, where G_d is the sum over
   features of psi_d with *fixed relative amplitudes*. To keep the test low-dimensional the relative
   amplitudes across features were estimated from 25 SOAP 2.0 spectra of a 1 % equatorial active region.
7. SAFE = F-statistic for H0: b_0 = b_2 = b_3 = b_4 = b_5 = 0; multiple-testing correction across epochs.
   The statistic is robust to RV errors of up to 5 m/s; needs |RV| below about 100 m/s after barycentric
   correction.

DCGHA (Ford et al. 2024), on CCFs: template CCF with Gaussian centre and width; residual CCF; project out
the template-derivative (Doppler) direction; coefficients of the residual on Gauss-Hermite functions are
the features; linear regression of RV on them. The 0th coefficient is useful alone; orders 1-3 add little
unless order 4 is included.

## Data products needed

Spectra + template (HGRV, SAFE) or CCFs (DCGHA). SAFE as published also needs SOAP 2.0 simulated spectra to
set the relative amplitudes - an external model; a data-driven replacement (e.g. amplitudes proportional
to line depth, or learned by PCA) would be needed under this collaboration's rules (my remark).

## Reported performance

* HGRV simulations: single-spectrum RV precision below 0.3 m/s; RMSE up to 15 cm/s lower than a CCF.
  51 Peg b recovered from EXPRES data.
* SAFE: higher statistical power than many classical indicators for a simulated active region at moderate
  to high S/N; tracks the projected area of active regions; flags most spectra of the active star HD 22049
  (Epsilon Eri) and only occasionally those of the quiet stars HD 34411, HD 10700, HD 3651 (EXPRES).
* DCGHA on NEID solar daily means: 2.11 -> 1.29 m/s in-sample with 5 features; out-of-sample 1.15 / 1.11
  m/s; the most stable of the CCF recipes between training sets, though not the lowest RMS.

## Limitations and failure cases reported

* SAFE is a detector, not a corrector: one scalar per spectrum; "may be useful" for disentangling is stated
  only as an initial exploration.
* Gaussian-line assumption (HGRV) fails for blends and Lorentzian wings; continuum errors bias psi_0/psi_2.
* SOAP-derived amplitudes tie SAFE to one simulated active-region geometry.
* Many features are rejected (about 55 %).

## Planet-signal preservation

The basis is orthogonal: psi_1 carries the shift, the tested terms exclude psi_1 (and the empirical
Doppdiff is fitted alongside), so a planet does not raise SAFE to first order. For DCGHA the Doppler
direction is projected out explicitly before features are computed. Higher-order leakage occurs when
the true shift pattern of non-Gaussian lines is not exactly psi_1 - hence the empirical Doppdiff.

## Newer cards (added 2026-12-23)

* Nearly the same basis with explicit Gram-Schmidt, higher orders and errors:
  `gram_schmidt_ccf_nn_blancopozo2026.md`. Hermite-Gaussian terms of each line as regressors:
  `lbl_shape_fixed_effects_salzer2025.md`.
