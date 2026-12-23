# Zeeman-broadening proxy of the unsigned magnetic flux from intensity spectra (Delta alpha B^2), and MM-LSD

Kind of approach: Zeeman-sensitive lines; multi-line (least-squares-deconvolution-like) fit of a
second-derivative-shaped residual weighted by each line's magnetic sensitivity; produces an indicator.

## Citations

* Lienhard, F., Mortier, A., Cegla, H. M., Collier Cameron, A., Klein, B., Watson, C. A. (2023). "Unsigned
  magnetic flux proxy from solar optical intensity spectra." MNRAS 522, 5862. arXiv:2305.03522.
  doi:10.1093/mnras/stad1343.
* Lienhard, F., Mortier, A., Buchhave, L., Collier Cameron, A., Lopez-Morales, M., Sozzetti, A., Watson,
  C. A., Cosentino, R. (2022). "Multi-mask least-squares deconvolution: extracting RVs using tailored
  masks." MNRAS 513, 5328. arXiv:2204.13556. doi:10.1093/mnras/stac1098. (MM-LSD.)
* Motivation: Haywood, R. D., et al. (2022), ApJ 935, 6: unsigned magnetic flux from SDO correlates
  strongly with solar RV variations (uses resolved-disc data, which this collaboration may not use).

## The idea in three sentences

In magnetic regions each line is Zeeman-split by an amount proportional to `lambda * g_eff * B`; unresolved,
this is a slight broadening whose residual with respect to an unsplit line has the shape of the line's
second derivative and an amplitude proportional to `depth * (lambda g_eff)^2 * alpha B^2` (alpha =
filling-factor-like weight). Fitting one common residual profile to about 4000 lines at once, each weighted
by its known `(lambda g_eff)^2 d`, isolates the part of the broadening that scales as Zeeman splitting
should, as opposed to broadening common to all lines. The fitted amplitude, Delta alpha B^2, tracks the
hemispheric unsigned magnetic flux and correlates with RV better than the classical indicators.

## Algorithm, step by step

1. Line list from VALD3 with rest wavelengths, depths d_l and effective Lande factors g_eff,l; 380-690 nm.
   Exclude telluric-affected pixels (TAPAS model) and bad lines as in MM-LSD.
2. Continuum-normalise each echelle order (MM-LSD procedure). Master spectrum: stack 100 normalised
   spectra in the barycentric frame, spline fit. Shift the master to each spectrum's RV; residual
   `I_diff = spectrum - master`.
3. Two-component line model (quiet + magnetic, Gaussian profiles of common velocity width sigma_v):
   magnetic profile = `alpha [f(lambda+dl) + f(lambda-dl)] + (1-2 alpha) f(lambda)`, Zeeman shift
   `epsilon = 1.4e-4 * lambda0 * g_eff * B / c` (their Eq. 10; units as given there). Expanding in epsilon
   (odd terms cancel by symmetry):
   `I_diff(v) = 2 d alpha epsilon^2 * R(v)`,
   `R(v) = [c^2/(2 sigma_v^2) + 3/8 - (1 + c^2/(2 sigma_v^2)) ((v-v0)/sigma_v)^2] exp(-(v-v0)^2 / (2 sigma_v^2))`.
4. Convolution model as in LSD: `I_diff,model = (alpha B^2) * M R`, with
   `M_ij = sum_l w_l * Lambda((v_j - v_il)/dv)`, `w_l = 2 d_l (1.4e-4 lambda_l g_eff,l / c)^2`,
   `v_il = c (lambda_i - lambda_l)/lambda_l`, Lambda = triangular interpolation kernel.
5. Weighted least squares for the single amplitude alpha B^2 per order (weights = inverse flux variances);
   combine orders by weighted mean. The result is relative to the master: Delta alpha B^2.
6. Sun-specific step: remove the 182-day line-width modulation caused by the changing viewing angle
   (double sinusoid of Collier Cameron et al. 2019), scaled to null the periodogram peak.

MM-LSD itself (2022): continuum normalisation, telluric masking, LSD common-profile extraction with several
masks (different depth and telluric thresholds), RV from the common profiles, averaged over masks.

## Data products needed

Spectra with variances, a line list with Lande factors and depths (external atomic data: VALD3 - under our
rules a typed-in, cited line list is allowed, but about 4000 lines is a lot to type; a reduced list of
strong unblended Fe I lines with tabulated g_eff is the practical variant), a telluric mask.

## Reported performance (HARPS-N Sun, 500 random spectra, 2015-2018)

* Delta alpha B^2 vs SDO unsigned flux: median absolute deviation 4.9 %; Pearson r = 0.67 on the rotation
  time scale and 0.91 over three years (0.80 before the viewing-angle correction).
* Delta alpha B^2 vs HARPS-N RV: r = 0.49 on the rotation time scale, 0.78 over three years - higher than
  log R'HK, BIS, FWHM, contrast.
* Central orders (5000-5500 A: many isolated lines, high S/N) carry most of the information.
* Mock-spectrum injection-recovery of alpha (field 1.5 kG, alpha = 0.005-0.015) validates the linearisation.
* MM-LSD RVs: on average 12 % lower scatter than the HARPS-N CCF pipeline for FGK stars with S/N > 100.
* No corrected-RV RMS after decorrelating against Delta alpha B^2 is given in the abstract or the
  sections I read. (For the SDO-based flux, Haywood et al. 2022 report a large RMS reduction; not re-read
  here, so no number quoted.)

## Limitations and failure cases reported

* Any line-width change mimics the signal: the annual viewing-angle modulation had to be removed by hand;
  instrumental focus/PSF changes would enter similarly (the g_eff^2 lambda^2 weighting only partly
  separates them).
* Assumes Gaussian lines of equal velocity width, equal field for all formation heights, constant
  pi/sigma ratio (homogeneous distribution of regions), unchanged equivalent width.
* Correlation with RV on rotational time scales is only about 0.5: an r of 0.5 removes at most 13 % of the
  RMS by linear decorrelation (my arithmetic: sqrt(1 - 0.25) = 0.87).
* S/N dependence studied in their section 6.2: the proxy degrades for lower S/N; averaging the template
  over many spectra was "crucial".

## Planet-signal preservation

The residual shape is even about line centre and about 20 km/s wide; a Doppler shift produces an odd
(first-derivative) residual, orthogonal to it. The master is additionally shifted to each spectrum's RV.
The authors state the extracted value is largely independent of planets. As a single regressor it has
negligible capacity to absorb a planet.

## Newer cards (added 2026-12-23)

* Lines scored by their change in a sunspot, with Lande factors: `magnetic_line_lists_rittipruk2026.md`.
