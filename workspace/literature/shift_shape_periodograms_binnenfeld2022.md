# Shift and shape periodograms (Binnenfeld et al. 2022); Gaussian-process periodogram (Daspute et al. 2026)

Kind of approach: diagnostics, not corrections: does a period belong to a Doppler shift or a line-shape change
(first method), and is it strictly periodic or quasi-periodic (second)?

## Citations

* Binnenfeld, A., Shahaf, S., Anderson, R. I., Zucker, S. (2022). "New Periodograms Separating Orbital Radial
  Velocities and Spectral Shape Variation." A&A 659, A189. doi:10.1051/0004-6361/202141406.
  arXiv:2111.02383. (Full text read, arXiv HTML; figures not seen.)
* Daspute, M., Tal-Or, L., Perger, M., et al. (7 authors) (2026). "Interpretable Gaussian process periodogram
  for identifying and differentiating periodic and quasi-periodic signals in time series." Submitted to A&A.
  arXiv:2612.03475. (Full text read, arXiv HTML; figures not seen.)

## The idea in three sentences

Distance correlation compares two matrices of pairwise distances and is zero only for independent quantities; it
works between a phase, a velocity and a whole spectrum. Projecting the spectral-shape distances out of the RV
distances leaves a periodogram of pure shifts, the reverse one of pure shape changes. The GP periodogram fits a
decaying oscillator at each frequency and reads off its lifetime.

## Algorithm, step by step

Shift and shape periodograms; n epochs t_i, RVs v_i, spectra shifted to rest by v_i:
1. Distances: V_ij = |v_i - v_j|; S_ij = sqrt(1 - C_ij), C_ij = Pearson correlation of two aligned spectra; for
   a trial period P, F_ij = f (P - f) with f = (t_i - t_j) mod P.
2. U-centre each matrix x: x_ij - [sum_k (x_ik + x_kj) - sum_kl x_kl / (n - 1)] / (n - 2) for i != j; 0 on the
   diagonal.
3. Inner product <x,z> = sum over i != j of x_ij z_ij, divided by n (n - 3).
4. Remove the nuisance: Vs = V - (<V,S> / <S,S>) S and Sv = S - (<S,V> / <V,V>) V.
5. Shift: D_v(P) = <Vs,F> / sqrt(<Vs,Vs> <F,F>). Shape: D_s(P) = <Sv,F> / sqrt(<Sv,Sv> <F,F>). F is left alone
   (semi-partial form), better than the partial one in their tests.
6. False-alarm level: random uniform phase for every epoch, recompute D, repeat. Negative D has no simple
   meaning. Vs and Sv do not depend on P, so a period costs only n^2 operations (my remark).

GP periodogram, time span T: at each frequency (1/T to 0.5 per day, step 1/(10 T)) maximise dlnL of offset +
jitter + kernel over offset + jitter. Kernel, w = 2 pi/P: w Q exp(-w tau/(2Q)) [S0 cos(w tau) + 4 S1
cos(2 w tau)]. Amplitude sqrt(2 S w Q), lifetime Q P/pi (at least 10 d). dlnL = 15 is their 0.1% false-
alarm level (white noise, n > 30). Planet: lifetime > 10 T, first amplitude larger. Activity: shorter lifetime,
both amplitudes above the errors, usually the second larger. A duplicate at half the true frequency has first
amplitude near 0.

## Data products needed

Epochs, RVs, aligned spectra or CCFs (first); epochs, RVs, errors (second).

## Reported performance

* Simulated 5800 K star, 35 epochs in 100 d, spots with a 25-d period, planet of 50 m/s at 7 d: D_v peaks only
  at 7 d, D_s only at 25 d, both above the 1e-4 level; the RV periodogram shows both.
* Random shape changes and a planet of 10 m/s at 7 d: only D_v shows it.
* Cepheids: beta Dor (135 spectra), 9.84318-d pulsation only in D_s; S Mus (60 spectra), 505-d orbit in D_v,
  pulsation in D_s; a 40-d peak in D_v is blamed on sampling.
* GP against Lomb-Scargle, 100 epochs in 1000 d, white noise sqrt(2) m/s: random spots of 2 m/s rms found in 33
  against 5 % of cases, circular planets of 1 m/s rms in 70 against 90 %. For GJ 880 a detection fraction of
  0.95 needs 98, not 159 epochs.

## Limitations and failure cases reported

* Shift and shape at the same period: only D_s peaks, so a planet there is missed.
* Tested on planets of 10 and 50 m/s and km/s pulsations, never below 1 m/s; S/N not given.
* D_v and D_s peaks weaken when phase or amplitude drifts, as in activity (Daspute et al.; not compared).
* The GP planet/activity rule was derived at 8 m/s rms and one period (40 d) only.

## Planet-signal preservation

Nothing is subtracted. A missing D_v peak near the rotation period or a harmonic does not exclude a planet.

## Relevance to NEID solar L2 data (librarian's remark)

* Carries over: gaps are no problem. With corrected RVs as v_i, D_v and D_s show whether a leftover or
  self-injected period is shift or shape.
* Without a phase, the distance correlation of corrected RVs with S tests for any leftover shape dependence,
  nonlinear ones included (my suggestion).
* At solar amplitudes 1 - C_ij is mostly photon noise, tellurics and continuum: use CCFs or chosen lines and
  subtract the noise level before the root (my suggestion).
* Half-year and one-year width changes appear in D_s and can hide planets there.
