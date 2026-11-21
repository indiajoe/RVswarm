# Shell decomposition — PCA in (normalised flux, flux gradient) space

Kind of approach: spectrum-level shape representation between CCF and full spectrum; PCA + Doppler-orthogonal
basis + time-domain decorrelation.

## Citation

* Cretignier, M., Dumusque, X., Pepe, F. (2022). "Stellar activity correction using PCA decomposition of
  shells." A&A 659, A68. arXiv:2202.05902.
* Uses spectra pre-cleaned by YARARA (Cretignier et al. 2021, A&A 653, A43; see `yarara.md`) and
  line-by-line RVs (Dumusque 2018; see `lbl_dumusque2018.md`).

## The idea in three sentences

For a small Doppler shift, the flux change at each pixel equals the shift times the local flux gradient, so
in the coordinates (flux gradient f', normalised flux f) a pure shift is one fixed, known pattern (the
"Doppler shell"). Binning the flux differences of all pixels of the spectrum on a coarse grid in (f', f)
gives a high-S/N 2-D "shell" that keeps information the CCF averages away (line depth, position in the
profile, some chromaticity). PCA of the shell time series, made orthogonal to the Doppler shell, yields
time coefficients of non-Doppler variability that are regressed out of the RVs.

## Algorithm, step by step

1. Continuum-normalised, merged 1-D spectra in the stellar rest frame; master spectrum f0 = stack of all
   spectra after removing a first RV estimate.
2. For every pixel compute `df(lambda, t) = (f - f0)/lambda * c`-scaled flux difference (so that
   `df = dv * df0/dlambda` for a pure shift) and its uncertainty.
3. Map each pixel to coordinates (df0/dlambda, f0); bin on a 9 x 9 grid; bin value = inverse-variance
   weighted mean of df. Keep bins with S/N > 1 (S/N = 1.48 MAD of points in the bin / median uncertainty);
   discard normalised flux > 0.95 and < 0.05. About 40 % (G8) to 60 % (K1) of pixels are used; only 7-9 %
   of the spectrum has a steep gradient and carries most Doppler information.
4. PCA of the shell time series -> components PS_j. Add the analytic Doppler shell DS (= f' pattern) and
   Gram-Schmidt so that all PS_j are orthogonal to DS. Fit each epoch's shell:
   `shell(t) = a_DS(t) DS + sum_j a_j(t) PS_j`.
5. Number of components by cross-validation: 300 random subsets with 20 % of epochs removed; keep
   components recovered in > 95 % of subsets (four significant components for HD 10700 and four for
   Alpha Cen B).
6. Do not use a_DS(t) as the RV (it is nearly identical to the CCF RV). Instead decorrelate the RVs
   (line-by-line, or the mean) linearly against the a_j(t): `RV_hat_i(t) = RV_i(t) - sum_j g_ij a_j(t)`.

## Data products needed

Merged, normalised, telluric-clean spectra with S/N high enough (see limitations), a master spectrum,
RVs. In our setting: `ds.spectrum()` flux + blaze for normalisation, barycentric wavelengths with the
residual observer motion handled (see DATA_DESCRIPTION "Reference frame").

## Reported performance

* Alpha Cen B (HD 128621), HARPS, 5 years: RV RMS 2.44 -> 1.73 m/s; the rotation-period peak and its 1-year
  aliases become insignificant; the first harmonic (19 d) is harder to remove.
* Tau Ceti (HD 10700), 10 years HARPS: planets of K = 3 and 2 m/s (P = 122.4, 37.9 d) injected at the
  spectrum level are captured by the Doppler component; worst-case absorption 13 %; instrumental
  1-year / half-year systematics are corrected.

## Limitations and failure cases reported

* Needs S/N_continuum > 250 per spectrum for the PCA components to be recovered (noise-injection test) -
  hence nightly stacking. (NEID solar combined spectra have S/N about 1150 at 660 nm, so this is satisfied.)
* Shell -> spectrum is not invertible (blends are degenerate), so the correction must be done in the time
  domain; collinearity between a_j(t) and a planet can occur, and the authors recommend simultaneous
  fitting with Keplerians (not implemented in the paper).
* Mean wavelength of shell bins spans only about 4200-5200 A: weak chromatic sensitivity.
* Requires a good master spectrum; a second-derivative dimension would lift blend degeneracy but costs S/N.

## Planet-signal preservation

Explicit: the PCA basis is orthogonalised against the analytic Doppler shell, so to first order a shift
projects only onto a_DS and not onto the a_j used as regressors. Tested by spectrum-level injection
(<= 13 % loss, larger than the <= few % one would want; attributed to time-domain collinearity with
1-year systematics).
