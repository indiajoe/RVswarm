# Template-free pairwise GP alignment of spectra, chunk by chunk (GPRV; Rajpaul et al. 2020)

Kind of approach: RV extraction without template or mask; quasi line-by-line (sub-order chunks) with
data-driven identification of contaminated chunks.

## Citation

* Rajpaul, V. M., Aigrain, S., Buchhave, L. A. (2020). "A robust, template-free approach to precise radial
  velocity extraction." MNRAS 492, 3960. arXiv:1912.09563.

## The idea in three sentences

Model the flux in a small chunk of two spectra jointly as one Gaussian process in wavelength plus a
velocity shift between them, and find the shift that maximises the joint likelihood; no template or line
mask is ever built. Doing this for all pairs of spectra and averaging gives a differential RV per
spectrum and per chunk. Chunks whose RV series behave differently from the rest (activity-sensitive lines,
tellurics, bad wavelength solution) can then be identified from the data and left out.

## Algorithm, step by step

1. Split each echelle order into `n_split` sub-orders (chunks); HARPS-N: 69 orders x 16 = 1104 chunks was
   the working choice. A chunk must be wider than several GP length scales and than the largest shift
   searched.
2. Kernel for the flux as a function of wavelength: Matern-5/2 plus white noise,
   `k = h^2 (1 + tau/rho + tau^2/(3 rho^2)) exp(-tau/rho) + delta sigma^2(lambda)`, `tau = sqrt(5) |dlambda|`;
   rho about 0.25 A for FGK dwarfs with HARPS. Mean function: low-order polynomial continuum per spectrum
   (kept from the full-order fit when sub-dividing). Matern-3/2 fitted noise, 7/2 was too smooth.
3. Pairwise shift: for spectra i and j, stack wavelengths `[lambda_i, lambda_j * doppler(v)]` and fluxes,
   and maximise the GP log-likelihood
   `log L_ij = -0.5 log det K_ij - 0.5 r^T K_ij^-1 r - M log 2pi` over v (|v| below a bound). Covariance
   hyper-parameters are learned beforehand per chunk and shared by the pair. A cheaper variant
   cross-correlates the two GP posterior means.
4. Errors for each pairwise RV from the likelihood curvature (their section 3.2.3).
5. Aggregate: `RV_i^(l) = sum_j w_ij^(l) RV_ij^(l) + const` with inverse-variance weights -> one RV per
   spectrum per chunk; then a variance-weighted mean over chunks.
6. Decontamination: compute per-chunk statistics (RMS, mean uncertainty, correlation with the median RV
   across chunks). Either drop the half of the chunks with the largest RMS, or greedy stochastic search:
   start from a few low-uncertainty chunks, add a random chunk, keep it if the RMS of the combined RV
   decreases, repeat.

## Data products needed

Extracted spectra, variances, wavelength solutions; barycentric correction. N^2/2 pairs x chunks GP
likelihood evaluations: for 500 spectra and about 1000 chunks that is about 1.2e8 small GP fits - feasible
only with banded/sparse solvers (my arithmetic).

## Reported performance (HD 127334, HARPS-N, quiet G5 standard star)

* All chunks: GP RVs RMS 2.04 m/s versus DRS 2.10 m/s.
* Maximum-likelihood RVs 1.77 m/s; dropping the noisiest half of sub-orders 1.66 m/s; greedy selection
  below 1.30 m/s reliably, best 1.21 m/s using about a third of the chunks (mean uncertainty 57 cm/s).
  About 30 % lower RMS than the starting point.
* Chunk diagnostics localise chromospheric (near 395 nm) and telluric (> 600 nm) contamination and
  order-edge wavelength-solution problems without prior knowledge.

## Limitations and failure cases reported

* Proof of concept ("crude implementation"); computationally heavy; memory grows with n_split.
* Finer chunks have fewer photons, so weak contamination cannot be told from white noise; no gain beyond
  n_split = 16 for this star.
* The greedy search explores a negligible fraction of chunk subsets and is not unique.
* No joint activity model; the authors name explicit joint modelling of activity as the main extension.

## Planet-signal preservation

Pairwise alignment measures the common shift, so per-chunk RVs all carry the planet. **But the chunk
selection minimises the RMS of the final RVs**, which on a star with planets would favour chunk
combinations whose noise cancels the planet; the paper does not test injected planets on real data
for the selection step (synthetic tests in their section 4 concern contamination). Safer criteria
are ones that are planet-blind: chunk RV minus the all-chunk RV (a difference, in which a planet cancels).
This is my reading, not a statement of the authors.
