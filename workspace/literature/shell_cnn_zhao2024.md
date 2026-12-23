# CNN on Doppler-free "shape shells", multi-task output (RV, FWHM, BIS) (Zhao et al. 2024)

Kind of approach: spectrum-derived shape representation (shells) + convolutional network; planet
protection by a Doppler-free input and by multi-task training.

## Citation

* Zhao, Y., Dumusque, X., Cretignier, M., Collier Cameron, A., Latham, D. W., Lopez-Morales, M., Mayor, M.,
  Sozzetti, A., Cosentino, R., Gomez-Vargas, I., Pepe, F., Udry, S. (2024). "Improving Earth-like planet
  detection in radial velocity using deep learning." A&A 687, A281. arXiv:2405.13247.
* Representation from Cretignier, Dumusque & Pepe (2022); see `shell_pca.md`.

## The idea in three sentences

Use the shell representation of each spectrum (binned flux differences in the plane of normalised flux
versus flux gradient) but with the Doppler component removed, so that the input carries only shape
changes. Train a convolutional network to predict, from one shape shell, the CCF RV, FWHM and BIS of the
same epoch simultaneously, so that the network must learn features common to activity indicators rather
than fit whatever is in the RV. Subtract the predicted RV.

## Algorithm, step by step

1. Spectra pre-cleaned with YARARA, nightly/daily binned; master spectrum; shell = binned
   (spectrum - master) in (f0, df0/dv) space; remove the Doppler shell component -> "shape shell" (2-D image).
2. Known planets are removed from spectra and RVs beforehand for stars that have them.
3. Network: three convolutional blocks (for the Sun: 128, 32 and 48 filters), adaptive average pooling
   (3 x 3), then three separate fully connected heads (352 and 416 units, dropout 0.2), one per output
   (RV, FWHM, BIS). Architecture chosen automatically with Optuna by training to predict log R'HK.
4. Loss = MSE(RV) + MSE(FWHM) + MSE(BIS) with equal weights (deliberately not learned).
5. Cross-validation scheme (their Algorithm 1): predictions for each subset come from a model trained on
   the other subsets; 100 training epochs.
6. Cleaned RV = RV - predicted RV.
7. Detection thresholds from spectrum-level injections of planets at periods of 10-300 d.

## Data products needed

Spectra (for shells), a master spectrum, CCF RV/FWHM/BIS. A GPU helps but the network is small.

## Reported performance

* HARPS-N Sun, 2040 daily-binned spectra (July 2015 - January 2024), after YARARA: RV RMS 0.822 -> 0.663 m/s;
  the half-rotation-period signal, hard for shell PCA, is captured; some power at the rotation period
  remains; residual level comparable to published supergranulation estimates (0.68-0.86 m/s).
* Detection threshold on the Sun: K = 0.2 m/s (about 2.2 Earth masses at 1 au).
* Alpha Cen B and Tau Ceti (HARPS): threshold K = 0.5 m/s for periods of 10-300 d.

## Limitations and failure cases reported

* Under-fitting of RV for quiet stars, where instrumental signals dominate the shells.
* Residual spikes from instrumental events (detector warm-up, ThAr lamp change) create long-period power.
* Multi-task optimisation is delicate: minimising the total loss can leave one output under-fitted.
* Needs many spectra: the Sun (2040 epochs) works better than the stars (a few hundred); with about 500
  epochs our data set is in the "few hundred" regime.
* Inputs are YARARA-cleaned spectra; the gain attributable to the CNN alone is 0.82 -> 0.66 m/s.

## Planet-signal preservation

Three explicit protections: (i) Doppler-free input; (ii) the RV head shares its convolutional features
with FWHM and BIS heads, penalising features that only explain RV; (iii) cross-validated prediction.
Tested by spectrum-level injection (detection thresholds quoted above; per-planet amplitude transfer
not transcribed by me).

## Librarian's remark

The multi-task trick is independent of the network: any regression (ridge, PLS) can be constrained to use
only feature directions that also predict shift-invariant indicators (reduced-rank / partial least squares
on [FWHM, BIS, ...]) before being applied to RV. That is a small-data version of the same safeguard. My
suggestion, not a published result.

## Newer cards (added 2026-12-23)

* The same shells used to return the shift itself: `deep_learning_solar_spectra_gomezvargas2026.md` (0.35 m/s
  detected in 400 held-out days).
