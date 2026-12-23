# RVs from windowed Fourier transforms of the spectrum, with an SVD per frequency (Shahaf & Zackay 2023, 2025)

Kind of approach: spectrum-level RV extraction; activity enters as extra low-rank terms. Simulations and two
quiet EXPRES stars; no Sun, no active star.

## Citations

* Part I: Shahaf, S., Zackay, B. (2023). "A linearized approach to radial velocity extraction." MNRAS 525, 6223. doi:10.1093/mnras/stad2742.
  arXiv:2308.05626 (v2, 7 Sep 2023).
* Part II: Shahaf, S., Zackay, B. (2025). "A Linearized Approach to Radial-Velocity Extraction. II: Shot-Noise-
  Limited Precision via Spectral Factorization." MNRAS 547, stag334. doi:10.1093/mnras/stag334. arXiv:2512.23040 (v2,
  14 Feb 2026). Code: doi:10.5281/zenodo.18628991. (Both: full text read, arXiv HTML.)

## The idea in three sentences

The disc-integrated spectrum is a sum of a few "principal spectra" (the mean star, its response to temperature
or limb angle), each convolved with a narrow velocity kernel that varies in time; the RV is the shift of the
first kernel. In Fourier space the convolutions become products, and all wavelength segments share the same
kernels, so each frequency can be solved by itself. Part I takes the principal spectra from models; part II
finds them and the kernels from the time series by SVD.

## Algorithm, step by step

1. Resample on a constant velocity step; cut into segments (Hann window, 75 % overlap, which keeps the sum of
   squares up to a factor); Fourier transform each: S_t,L(z), epoch t, segment L, frequency z in s/km.

Part I (principal spectra f_k known)
2. S_L(z) = a exp(-2 pi i z v) K_inst(z) K_rot(z) f_0,L(z) + sum_(k>0) eta_k(z) f_k,L(z). For each trial v shift
   the data by -v, fit a, then solve eta(z) = (X^H W X)^-1 X^H W y at every z, with X = [f_k,L(z)] and W =
   inverse variance per segment. The summed squared residuals against v give the RV and its error. f_k = k-th
   derivative of a model spectrum in temperature, or of a solar atlas in cos(mu) (five terms).

Part II (unknown)
3. At each z: SVD of the matrix [epochs x segments] = U S V^H, singular values S00 > S11 > ... Column U[:,0] is
   the main kernel; its arbitrary phase cancels in R_i(z) = U[i,0]/U[0,0].
4. v_i(z) = -Im R_i / (2 pi z Re R_i), for small z v. Average over z with weights z^2 (S00/Sinf)^2, using only z
   with S00/Sinf > 10; Sinf = singular value of pure noise, read where S00 levels out (z = 0.25-0.3 s/km).
   Rough error: (Sinf/pi) sqrt(n)/(sqrt(n)+sqrt(m)) (sum_z z^2 S00^2)^-1/2 for n epochs, m segments.
5. Activity leaks in from the next kernel: v_obs = (1 - e) v0 + e v1, v1 = the same formula on U[:,1], z < 0.1
   s/km. Leak / photon error <= about (pi/2) n^-1/2 max(S11)/Sinf. Model v1(t) (five harmonics of the rotation,
   or a GP) and regress it out of v_obs.
6. Choose about as many independent segments as epochs. Echelle orders are solved one by one and combined by
   inverse variance (EXPRES: 600 m/s step, 2^5 samples per segment).

## Data products needed

Normalised spectra with variances. Part I also needs model spectra or a limb-angle atlas (external).

## Reported performance

* I, five simulated spots, 100 runs, S/N about 80 in the continuum: scatter 0.40 m/s (once printed as cm/s),
  CCF 1.6 m/s. As S/N rises the CCF stalls at 0.6 m/s, the method follows 1/SNR.
* I, SOAP-GPU (249 spectra in 50 d, spots and faculae, planet of 30 cm/s at 17 d): 34 cm/s around the planet,
  photon limit 35; small correlated residuals remain.
* II, same simulation without models: v1 swings by 5 km/s with the rotation and enters with a factor of 292 +-
  23 ppm; result "comparable" to part I, no RMS printed.
* II, HD 34411: 50 cm/s at 75 d injected into spectra came back as 47.3 +- 6.8 (period known, 163 exposures).
  RMS 100 cm/s for 1-min, 30 cm/s for about 8-min exposures (p-modes). No activity term used.
* II, tau Ceti: 174 spectra, RMS 100 cm/s, mostly p-modes.

## Limitations and failure cases reported

* Active stars and the Sun are left to future work. Higher components are not ordered alike in every order.
* Noise must be uniform within a segment; blaze, line-spread function, tellurics: possible problems.

## Planet-signal preservation

A planet is the phase of the main kernel and passes in full: 47.3/50 = 0.95 +- 0.14 (my arithmetic). v1 contains
it too, but entered with a factor of only 3e-4.

## Relevance to NEID solar L2 data (librarian's remark)

* Only part II fits our rules. It reaches photon-limited RVs, but a convective shift common to all lines stays
  in the main kernel: expect new regressors (v1, higher kernels), not a clean RV (my inference).
* First move the spectra to the heliocentric frame: 0.5 km/s at z = 0.25 is a phase of 0.8 rad (mine).
* Epochs days apart: regress v_obs on v1 itself instead of on a time model of v1.
