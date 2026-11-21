# YARARA and YARARA V2 — spectrum-level cleaning, then PCA on line-by-line RVs

Kind of approach: post-processing of spectral time series (flux-domain corrections) + line-by-line RVs +
PCA of the line-by-line RV matrix (time-domain correction) with Keplerians fitted jointly.

## Citations

* Cretignier, M., Dumusque, X., Hara, N. C., Pepe, F. (2021). "YARARA: Significant improvement in RV
  precision through post-processing of spectral time series." A&A 653, A43.
  doi:10.1051/0004-6361/202140986. arXiv:2106.07301.
* Cretignier, M., Dumusque, X., Aigrain, S., Pepe, F. (2023). "YARARA V2: Reaching sub-m/s precision over a
  decade using PCA on line-by-line radial velocities." A&A 678, A2. arXiv:2308.11812.

## The idea in three sentences

V1: many systematics (tellurics, ghosts, interference patterns, detector stitching, PSF changes, activity)
leave fixed-pattern flux residuals in the spectra that can be found by regressing each wavelength column
of the spectral time series on suitable proxies or on principal components, and removed in flux before
RVs are measured. V2: after that, the matrix of line-by-line RVs (lines x epochs) is mean-subtracted
across lines at each epoch - which removes any true Doppler shift - and its principal components in time
are, by construction, non-Doppler signals. Those components (computed on group-averaged lines to raise
S/N) are fitted to each line's RV together with sinusoids at known planet periods, and removed.

## Algorithm, step by step

V1 (flux domain), on nightly-stacked, continuum-normalised 1-D spectra in the stellar frame:

1. Master spectrum; cosmic-ray, interference-pattern, telluric (PCA of telluric line depths in the
   terrestrial frame), ghost, stitching and ThAr-contamination recipes, each a multi-linear regression per
   wavelength column on recipe-specific basis vectors.
2. "PSF variation and activity" recipe: for every wavelength column, regress the flux difference to the
   master on CCF contrast, CCF FWHM and the Ca II S-index; subtract the fit.
3. LBL RVs (Dumusque 2018) on the cleaned spectra with an optimised line mask.
4. LBL morphological correction: for each line measure left-wing + right-wing flux (L+R), L-R, and core
   depth (parabola within +-2 km/s). Because a shift changes L and R, build a per-line calibration curve
   by shifting the line from -100 to +100 m/s (0.5 m/s steps), and use the deviation of L+R and L-R from the
   value expected at the line's measured RV. Regress each line's RV on the three proxies.

V2 (time domain):

5. Model: `RV_i(t) = RV_planets(t) + sum_j a_ij V_j(t)`. Split `a_ij = <a_j> + b_ij`. Centre across lines at
   each epoch: `RVhat_i(t) = RV_i(t) - <RV>(t)`; PCA (scikit-learn) of RVhat gives PC_j(t) that span the
   non-Doppler V_j(t). Weighting the PCA by LBL errors made no difference.
6. Do not run PCA on individual lines (errors 5-15 m/s per line; outliers dominate). Average lines in
   groups chosen for the effect sought - by wavelength ("colours"), by detector position ("slices"), by
   line depth, etc. - and run PCA on each grouped matrix. Add the shell coefficients (see `shell_pca.md`).
7. Select significant components by a modified leave-p-out cross-validation (their Appendix A).
8. De-projection: fit every individual line's un-centred RV_i(t) with the retained PC_j(t)
   (`RV_i = RV_P + sum_j alpha_ij PC_j`), which also removes the *mean* effect <a_j> V_j, then average lines.
9. Include Keplerians: fit per line `sum_k [A_ik sin(2 pi t/P_k) + B_ik cos(2 pi t/P_k)] + sum_j alpha_ij
   PC_j(t)` for the known/candidate periods P_k; subtract only the PC part.

## Data products needed

Spectral time series with good S/N per night (they stack within a night), CCF moments and S-index for V1,
a line list, detector coordinates of each line for the "slice" grouping. In our setting all are obtainable
from `ds.spectrum()` and the DRP scalars; the telluric recipes are less relevant because NEID flux is
already telluric-divided.

## Reported performance

* V1, HD 10700 (HARPS, 13 years): RV RMS below 1 m/s, 20 % better than the DRS and 10 % better than SERVAL;
  injected planets (K = 3 and 2 m/s) recovered within the 7 % uncertainty.
* V2, 20 intensively observed HARPS stars: RMS about 90 cm/s over the instrument's lifetime for several
  targets; first PCs are common instrumental systematics across stars; a K = 60 +- 6 cm/s candidate around
  HD 20794.

## Limitations and failure cases reported

* **Absorption of planets by the time-domain basis.** On HD 10700 with 13 basis vectors (4 shells, 2 slices,
  3 colours, 5 lbl) and 380 epochs, an injected P = 122 d, K = 3 m/s planet (one third of a year) fell to
  2.75 m/s after the 4 shell vectors and to 1.50 m/s after all 13, and a spurious 1-year signal of about
  1 m/s appeared; a 37-day planet was unaffected. Cure: include the sinusoids in the fit (step 9), which
  requires the periods to be known or found iteratively.
* PCs mix physical effects, their order changes from star to star, and the direction of largest variance
  across lines is not necessarily the one with the largest mean (RV) effect.
* PCA is sensitive to outliers and low S/N; individual-line RVs are too noisy.
* A non-Doppler effect with non-zero mean across lines is indistinguishable, in the centred matrix, from
  nothing: only its line-to-line variance is visible, and step 8 recovers the mean part only "at least in
  part".
* Stellar activity was not the target of V2's demonstrations (quiet stars); V1's activity recipe relies
  on the S-index and CCF moments.

## Planet-signal preservation

Centre-across-lines makes the PCs planet-free by construction (if the weighted mean is unbiased). The
de-projection step is an ordinary regression in time and absorbs whatever part of the planet is
collinear with the PCs - demonstrably up to 50 % for a period commensurate with one year. Simultaneous
sinusoid fitting restores it. For a blind setting (unknown planets), the lesson is to keep the number of
regressors small relative to the number of epochs and to avoid regressors with strong power at long
periods unless they are well determined.
