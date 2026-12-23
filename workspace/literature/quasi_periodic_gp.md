# Quasi-periodic Gaussian processes on RVs: Haywood et al. 2014, celerite, kernel interpretation, solar detection limits

Kind of approach: correlated-noise model of the RV series itself (hyperparameters often trained on a light curve or chromospheric index); planets fitted jointly as the mean function.

## Citations

* Haywood, R. D., Collier Cameron, A., Queloz, D., Barros, S. C. C., Deleuil, M., Fares, R., et al. (2014). "Planets and stellar activity: hide and seek in the CoRoT-7 system." MNRAS 443, 2517-2531. arXiv:1407.1044. doi:10.1093/mnras/stu1320. (Full text read.)
* Foreman-Mackey, D., Agol, E., Ambikasaran, S., Angus, R. (2017). "Fast and scalable Gaussian process modeling with applications to astronomical time series." AJ 154, 220. arXiv:1703.09710. doi:10.3847/1538-3881/aa9332. (Sections III, IV, VI.3 read.)
* Nicholson, B. A., Aigrain, S. (2022). "Quasi-periodic Gaussian processes for stellar activity: from physical to kernel parameters." MNRAS 515, 5251-5266. arXiv:2207.12164. doi:10.1093/mnras/stac2097. (Full text read.)
* Langellier, N., Milbourne, T. W., Phillips, D. F., Haywood, R. D., Saar, S. H., Mortier, A., et al. (2021). "Detection limits of low-mass, long-period exoplanets using Gaussian processes applied to HARPS-N solar RVs." AJ 161, 287. arXiv:2008.05970. doi:10.3847/1538-3881/abf1e0. (Full text read.)
* Perger, M., et al. (2021), A&A 645, A58: quasi-periodic plus cosine kernel (not read; cited by Nicholson & Aigrain 2022).

## The idea in three sentences

The activity RV is a stationary GP whose covariance repeats at the rotation period and decays as active regions evolve, k = A·exp[-Gamma·sin^2(pi·dt/P) - dt^2/(2·l^2)]; Keplerians are the mean function and the GP is marginalised. P, l and Gamma are often fixed or given priors from a light curve or Ca II H&K series. celerite evaluates the likelihood in O(N·J^2) for kernels that are sums of damped complex exponentials (stochastically driven damped oscillators), which can replace the QP kernel approximately.

## Algorithm, step by step

1. Haywood et al.: QP GP fitted to the CoRoT light curve (0.07-d bins); period fixed at P_rot = 23.81 d from the light-curve autocorrelation; evolution time-scale (20.6 +- 2.5 d) and smoothing parameter by MCMC.
2. RV model = offset + A·dRV_rot + B·dRV_conv (FF' terms, `ffprime.md`) + QP GP with the light-curve P, l, Gamma fixed and only its amplitude free + Keplerians; modified Jeffreys priors (knee = mean RV error) on K, A, B and the GP amplitude; MCMC; models compared by marginal likelihood.
3. Langellier et al.: QP GP + white noise fitted to the daily S index; P_rot, l, eta then fixed for the RV fit, where only GP amplitude, white noise, offset and a circular Keplerian are free.
4. Parametrisations differ: Haywood exp(-dt^2/(2·eta2^2) - 2·sin^2(pi·dt/eta3)/eta4^2); Rajpaul exp(-sin^2(pi·dt/P)/(2·lp^2) - dt^2/(2·le^2)); Langellier uses eta in place of lp. So Gamma = 2/eta4^2 = 1/(2·lp^2) = 1/(2·eta^2) (my algebra); check before copying priors.
5. celerite: k(tau) = sum_j exp(-c_j·tau)[a_j·cos(d_j·tau) + b_j·sin(d_j·tau)]; the SHO term (S0, Q, omega0); Q = 1/sqrt(2) gives the Harvey-type granulation spectrum; rotation-like term k = B/(2+C)·exp(-tau/L)·[cos(2·pi·tau/P) + (1+C)].

## Data products needed

RVs; one activity series to train hyperparameters; sampling that covers rotation and evolution time-scales.

## Reported performance

* CoRoT-7 (HARPS, 26 nights in 2012, simultaneous CoRoT): two planets + FF' + QP GP leave rms 1.96 m/s, at the error-bar level; QP preferred to a squared-exponential GP by a Bayes factor of 3e6; the 9-d "planet d" not supported (near a rotation harmonic).
* HARPS-N Sun, about 800 days of daily averages (Langellier et al.): S-index fit gives l = 23.6 d, eta = 0.58, P_rot = 28.1 d; RV rms 1.65 -> 1.14 m/s (in-sample; GP amplitude 1.44, white noise 1.25 m/s). 210 injected circular planets (K = 0.6-2.4 m/s, P = 100-500 d): K and P recovered without systematic bias, but at 5 sigma only for K above about 1 m/s. Synthetic GP draws with a realistic schedule: 0.5 m/s at 225 d needs 10-15 yr, 0.1 m/s at least 25 yr; even with activity removed, white noise must approach 0.2 m/s to detect 0.1 m/s within a few years.
* Nicholson & Aigrain (100 simulated spotted stars, 250 d, 2 points per day, noise-free): GP period equals P_rot apart from rare harmonic outliers; l tracks the spot decay time; Gamma has no clear physical counterpart, is systematically higher for RV than for flux, and is driven mainly by the noise. RVs resampled to N = 250, 100, 50, 30 with 0.20 m/s errors: N = 100 changes little; at N = 50 or 30, rotation periods below 4 d and evolution times below 8-10 d were mostly not recovered.

## Limitations and failure cases reported

* A GP absorbs whatever has power inside its spectrum. Haywood et al. argue the likelihood keeps the GP amplitude small, so a strictly coherent signal goes to the Keplerian (one test); Nicholson & Aigrain find that fewer points make the GP and a planet more degenerate.
* Gamma from photometry must not be transferred to RVs (also Barragán et al. 2022). Langellier's l is shorter than one rotation although faculae live more than six rotations.
* Fixing noise hyperparameters from an indicator gave more wrong detections than leaving them free (Hara et al. 2022: 510 vs 418 per 1000 simulated systems; `frequency_domain_diagnostics.md`).
* GP and physically motivated solar models all stall near 1 m/s (Langellier et al.), suggesting a missing process or instrumental limit. Matérn-5/2 beat QP in solar simulations (Gilbertson et al. 2020; `multidimensional_gp.md`). The QP kernel is not semiseparable, so celerite needs a substitute.

## Planet-signal preservation

The only protection is a joint Keplerian fit. Tests: a synthetic 9-d signal injected into the CoRoT-7 residuals, 5.16 +- 1.84 m/s in and 4.97 +- 0.35 m/s out; Langellier's 210 injections unbiased in K but with large sigma_K.

## Relevance to NEID solar L2 data (librarian's remark)

* Our harness wants corrected RVs with blind planets of 0.08-0.25 m/s. RV minus the GP posterior mean is a Wiener-type filter whose gain approaches one wherever GP power exceeds the white noise: near P_rot and its harmonics and, through the squared-exponential envelope, at all frequencies below about 1/(2·pi·l), i.e. periods longer than about 150 d for l = 24 d (my arithmetic). Planets there would be largely removed. Use the QP GP as a noise model in joint fits, or condition only on indicators (`multidimensional_gp.md`).
* Solar starting values: P about 26-28 d, l about 20-25 d, Gamma about 1.5 (my conversion of eta = 0.58).
* 1.14 m/s (in-sample) is the solar-RV GP benchmark; our goal is 0.20 m/s.
* A few hundred epochs over 5 years is about 40-70 per 250 d, between Nicholson & Aigrain's N = 30 and 100 cases; their low-N losses concerned scales far shorter than the solar P and l.
* SHO terms with Q = 1/sqrt(2) suit granulation-like noise, which is white at one epoch per day.

## Newer cards (added 2026-12-23)

* A kernel with physical parameters: `fenrir_physical_gp_hara2025.md`; on the Sun it gives a region lifetime
  of 257 d, far longer than quasi-periodic fits.
* Solar hyperparameters by activity level and formation temperature:
  `harpsn_sun_ccf_distortions_klein2024.md`, `gp_temperature_binned_rvs_rescigno2025.md`.
