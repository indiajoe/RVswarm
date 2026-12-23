# Telluric and micro-telluric contamination of precise RVs: size, airmass and water dependence, corrections

Kind of approach: spectrum-level correction (division by a transmission model, forward modelling, empirical
regression, masking) and planet-blind nuisance regressors (water vapour, airmass, barycentric velocity).

## Citations

* Cunha, D., Santos, N. C., Figueira, P., Santerne, A., Bertaux, J. L., Lovis, C. (2014). "Impact of micro-telluric
  lines on precise radial velocities and its correction." A&A 568, A35. doi:10.1051/0004-6361/201423723.
  arXiv:1407.0181. (Full text read.)
* Wang, S. X., Latouf, N., Plavchan, P., Cale, B., Blake, C., Artigau, E., Lisse, C. M., Gagne, J., Crass, J.,
  Tanner, A. (2022). "Characterizing and Mitigating the Impact of Telluric Absorption in Precise Radial Velocities."
  AJ 164, 211. doi:10.3847/1538-3881/ac947a. arXiv:2206.07287. (Full text read.)
* Leet, C., Fischer, D. A., Valenti, J. A. (2019). "Toward a Self-calibrating, Empirical, Light-weight Model for
  Tellurics in High-resolution Spectra" (SELENITE). AJ 157, 187. doi:10.3847/1538-3881/ab0d86. arXiv:1903.08350.
  (Full text read.)
* Abstracts read: Allart, R., et al. 2022, A&A 666, A196, arXiv:2209.01296 (ESPRESSO pipeline telluric model);
  Wang, S. X., et al. 2019, AJ 158, 216, arXiv:1910.00688 (iodine RVs); Latouf, N., et al. 2022, AJ 164, 212,
  arXiv:2206.05233 (M dwarf); Artigau, E., et al. 2014, Proc. SPIE 9149, 914905, arXiv:1406.6927 (PCA).
* Not read (cited by Wang et al. 2022 and Fischer et al. 2016; metadata checked on arXiv/Crossref): Bedell et al.
  2019, wobble, AJ 158, 164; Smette et al. 2015, Molecfit, A&A 576, A77; Bertaux et al. 2014, TAPAS, A&A 564, A46.
* NEID solar use: Liang et al. 2026, AESTRA II, arXiv:2606.13574 (submitted, not refereed; full text read).

## The idea in three sentences

Shallow water and O2 lines ("micro-tellurics", depths below about 1-2 %) that CCF masks do not avoid pull the
centroids of overlapping stellar lines; the RV error depends on airmass, precipitable water vapour (PWV) and the
velocity of the star relative to the telluric lines. Corrections divide by or forward-model a synthetic (TAPAS,
LBLRTM, Molecfit) or empirical (SELENITE, PCA, wobble) transmission spectrum, or mask and down-weight pixels. In the
visible the residual error is a few cm/s in simulations but grows to m/s in the red and near-IR, and it appears as
coherent signals correlated with barycentric velocity and PWV, not as white noise.

## Method and findings

* Cunha et al.: synthetic solar spectrum x TAPAS transmission (airmass 1-2), CCF RVs with and without atmosphere,
  star shifted over +-100 km/s; then real HARPS spectra divided by TAPAS models (water depth rescaled as T^X).
* Wang et al.: 365 nightly simulated spectra (Kurucz Sun x TAPAS for Kitt Peak; PWV 5 +- 2 mm; airmass about
  1.25 +- 0.2; barycentric velocity +-30 km/s; R = 120,000; no photon noise), 230 chunks from 350 nm to 2.5 um; no
  correction, division by the true model, division or forward modelling with a mismatched line profile. Two error
  mechanisms: line pulling, and a division error because convolution does not distribute over multiplication
  (larger for deep lines; forward modelling avoids it).
* SELENITE: 51 B-star CHIRON spectra (R = 140,000). In ln(flux) all water lines scale together (same PWV), so pixels
  whose ln-depth correlates with a calibration water line (Pearson > 0.425) are flagged and modelled by regression on
  it; O2 pixels are regressed on airmass. No line list or PWV measurement needed; 450-680 nm.

## Data products needed

Spectra with variance and wavelength; a transmission model or empirical telluric basis; PWV and airmass per exposure
(the NEID L2 header carries the pipeline's fitted water column, see `telluric_and_activity_lines_lisogorskyi2019.md`).

## Reported performance

* Cunha: synthetic G2 maximum impact 50.1 cm/s at airmass 1 and 96.2 cm/s at airmass 2; scatter of impact versus
  stellar RV 0.17 / 0.20 / 0.34 m/s at airmass 1 / 1.15 / 2. Real HARPS: impact roughly linear in airmass within a
  night; maximum |impact| 31, 23 and 150 cm/s for G8, K5, M1 stars, varying with barycentric velocity. Correction
  reduced night RMS only marginally (< 1 cm/s), other noise dominating.
* Wang (NEID band 380-930 nm, S/N 100 weighting): 0.034 m/s uncorrected, 0.019 perfect division, 0.021 / 0.033 with
  mismatched profile (division / modelling), photon limit 0.059 m/s. Uncorrected by band: B 0.022, V 0.17, R 0.45,
  I 0.97 m/s. Combined RVs correlate weakly with airmass, strongly with PWV, most with barycentric velocity.
* SELENITE: residuals about 1 % of continuum (B star; 1.1 % on alpha Cen B), reduced chi-square 1.25 (water) and
  1.17 (O2); detects micro-tellurics at photon-noise depth. No RV test. EXPRES uses it to mask tellurics.
* Abstracts: Allart 2022, micro-tellurics gave one-year systematics up to 58 cm/s in ESPRESSO RVs of tau Ceti;
  Wang 2019, 10-20 cm/s for iodine RVs, removed by forward modelling; Latouf 2022, red-optical error 3 cm/s for a G
  dwarf, 16 cm/s for an M dwarf.

## Limitations and failure cases reported

* Cunha: TAPAS profiles update only every 6 h (2.8 cm/s jumps); wind shifts not modelled.
* Wang: idealised (perfect template, PSF, wavelengths); tellurics left in a co-added template latch onto observed
  ones; targets with small barycentric range are hardest. SELENITE: retrain when the instrumental profile changes.
* Crass et al. 2021: daytime atmosphere may differ spectrally from night; HITRAN line lists need laboratory work.
* Zhao et al. 2023 (ESSP III): the Sun's small barycentric range makes data-driven telluric separation (wobble,
  YARARA) hard to test on solar data.
* AESTRA II on NEID: orders 103-104 (5875-5990 A, near Na D), with water lines up to about 50 % deep, could not be
  cleaned and were dropped; elsewhere in 430-623 nm depths were up to about 10 %.

## Planet-signal preservation

Corrections act in the Earth frame and are not regressions on RV, so they do not absorb a stellar Doppler signal
directly. Residuals, however, are coherent (annual through barycentric velocity, seasonal through PWV) and can create
or bias long-period signals (Allart: one-year period). Masking or weighting by planet-blind criteria is safe.

## Relevance to NEID solar L2 data (librarian's remark)

* For the Sun, telluric lines move against solar lines only by the annual +-0.5 km/s and the diurnal rotation term,
  so they never sweep across the line profiles; the error is a quasi-static bias modulated by PWV and airmass, i.e.
  by season and time of day (my inference). Wang's 0.02-0.03 m/s for NEID assumes optimal weighting and a perfect
  template; Cunha's factor of about 2 between airmass 1 and 2 matters for low winter Sun.
* AESTRA II's learned telluric depth tracks the pipeline PWV (r > 0.999), so the header value is a good regressor.
  Test (order RV - mean RV) against PWV, airmass and day of year; down-weight red orders.

## Newer cards (added 2026-12-23)

* Water lines near He I D3: `helium_d3_proxy_ellwarth2025.md`. Gain from telluric correction on tau Ceti:
  `precision_floors_espresso_hpf_2025_2026.md`.
