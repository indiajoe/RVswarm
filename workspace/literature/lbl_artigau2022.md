# LBL — outlier-resistant line-by-line velocimetry with a second-derivative activity indicator

Kind of approach: line-by-line RV extraction with robust (mixture-model) combination; per-line projections
onto higher derivatives of the template as shape indicators.

## Citations

* Artigau, E., Cadieux, C., Cook, N. J., Doyon, R., Vandal, T., et al. (2022). "Line-by-line velocity
  measurements, an outlier-resistant method for precision velocimetry." AJ 164, 84.
  doi:10.3847/1538-3881/ac7ce6. arXiv:2207.13524.
* Framework: Bouchy, F., Pepe, F., Queloz, D. (2001), A&A 374, 733 (cited as B01 by the authors).
* dLW origin: Zechmeister, M., et al. (2018), A&A 609, A12, arXiv:1710.10114 (SERVAL; see
  `serval_crx_dlw.md`).

## The idea in three sentences

Define a "line" as the stretch of spectrum between two consecutive local maxima of the template and
measure a velocity for each such stretch by projecting the residual (spectrum minus template) on the
template's first derivative. Combine the thousands of per-line velocities with a two-population mixture
model so that lines hit by telluric residuals, sky lines or detector defects are down-weighted
automatically, epoch by epoch. Projecting the same residuals on the second derivative gives a per-line
differential line width, averaged the same way into an activity indicator.

## Algorithm, step by step

1. Template: high-S/N combination of all spectra of the star, in the stellar frame (iterated: first RVs ->
   better template -> RVs).
2. Line domains: smooth the template with a boxcar of 1 FWHM, find local maxima (zero first derivative,
   negative second derivative); each interval between consecutive maxima is one line (about 16 000-19 000
   lines for an M dwarf with SPIRou).
3. Per-line velocity: weighted projection of `A - A0` on `dA0/dlambda` over the line domain (Bouchy et al.
   2001 optimal weights), with uncertainty from the pixel variances. Iterate the template shift so that
   the first-order approximation holds.
4. Per-epoch velocity by mixture model: with outlier fraction f0, value v_i, error sigma_i and normalised
   distance x_i = (v_i - vbar)/sigma_i, the probability that line i is valid is
   `p_i = (1-f0) exp(-x_i^2/2) / [(1-f0) exp(-x_i^2/2) + f0]`;
   `vbar = sum(v_i p_i / sigma_i^2) / sum(p_i / sigma_i^2)`, `sigma_bar = [sum(p_i / sigma_i^2)]^(-1/2)`.
   Start from the median, iterate (converges in about 2 iterations). Observed > 5 sigma outlier rate:
   5.8e-4 of 4.6e6 line measurements (versus 6e-7 for a normal distribution).
5. No wavelength region is masked a priori for barycentric motion; lines are simply rejected when
   discrepant in a given epoch.
6. Debiasing / per-line zero points and optional high-pass filtering of the spectra (their sections
   4.7, 4.10).
7. Activity indicator: expand the residual to second order, `A - A0 = A0' dlambda + A0'' w dw`; per line
   `dLW/c^2 = (A - A0) / (lambda^2 A0'')` (projection, as for the velocity), then the same robust mean.
   dLW has units of m^2/s^2 and scales as `FWHM x dFWHM / (8 ln 2)`.

## Data products needed

Telluric-corrected spectra with variances and wavelength solutions; a template. In our setting
`ds.spectrum()`; the per-epoch robust mean matters for NEID because the flux is already telluric-divided
and saturated telluric cores leave wild values (DATA_DESCRIPTION).

## Reported performance

* SPIRou, Barnard's star, 2.7 years: m/s-level near-infrared RVs; the 233-day super-Earth candidate is
  attributed to sampling plus activity.
* HARPS, Proxima: recovers Proxima b, 2-sigma detection of the 5-day Proxima d, disfavours the 1900-day
  Proxima c (attributed to systematics of a template-matching code at long periods).
* The LBL dLW indicator gives a rotation period of 92.1 (+4.2/-3.5) d for Proxima.

## Limitations and failure cases reported

* Designed for outliers and tellurics, not for activity removal: the output RV still contains the activity
  signal; dLW is only an indicator.
* The first-order (small-shift) approximation requires iterating template alignment.
* Line definition is purely geometric (blends are one "line"); the second-derivative = width
  interpretation is exact only for isolated Gaussian lines.
* Demonstrated on M dwarfs; no solar-type sub-m/s activity test in the paper.

## Planet-signal preservation

The epoch RV is a weighted mean of per-line velocities with data-dependent weights p_i. A planet shifts
all lines equally, so vbar follows it; because p_i depends on deviations from the mean rather than on the
mean, transfer is 1 to first order. dLW is built from the second-derivative projection, which is
orthogonal to a shift for symmetric lines only - for asymmetric or blended domains a shift leaks weakly
into dLW (my remark; not quantified in the paper).
