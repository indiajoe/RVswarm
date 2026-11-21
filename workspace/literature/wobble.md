# wobble: data-driven stellar and telluric templates in log flux, with per-epoch RVs (Bedell et al. 2019)

Kind of approach: pixel-level generative model of a spectral time series (stellar template + low-rank
tellurics) learned from the data themselves; a Doppler extractor, not an activity corrector.

## Citations

* Bedell, M., Hogg, D. W., Foreman-Mackey, D., Montet, B. T., Luger, R. (2019). "wobble: A Data-driven
  Analysis Technique for Time-series Stellar Spectra." AJ 158, 164. doi:10.3847/1538-3881/ab40a7.
  arXiv:1901.00503 (v1 2 Jan 2019, v2 30 Sep 2019). (Full text read, ar5iv HTML of the arXiv version.)
* Code: Python/TensorFlow package `wobble`, MIT licence, github.com/megbedell/wobble (as stated in the paper).
* NEID-tested successor with a Doppler-orthogonal stellar-variability basis and an LSF model:
  Gilbertson et al. (2026), see `ssof_gilbertson.md`.

## The idea in three sentences

Each echelle order of a time series is written, in log flux, as a stellar template shifted by a per-epoch
velocity plus a telluric template fixed in the observatory frame, scaled by airmass, with a few telluric
basis spectra whose weights change from epoch to epoch. Templates, basis vectors, weights and velocities are
all fitted to the observed spectra, so no line mask, synthetic template or external telluric model is used
and no wavelength region has to be thrown away. The stellar spectrum is assumed constant in time, so wobble
uses the Doppler information more completely than a masked CCF but makes no attempt to separate activity
from motion.

## Algorithm, step by step

1. Inputs per order: flux, uncertainty and wavelength for N epochs in the observatory frame; barycentric
   velocity (BERV) and airmass a_n per epoch.
2. Pre-processing: ln(flux); per-order continuum normalisation by iteratively fitting a 6th-order polynomial
   while rejecting points more than 0.3 sigma below or 3 sigma above the fit (so it follows the continuum);
   non-positive flux and order edges with S/N < 5 masked through zero inverse variance.
3. Model at x = ln(lambda) for epoch n: the stellar template mu_star (values on an oversampled uniform grid in
   ln lambda, linearly interpolated) evaluated at x shifted by 0.5 ln[(1 - v/c)/(1 + v/c)], with
   v = v_star,n + BERV_n, plus a_n (mu_t + W_t z_n): mean telluric template mu_t, K telluric basis vectors
   W_t (not orthogonalised), weights z_n. K = 3 for 51 Peg and HD 189733, K = 0 for Barnard's Star.
4. Objective: chi-squared plus L1 and L2 penalties on mu_star, mu_t and W_t (six strengths) and an L1 penalty
   of fixed weight 1 on z, which removes the scale degeneracy between W_t and z.
5. Penalty strengths by validation: hold out 10-15 % of epochs, fit templates on the rest, fit only RVs and
   weights on the held-out epochs, grid-search on held-out chi-squared. Tellurics end up more strongly
   regularised than the star.
6. Initialisation: star at rest (v = BERV only); mu_star = median of BERV-corrected data on the model grid;
   mu_t = median of the star-subtracted residuals; W_t and z from a K-component PCA of what remains.
7. Optimisation alternates (a) templates and basis vectors at fixed RVs and weights (a convex problem) and
   (b) RVs and weights at fixed templates; about 100 iterations; 91 spectra x 72 orders took about an hour
   on a desktop.
8. Per-order RV errors from the inverse Hessian of the likelihood. Orders are combined with
   v_{n,r} = v_n + v_r + noise (one offset v_r and one extra jitter term per order); an instrumental drift
   from the header is subtracted when available.

## Data products needed

Per-order 1-D flux, variance and wavelength in the observatory frame; BERV and airmass per epoch. The paper
asks for many more epochs than model components (roughly N >= 10 at the very least), epochs spread over a
good part of a season, and a stellar-versus-telluric relative shift of at least one resolution element; one
night was not enough, so for HD 189733 the telluric spectrum was held fixed.

## Reported performance (HARPS archive data)

* 51 Peg (91 epochs, S/N about 100-300): K = 55.57 (+2.28/-2.04) m/s against 53.84 (+1.96/-2.20) m/s from
  the HARPS pipeline; fitted extra jitter 0.01 (+0.08/-0.01) m/s for wobble against 0.74 m/s for the pipeline.
* Barnard's Star (237 epochs, S/N 20-50): residual RMS 2.0 m/s against 2.5 m/s for the pipeline; the
  secular-acceleration trend (about 4.5 m/s/yr expected) is recovered. The authors call 2.0 m/s an upper
  limit, since m/s-level barycentric-correction errors and a one-year periodogram peak remain.
* HD 189733 (40 spectra, one night): Rossiter-McLaughlin obliquity -0.43 +- 0.34 deg.
* No solar data and no activity test.

## Limitations and failure cases reported

* Time-invariant stellar template; the authors name oscillations, convection and spots/plages as known
  violations and note that line asymmetries (e.g. the RM effect) are read as velocity.
* Their proposed extension, a PCA-like basis for the star, would be degenerate with the Doppler shift; an
  alternative would be parameterised line profiles with variable depth, width and skew. Neither implemented.
* Low-S/N data need much stronger regularisation (several orders of magnitude for Barnard's Star).
* Gaussian noise in log flux is an approximation; stellar RV and BERV are simply added (a small neglected
  term may matter at the few-m/s level, per the authors); orders are fitted independently.

## Planet-signal preservation

A planet is a pure shift of the stellar template, which the model places in v_n by construction (51 Peg b
and Barnard's trend recovered). Nothing is regressed out, so there is no absorption risk - and equally no
activity correction: any apparent shift produced by activity stays in v_n.

## Relevance to NEID solar L2 data (librarian's remark)

* Relation to other cards: wobble provides what `dcpca.md` presupposes (an aligned, high-S/N data-driven
  template and residual spectra) and does in one joint fit what YARARA (`yarara.md`) does with separate
  regression recipes, including its terrestrial-frame telluric PCA. Its natural use here is as a front end:
  template-matched RVs plus per-epoch log-flux residuals, which then feed a Doppler-projected PCA, shells
  (`shell_pca.md`) or an AESTRA-type encoder (`aestra.md`).
* Star-telluric separation is weak for the Sun: the orbital eccentricity moves the Sun relative to the
  telluric frame by only about +-0.5 km/s over a year, plus a few hundred m/s from Earth's rotation within a
  day, against a NEID resolution element of c/R ~ 2.7 km/s (my arithmetic). The SSOF paper names the Sun as
  the hard case. A fixed or pre-learned telluric model, or masking of telluric pixels, would be needed.
* At about 6 cm/s photon noise per 20-minute epoch, extraction precision is not what limits us; the ~2 m/s
  activity signal is, and wobble alone would carry it into its RVs unchanged.
