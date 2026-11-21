# Blind RV challenges with injected planets: the RV fitting challenge (Dumusque 2016, 2017) and the PLATO RV data challenge (Cretignier et al. 2026)

Kind of approach: community blind tests of planet recovery under stellar signals; benchmarks, not mitigation methods.

## Citations

* Dumusque, X. (2016). "Radial velocity fitting challenge. I. Simulating the data set including realistic stellar
  radial-velocity signals." A&A 593, A5. doi:10.1051/0004-6361/201628672. arXiv:1607.06487. (Full text read.)
* Dumusque, X., Borsa, F., Damasso, M., Diaz, R. F., Gregory, P. C., Hara, N. C., Hatzes, A., Rajpaul, V., Tuomi,
  M., Aigrain, S., Anglada-Escude, G., Bonomo, A. S., et al. (25 authors) (2017). "Radial-velocity fitting challenge.
  II. First results of the analysis of the data set." A&A 598, A133. doi:10.1051/0004-6361/201628671.
  arXiv:1609.03674. (Full text read.)
* Cretignier, M., Hara, N. C., Aigrain, S., Sulis, S., Bouchy, F., Hodgkin, S. T., et al. (2026). "Measuring masses
  of transiting Earth-like planets: first insights from the PLATO RV data challenge." MNRAS 551(3), article stag1543.
  doi:10.1093/mnras/stag1543. arXiv:2610.36201. (Full text of arXiv v1 read.)

## The idea in three sentences

Give independent teams RV data containing planets known only to the organisers and score what they recover. In
2016-17, 14 systems on real HARPS calendars (10 simulated, 4 built on real HARPS data of alpha Cen B and CoRoT-7)
carried 45 planets with K = 0.16-5.85 m/s injected into the RV series, with BIS, FWHM and log R'HK; eight teams took
part. In 2026, three multi-planet systems were injected into HARPS-N solar spectra after instrumental features had
been separated, and eight teams were scored on the accuracy and calibration of the recovered K.

## Algorithm, step by step (design)

2016-17:
1. Short-time-scale noise: periodogram of six nights of about 1-min HARPS RVs of tau Ceti, fitted with two Harvey
   laws (granulation, supergranulation), a Lorentzian (p-modes) and a white floor, inverted with random phases at
   the challenge times; checked against 10-day RMS of four quiet HARPS stars.
2. Activity: SOAP 2.0-based solar model of active-region groups (rotation, 11-yr cycle), every 2 h.
3. Planets added to the RV series, some near the rotation period or its harmonics, plus Earth twins and long periods.
4. Score with K/N = (K / RV_rms) x sqrt(N_obs), RV_rms taken after removing a linear log R'HK term and a quadratic.

2026:
1. HARPS-N solar spectra 2015-2023; three 5-min exposures per epoch (S/N quoted as 450-540); 800, 1050 and 1300
   epochs; seasons 207-236 d.
2. YARARA isolates instrumental and telluric features; spectra are shifted by the Keplerians with activity and PSF
   changes still in, the contaminants are re-added and the pipeline re-run; teams get raw and systematics-corrected
   spectra, CCFs, RVs and an S-index.
3. Four to six circular planets per system; transiting ones (K = 0.19-0.71 m/s, one habitable-zone planet per
   system) with ephemerides given (one mono-transit); non-transiting ones to be found.
4. False detection: period more than 10 % from every injected one. Metrics: accuracy dK/K, precision 1.48 MAD/K,
   maximum error, N_sigma. Benchmark: exact Keplerians plus ARVE red noise.

## Data products needed

2016-17: RVs and three indicators only. 2026: spectra, CCFs, RVs, S-index, total solar irradiance.

## Reported performance

* 2016-17: the best teams recovered nearly all planets with K/N > 7.5 with no false positives there; below 7.5 at
  most 20 %; below 5 none confidently. Bayesian model comparison (teams 1-5, four with red noise) beat pre-whitening,
  frequency filtering and compressed sensing. Ranking: moving average with linear indicator terms (Tuomi &
  Anglada-Escude; some planets at K/N 5-7.5, no false positives), then apodised Keplerians, then a GP with several
  false positives near the rotation period. 20-45 % of reported rotation periods were harmonics; quadratic drifts
  absorbed planets longer than the 4-yr span; parameters mostly within 3 sigma, errors often underestimated.
* 2026: no team reached 10 % maximum error on transiting planets (benchmark about 15 %, most teams 20-25 %); below
  25 %: YARARA V2, multi-GP, linear S-index regression. Shell CNN and YARARA V2 quoted errors smaller than the
  benchmark's (understated; no joint Keplerian and noise fit). Equivalent white noise about 0.8 m/s, mostly
  supergranulation. 27 false detections in total; empirical reliability boundary K_crit = 0.30 m/s for P <= 80 d and
  0.34 (P / 100 d)^0.634 m/s above. Signals near one year are hardest.

## Limitations and failure cases reported

* 2016-17: preliminary (8 months, unequal effort; some Bayesian teams analysed 2-5 systems); simplified activity
  (one scaled template) with tighter indicator correlations than real data; no absolute activity level; injection in
  RV only; white instrumental noise. The 2026 paper notes that linear indicator regression worked too well on it.
* 2026: only 16 planets; circular orbits; known transit ephemerides; partly non-blind (familiar data); one instrument;
  shift injection valid below about 25 m/s; long-term instrument stability suspected for long periods.

## Planet-signal preservation

It is what both challenges measure. Lessons: flexible noise models absorb planets near the rotation period and its
harmonics; drift polynomials absorb long periods; methods without a joint fit understate their K errors; injection
should shift only the stellar component, not Earth-frame features.

## Relation to the ESSP

The ESSP (`essp_comparison_zhao2022.md`) used real EXPRES data, no injections and RMS as the score; the 2026 paper
argues that an RMS score can reward over-fitting and notes that no ESSP method won consistently. The 2016-17 test had
ground truth but only RV-level products; the 2026 test combines real solar spectra with spectrum-level injection.

## Relevance to NEID solar L2 data (librarian's remark)

* Our planets (K = 0.08-0.25 m/s, 2-400 d) lie below K_crit at all periods (0.30 m/s short, about 0.8 m/s at 400 d),
  and the 0.20 m/s target is a quarter of the 0.8 m/s equivalent white noise implied by the 2026 results.
* My arithmetic, white residuals, known period, good phase coverage: sigma_K is about sigma sqrt(2/N), so 0.20 m/s
  and N = 300 give 0.016 m/s, the full 20 % window for K = 0.08 m/s (K/N = 6.9): in a real search such a planet
  would be measured within 20 % only about two times in three. Our transfer gate does not suffer from this: it is
  measured on the difference between outputs with and without the injected planets on the same data
  (`ALGORITHM_INTERFACE.md`, section 6), so it tests what a correction does to a planet, not the noise.
* AESTRA II (Liang et al. 2026, arXiv:2606.13574, not refereed) ran 500 RV-level injections on NEID solar data
  (P = 2.5-400 d, K = 0.1-0.7 m/s): at zero false positives 238 recovered, 13 with K = 0.2-0.3 m/s, versus 9 for CCF
  indicator regression; detection, not amplitude accuracy, was scored.
