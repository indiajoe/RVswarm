# Regression of activity RV on residual-CCF shape (linear / dense / convolutional networks)

Kind of approach: CCF shape, supervised learning without time information.

## Citation

* de Beurs, Z. L., Vanderburg, A., Shallue, C. J., Dumusque, X., Collier Cameron, A., Mortier, A., et al.
  (2022). "Identifying Exoplanets with Deep Learning. IV. Removing Stellar Activity Signals from Radial
  Velocity Measurements Using Neural Networks." AJ 164, 49. doi:10.3847/1538-3881/ac738e. arXiv:2011.00003.

## The idea in three sentences

A planet translates the CCF; activity changes its shape. If every CCF is first re-centred on its own
measured RV, the residual with respect to a reference CCF contains (to first order) only shape
information, and a regression model can be trained to predict the activity RV from that residual alone.
No time stamps are used, so the model cannot learn a periodicity.

## Algorithm, step by step

1. Daily S/N-weighted mean CCF and RV (HARPS-N solar telescope; cloud and differential-extinction cuts as in
   Collier Cameron et al. 2019, 2021).
2. Remove the Solar-System planets: put RVs and CCFs in the heliocentric frame (JPL Horizons). (On another
   star this step does not exist; the target RV would be the measured RV.)
3. Shift each CCF (re-interpolate on the common velocity grid) so that the Gaussian-fit RV is zero.
4. Subtract a reference CCF to form Delta-CCF. They chose one quiet-Sun day; they state that any other
   template gives the same results.
5. Standardise each velocity bin over the training set (subtract median, divide by standard deviation).
6. Models, input = Delta-CCF vector, output = activity RV (scalar):
   * linear: ridge regression (scikit-learn), regularisation strength alpha found by random search over
     0-800 (best alpha about 3.6 for the Sun);
   * fully connected network;
   * 1-D CNN (best: 1 conv layer, kernel 9-11 bins, 8-64 filters, 1-4 dense layers; weight decay;
     75-100 epochs), ensembles averaged over several trainings.
7. Train / validation / test splits plus cross-validation; corrected RV = RV - prediction.
8. The fitted linear weights are smooth and concentrated within about 5 km/s of line centre.

## Data products needed

CCFs on a common grid, RVs, a way of removing known reflex motion from the training targets. In our setting:
`ds.ccf()` + `ds.rv_pipeline` (already heliocentric for the Sun).

## Reported performance

* SOAP 2.0 simulations (spots/faculae only, noise-free physics): 82 cm/s -> 3-6 cm/s (linear 3.7, FC 3.1,
  CNN 6.2 cm/s on the test set).
* HARPS-N Sun, about 600 daily observations over 3 years: full-data scatter 1.85 m/s -> 1.11 m/s
  (standard deviation), essentially identical for linear (1.108), FC (1.113) and CNN (1.121); the abstract
  quotes 1.753 -> 1.039 m/s with a percentile metric. Test set alone: 1.74 -> 0.97-0.98 m/s.
* **The linear model does as well as the networks** on real solar data.
* Injection: one planet, K = 0.4 m/s at P = 365 d, recovered as K = 0.53 +- 0.07 m/s
  (P = 363 +9/-8 d); the authors remark that the MCMC uncertainties look underestimated.

## Limitations and failure cases reported

* The residual of about 1 m/s is far above the photon limit; the authors argue that it is *not* residual
  rotationally modulated activity (no periodogram peaks) but signals with no CCF-shape signature
  (granulation / supergranulation, instrumental).
* Supervised training needs target RVs that are pure activity. For another star the planets are unknown, so
  the model would have to be trained jointly with a planet model or transferred from the Sun (listed as
  future work).
* Cretignier, Dumusque & Pepe (2022) point out that it is unclear whether such a network absorbs planetary
  signal, and recommend fitting Keplerians simultaneously.
* Only one period/amplitude tested for injection; recovered K is 30 % high (0.53 vs 0.40), i.e. outside a
  +-20 % band, although within 2 sigma of their error bar.

## Planet-signal preservation

Rests entirely on step 3: the CCF is re-centred on the *measured* RV, so a planet's shift is removed from
the input before the model sees it. Leakage paths: (i) the Gaussian-fit centre is itself biased by shape
changes, so the re-centring is imperfect and correlates with activity (harmless for the planet);
(ii) interpolation error in the shift; (iii) the regression target contains the planet when trained on the
star itself, so a flexible model with many inputs (hundreds of CCF bins vs. hundreds of epochs) can fit
planet signal through chance correlation with noise in the inputs. Strong ridge regularisation and
cross-validation (predict each epoch with a model that did not train on it) are the defences.

## Librarian's remark

With about 500 epochs, a ridge model on about 50-100 CCF bins is the natural scale; the paper's own result
that linear = CNN on about 600 solar epochs says depth buys nothing at this sample size.

## Newer cards (added 2026-12-23)

* Planets and activity weights fitted together: `calm_ccf_linear_model_debeurs2024.md`. In simulations a
  network that sees the neighbouring epochs beats a single-epoch one (12.9 against 38.8 % of the RMS left):
  `gram_schmidt_ccf_nn_blancopozo2026.md`.
* Networks that return the Doppler shift itself: `deep_learning_solar_spectra_gomezvargas2026.md`.
