# Measuring or reducing granulation in real data: GP kernels and formation-temperature-binned RVs (Anna John et al. 2025; Al Moulla 2025; O'Sullivan & Aigrain 2024)

Kind of approach: (a) time-domain Gaussian-process models of granulation; (b) RVs from line subsets binned by
formation temperature T_1/2, applied to observed spectra. Complements the simulation cards.

## Citations

* Anna John, A., Al Moulla, K., O'Sullivan, N. K., Fitzpatrick, J., Collier Cameron, A., Lakeland, B. S., et al.
  (2025). "Granulation on a quiet K dwarf: HD 166620 I. Spectral signatures as a function of line-formation
  temperature." MNRAS 543, 1974-1994. doi:10.1093/mnras/staf1523. arXiv:2509.04573. (Full text read.)
* O'Sullivan, N. K., Aigrain, S. (2024). "Modelling stochastic and quasi-periodic behaviour in stellar
  time-series: Gaussian process regression versus power-spectrum fitting." MNRAS 531, 4181 (as cited by
  O'Sullivan et al. 2025; not checked). arXiv:2404.11662. (Abstract read.)
* Al Moulla, K. (2025). ARVE, arXiv:2507.18869 (citation in `granulation_supergranulation_rv.md`; section 4.2
  read).
* Sulis, S., Lendl, M., Cegla, H. M., Rodriguez Diaz, L. F., Bigot, L., Van Grootel, V., et al. (2023).
  "Connecting photometric and spectroscopic granulation signals with CHEOPS and ESPRESSO." A&A 670, A24.
  doi:10.1051/0004-6361/202244223. arXiv:2211.14398. (Abstract read.)
* Exposure-integrated kernels: Luhn et al. (2026), in `oscillations_and_observing_strategy.md`.

## The idea in three sentences

Granulation is a stochastic signal that, with dense sampling, a GP with an SHO kernel (Q = 1/sqrt 2) can
characterise and predict, and time-domain GP fitting is more accurate than fitting the power spectrum. Separately,
RVs computed only from lines or line parts formed in a chosen T_1/2 range show where in the photosphere the
granulation RV is strongest and which layers are quietest. Both have been applied to observed spectra, but
neither has been shown to remove granulation from an isolated epoch.

## Method and findings

* Anna John et al.: HD 166620 (K2V, in a Maunder-minimum-like state), two full nights of HARPS-N (290 x 180-s
  exposures, S/N about 180) plus 64 EXPRES exposures.
  1. Instrument first: in 0.6-arcsec seeing, fibre-injection instability changed the CCD illumination and moved
     the RVs by up to about 2 m/s; an SVD of 16 CCD-block flux curves, rank 4, was regressed out (RMS 70.6 ->
     52.9 cm/s).
  2. Structure functions and a one-component SHO GP: sigma_G = 0.23 (+0.05/-0.07) m/s, tau_G = 43.5
     (+16.9/-13.6) min; scaling relations predict 0.39 m/s and 35.8 min.
  3. T_1/2 per pixel from 1D LTE synthesis (ARVE with PySME, MARCS, VALD); each mask line gets a |dF/dv|-weighted
     T_1/2; CCFs from lines in 3551-4398 K and 4398-5234 K (CCF_T), and line-segment RVs (LBL_T).
  4. The cool (upper-layer) bin gives the cleaner granulation timescale; with 2-20 variance-balanced bins the RV
     RMS is lowest at intermediate T_1/2 and higher at both extremes, not explained by line strength.
* Al Moulla (ARVE): daily, YARARA-corrected HARPS-N solar spectra; LBL RVs from line parts with T_1/2 of
  4000-4750 K (a low-RMS range found by Rescigno & Al Moulla 2025) recover more injected planets than
  CCF RVs at nearly all periods, with less mass overestimation near the rotation period and 1 yr.
* O'Sullivan & Aigrain: on simulated data, periodogram fitting can be inaccurate, especially with irregular
  sampling; GP regression is more precise and systematically more accurate.
* Sulis et al.: simultaneous CHEOPS and ESPRESSO; spectroscopic granulation detected for the 6205 K star but not
  for the 5833 K star; flux-RV and CCF-shape correlations hard to isolate because of S/N-dependent variations.

## Data products needed

GP: timed RVs at minute cadence. T_1/2 binning: spectra, a line list with T_1/2 from synthesis, per-line RVs.

## Reported performance

As above; no study reports a per-epoch granulation correction on the Sun.

## Limitations and failure cases reported

* Two nights; supergranulation not seen; the second night is dominated by the instrument effect; the white-noise
  part is of unknown origin.
* T_1/2 from 1D LTE synthesis (see `granulation_sensitivity_and_line_formation.md` for Palumbo's critique).
* ARVE injects planets into corrected RVs, not spectra; the author calls such limits optimistic.

## Planet-signal preservation

A T_1/2-restricted RV is an ordinary Doppler measurement of a line subset, so a planet passes at full amplitude;
ARVE's injections show less mass bias for it than for the CCF. GP terms with minute-to-hour timescales cannot
absorb planets with P >= 2 d.

## Relevance to NEID solar L2 data (librarian's remark)

With one 20-min epoch per day a GP sees granulation and supergranulation as white noise, so it can only weight,
not remove, them. The transferable idea is the T_1/2-selected RV: a CCF or line-by-line RV from intermediate-T_1/2
lines may scatter less per epoch while preserving planets exactly. The L2 files have per-order CCFs but no line
T_1/2, so a cited, typed-in line list (or line depth as a proxy) is needed. Instrument terms like those found by
Anna John et al., and NEID's intra-day extinction trend (Lakeland et al. 2024), must be handled first.

## Newer cards (added 2026-12-23)

* The study behind the 4000-4750 K range: `gp_temperature_binned_rvs_rescigno2025.md`.
