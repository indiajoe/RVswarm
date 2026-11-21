# AESTRA: spectrum auto-encoder plus a Doppler-trained RV network (Liang, Winn & Melchior 2024)

Kind of approach: self-supervised pixel-level deep learning; augmentation-trained RV estimator, auto-encoder
latent as activity state, zero-point removed by latent-neighbour averaging. Simulations only.

## Citations

* Liang, Y., Winn, J. N., Melchior, P. (2024). "AESTRA: Deep Learning for Precise Radial Velocity
  Estimation in the Presence of Stellar Activity." AJ 167, 23. doi:10.3847/1538-3881/ad0e01.
  arXiv:2311.18326 (v1, 30 Nov 2023). (Full text read, arXiv HTML.) Volume and DOI confirmed in the AAS
  figure database; article number 23 taken from the reference list of Liang et al. (2026) (journal page not
  accessible, so not verified there).
* Encoder design from Melchior, P., Liang, Y., Hahn, C., Goulding, A. (2023). "Autoencoding galaxy spectra.
  I. Architecture." AJ 166, 74. (Not read; cited by Liang et al. 2026.)
* Real-data follow-up on NEID solar spectra: `aestra_ii_neid_sun.md`.

## The idea in three sentences

An encoder compresses each template-subtracted spectrum into a three-number latent vector, a decoder
rebuilds the rest-frame spectrum from it, and a separate convolutional network estimates the velocity by
which that rebuilt spectrum must be shifted to match the observation. The velocity network is trained without
any true RVs: each spectrum is also presented with an artificial extra shift of up to 3 m/s, and the network
must report exactly that difference, so it learns to respond to translation. Because the network's
zero-point still varies with the activity state, the corrected RV is its output minus the average output of
spectra that lie close by in latent space.

## Algorithm, step by step

1. Input: normalised 1-D spectrum (simulations: 2000 pixels, 500.0-505.0 nm, 0.0025 nm spacing) minus a
   representative template, giving the residual r_obs.
2. Encoder: three convolutional layers, an attention layer (feature map times softmax weights, summed over
   wavelength), three-layer MLP -> latent s with S = 3 components.
3. Decoder: three-layer MLP from s to an "activity spectrum" on a slightly wider grid, plus a trainable
   rest-frame template -> rest-frame model spectrum.
4. RV estimator, input r_obs: two convolutional layers with PReLU, max-pooling to 64 channels x 20
   wavelength segments, softmax along wavelength, flatten (1280), dense 128-64-32 -> v_encode.
5. Forward model: the rest-frame model shifted by v_encode and cubic-spline interpolated onto the observed
   wavelengths.
6. Augmentation, drawn afresh for every batch: offset uniform in [-3, +3] m/s applied as a pure stretch of the
   wavelength scale. RV loss = (estimate on the shifted copy - estimate on the original - offset)^2 divided by
   the squared photon-limited (Cramer-Rao) RV error.
7. Total loss = weighted-MSE reconstruction + RV loss + penalty on the activity spectrum
   (k_reg x mean of y_act^2 / 0.1^2, k_reg ramped from 0 to 1 every 1000 iterations). A latent-consistency
   loss (same latent for shifted copies) was defined but not needed in the simulations.
8. Schedule: RV estimator alone first (other parts frozen) until its loss approaches 1, then everything
   jointly; several hours on one A100 GPU; no train/validation split.
9. Activity zero-point: for each spectrum, Gaussian-weighted mean of v_encode over its latent neighbours
   (nearest 5 %, at least 10; kernel width = mean distance to the 10 nearest); v_correct = v_encode - mean.
10. Planet search on v_correct: Lomb-Scargle, then an MCMC circular-orbit fit (P 10-200 d, K 0-10 m/s);
    error bars set to the RV scatter.

## Data products needed

Spectra on a common grid with uncertainties, a template, and the photon-limited RV error (loss scaling).
No time stamps are used.

## Reported performance (simulations, in-sample)

Spectra: 70 Gaussian lines (width 0.020 +- 0.002 nm, depth 0.01-0.70) distorted by SOAP 2.0 spot/plage
CCF changes; four active regions per epoch (spot or plage 50/50, radius 0.10 +- 0.05 R_star, random
longitude, latitude within +-30 deg); white noise for a 0.3 m/s photon-limited RV; activity RV scatter
3.3-3.5 m/s; planets injected as Doppler shifts K sin(2 pi t / P). RMS in m/s:

| case | apparent | indicators (BIS, FWHM, depth) | AESTRA | reference* |
|---|---|---|---|---|
| I, N = 1000, K = 0.10 m/s, P = 100 d | 3.38 | 0.98 | 0.46 | 0.39 |
| I, N = 100, K = 0.30 m/s | 3.27 | 0.96 | 0.73 | 0.38 |
| II, evolving spots, N = 200, K = 0.30 m/s | 3.51 | 0.98 | 0.44 | 0.41 |

*Noise-free intrinsic spectrum fitted to the noisy data; slightly above the Cramer-Rao bound.

Recovered planets: case I/1000 P = 100.0 +- 0.27 d, K = 0.12 +- 0.01 m/s; case I/100 P = 115.1 (+7.6/-7.8) d,
K = 0.36 (+0.08/-0.07) m/s (a 5-sigma detection); case II P = 101.9 +- 1.3 d, K = 0.29 +- 0.03 m/s, where
indicator regression gave 0.52 +- 0.09 m/s. Amplitudes are accurate for small K but low for K above ~1 m/s.

## Limitations and failure cases reported

* Synthetic data only: no tellurics, no LSF or instrumental change, no barycentric motion, no granulation;
  70 idealised lines in a 5 nm window.
* Spectra treated independently; no use of time.
* Small samples leave the latent space thinly populated and the zero-point poorly calibrated (N = 100).
* The de-trending treats planet RVs as noise, which biases large amplitudes low, and assumes orbital phase is
  uncorrelated with activity state - not true when the timescales coincide.
* Uncertainties approximate; optimiser and batch size not given.

## Planet-signal preservation

Two layers. (i) The latent vector is pushed towards Doppler invariance: shifted copies of a spectrum land much
closer together in latent space than random pairs, so the activity state should not encode the planet.
(ii) The zero-point averages over many spectra in similar activity states, which should span random orbital
phases, so the planet cancels in the average and survives in v_correct. Recovered/injected K: 1.2, 1.2 and
0.97 in the three cases (my ratios) - at the edge of a +-20 % band; the shortfall for large K shows leakage.

## Relevance to NEID solar L2 data (librarian's remark)

* A few hundred 20-minute epochs sit between the N = 100 and N = 200 cases; the degradation at N = 100 is the
  paper's own warning about our sample size.
* The neighbour averaging is a kernel regression of RV on Doppler-insensitive features; it can run without
  a network on DCPCA scores (`dcpca.md`) or CCF-shape features (cf. Lanza et al. in
  `bisector_asymmetry_indicators.md`).
* Main hazard in our long-period bands: solar epochs with similar activity state tend to be close in time
  (active regions live weeks to months), so for P = 100-400 d latent neighbours share orbital phase and the
  neighbour mean absorbs part of the planet. Test per period band.
* The simulation contains no granulation, supergranulation, tellurics or instrument, so 0.46 m/s says nothing
  about the floor on real solar data.
