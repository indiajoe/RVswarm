# Reviews and roadmaps: Fischer et al. 2016, Crass et al. 2021 (EPRV Working Group), Meunier 2021, Hara & Ford 2023

Kind of approach: community reports and reviews; their conclusions on priorities, limits and open problems.

## Citations

* Fischer, D. A., Anglada-Escude, G., Arriagada, P., Baluev, R. V., Bean, J. L., Bouchy, F., Buchhave, L. A., et al.
  (56 authors) (2016). "State of the Field: Extreme Precision Radial Velocities." PASP 128, 066001.
  doi:10.1088/1538-3873/128/964/066001. arXiv:1602.07939. (Read: Sects. IV.2, IV.3.2, IV.4-IV.6, VI, VII.)
* Crass, J., Gaudi, B. S., Leifer, S., Beichman, C., Bender, C., et al. (36 authors) (2021). "Extreme Precision
  Radial Velocity Working Group Final Report." arXiv:2107.14291 (NASA/NSF report, 103 pp., no journal). (Executive
  summary, Table A-4 and Sect. A.5 read in the arXiv PDF.)
* Meunier, N. (2021). "Stellar variability in radial velocity." arXiv:2104.06072; lecture at the Evry Schatzman
  School 2019, to appear in EDP proceedings according to arXiv. (Full text read.) Crossref lists Meunier chapters in
  "Star-Planet Interactions" (EDP Sciences), e.g. doi:10.1051/978-2-7598-3153-1.c011; not verified to be this text.
* Hara, N. C., Ford, E. B. (2023). "Statistical Methods for Exoplanet Detection with Radial Velocities." Annual
  Review of Statistics and Its Application 10, 623-649. doi:10.1146/annurev-statistics-033021-012225.
  arXiv:2308.00701. (Full text read for Sects. 1-3, 6.2, 7.)

## The conclusions in three sentences

All four place stellar variability, not photon noise or wavelength calibration, at the head of the obstacles to
about 10 cm/s, and stress that it changes line shapes with wavelength and time differently from a Doppler shift,
so classical Ca II H&K, FWHM and BIS decorrelation is not enough. Telluric absorption (optical micro-tellurics at
0.2-1 m/s) and long-term instrument stability come next, and the Sun observed by several stabilised spectrographs is
the agreed test bed. The open methodological problem is validation: a lower RMS does not show that the removed
signal was stellar, so they ask for injection-recovery tests, careful cross-validation and blind data challenges.

## Method and findings

* Fischer 2016 (2015 workshop): best instruments about 1 m/s per measurement (HARPS about 0.8 m/s at S/N 200);
  frequency combs probably not the limit; quiet-star jitter 1-3 m/s, with plage about 90 % and spots about 10 % for
  slow rotators; averaging many observations does not remove systematics; in the RV fitting challenge signals below
  1 m/s were rarely recovered. Tellurics: micro-telluric depths 0.2-2 %, models good to 2-5 %; store water vapour as
  metadata; derive wavelength-dependent barycentric corrections from a chromatic exposure meter.
  Recommendations: dedicated telescopes and high cadence; stable fibre-fed instruments; R about 150,000 and
  optical-plus-infrared coverage to see higher-order line-shape changes (centroids need only R about 60,000).
* Crass 2021: four error categories (stellar variability, tellurics, instrument, statistics). Stellar variability is
  "the most significant obstacle": start a long-term interdisciplinary programme (solar, stellar, numerical,
  theoretical). Solar feeds on several spectrographs with < 50 cm/s stability over a day, daily cadence, R > 100,000,
  S/N > 300 per resolution element, ideally over a solar cycle. One or two EPRV data challenges per year; a curated
  public data archive and a modular open-source pipeline. Tellurics: laboratory line lists (water first in the
  visible), data-driven methods, water-vapour monitoring; daytime atmosphere may differ from night. 15-year roadmap
  in three stages; first about 5 years to test feasibility; cost comparable to a NASA MIDEX mission.
* Meunier 2021: processes and time scales (p-modes, granulation, supergranulation with power up to habitable-zone
  periods, spots, plage, convective-blueshift inhibition dominant on long time scales, flows, flares); a table of mitigation methods, including chromatic indices (Tal-Or et al. 2018). None removes the stellar
  signal fully; it is unknown whether they remove planets or add spurious signals; reasons: degeneracies,
  stochasticity, imperfect physics, an ill-defined rotation period, sparse sampling. Likely need: > 1000 points per
  star and combined methods. Sun-as-a-star data need corrections for the finite solar disc.
* Hara & Ford 2023: analysis = (a) spectra to RVs and indicators, (b) nuisance model and priors, (c) planet number
  and orbits; repeat with alternative reasonable choices. Instrument and telluric residuals of a few times 9 cm/s
  have no concise statistical model. Indicators can correlate weakly with RV (time lags). HARPS-N solar variability
  needs 6-13 basis vectors, at least four tied to the instrument or to Sun-as-a-star effects (Collier Cameron 2021).

## Data products needed

Reviews; they ask for R > 100,000, S/N > 300, daily cadence and atmospheric metadata.

## Reported performance

Crass Table A-4 (approximate, my reading of the table layout): granulation RMS 0.4-0.8 m/s, best current residual
about 0.5 m/s, improvement to < 10 cm/s expected; supergranulation RMS 0.3-1.1 m/s, residual about 0.8 m/s,
improvement "unknown"; rotationally modulated plage and spots 1-10 m/s, residual about 1 m/s. Hara & Ford: HARPS-N
solar RV standard deviation about 22 x 9 cm/s; with independent noise 200 epochs would give an Earth mass to 20 %.

## Limitations and failure cases reported

Fischer predates solar feeds; Crass's tables are approximate. Meunier's summary of the RV
fitting challenge differs from the challenge paper: she credits mostly GP-based methods and describes K/N above 7.5
as the poor regime, whereas Dumusque et al. (2017) rank the moving-average method first and find K/N > 7.5 to be the
reliable regime (`rv_fitting_challenge.md`). Hara & Ford treat statistics, not solar geometry.

## Planet-signal preservation

Hara & Ford: (1) compare models on the Sun, whose true velocity is known; (2) cross-validate by predicting held-out
data, but design the split so that same-night neighbours do not make prediction trivial; (3) blind injection-
recovery, injecting Doppler shifts into spectra after removing telluric and instrumental features and re-adding them,
with teams reporting every candidate and its significance (FAP, Bayes factor, FIP). Crass: regular data challenges.

## Relevance to NEID solar L2 data (librarian's remark)

* The 0.20 m/s per-epoch target is below the granulation and supergranulation residuals in Crass's table; a 20-min
  epoch averages p-modes and part of granulation but not supergranulation, which correlates over 1-2 days. No source
  here claims 0.2 m/s on single solar epochs.
* For cross-validation, split by blocks of days, not by single epochs.
* An RV-level injection cannot test methods that work on spectra; whole-spectrum shifts also move tellurics and
  instrument features (Hara & Ford's warning).
