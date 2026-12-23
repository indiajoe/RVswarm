# FIESTA / phi-ESTA — Fourier phase spectrum analysis of the CCF

Kind of approach: CCF shape, fixed (Fourier) basis, shape indicators + regression.

## Citations

* Zhao, J., Tinney, C. G. (2020). "FIESTA - disentangling stellar variability from exoplanets in the Fourier
  domain." MNRAS 491, 4131-4146. doi:10.1093/mnras/stz3254.
  https://ui.adsabs.harvard.edu/abs/2020MNRAS.491.4131Z/abstract
* Zhao, J., Ford, E. B., Tinney, C. G. (2022). "FIESTA II. Disentangling stellar and instrumental variability
  from exoplanetary Doppler shifts in the Fourier domain." ApJ 935, 75. doi:10.3847/1538-4357/ac77ec.
  arXiv:2201.03780.

## The idea in three sentences

A translation of a profile multiplies every Fourier coefficient by a phase factor whose phase is exactly
proportional to the velocity frequency, so each Fourier mode of a Doppler-shifted CCF reports the *same*
velocity and unchanged amplitude. A shape change instead moves the phases of different modes by different
amounts and changes amplitudes. The differences between the per-mode velocity and the overall RV
(`Delta RV_k`), and the amplitudes `A_k`, are therefore shift-insensitive shape indicators at different
velocity scales, which can be regressed against the RVs.

## Algorithm, step by step (FIESTA II version)

1. Take the CCF of every observation on one common, equally spaced velocity grid `v_n`, n = 0..N-1,
   of total length L. Build a reference CCF (inverse-variance weighted mean over time).
2. Real FFT of each CCF (`numpy.fft.rfft`): `CCF^(xi_k)`, `xi_k = k/L`. Amplitude `A_k = |CCF^(xi_k)|`,
   phase `phi_k = arg CCF^(xi_k)`.
3. Per-mode velocity relative to the reference: `RV_FT,k = -(phi_k - phi_k,ref) / (2 pi xi_k)`.
4. Shape indicator: `Delta RV_k = RV_FT,k - RV_apparent`, where `RV_apparent` is one overall RV of the same
   CCF (they use a Gaussian fit within +-5 sigma of the centre; a noise-weighted mean of the `RV_FT,k` is the
   alternative). A pure shift gives `Delta RV_k = 0` for all k and leaves `A_k` unchanged.
5. Choose the number of modes k_max from five criteria (photon-limited regime, Gaussianity of the phase
   noise, single-epoch S/N of `A_k`/`phi_k`, time-series S/N, instrument resolution). For HARPS-N solar CCFs
   these give min(20, 20, 20, 11, 12) = 11; the analysis uses k = 1..9. Uncertainties on `A_k`, `phi_k` are
   propagated from photon noise (their Appendix B).
6. PCA of the `Delta RV_k` time series (k = 1..9): three components hold 75 % of the variance.
7. Optional time-scale split: smooth each PC score with a GP mean (Matern-5/2, length scale 100 d) to get a
   long-term part L-PC_i; the remainder S-PC_i carries rotational modulation.
8. Weighted multiple linear regression of RV on the features with an L1 (Lasso) penalty; lambda chosen by
   repeated (100x) random 5-fold cross-validation on residual weighted RMS.
9. Optional lags: allow each short-term feature S-PC_i to enter with integer-day lags (features linearly
   interpolated to the lagged time stamps); long-term features enter with zero lag.
10. Cleaned RV = RV minus the fitted linear combination.

FIESTA I used only two summary velocities: `RV_FT,L` and `RV_FT,H`, fitted slopes of the differential phase
spectrum over a lower and a higher band of velocity frequency, and the "jitter" proxies formed from their
differences with the Gaussian RV.

## Data products needed

* CCFs on a common velocity grid, RVs and RV uncertainties; time stamps only for the long/short split and
  the lagged regression (which need reasonably dense sampling to interpolate).
* In our setting: `ds.ccf()` + `ds.rv_pipeline`. The lagged model of step 9 interpolates daily series by
  days and is ill-suited to sampling with multi-day gaps (my assessment).

## Reported performance

* HARPS-N Sun, 3 years of daily-binned data (weighted RMS): 2.00 m/s raw -> 1.36 m/s with 3 PCs (Model 1),
  -> 1.14 m/s with the long/short split (Model 2), 1.89 -> 0.94 m/s with lags added (Model 3; the abstract
  quotes 1.89 -> 0.98 m/s). The same three models built from FWHM and BIS: 1.34, 1.18, 1.04 m/s. So the
  Fourier features beat BIS+FWHM by only about 0.1 m/s.
* Most of the removed variance (about 90 %) is the long-term (magnetic cycle + instrumental) part; they
  estimate rotational modulation accounts for only about 7 % of the variance (about 0.4 m/s RMS).
* On the 5-year data set of Collier Cameron et al. (2021): 1.09 m/s, versus 1.25 m/s for SCALPELS
  (described by the authors as a preliminary comparison).
* The RV variations lead the phi-ESTA metrics by about 3 days, like BIS and FWHM (Collier Cameron et al. 2019).
* FIESTA I (simulations, SOAP 2.0 spots, 2 m/s planet in ~2 m/s spot jitter, S/N > 200 per pixel): nearly
  triples the fraction of planets whose parameters are recovered within 10 %, relative to no activity model.
  Real-star examples: HD 224789, HD 103720 (HARPS).

## Limitations and failure cases reported

* No injection-recovery test in FIESTA II (I searched the text; there is none). The quoted RMS values are
  in-sample fits of nuisance RVs on a star known to have no planet signal.
* `Delta RV_k` subtracts a noisy `RV_apparent`, which dilutes the indicator; the authors propose iterating
  with a planet model instead, or a joint Bayesian / multivariate-GP analysis (not implemented).
* Higher modes are noise-dominated; instrumental resolution limits useful k to about 12 for HARPS-N.
* PCs mix physical causes: instrument changes, apparent solar rotation-rate changes (annual, half-annual)
  and the magnetic cycle all appear in the same components.
* Phase lags between RV and shape indicators mean an instantaneous linear regression is incomplete.

## Planet-signal preservation

The indicators are built to be insensitive to a bulk shift (step 4), so a planet does not enter the
regressors to first order. The regression itself can still absorb planet signal that is by chance
correlated with the features, and the low-pass (100 d) long-term features in particular could soak up
long-period planets; the papers do not quantify this. Lasso + cross-validation limits over-fitting only.

## Not verified

* The arXiv number of FIESTA I (I read the MNRAS abstract page, not the preprint).
* Exact definitions of the FIESTA I frequency bands.

## Newer cards (added 2026-12-23)

* A velocity per Fourier frequency from the spectrum instead of the CCF: `linearized_rv_extraction_shahaf.md`.
