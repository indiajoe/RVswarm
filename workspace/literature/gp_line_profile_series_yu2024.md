# GP on the whole CCF time series: CCF-GP (Yu et al. 2024) and fast exact 2-D GPs (Fortune et al. 2026)

Kind of approach: joint model of line profiles in time and velocity; activity = a latent GP and its derivative
times fixed velocity templates; planets are profile shifts, fitted jointly.

## Citations

* Yu, H., Aigrain, S., Klein, B., Cretignier, M., Lienhard, F., Roberts, S. J. (2024). "A Gaussian process model
  for stellar activity in 2-D line profile time-series." MNRAS 535, 634. doi:10.1093/mnras/stae2421.
  arXiv:2410.12698. (Full text read, arXiv HTML; figures not seen.)
* Fortune, M., Gibson, N. P., Pope, B. (2026). "New optimisations for exact, scalable 2D Gaussian process
  inference, with applications to astronomical time-series." Submitted to PASA. arXiv:2611.09198. (Kernels,
  costs, applications and benchmarks read.)

## The idea in three sentences

An active region adds a small displaced copy of the local line profile, so the change of the CCF is a sum of
velocity derivatives of that profile times functions of time. All these functions are approximated by one latent
GP and its derivative, as in `multidimensional_gp.md`, but for every velocity bin instead of RV, BIS and FWHM. A
planet shifts the profile without the shape changes that accompany activity.

## Algorithm, step by step

1. Data: dC(v,t) = C(v,t) - c_ref(v), c_ref = time average of the CCFs, or of quiet epochs.
2. Physics: a region of flux effect F(t) at velocity V(t) ~ F'(t) adds F C_loc(v - V) (brightness) and
   F [C_loc(v - V - dVc) - C_loc(v - V)] (suppressed blueshift, redshift dVc). Taylor expansion:
   dC = sum_k u_k(t) p_k(v), p_k = k-th velocity derivative of the quiet local profile C_loc.
3. Approximation: u_k = a_k G + b_k G', orders 0 to r = 3 (yet they count 2r coefficients), G a GP with kernel
   k(t,t'). Covariance (written out by me), with A = sum a_k p_k(v), B = sum b_k p_k(v), A2 and B2 the same at
   v': A A2 k + A B2 dk/dt' + B A2 dk/dt + B B2 d2k/dt dt' + a constant on the diagonal.
4. Kernel: Matern-3/2 exponential periodic (S+LEAF 2), a fast stand-in for the quasi-periodic one.
5. C_loc = c_ref deconvolved by the rotation profile, or c_ref itself for slow rotators.
6. Planet: for each trial orbit, shift every observed CCF back by the planet RV (cubic interpolation), then
   evaluate the GP likelihood. Orbit and activity are sampled together (PolyChord).

Fast algebra (Fortune et al.; JAX package luas): exact likelihood for noise S(v,v') times a variance per epoch
plus N_a independent components alpha_i(v) alpha_i(v') K_i(t,t') (my reading: not the G-G' cross terms of step
3). Whitening and a QR rotation leave signal in only N_a series. Cost N_a^3 N_t J^2 + N_a N_v N_t (J = rank of
the time kernel), plus N_v^3 + N_v^2 N_t for general S; 1.5 ms on a laptop for 1024 x 128 points, 16 components.
Every bin must exist at every epoch; uneven epochs are ok.

## Data products needed

CCFs on one velocity grid, epochs, v sin i.

## Reported performance

* SOAP 2.0 star, 150 daily epochs, planet and rotation both at 25 d: K = 1.86 +- 0.05 m/s; a multi-GP on RV,
  BIS and FWHM gives 2.57 (+0.26/-0.24). The injected K is given as 1.0 and as 1.5 m/s.
* HARPS-N Sun, 2015-2017, 130 epochs of 15 min, one per 3.8 d: RV (Gaussian fit to CCF minus GP) 1.64 ->
  0.44 m/s RMS, in-sample.
* Planets injected into these CCFs, P = 33 d: K = 1.0 m/s recovered; 0.3 m/s returned as 0.42 +- 0.04. With 290
  epochs, K = 0.5 m/s at 101.2 d recovered (no number given).
* HD 13808 (246 HARPS spectra): both K agree with published values.

## Limitations and failure cases reported

* False positive: on the simulated star without a planet the one-planet model wins by 45.44 in log Z
  (multi-GP: 2.31).
* K = 0.3 m/s is overestimated (the abstract says accurate); blamed on the approximated u_k and missing physics
  (bisectors, supergranulation).
* a_k, b_k constant in time; sampling must suit the rotation period.

## Planet-signal preservation

p_1 is the Doppler direction itself, so only its link with orders 0, 2, 3 tells activity from a planet (my
reading). The authors warn that a GP without a planet term absorbs or alters planets.

## Relevance to NEID solar L2 data (librarian's remark)

* Our cadence, 500 epochs in five years, one per 3.7 d (my arithmetic), is that of the solar test.
* Our output must keep unknown planets, so do not subtract the full GP mean: infer G from orders 0, 2, 3 only,
  predict the order-1 term, subtract that (my suggestion).
* Shortcut (my derivation): with separable noise a CCF enters only through its S-weighted fit coefficients on
  p_0 to p_3; 500 epochs need one dense 2000 x 2000 matrix.
* Neighbouring CCF bins (0.25 km/s) share noise: use S.
* Half-year and one-year width changes mimic order 2; remove them first.
