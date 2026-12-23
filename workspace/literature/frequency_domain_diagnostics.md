# Frequency-domain diagnostics: RV-indicator coherence, stacked and apodised periodograms, l1 periodogram, false inclusion probability

Kind of approach: diagnostics for telling activity periodicities from planets and for checking that a correction keeps planets; not corrections themselves.

## Citations

* Dodson-Robinson, S. E., Ramirez Delgado, V., Harrell, J., Haley, C. L. (2022). "Magnitude-squared coherence: a powerful tool for disentangling Doppler planet discoveries from stellar activity." AJ 163, 169. arXiv:2201.13342. doi:10.3847/1538-3881/ac52ed. (Full text read.)
* Mortier, A., Collier Cameron, A. (2017). "Stacked Bayesian general Lomb-Scargle periodogram: identifying stellar activity signals." A&A 601, A110. arXiv:1702.03885. doi:10.1051/0004-6361/201630201. (Full text read.) Builds on BGLS: Mortier, A., Faria, J. P., Correia, C. M., Santerne, A., Santos, N. C. (2015), A&A 573, A101, arXiv:1412.0467 (abstract read).
* Hara, N. C., Boué, G., Laskar, J., Correia, A. C. M. (2017). "Radial velocity data analysis with compressed sensing techniques." MNRAS 464, 1220-1246. arXiv:1609.01519. doi:10.1093/mnras/stw2261. (Sections 2-3, 4.6, 5 read.)
* Hara, N. C., Unger, N., Delisle, J.-B., Díaz, R., Ségransan, D. (2022). "Improving exoplanet detection capabilities with the false inclusion probability. Comparison with other detection criteria in the context of radial velocities." A&A 663, A14. arXiv:2105.06995. doi:10.1051/0004-6361/202140543. (Sections 3, 6.4, 7 read.)
* Hara, N. C., Delisle, J.-B., Unger, N., Dumusque, X. (2022). "Testing whether a signal is strictly periodic. Application to disentangling planets and stellar activity in radial velocities." A&A 658, A177. arXiv:2106.01365. doi:10.1051/0004-6361/202141197. (Sections 2, 3.1, 4 read.)

## The idea in three sentences

A planet changes only the RV and keeps a constant period, phase and amplitude; activity appears in RV and indicators and wanders in phase and amplitude. Hence high RV-indicator coherence at a frequency marks activity, a planet's periodogram peak grows steadily as data accumulate while an activity peak fluctuates, and windowed sine fits to a planet return constant amplitude and phase. The l1 periodogram and the FIP fit all signals jointly and give significances that account for aliases and model choice.

## Algorithm, step by step

1. Coherence (Welch): split RV y and indicator x into K segments with 50 % overlap; taper each (minimum 4-term Blackman-Harris; boxcar if the cadence is very uneven) and detrend; non-uniform FFT per segment; average S_xx, S_yy, S_xy over segments (with one segment C^2 is identically 1); C^2 = |S_xy|^2/(S_xx·S_yy); debias; false-alarm levels analytic or from 10,000 bootstraps; Fisher z = atanh; the phase spectrum gives the lag at each frequency. Half-width B = 1.21 R (boxcar) or 2.72 R (Blackman-Harris), R = segment Rayleigh resolution. Inspect within +-B of P_rot, harmonics and candidate periods.
2. Stacked BGLS: BGLS of the first n points, add one point at a time, normalise each by its minimum, plot n against period; track SNR_K = K/sigma_K of the best sinusoid with a fitted white-noise term; a stable signal grows about as sqrt(n).
3. Apodised sine periodogram (ASP): fit w(tau,t0)·(A·cos wt + B·sin wt), Gaussian or box window, on top of a base model; z = chi2(base) - chi2(base + windowed sine); compare tau/T_obs = 10, 1/3, 1/9, 1/27; amplitude and phase in disjoint box windows tested for constancy with a chi2 of M-1 degrees of freedom; frequency fixed from all data (an error gives a spurious linear phase drift).
4. l1 periodogram: minimise ||x||_1 subject to ||W(Ax - y)||_2 <= eps, A = complex exponentials on a frequency grid plus trends and, for active stars, the indicators; W^2 = inverse noise covariance (can be a GP); smooth; refit the selected frequencies for unbiased amplitudes.
5. FIP: posterior probability that no planet has a period in an interval of width 2·pi/T_obs, averaged over the number of planets (nested sampling); plotted against period.

## Data products needed

Simultaneous RV and indicator series; coherence needs N > 100 (biased below about 75); the FIP needs a full Bayesian model.

## Reported performance

* Coherence: GJ 581 "planets" d and g lie on rotation harmonics with significant H-alpha-RV coherence (one peak near the 0.1 % false-alarm level); GJ 3998 b and c coincide with significant H-alpha-RV and S-RV coherence; Alpha Cen B: near-zero coherence in the rotation band but coherent RV-indicator signals at 3.47-8.70 d.
* Stacked BGLS: HARPS-N Sun, 215 daily points: 27-d and 13.5-d signals strengthen and weaken alternately; Gl 581 b grows steadily to 40 sigma; SOAP 2.0 star + 2 m/s, 6-d planet: K = 1.87 +- 0.18 m/s recovered while the activity harmonic's SNR flattens and falls.
* ASP, HARPS-N Sun (3 yr, half-day bins, 1 m/s jitter): the 13.39-d harmonic has constant period and phase but an amplitude that varies on 121-d windows with activity; the 25-27-d signal varies in period, phase and amplitude; the RV 26-d signal leads log R'HK by 1.5 +- 0.5 d.
* FIP simulations (1000 systems): fewest false plus missed detections 418 with free noise parameters versus 510 with noise parameters fixed from a simulated indicator.
* l1: RV-challenge system of 492 points, after a linear fit of FWHM, BIS and log R'HK: the three planets above 1 m/s found, the smallest not clearly.

## Limitations and failure cases reported

* Coherence assumes stationary, simultaneous series; segments hide periods longer than a segment; broad-band processes (granulation) raise coherence everywhere, so analytic false-alarm levels are too optimistic; false-positive rate on RV cadences unknown (the authors always found significant coherence somewhere).
* Stacked BGLS: growth is not proof of a planet; long-lived active regions look coherent over short spans; periods near rotation harmonics are hard.
* ASP is valid only if other signals are modelled; activity can look periodic (solar 13.39-d phase).
* l1 amplitudes biased low; FIP sensitive to period and amplitude priors, and expensive.

## Planet-signal preservation

These are tests, applicable to raw RVs, residuals and the correction itself.

## Relevance to NEID solar L2 data (librarian's remark)

* All transfer: RVs plus Ca II H&K, H-alpha, Na D, Ca IRT, CCF FWHM/BIS from the same spectra.
* Preservation checks (my suggestions): the correction d(t) = RV - RV_corr should show no coherence with a self-injected sinusoid and no peak that grows steadily with n; corrected RVs should show no significant coherence with any indicator.
* With a few hundred epochs over 5 years, segments of 1-1.5 yr resolve 27 d and its harmonics but cannot test 200-400-d periods, where yearly sampling aliases also sit.
* Scale (my arithmetic): white residuals of 0.20 m/s and N = 300 give sigma_K = 0.2·sqrt(2/300) = 0.016 m/s, so K = 0.08 m/s is a 5-sigma signal.
* The 1.5-d lead of RV over log R'HK motivates `time_lagged_indicator_regression.md`.

## Newer cards (added 2026-12-23)

* Periodograms that separate shift from line shape, and periodic from quasi-periodic signals:
  `shift_shape_periodograms_binnenfeld2022.md`.
