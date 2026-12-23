# CALM: linear regression of the RV on a few CCF points, fitted together with the planets (de Beurs et al. 2024)

Kind of approach: CCF shape + linear regression without time information; one F7 star (K2-167, HARPS-N). No
ridge penalty and no cross-validation.

## Citations

* de Beurs, Z. L., Vanderburg, A., Thygesen, E., Rodriguez, J. E., Dumusque, X., Mortier, A., Malavolta, L.,
  Buchhave, L. A., et al. (2024). "Characterization of K2-167 b and CALM, a new stellar activity mitigation
  method." MNRAS 529, 1047. doi:10.1093/mnras/stae207. arXiv:2401.12276 (v1, 22 Jan 2024). (Full text read, arXiv
  HTML.)
* The solar network it simplifies: `ccf_neural_regression.md`.

## The idea in three sentences

Once every CCF is shifted to a common centre, its value at a fixed velocity depends on shape and not on the
shift. CALM ("CCF Activity Linear Model") uses 5 to 25 such values as regressors of the measured RV. Because the
activity RV of another star is not known separately, the weights and the Keplerians are fitted in one linear
model.

## Algorithm, step by step

1. Input: pipeline CCFs and their Gaussian-fit RVs, 74 epochs (76 in section 2.1) of 15 min, typical RV error
   1.4 m/s. CCF length: 49 points (new pipeline DRS 2.3.5, G9 mask) or 161 (old DRS 3.7, K5 mask).
2. Shift each CCF so that its Gaussian centre lies at the median velocity of all epochs. Subtract the median
   CCF (only needed for plots). Normalise so that all velocity points vary on a similar scale.
3. Model: RV = sum_(i=1..m) w_i CCF_i + sum_j b_j Kepler_j. b_j is the semi-amplitude; for given orbital shape
   and phase the model is linear in w and b.
4. Choosing the points: fit with many (>= 30: neighbours are degenerate, the best weights reach only 1-2
   sigma); rank by weight / uncertainty; keep the best 5-25 and refit (now 3-5 sigma).
5. Number of points m: 5-40 tried, chosen by judgement: 25 for the old pipeline, 5 for the new one, where more
   points changed little. Two diagnostic plots: (a) residual CCFs coloured by RV that look like the derivative
   of a Gaussian mean that the centring failed; (b) neighbouring weights that compensate each other mean too
   many points.
6. Sampler: differential-evolution MCMC (edmcmc), first 25 % dropped, Gelman-Rubin < 1.01; Gaussian priors on
   period and transit time.
7. Score: unexplained scatter = sqrt(SD(RV - activity - planets)^2 - sigma_meas^2); sigma_meas = median error.

## Data products needed

One CCF per epoch, its RV and RV error; candidate periods for the planets.

## Reported performance (K2-167, in-sample; raw -> unexplained scatter as defined in step 7)

* Old pipeline, 25 points: 4.02 -> 2.04 m/s; planet detected at 3.0 sigma before, 4.3 sigma after.
* New pipeline, 5 points: 3.01 -> 2.41 m/s; 4.3 sigma before and after.
* Old pipeline, other regressors: FWHM + BIS + contrast 3.18 m/s (2.92 sigma); other indicator models 3.16-3.25
  sigma. Adding S-index, H-alpha and Na D to the 25 points gives no gain (2.0 m/s, 3.95 sigma).
* Peaks at the rotation period (~15 d), its half and long periods shrink as m grows from 5 to 25 (old pipeline);
  hardly any change with the new one.
* EXPRES stars: about a factor of two less scatter for the more active ones (Zhao et al. 2022, as quoted).

## Limitations and failure cases reported

* No held-out data: 25 free weights on 74 RVs. Chance alone would lower the scatter by a factor
  sqrt(1 - 25/74) = 0.81 (my arithmetic); the points are also selected on the same data.
* The gain depends on the line mask. The new mask avoids activity-sensitive lines, which gives quieter RVs but
  less shape signal, and a worse final scatter (2.41 against 2.04 m/s).
* Granulation and supergranulation are not addressed (authors).

## Planet-signal preservation

Centring plus the joint fit. K without activity model 2.0 +- 0.7 (old) and 2.0 +- 0.5 m/s (new); with CALM it
agrees within the errors for every m, rising slightly with m. Without centring the planet signal is strongly
attenuated (their Fig. 6). No injection test.

## Relevance to NEID solar L2 data (librarian's remark)

* With about 500 epochs there is no need to go down to 5-25 points: ridge regression on all CCF bins is the
  tested solar version (1.85 -> 1.11 m/s, `ccf_neural_regression.md`).
* Worth copying: planets (sinusoids at trial periods) inside the regression, so that they cannot bias the
  weights, and the two diagnostic plots.
* L2 CCFs have a 0.25 km/s step, finer than a pixel (about 0.6 km/s, my estimate): rebin first. The DRS went
  from 161 to 49 points for the same reason.
* Untested idea of the authors: CCFs from activity-sensitive lines as regressors; possible from L2 spectra.
