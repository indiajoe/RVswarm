# Skew-normal fit to the CCF (SN mean/median RV, SN FWHM, skewness gamma)

Kind of approach: CCF shape, parametric indicators + linear decorrelation.

## Citations

* Simola, U., Dumusque, X., Cisewski-Kehe, J. (2019). "Measuring precise radial velocities and
  cross-correlation function line-profile variations using a Skew Normal density." A&A 622, A131.
  arXiv:1811.12718.
* Background: Azzalini, A. (1985), Scand. J. Statist. 12, 171 (the skew-normal family; cited by Simola et al.,
  not read by me).

## The idea in three sentences

A Gaussian fit to the CCF returns centre, width and contrast but has no asymmetry parameter, so asymmetry
is measured separately (bisector span) with a different noise behaviour. Fitting a skew-normal profile
gives location, width and skewness in one least-squares fit, and the resulting shape parameters correlate
more strongly with activity-induced RV than BIS and Gaussian FWHM do. The activity RV is then modelled as a
linear function of contrast, skewness, width and a skewness x width interaction.

## Algorithm, step by step

1. Model each CCF as `f(x) = C - A * SN(x; mu, sigma^2, gamma)` with the skew-normal density
   `SN(y; xi, omega, alpha) = (2/omega) phi((y-xi)/omega) Phi(alpha (y-xi)/omega)`.
2. Fit in the "centred parametrisation" (mean mu, variance sigma^2, skewness gamma), related to
   (xi, omega, alpha) by `beta = sqrt(2/pi) alpha / sqrt(1+alpha^2)`, `mu = xi + omega beta`,
   `sigma^2 = omega^2 (1 - beta^2)`, `gamma = 0.5 (4 - pi) beta^3 (1 - beta^2)^(-3/2)`. This avoids the
   numerical degeneracy of alpha near zero.
3. Outputs: RV estimate = SN mean (mu) or SN median; width `SN FWHM = 2 sqrt(2 ln2) sigma`
   (a convention, not the true half-maximum width); asymmetry = gamma; contrast = A.
4. Activity model fitted together with the planet model:
   `RV_act = b0 + b1 A + b2 gamma + b3 SNFWHM + b4 (gamma * SNFWHM)`.
   The same form with (BIS, FWHM) in place of (gamma, SN FWHM) is their improved "Normal" model.
5. Uncertainties on the parameters by bootstrap / propagation (their section 6).

## Data products needed

A CCF per observation (summed CCF). In our setting `ds.ccf()`; `ds.scalar('FWHMMOD')`,
`ds.scalar('BISMOD')` exist already for the Gaussian equivalents.

## Reported performance

* Real stars (HARPS; Alpha Cen B 2010 season, HD 192310, HD 10700, HD 215152, CoRoT-7): correlations
  RV-asymmetry and RV-width are stronger with SN parameters than with BIS/Gaussian FWHM (one exception:
  width for HD 10700).
* Uncertainty of the SN-median RV about 10 % smaller than that of the Gaussian mean; uncertainty of gamma
  about 15 % smaller than that of BIS.
* Simulated single-spot + planet tests: the five-term model improves detection limits by 12 % on average
  over the usual two-term (asymmetry + width) correction. For CoRoT-7 the new correction gives a residual
  RMS 23 cm/s lower than the usual one.
* After the linear correction, residual RMS is essentially the same whichever RV estimator (Gaussian mean,
  SN mean, SN median) is used.
* SOAP 2.0 facula case: R(SN FWHM, SN mean RV) = 0.92, versus R(BIS, RV) = -0.61 and R(FWHM, RV) = 0.47 for
  the Gaussian parameters.

## Limitations and failure cases reported

* The SN-mean RV is *more* sensitive to activity (larger amplitude) - useful as an indicator, bad as an RV.
* Observed RV-asymmetry correlations are positive in all real stars, whereas SOAP 2.0 single-region
  simulations give negative ones; the simulations are not a reliable guide to the sign or size of the
  coefficients.
* Gains are modest (10-15 %); a handful of scalars cannot capture all shape variability.
* Demonstrated on active stars with meter-per-second signals, not at the sub-m/s solar level.

## Planet-signal preservation

A, gamma and SN FWHM are shape parameters, unchanged by a pure shift. Planet and activity coefficients are
fitted simultaneously in the paper; with only 4 regressors the capacity to absorb a planet is small
(about 4/N of a random signal's variance; my estimate).

## Not verified

The journal details of Azzalini (1985); section-6 error formulae not transcribed.
