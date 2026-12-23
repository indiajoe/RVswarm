# Oscillations, exposure averaging and observing strategy: what one 20-minute epoch per day leaves behind

Kind of approach: observing-strategy and noise-model studies (exposure filtering of p-modes, visit patterns for
granulation, GP kernels integrated over exposures, survey forecasts).

## Citations

* Dumusque, X., Udry, S., Lovis, C., Santos, N. C., Monteiro, M. J. P. F. G. (2011). "Planetary detection limits
  taking into account stellar noise. I. Observational strategies to reduce stellar oscillation and granulation
  effects." A&A 525, A140. doi:10.1051/0004-6361/201014097. arXiv:1010.2616. (Full text read.)
* Chaplin, W. J., Cegla, H. M., Watson, C. A., Davies, G. R., Ball, W. H. (2019). "Filtering Solar-Like
  Oscillations for Exoplanet Detection in Radial Velocity Observations." AJ 157, 163.
  doi:10.3847/1538-3881/ab0c01. arXiv:1903.00657. (Full text read.)
* Luhn, J. K., Ford, E. B., Guo, Z., Gilbertson, C., Newman, P., Plavchan, P., et al. (2023). "Impact of
  Correlated Noise on the Mass Precision of Earth-analog Planets in Radial Velocity Surveys." AJ 165, 98.
  doi:10.3847/1538-3881/acad08. arXiv:2204.12512. (Abstract and sections III, V.2 read.)
* Luhn, J. K., Rubenzahl, R. A., Halverson, S., Zhao, L. L. (2026). "Exposure-averaged Gaussian Processes for
  Combining Overlapping Datasets." AJ 171, 342. doi:10.3847/1538-3881/ae5d38. arXiv:2601.02462. (Full text read.)
* Rubenzahl, R. A., Halverson, S., Walawender, J., et al. (2023). "Staring at the Sun with the Keck Planet
  Finder..." Accepted by PASP (volume not verified). arXiv:2311.05129. (Abstract and NEID comparison read.)
* Lin, A. S. J., Monson, A., Mahadevan, S., et al. (2022). "Observing the Sun as a Star: Design and Early Results
  from the NEID Solar Feed." AJ 163, 184. doi:10.3847/1538-3881/ac5622. arXiv:2112.05711. (Abstract read.)
* Gupta, A. F., Bedell, M. (2024). "Fishing for Planets..." AJ 168, 29. arXiv:2303.14571. (Abstract read.)

## The idea in three sentences

p-modes are a narrow band near 5 min that a boxcar exposure of roughly two oscillation periods filters out;
granulation and supergranulation are red noise that exposure length barely touches and that only visits spread
over hours or days average down. The classic recipe is three 10-min visits per night, 2 h apart (Dumusque et
al.); for the Sun about 10 min of integration handles the p-modes (Chaplin et al.). One integration per day
therefore solves the p-modes but leaves the convective terms at nearly full strength, white across epochs.

## Method and findings

* Dumusque: HARPS asteroseismic runs (5-8 nights) of five G-K stars; power spectrum fitted with a p-mode
  Lorentzian, three Harvey terms (granulation, mesogranulation, supergranulation) and white noise; synthetic RVs
  on a 4-year, 256-night calendar for 1x15 min, 1x30 min, 2 visits 5 h apart, 3 visits 2 h apart.
* Chaplin: sinc(pi nu dt) transfer function applied to a model solar p-mode spectrum (nu_max 3100 microHz,
  radial-mode amplitude 0.19 m/s, envelope width 331 microHz), Monte Carlo for stochastic excitation, scaling
  relations across the HR diagram; amplitudes are full (not RMS) amplitudes.
* Luhn 2023: ten-year survey simulations with exposure-integrated GP kernels (active regions, SHO oscillations,
  two-component granulation from scaling relations); mass S/N with correlated vs white noise models.
* Luhn 2026: analytic double integrals of SHO kernels over finite, overlapping exposures; applied to one day of
  KPF + NEID and to 28 days of HARPS, HARPS-N, EXPRES and NEID solar data, with kernels for oscillation,
  granulation (0.33 m/s, 44.6 min), supergranulation (0.72 m/s, 25.3 h) and instrument drift.

## Data products needed

RVs with frame start times and durations; nothing spectral.

## Reported performance

* Chaplin, Sun: residual just above 0.1 m/s for 5.4 min (= 1/nu_max), worse at 7.9 min (sidelobe on nu_max),
  just below 0.1 m/s at twice 5.4 min, much lower at 16.7 min; guideline 9.7 (+5.9/-5.6) min. The residual
  scatters intrinsically by about 50 % for 5-min and 35 % for 15-20-min integrations.
* p-modes in 30-s HARPS exposures: 0.73 m/s RMS (Al Moulla et al. 2023).
* Dumusque: three visits 2 h apart give 30-40 % lower binned RMS than one 15-min visit and about 30 % better
  detection limits; one 30-min exposure is not efficient. Alpha Cen A: 0.77 (super-), 0.62 (meso-), 0.40 m/s
  (granulation). Limits at 100 d with three visits: 3.5, 2.5, 2 Earth masses for G2V, G8V, K1V.
* Luhn 2023: correlated noise cuts mass S/N by about 5.5 (active regions) and 3 (granulation); p-modes matter
  little; 5 cm/s instruments gain little over 10 cm/s. One architecture: granulation factor 1.14 if white, 2.5
  if correlated.
* Luhn 2026: NEID frames 55 s + 28 s readout, 0.16 m/s per frame; NEID drift kernel 15 cm/s over 2.6 h on the
  test day. Rubenzahl: NEID and KPF see the 5.5-min p-modes with equal amplitude and phase and agree to 30-40 cm/s
  over hours. Lin: NEID solar RMS 0.66 m/s (good) and 0.41 m/s (best conditions) over 4 months.

## Limitations and failure cases reported

* Dumusque: no activity in 5-8-night runs; supergranulation RMS sensitive to the fit and lowest frequency.
* Chaplin: stochastic modes blur the curve; amplitudes drop about 10 % from minimum to maximum.
* Luhn 2026: integrated kernels lose celerite scaling (slow above ~3000 points); absolute drifts of overlapping
  instruments are degenerate; at survey cadence a jitter term suffices for oscillations and granulation.
* Unresolved (my check): Luhn 2026 quote 0.17 m/s for the oscillation kernel, but S0 w0 Q from their listed
  S0 = 2.20, w0 = 0.0194 rad/s, Q = 7.26 gives 0.56 m/s.

## Planet-signal preservation

Averaging is linear and shift-preserving; planets with P >= 2 d are untouched by 20-min or daily binning.

## Relevance to NEID solar L2 data (librarian's remark)

My arithmetic for one epoch (16 frames, about 22 min): p-modes 0.06-0.07 m/s with Lorentzian or SHO envelopes
(their low-frequency wings dominate; Chaplin's Gaussian envelope implies less), granulation 0.22-0.29 and
supergranulation 0.66-0.89 (`granulation_supergranulation_rv.md`); total 0.70-0.94 m/s. Several visits per
day are not available, and epochs one day apart are nearly uncorrelated, so a planet search sees white noise.
With sigma_K = sigma sqrt(2/N): at N = 300, sigma = 0.75 m/s gives sigma_K = 0.061 m/s (K = 0.1 at 1.6 sigma);
sigma = 0.20 gives 0.016 (6.1 sigma; 4.9 sigma for K = 0.08). In a real search K = 0.08 m/s would thus be
measured within +-20 % in only about 67 % of cases (79 % at N = 500); 95 % needs about 0.10 m/s per epoch. Our
transfer gate is not affected by this noise: it is measured on the difference between outputs with and without
the injected planets on the same data (`ALGORITHM_INTERFACE.md`, section 6). It is the 0.20 m/s RMS goal that
needs most of the supergranulation removed from each epoch's spectrum.

## Newer cards (added 2026-12-23)

* A p-mode recipe that matches the scatter within ESPRESSO nights:
  `precision_floors_espresso_hpf_2025_2026.md`.
