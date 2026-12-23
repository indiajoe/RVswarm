# EXPRES Stellar Signals Project II — blind comparison of 22 mitigation methods (Zhao et al. 2022)

Kind of approach: community benchmark; not one method. Useful for limitations and failure modes.

## Citation

* Zhao, L. L., Fischer, D. A., Ford, E. B., Wise, A., Cretignier, M., Aigrain, S., Barragan, O., Bedell, M.,
  Buchhave, L. A., Camacho, J. D., Cegla, H. M., Cisewski-Kehe, J., Collier Cameron, A., de Beurs, Z. L.,
  Dodson-Robinson, S., Dumusque, X., et al. (2022). "The EXPRES Stellar Signals Project II. State of the
  Field in Disentangling Photospheric Velocities." AJ 163, 171. arXiv:2201.10639. (Author order
  checked against the arXiv listing; about 40 authors in total.)

## The idea in three sentences

Give eleven teams the same EXPRES spectra, CCFs and RVs of four stars (HD 101501, HD 26965, HD 10700,
HD 34411; S/N about 250 per pixel, R about 137,000) and let each return "cleaned" RVs with its own method.
Compare the returned RVs by total RMS, intra-night RMS and mutual agreement, since no ground truth exists
for real stars. Twenty-two methods (15 unique plus variations) took part, spanning indicator
decorrelation, CCF-shape methods (SCALPELS, FIESTA, CCF-based regression), line-by-line methods, spectrum
PCA / DCPCA, Gauss-Hermite features and GP models.

## What was done, step by step

1. Common data: chunk-by-chunk forward-model RVs, CCFs, spectra, classical indicators; non-simultaneous
   ground-based photometry (unused by every team).
2. Each team applies its method; three broad families: (a) derive an indicator and decorrelate; (b) model
   the map from indicator/time to RV (GP, FF'-like); (c) separate shape and shift components directly.
3. Metrics: change of total RMS and of nightly RMS relative to the provided RVs; pairwise correlation of
   the returned RV corrections between methods.

## Reported results

* Nearly all methods give a lower RMS than classical linear decorrelation, which itself barely helps
  (modestly for the most active star, HD 101501).
* No method consistently brings the more active stars below 1 m/s; quiet-star EXPRES data already sit at
  0.5-0.8 m/s.
* Ranking changes from star to star; methods with the same input data do not return similar RMS.
* **Different methods remove different signals**: the corrections are poorly correlated between methods,
  so a low RMS does not show that the removed signal was stellar.
* Stated need: disentangling to below 50 cm/s before Earth analogues are detectable.

## Limitations and failure cases identified (the paper's own list)

* Interpretability: it is unclear what each method removes.
* Generality: methods must be cross-validated; several were tuned in-sample.
* Alignment: methods that re-centre CCFs/spectra on measured RVs should iterate that alignment.
* Coverage: methods assume the data span a wide and balanced range of activity states.
* RMS is an inadequate metric on its own; planet preservation was not tested. Recommended tests: solar
  data and data with injected Keplerians (injecting at the spectrum level without shifting tellurics).
* Data needs: dense sampling of all time scales (they suggest 4-5 consecutive nights with 2-3 h of
  continuous observations per night).

## Planet-signal preservation

Not assessed (no ground truth, no injections). The authors flag this as the main gap.

## Contrast with later NEID solar work

Ford et al. (2024) find the corrections of DCPCA, FIESTA, Gauss-Hermite and SCALPELS highly correlated on
NEID solar daily means, and attribute the difference to a more homogeneous analysis, the absence of
time-domain methods and higher S/N (see `neid_solar_ford2024.md`).

## Not verified

Per-method RMS values (their Table 7 / Figure 4) were not transcribed.

## Newer cards (added 2026-12-23)

* CALM, one of the methods applied to these stars: `calm_ccf_linear_model_debeurs2024.md`. Later RVs of HD
  34411 and tau Ceti: `linearized_rv_extraction_shahaf.md`.
