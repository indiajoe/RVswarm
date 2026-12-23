# Multidimensional Gaussian processes: one latent activity process and its derivatives shared by RV and indicators

Kind of approach: joint time-domain model of RV and indicators; activity = linear combination of a latent GP and its derivatives; planets in the RV mean.

## Citations

* Rajpaul, V., Aigrain, S., Osborne, M. A., Reece, S., Roberts, S. J. (2015). "A Gaussian process framework for modelling stellar activity signals in radial velocity data." MNRAS 452, 2269-2291. arXiv:1506.07304. doi:10.1093/mnras/stv1428. (Full text read.)
* Barragán, O., Aigrain, S., Rajpaul, V. M., Zicher, N. (2022). "pyaneti II: a multidimensional Gaussian process approach to analysing spectroscopic time-series." MNRAS 509, 866-883. arXiv:2109.14086. doi:10.1093/mnras/stab2889. (Sections 3 and 5 read.)
* Gilbertson, C., Ford, E. B., Jones, D. E., Stenning, D. C. (2020). "Toward Extremely Precise Radial Velocities. II. A Tool for Using Multivariate Gaussian Processes to Model Stellar Activity." ApJ 905, 155. arXiv:2009.01085. doi:10.3847/1538-4357/abc627. (Full text read.) Code: GLOM.
* Delisle, J.-B., Hara, N., Ségransan, D. (2020). "Efficient modeling of correlated noise. II. A flexible noise model with fast and scalable methods." A&A 638, A95. arXiv:2004.10678. (Abstract read.) Introduces S+LEAF, one series only.
* Delisle, J.-B., Unger, N., Hara, N. C., Ségransan, D. (2022). "Efficient modeling of correlated noise. III. Scalable methods for jointly modeling several observables' time series with Gaussian processes." A&A 659, A182. arXiv:2201.02440. doi:10.1051/0004-6361/202141949. (Sections 4-5 read.) This paper adds multi-series support (S+LEAF 2).
* Camacho, J. D., Faria, J. P., Viana, P. T. P. (2023). "Modelling stellar activity with Gaussian process regression networks." MNRAS 519, 5439-5453. arXiv:2205.06627. doi:10.1093/mnras/stac3727. (Sections 3, 5, 6 read.)
* Jones et al. (2017/2022), model choice by detection power with DCPCA indicators: see `dcpca.md`.

## The idea in three sentences

An unobserved process G(t) (for Rajpaul et al. the F^2 term of FF', `ffprime.md`) drives all series: RV = Vc·G + Vr·G', log R'HK = Lc·G, BIS = Bc·G + Br·G'. Derivatives of a GP are GPs with analytic cross-covariances, so all series share one block covariance matrix and the planet-free indicators constrain the activity part of the RVs. The derivative terms give the RV different harmonic content from the indicators and an apparent phase offset.

## Algorithm, step by step

1. Concatenate the series (equal epochs not needed in S+LEAF 2); inputs (time, series label).
2. Latent kernel gamma: quasi-periodic exp{-sin^2[pi·dt/P]/(2·lp^2) - dt^2/(2·le^2)} (Rajpaul); squared exponential or Matérn-5/2 (pyaneti, GLOM); for O(N) cost the semiseparable MEP kernel (Matérn-3/2 plus damped oscillators at P and P/2; S+LEAF 2).
3. Cross-covariances: gamma(G,dG) = d gamma/dt evaluated at t_i; gamma(dG,dG) = d^2 gamma/(dt dt'). Block (l,m) = Al·Am·gGG + Bl·Bm·gdGdG + Al·Bm·gGdG + Am·Bl·gdGG. GLOM adds second derivatives (kernel must be twice mean-square differentiable).
4. Per-series white noise; offsets/trends on indicators; Keplerians on RV. Rajpaul et al. needed relatively more white noise on indicators than on RV (SOAP 2.0: up to about 5 % of the rms for RV, 20 % for BIS) for white RV residuals.
5. Maximise or sample the joint likelihood (MultiNest, MCMC, or MAP + Laplace evidence in GLOM).
6. GPRN variant: y(t) = W(t)[f(t) + noise] + noise; QP-GP node f, squared-exponential GP weights W (time-varying coupling); variational inference.

## Data products needed

RVs plus one to three indicators with uncertainties, sampled densely enough to resolve rotation and evolution time-scales (Barragán et al.). Dense cost N^3, N summed over series.

## Reported performance

* SOAP 2.0, 4 spots (activity semi-amplitude 1.65 m/s at 25.05 d), one season of Alpha Cen B sampling (Rajpaul et al.): K = 1.4 m/s injected at 10 d or 25.05 d recovered to a fraction of a per cent; K = 0.28 m/s at 25.05 d recovered slightly low, inside 2 sigma; RV residual rms about 0.2 m/s. Gl 15 A (117 HIRES RVs + S_HK): K = 2.22 +- 0.36 m/s at 11.443 d versus 2.94 +- 0.28 published. Alpha Cen B (459 HARPS points; RV, log R'HK, BIS): residual rms 0.70 m/s, the 3.24-d planet not recovered.
* pyaneti II toy (50 points in 60 d, activity much larger than planets): true K = 5 m/s gave 7.41, 7.27, 6.82 m/s (RV-only GP; GP trained on an indicator; same with derivative) and 4.89 (+1.01/-0.88) m/s with the multi-GP; true K = 10 m/s: 11.49, 11.47, 11.61 and 9.97 (+1.0/-0.89) m/s.
* GLOM, SOAP-based solar simulations (RV rms 0.82 m/s; 100 epochs per year, 24 cm/s each; RV + 2 DCPCA scores; known period 8.485 d): detects planets about half as massive as a white-noise jitter model; Matérn-5/2 beat the QP kernel.
* S+LEAF 2, HD 13808 (246 HARPS epochs x 3 series): earlier result reproduced, likelihood about 130 times cheaper.
* GPRN, HARPS-N Sun 2015-2018 (three consecutive 5-min exposures averaged per day): RV rms 1.93 -> 1.03-1.18 m/s jointly with one indicator, and -> 0.69 m/s when the RVs are fitted alone. In-sample; no injection test.

## Limitations and failure cases reported

* The G/G' link is a first-order toy model (Rajpaul et al.; Barragán et al.); indicator misfits must be absorbed by white noise; a 6.5-d (fourth-harmonic) residual remained in the SOAP tests.
* GPRN joint fits were worse than RV-only fits because one node cannot reproduce the 1-2-day lead of the solar RV over the indicators; proposed fix: a second node with the derivative kernel, or lag parameters.
* Training a GP on an indicator, then fitting an independent RV GP, is more flexible and more likely to absorb planets (Barragán et al.); do not copy the indicator's harmonic complexity to the RV.
* Sparse sampling; cubic cost; Rajpaul et al. fixed kernel hyperparameters at MAP values.

## Planet-signal preservation

The main argument: activity in the RV must be consistent with the planet-free indicators, so a signal present only in the RV goes to the Keplerian. Supported by injections (Rajpaul et al.; Barragán et al.) and detection-power tests (GLOM). The GPRN RV-only fit (0.69 m/s) shows what an unconstrained GP absorbs.

## Relevance to NEID solar L2 data (librarian's remark)

* All inputs exist in L2 (RVs, Ca II H&K, H-alpha, Na D, Ca IRT, CCF FWHM/BIS); DCPCA, FIESTA or SCALPELS scores can also be indicators.
* Subtracting a GP prediction conditioned on the RVs themselves is a smoothing filter that also removes planet power wherever the GP has power (my inference). Planet-safe variant: predict the RV activity term from the indicators alone (cross-covariance x inverse indicator covariance x indicator data); only the few global parameters see the RVs.
* 500 epochs x 3 series = 1500 points: dense Cholesky is cheap. Expect non-stationary amplitudes in the cycle-25 rise (GPRN weights declined in 2015-2018) and a few-day lead of RV over indicators (`time_lagged_indicator_regression.md`).

## Newer cards (added 2026-12-23)

* `fenrir_physical_gp_hara2025.md` replaces the G and G' links between series by physical ones;
  `gp_line_profile_series_yu2024.md` extends them to every velocity bin of the CCF.
* Injection into a joint GP on RV and FWHM, HARPS-N Sun: K = 0.4 m/s at 100 d with an error of 0.06-0.07 m/s
  (`harpsn_sun_ccf_distortions_klein2024.md`).
