# Instrument drifts in multi-year RV series: EXPRES, MAROON-X, etalons, NEID (Zhao et al. 2026 + four papers)

Kind of approach: measured slow and chromatic instrument drifts; linear regression on tracers.

## Citations

* Zhao, L. L., et al. (2026). "Uncovering Hidden Systematics in Extreme-Precision Radial Velocity Measurements."
  ApJS 282, 71. doi:10.3847/1538-4365/ae3088. arXiv:2601.02296.
* Basant, R., et al. (2026). "A Multi-Component Calibration Framework for the Long-Term Stability of MAROON-X."
  arXiv:2612.17708 (submitted to AJ).
* Getz, A., et al. (2026). "Reducing Anomalous Wavelength-Dependent Drifts in Broad Bandwidth Fabry-Perot
  Astro-Etalons." arXiv:2612.20251.
* Kanodia, S., et al. (2023). "Stable fiber-illumination for extremely precise radial velocities with NEID." AJ
  166, 105. doi:10.3847/1538-3881/acea60. arXiv:2307.12403.
* Gupta, A. F., et al. (2025). "The NEID Earth Twin Survey. III." AJ 170, 264. doi:10.3847/1538-3881/ae0339. arXiv:2506.23704.

Full texts read (arXiv HTML). Journals not checked unless given.

## The findings in three sentences

EXPRES RVs carry a 2.8 m/s trough-to-peak trend, common to twelve quiet stars and the solar EXPRES-NEID
difference; regression on line-profile, echellogram and temperature tracers removes two thirds of it. Etalons
drift by 1-3 cm/s per day, plus chromatic and thermal terms. NEID's zero point stepped around August 2021 and in
2022, the second time only in ThAr-calibrated orders (below 530 nm).

## Method and findings

| drift | size | tracer |
|---|---|---|
| EXPRES | 2.8 m/s over months, minimum near MJD 59580 | laser-comb line shape, y shift, temperature |
| NEID, 2021 | run 1 - run 0.5 = 0.71 +- 1.51 m/s; FWHM -25 m/s; cause unknown | CCF shape |
| NEID, 2022 | run 1 - run 2 = 1.58 +- 0.99 m/s; ThAr orders 2.32 +- 1.03, comb -0.02 +- 1.06 | order RVs |
| NEID - EXPRES, Sun, 2025 | +3.86 m/s, no cause given | second instrument |
| MAROON-X etalon | linear: red 1.67, blue 1.44 cm/s per day | comb |
| its temperature | -12 m/s per deg C; 50 cm/s peak to peak in 2025 | sensor |
| NEID fibre illumination | 9.8 of the 27 cm/s error budget | none |

NEID (DRP v1.4): run 0.5 to 31 Aug 2021, run 1 to 16 Jun 2022, run 2 from 18 Oct 2022. More breaks:
`neid_solar_feed.md`.

EXPRES correction:
1. Target Y: RVs of 12 stars (rms < 2.5 m/s), or EXPRES - NEID solar RVs in 16.2-min bins; 11-day running
   median.
2. Profile: 20 normalised comb lines, 5838-5841 A; difference of the bisector midpoints at 30 % and 90 % flux.
3. Echellogram: 2-D comb-line centres in orders 120, 104, 86; shift, scale, skew in x (dispersion) and y
   (cross-dispersion); Eq. 3 (skew) looks misprinted.
4. Three temperatures (4-h means), the rest daily means; spline to RV times; zero mean, unit variance.
5. beta = (X^T C^-1 X)^-1 X^T C^-1 Y, trained without the target star or a random 10 % of solar data.

MAROON-X: RV = m (t - t0) + b + c T_etalon per order. Getz: ageing coatings give df/f = A + B cos(phi(lambda)),
phi = mirror phase (35.8 rad over 810-1280 nm for HPF): the drift oscillates with wavelength.

## Data products needed

Raw comb frames, telemetry, order RVs, CCFs; many stars or a second spectrograph.

## Reported performance

* EXPRES: binned solar difference 1.32 -> 0.43 m/s (text: 44.0 cm/s); scatter of the twelve stars -26 %. x terms
  alone fail (already in the wavelength solution); y, profile and temperature terms help; no lags found.
* rho CrB: residuals only 1.732 -> 1.618 m/s, but the 281.4-d "planet" vanishes; NEID does not detect it either.
* HD 3651: MAROON-X 82/79 cm/s rms (red/blue), 5 / 2.5 % less with the temperature term; NEID 77 cm/s, slope
  0.09 +- 0.07 cm/s per day.

## Limitations and failure cases reported

Causes unproven; too many tracers destabilise the fit; no time-block validation. NEID's steps depend on v sin i,
Teff, mask and systemic velocity (no solar value); FWHM and probably BIS change, line indices should not.

## Planet-signal preservation

EXPRES: planets injected into RVs, correction refitted, detection = highest peak within 15 % of the period: more
found down to K = 0.5 m/s at P < 200 d (abstract: sensitivity doubled), fewer false periods (225-285 d). K
transfer not given.

## Relevance to NEID solar L2 data (librarian's remark)

* One star, one instrument: a fit to slow tracers also absorbs the solar cycle. Safer: planet-free contrasts,
  e.g. ThAr orders (0-based index <= 56) minus comb orders, PCA of centred order RVs.
* NEID's etalon drifts chromatically as well (Getz), but nightly comb solutions should reset it (Basant).
* Fit offsets for four eras (three runs, 2025), also in FWHM, BIS; free RV offsets cost about 8 % of K at 400 d,
  2 % up to 300 d (my arithmetic).
* L2 lacks comb frames and echellogram shifts; stand-ins: header telemetry and, if offered, the etalon fibre.
