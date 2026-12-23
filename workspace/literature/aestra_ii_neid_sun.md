# AESTRA II: generative model of NEID solar spectra; latent activity RV fitted jointly with candidate planets (Liang et al. 2026)

Kind of approach: learned pixel-level model (telluric x continuum x star) of ~29,000 NEID solar exposures;
latent -> MLP activity RV, fitted with sinusoids at candidate periods; 500 injection tests.

## Citations

* Liang, Y., Winn, J. N., Melchior, P., Lu, S., Tran, Q. H. (2026). "AESTRA II: Generative Spectral
  Modeling of the Sun as a Star for Precise Radial Velocities." arXiv:2606.13574 (v1, 11 Jun 2026;
  submitted to AJ; no journal reference found). (Full text read, arXiv HTML.)
* Method paper (architecture, augmentation, simulations): `aestra.md`.

## The idea in three sentences

Each 55-s NEID solar exposure over 42 orders (430.8-623.2 nm) is decomposed by a learned model into a
telluric absorption spectrum fixed in the Earth frame, a smooth multiplicative continuum, and a stellar
spectrum = static template + flexible line-shape distortions, without external templates. After tellurics and continuum are divided out and the spectrum is shifted to zero apparent RV,
an attentive encoder maps it to a 20-dimensional latent vector, and a small MLP maps that vector to an
activity RV. The MLP is fitted to the measured RVs together with sinusoids at 20-30 candidate periods, so
activity and planets compete within one regression.

## Algorithm, step by step

1. Data: NEID solar L1 spectra (DRP v1.4.2) plus L2 products, Dec 2020 - Jun 2024; 233,211 exposures. Cuts:
   fire shutdown (13 Jun - 30 Nov 2022), hardware windows, eclipses, airmass > 2.5, near irradiance drops,
   days with < 10 spectra or mean irradiance < 500 W/m^2, intra-day RV RMS > 1.5 m/s, daily mean RV offset
   > 5 m/s -> 72,449; a random ~30,000 subset (521 clear days over 1294 d; 29,352 in the merged training
   set) is modelled exposure by exposure.
2. Pre-processing: orders 142-99 minus 103-104 (Na D / water region); free-spectral-range mask; divide by the
   L2 blaze, median-normalise, zero negative and single-pixel outliers; barycentric correction; per-order
   cubic-spline wavelength correction aligning pre- and post-fire solutions; resample to a stellar-rest-frame
   grid of 170,923 bins; inflate the pipeline variance by a 6-pixel sliding residual variance.
3. Forward model: y = (1 - t)(1 + c)(y_mean + dy_star) + b. t: one telluric eigenspectrum in the Earth frame
   with per-exposure depth and a learned broadening kernel, applied only within +-0.02 nm of bins that
   correlate (r > 0.9) with the strongest telluric line; c: smooth continuum; dy_star: localised line-shape
   distortions in the stellar frame; b: scalar offset. Airmass enters only as a cut.
4. Losses: inverse-variance weighted reconstruction; regularisers on telluric depth (squared, capped at
   0.05; weight 0.02), batch-mean continuum (weight 1) and the high-pass stellar component at
   near-continuum pixels (weight 10).
5. Apparent RV per exposure: chi-squared fit of the shifted mean template.
6. Encoder input: cleaned spectrum shifted by minus its apparent RV; attentive encoder -> latent z with
   S = 20 (little sensitivity between 5 and 20); decoder reduced to one wide linear layer. AESTRA I's
   augmentation-trained RV network is dropped (computational scalability).
7. Candidate periods: regress apparent RVs on CCF depth, FWHM and BIS plus an offset; periodograms on
   several subsets; merge periods within 10 % -> 20-30 candidates.
8. Decomposition: v_meas = MLP(z) [hidden layers 128, 8] + sum_k K_k sin(2 pi t / P_k + phi_k) + v_trend;
   P_k and phi_k fixed, K_k fitted with the MLP; separate runs for P < 10, 10-100, 100-250 and > 250 d;
   v_trend (linear in CCF indicators) used in the short- and intermediate-period runs, zero in the long ones
   (so as not to absorb long-period signals). Only this stage is refitted per injection.
9. Detection score Q = K_rec - 3.5 x (residual periodogram power), K_rec < 0.2 m/s rejected; threshold
   Q > 0.185, raised until no false positives remain.

## Data products needed

Per-exposure flux, variance, blaze, wavelength; CCF depth/FWHM/BIS; times; telemetry for cuts.

## Reported performance

* 500 injections: circular, P log-uniform 2.5-400 d, K uniform 0.1-0.7 m/s, random phase, added to the RVs
  only (a pure shift leaves the zero-RV spectra unchanged, the authors argue).
  Success = top-ranked candidate within 20 % in period and |K_rec - K_inj| < K_inj.
* At zero false positives: AESTRA 238/500; daily-binned, indicator-detrended GLS 9/500 (FAP < 1e-19). At
  FAP = 0.1 % the GLS recovers 159 but with 322 spurious detections.
* 13 AESTRA recoveries with K < 0.3 m/s (the text places them at 0.2-0.3 m/s); none below 0.5 m/s for the GLS.
* Relative amplitude error of successful recoveries: 13.6 %, 27.1 %, 43.1 % (50th/84th/95th percentiles);
  phases within 0.25 cycle. The injected period is in the top-20 candidate list ~95 %, ~80 % and ~60 % of
  the time at K ~ 0.4, 0.3 and 0.2 m/s.
* Latent PC1 (~20 % of latent variance) correlates with Ca II H&K at r = 0.889 although the H&K region was
  excluded; the telluric depth tracks the pipeline water vapour at r > 0.999.
* I found no RMS of activity-corrected RVs in the paper. Median intra-day RMS of the CCF RVs: 0.8 m/s.

## Limitations and failure cases reported

* Single circular planets only; eccentric and multi-planet systems untested.
* A period missing from the conventional candidate list cannot be recovered.
* Degeneracy with activity at rotation harmonics, active-region lifetimes and the magnetic cycle.
* Telluric-heavy orders excluded: one eigenspectrum is insufficient.
* Regularisation tuned to NEID solar data; fainter, more active or sparsely sampled stars untested.
* Competition between candidates can bias amplitudes low (stated, not quantified).

## Planet-signal preservation

Spectra are shifted to zero apparent RV before encoding, so the latent vector carries little Doppler
information; planets are fitted simultaneously; long-period runs omit the indicator regression. I saw no held-out split for the activity MLP and no null test separate from the injections that
set the threshold (librarian's observation).

## Relevance to NEID solar L2 data (librarian's remark)

* Same instrument, star and years, and an injection grid close to ours (2.5-400 d): the most direct
  precedent. But our K = 0.08-0.25 m/s is where it is weakest: about one third of the 500 injections had
  K < 0.3 m/s and 13 of those (~8 %) were recovered (my arithmetic).
* Its 27 % amplitude error (84th percentile) mixes noise with absorption by the fit. Our gate compares outputs
  with and without the planet on the same data, so only the change caused by the planet counts there; but an
  activity model refitted in each run (here an MLP with candidate sinusoids) can still absorb part of a planet.
* It trains on 29,352 exposures; we have a few hundred 20-minute averages (~100 times fewer), and AESTRA I
  already degraded at N = 100.
* Blind use needs candidate periods from the data and a cap on sinusoids per few hundred epochs.
  Transferable without a network: zero-apparent-RV shift before feature extraction; per-period-block fits;
  no indicator detrending in long-period blocks.

## Newer cards (added 2026-12-23)

* Its data are aligned before and after the 2022 shutdown, not at the step of August 2021
  (`instrument_drifts_2023_2026.md`).
