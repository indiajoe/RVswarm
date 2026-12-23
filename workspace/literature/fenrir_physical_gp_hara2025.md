# FENRIR: a Gaussian-process kernel built from rotating spots and faculae (Hara & Delisle 2025)

Kind of approach: time-domain model of RV and indicators; physical alternative to the quasi-periodic kernel.

## Citations

* Hara, N. C., Delisle, J.-B. (2025). "A statistical model of stellar variability. I. FENRIR: a physics-based
  model of stellar activity, and its fast Gaussian process approximation." A&A 696, A141.
  doi:10.1051/0004-6361/202346391. arXiv:2304.08489. (Full text of arXiv v1 of 2023 read, HTML; journal version
  not compared.) Code: S+LEAF, https://gitlab.unige.ch/jean-baptiste.delisle/spleaf

## The idea in three sentences

Active regions appear at random times (Poisson process), rotate with the star and fade; each adds a known
response to RV, flux and indicators. The covariance of the summed signals follows from these responses, so the
kernel parameters are physical: inclination, latitudes, lifetime, ratio of brightness to convective effect. The
Gaussian process is an approximation: the solar RVs are measurably skewed.

## Algorithm, step by step

1. Geometry: latitude d, longitude p = w t + p0 (w = 2 pi/P_rot, p0 random), ib = 90 deg - inclination.
   `J = sin(ib) sin(d) + cos(ib) cos(d) cos(p)`; visible while `cos(p) >= -tan(ib) tan(d)`.
2. Responses while visible, else zero: RV `l(J) [J^2 + beta b(J) J cos(ib) cos(d) sin(p)]` (convective +
   brightness term; Eq. 19 drops cos(d), Eq. 13 has it); flux-like series `l(J) b(J) J`. For the Sun: limb law
   `l = 0.3 + 0.93 J - 0.23 J^2`; brightness of spots plus faculae `b = b0 + b1 J + b2 J^2`, `b1 = -407.7/s`,
   `b2 = 190.9/s`, `s = 250.9 - 407.7 + 190.9`, `b0 = 1/4 - b1 - b2`.
3. Fourier coefficients of each response x over p, `x_k = (1/2 pi) integral x exp(-i k p) dp`, k = 0-4.
4. Average over latitudes (Gaussians of width s_d at +-m_d): `S_k = <conj(y_k) z_k>` for each pair of series.
5. Kernel at lag T: `Cov(y(t), z(t+T)) = W(T) [S_0 + 2 sum_{k>0} (Re S_k cos(k w T) - Im S_k sin(k w T))]` (real
   form: my algebra). A twin region on the far side with weight alpha multiplies x_k by 1 + alpha (-1)^k (mine).
6. Window W: `exp(-|T|/rho)` for sudden birth and exponential decay, `(1 + |T|/rho) exp(-|T|/rho)` for symmetric
   growth and decay.
7. Changing birth rate (cycle): add `<y_0><z_0>` times exp(-|T|/rho_mag), scaled by a free factor.
8. Add supergranulation exp(-|T|/rho_gran), white noise and an offset per series; Gaussian likelihood, MCMC.
9. Cost: semiseparable rank r = m r_W (2 k_max + 1) for m series (r_W = 1 for the first window); O(r^2 n) per
   likelihood with S+LEAF instead of O(n^3). S_k is tabulated beforehand on a 51 x 51 x 51 grid of ib, m_d, s_d.

## Data products needed

RVs plus flux-like series; epochs may differ.

## Reported performance

* Daily HARPS-N RVs (2015-2018) with SORCE irradiance (2003-2020), r = 21: P_rot 26.979 +- 0.108 d; rho 257
  (+135/-87) d; ib 16.3 (+19.1/-10.0) deg; convective amplitude 10.50 (+3.99/-4.43); brightness term in RV
  -0.026 (+0.453/-0.440), i.e. none found; supergranulation 0.9767 (+0.0679/-0.0714), rho_gran 1.667 d; RV white
  noise 0.193 (units not printed, presumably m/s).
* RVs in 15-h bins, slow trend removed: third moment 0.91 m3/s3, 5 sigma from Gaussian if correlations are
  ignored (excess of large redshifts).
* No residual rms, no comparison with other kernels, no planet test.

## Limitations and failure cases reported

* Inclination and latitudes are barely constrained; results depend on the assumed responses.
* Left out: differential rotation (shortens the coherence), extended regions, latitude drift, clustering.
* The authors read the solar RV's lead over log R'HK (20 +- 6 deg) as a sign of dark spots, since in this model
  a bright region on the approaching half shifts the RV to the blue. MHD line profiles give faculae the opposite
  sign, hence the same lead (`faculae_mhd_rv_kroll2026.md`), and a limb blueshift that l J^2 cannot produce (my
  remark).

## Planet-signal preservation

Not tested. Subtracting a GP mean conditioned on the RVs removes slow planets (`quasi_periodic_gp.md`).

## Relevance to NEID solar L2 data (librarian's remark)

* Irradiance is not allowed. Flux-like stand-ins: Ca II H&K and, by their Appendix B.2, FWHM and minus the
  contrast.
* 500 epochs x 3 series: dense Cholesky is fast enough, S+LEAF not needed; gaps do no harm.
* Planet-safe use: fit the kernel, then predict the RV from the indicators alone (`multidimensional_gp.md`).
* Supergranulation (1.667 d) is nearly white at our sampling: about 1 m/s per epoch stays.
* rho = 257 d keeps 90 % correlation after one rotation (my arithmetic), far more than quasi-periodic fits;
  refit it on our data.
