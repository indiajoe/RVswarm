# CNN on re-centred CCFs plus activity indicators, irradiance and magnetic flux: HARPS-N Sun, six years (McWilliam et al. 2026)

Kind of approach: supervised regression (1-D CNN) of activity RV on Doppler-free CCF shape plus scalar
indicators, without time stamps; extension of `ccf_neural_regression.md`.

## Citations

* McWilliam, N., de Beurs, Z. L., Vanderburg, A., Viana, J., Mortier, A., Buchhave, L. A., Collier Cameron, A.,
  Cosentino, R., Dumusque, X., Ghedina, A., Lakeland, B., Lodi, M., Lopez-Morales, M., Sasselov, D.,
  Sozzetti, A. (2026). "Identifying Exoplanets with Deep Learning. VI. Enhancing Neural Network Mitigation of
  Stellar Activity RV Signals with Additional Metrics." AJ 171 (issue 4 inferred from a file path; article
  number not verified). doi:10.3847/1538-3881/ae45fd. arXiv:2602.17760 (v1, 19 Feb 2026). (Full text read,
  arXiv HTML.)
* Predecessor: de Beurs et al. (2022), `ccf_neural_regression.md`.
* Related, no card: Perger, M., Anglada-Escude, G., Baroch, D., et al. (2023). "A Machine Learning approach
  for correcting radial velocities using physical observables." A&A 672, A118. doi:10.1051/0004-6361/202245092.
  arXiv:2301.12872. (Abstract read.) A network trained on starsim simulations, with line-profile parameters
  and multi-band photometry as inputs; on real eps Eri and AU Mic data the gain was smaller than in
  simulations, which the authors attribute to incomplete physics.

## The idea in three sentences

As in de Beurs et al. (2022), each daily CCF is shifted to a common centre so that only its shape remains,
and a small CNN learns to predict the activity part of the RV from it. Here six years of HARPS-N solar data are
used and scalar inputs are added after the convolutional layer: CCF moments, chromatic CCFs, S-index, H-alpha
and Na D equivalent widths, and the external SDO/HMI unsigned magnetic flux and total solar irradiance (TSI).
The spectral extras help little; magnetic flux and TSI help most, and the residual is attributed to
supergranulation and instrumental drift.

## Algorithm, step by step

1. HARPS-N solar telescope, 5-min exposures, DRS 2.3.5, daily averages; cuts on a quality factor > 0.99
   (S/N/airmass mixture model), exposure-meter ratio (3 sigma) and RV (5 sigma), removing 35 % of spectra
   but ~20 % of days; 978 days with all features, 29 Jul 2015 - 8 Sep 2021.
2. White-light CCF: 49 points per order, S/N-weighted sum over 69 orders; heliocentric frame (JPL
   Horizons, cubic interpolation); Gaussian fit and shift to the mean centre; continuum-normalised; every
   velocity bin standardised (median, standard deviation). Target: the DRS RV.
3. Chromatic CCFs: three 49-point CCFs from 23 orders each (387.4-459.0, 453.9-554.0, 547.9-690.9 nm).
4. Scalars: CCF FWHM, contrast, bisector (the abstract says bisector inverse slope); S-index; H-alpha and
   Na D1/D2 equivalent widths; unsigned flux from one HMI magnetogram per day (pixels above 8 G); TSI (SORCE
   and TSIS-1 merged) and its time derivative (spline with ~3.4-d knot spacing, central differences). Each
   scalar normalised and joined to the network after the pooling layer.
5. Network: one convolutional layer (kernel 9, 8 filters), max pooling (3, stride 2), four dense layers of
   500 units, ReLU; MSE loss; SGD with momentum 0.9, batch 1024, learning rate 0.003, weight decay 0.003,
   90 epochs; ~300 random-search trials per feature set; 100 random initialisations, median reported.
6. Split: 80 % (10-fold cross-validation) / 10 % validation / 10 % test; whether days were assigned at random
   or in blocks I did not find stated.
7. Corrected RV = RV - prediction.

## Data products needed

Per-order CCFs (white-light and chromatic), CCF moments, S-index, H-alpha and Na D equivalent widths. The best
rows also need SDO/HMI magnetograms and TSI, which are external data.

## Reported performance (sigma_percentile, a percentile-based scatter, m/s; test set unless stated)

* Raw 1.471; CCF only 0.955; nominated best model (CCF + magnetic flux + TSI derivative) 0.933.
* Spectrum-only additions: + H-alpha and Na D widths 0.952; + red and yellow CCFs 0.947; + contrast,
  bisector and FWHM 0.933.
* With external inputs: + flux + S-index 0.921; + flux + TSI 0.856; + flux + FWHM 0.851.
* Full data set: raw 1.545, CCF only 1.026, best 0.916. RMSE on the full set: CCF only 1.097, three chromatic
  CCFs 1.054, flux + TSI 0.965.
* Injections (circular, P = 400 d, into CCFs and RVs but not into TSI or flux): K = 0.10 and 0.20 m/s not
  detected (FAP 0.1 %); K = 0.30 m/s recovered as 0.29 +- 0.04 m/s at P = 421 d (weak); K = 0.40 m/s as
  0.39 +- 0.04 m/s.
* Residual periodogram: most rotational power removed; some remains near half the rotation period.

## Limitations and failure cases reported

* Training dominated by quiet days, so the largest activity excursions are under-predicted.
* Re-centring discards translations, so granulation and supergranulation are invisible; the residual is
  attributed to supergranulation (0.68-0.86 m/s) plus wavelength-solution drift (~0.49 m/s day to day),
  0.84-0.99 m/s combined.
* The nominated best model was chosen on the full data set (training days included); on the test set other
  combinations rank higher.
* (Librarian's note) The TSI derivative comes from the time-ordered series, so not every input is time-free.

## Planet-signal preservation

Inputs are Doppler-free by construction (re-centred CCF, shift-invariant scalars, external data). Tested at a
single period (400 d): recovered/injected K = 0.97-0.98 for K = 0.30-0.40 m/s; K <= 0.20 m/s undetectable
after correction.

## Relevance to NEID solar L2 data (librarian's remark)

* Only the spectrum-derived rows are open to us, and they add at most ~2 % over the CCF alone
  (0.955 -> 0.933 m/s); most of the gain from extra inputs needs SDO or TSI.
* A 4 x 500-unit network on ~780 training days is already generous; with a few hundred epochs, ridge or
  partial least squares on CCF bins plus L2 indicators is the realistic analogue (de Beurs et al. found
  linear = CNN).
* The ~0.9 m/s HARPS-N floor is shape-blind physics plus instrument; NEID's instrumental floor is lower
  (`neid_solar_ford2024.md`), but 20-minute epochs average granulation and supergranulation less than daily
  means do.
* One period and K >= 0.3 m/s do not test our band-wise 0.8-1.2 requirement at K = 0.08-0.25 m/s.

## Newer cards (added 2026-12-23)

* The successor of Perger et al. (2023) on eps Eri (52.5 % of the scatter left, against 67 %):
  `gram_schmidt_ccf_nn_blancopozo2026.md`.
