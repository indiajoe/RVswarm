# SSOF: data-driven telluric and stellar-variability model with a Doppler-orthogonal stellar basis, on NEID (Gilbertson et al. 2026)

Kind of approach: pixel-level generative model per order (telluric x star, LSF-convolved) with low-rank
time-variable components and Gaussian-process smoothness priors; successor of wobble.

## Citations

* Gilbertson, C., Ford, E. B., Halverson, S., Fitzmaurice, E., Blake, C. H., Stefansson, G., Mahadevan, S.,
  Wright, J. T., Luhn, J. K., Ninan, J. P., Robertson, P., Roy, A., Schwab, C., Terrien, R. C. (2026).
  "Data-Driven Modeling of Telluric Features and Stellar Variability with StellarSpectraObservationFitting.jl."
  AJ 172, 269. doi:10.3847/1538-3881/aea69e. arXiv:2408.17289 (v1, 30 Aug 2024). (Full text of arXiv v1 read;
  the published version may differ.)
* Predecessor: `wobble.md`.

## The idea in three sentences

Each order of a NEID time series is modelled as the LSF-convolved product of a telluric spectrum in the
Earth frame and a Doppler-shifted stellar spectrum, each written as a mean template times the exponential of
a few feature vectors weighted by per-epoch scores. The stellar feature vectors are constrained to be
orthogonal to the first-order Doppler direction, so stellar variability can be modelled without absorbing
real shifts, and Matern-5/2 GP priors keep templates and feature vectors smooth on the scale of the LSF
(tellurics) or of the solar line width (star). The number of components per order is chosen by AIC and the
regularisation strengths by cross-validation; the outputs are RVs, templates and per-epoch scores.

## Algorithm, step by step

1. Per order: P x N matrix of continuum-normalised, blaze-corrected flux with variances and observer-frame
   log wavelengths.
2. Model: Y_n = L_n [Y_tel,n * Y_star,n] + noise, an element-wise product with Gaussian noise in linear flux
   (wobble used log flux); L_n is a sparse per-epoch LSF convolution (< 20 % extra run time for NEID).
3. Tellurics: mu_tel * exp(W_tel s_tel,n), integrated over pixel top-hats (a linear form is optional).
4. Star: mu_star * exp(W_star s_star,n), sampled at log wavelengths shifted by log(1 + z_n), z_n = barycentric
   + fitted stellar shift (linear interpolation); an alternative adds an explicit Doppler basis vector
   lambda d(mu_star)/d(lambda).
5. Constraint: W_star orthogonal to the Doppler vector.
6. Loss: chi-squared + L1 and L2 on templates and feature vectors + L2 on scores + Matern-5/2 GP
   log-likelihoods (telluric length-scale tied to the LSF width, stellar length-scale to the line width of a
   quiet solar spectrum), evaluated as state-space models with a Kalman filter (linear cost).
7. Twelve regularisation strengths by cross-validation on a 67/33 split of epochs, scanned in factors of 10
   to a local minimum of the test loss.
8. Model selection: greedy AIC search adding one telluric or stellar component at a time, up to 5 each;
   initialisation by noise-weighted EM-PCA (with a Doppler-constrained variant).
9. Optimisation: ~100 Adam steps on all parameters (non-negative templates), then L-BFGS for scores and RVs.
10. RV errors from a diagonal finite-difference Hessian or, recommended, a bootstrap (1.1-1.5 times larger);
    orders combined by inverse-variance weighting after screening on RMS, error and chi-squared consistency.

## Data products needed

Per-order flux, variance, wavelength and blaze; barycentric velocities; an LSF model per order; a quiet-Sun
spectrum for the GP hyper-parameters; roughly 20 or more epochs spread in barycentric velocity.

## Reported performance (NEID)

* HD 26965 (K1 V, 61 epochs, Oct 2021 - Mar 2022, S/N 140-440): photon-limited single-measurement error
  0.12 m/s against 0.23 m/s for the NEID CCF pipeline; RV RMS 2.36 against 2.75 m/s; SERVAL similar to SSOF.
* HD 3651: 0.17 against 0.34 m/s, residual RMS ~0.6 m/s. Barnard's Star (45 epochs): 0.25 against 1.67 m/s.
* Abstract: photon-limited errors 2-6 times smaller than the CCF pipeline, on a par with SERVAL.
* HD 26965: stellar scores in the orders with Ca II H&K and the Mg triplet follow the NEID Ca II H&K index
  and a ~40-d quasi-periodic signal; the RV residuals resemble a time-shifted Ca II H&K series (Pearson 0.945
  for one extended model). Barnard's Star: scores of the H-alpha order track the pipeline H-alpha index.

## Limitations and failure cases reported

* RVs are not activity-cleaned: modelling stellar variability reduced the activity signal but did not
  remove it; HD 3651 needed a separate GP analysis (GLOM), which widened the uncertainties 5-10 times.
* Feature vectors span whole orders and pick up non-activity structure; regularisation must improve before
  scores can serve as activity indicators.
* Saturated lines (Ca II H&K, O2 band heads, near-IR water) need more than two feature vectors;
  uncertainties are underestimated in orders with three or more.
* Feature vectors and scores are degenerate under rescaling and rotation.
* The model is evaluated at instrument resolution before multiplication, so overlapping narrow telluric and
  stellar lines are mis-modelled; the shift-by-interpolation scheme is less accurate for lines whose slopes
  change in time.
* Small barycentric coverage (the Sun is cited) prevents star/telluric separation without a pre-learned
  telluric model.

## Planet-signal preservation

Doppler-orthogonal stellar basis plus an explicit RV parameter. No formal injection test. The real planet
HD 3651 b survives with the selected model but is partly removed by a model with five telluric and five
stellar components: orthogonality alone did not protect it at high model complexity.

## Relevance to NEID solar L2 data (librarian's remark)

* Built for NEID; uses per-order flux, variance, wavelength and blaze, all in L2 (AESTRA II used the L2
  blaze), plus an LSF model that would have to be assumed.
* For the Sun the star/telluric separation is the obstacle (see `wobble.md`); a fixed telluric model or
  masking would be needed.
* With ~6 cm/s photon noise per epoch the precision gain matters little. The potential value is per-order
  Doppler-orthogonal stellar scores as activity regressors - with the paper's warnings about non-activity
  content and the partial absorption of a real planet by a complex model. Keep component counts low and test
  with injections.
