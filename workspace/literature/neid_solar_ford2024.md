# NEID Sun-as-a-star benchmark of CCF-shape methods (Ford et al. 2024) — the closest published analogue of this project

Kind of approach: comparison study on NEID solar data; classical indicators, chromatic RV, DCPCA, FIESTA,
Gauss-Hermite (DCGHA), SCALPELS - all purely wavelength-domain, all applied to daily-mean CCFs.

## Citation

* Ford, E. B., Bender, C. F., Blake, C. H., Gupta, A. F., Kanodia, S., Lin, A. S. J., Logsdon, S. E.,
  Luhn, J. K., Mahadevan, S., Palumbo, M. L., Terrien, R., Wright, J. T., Zhao, J., et al. (2024). "Earths
  within Reach: Evaluation of Strategies for Mitigating Solar Variability using 3.5 years of NEID
  Sun-as-a-Star Observations." arXiv:2408.13318. (Remaining authors on the arXiv listing:
  Halverson, S., Hunting, E., Robertson, P., Roy, A., Stefansson, G. I did not find a journal reference;
  cited as a public arXiv preprint.)

## The idea in three sentences

Take 3.5 years (January 2021 - June 2024) of NEID solar spectra, filter them hard for weather, pointing and
calibration problems, and form daily-mean CCFs and RVs. Describe each daily CCF by shift-insensitive
features from several published recipes and linearly regress the daily RV on those features. Compare the
residual RMS in-sample and out-of-sample across recipes and numbers of features.

## Algorithm, step by step (what they did)

1. Data selection: 117,060 good exposures; essential filters on wavelength calibration, hardware, weather
   (exposure meter + pyrheliometer), pointing; additional filters on airmass and on calibration issues;
   observations binned by five; days kept if they have at least 15 binned observations -> 544 daily CCFs.
2. Their own CCF pipeline (Penn State research pipeline) with line lists chosen to avoid tellurics.
3. Solar-specific corrections: differential extinction following Collier Cameron et al. (2019)
   (extinction coefficient from a linear fit of S/N in echelle order 98 versus airmass, per-segment
   offsets, constant k = 0.157 tabulated); apparent-rotation (viewing-geometry) terms.
4. An RV offset is allowed between "run 1" and "run 2" (before/after the 2022 Contreras-fire shutdown and
   instrument warm-up); activity indicators get per-run offsets too.
5. Feature recipes, each followed by linear regression of RV on k features:
   * classical indicators (Ca II H&K, H-alpha, CCF FWHM, BIS, bisector curvature);
   * chromatic RV = RV(orders >= 97, lambda <= 631 nm) - RV(orders 70-96, 632-884 nm);
   * DCPCA on CCFs: residual CCF = CCF - template; remove its projection on d(template)/dv; PCA of the rest;
   * FIESTA: normalise, 1 - CCF, FFT, per-mode RV_k minus weighted-mean RV; velocity span 25 km/s;
   * DCGHA: project the residual CCF on Gauss-Hermite functions with the template's centre and width;
   * SCALPELS: ACF of each CCF, SVD, regress RV on the leading U-vectors.
6. Cross-validation: train on run 1 / test on run 2 and vice versa; also 4 time segments (train on 3,
   test on 1).

## Data products needed

Exactly the products of this collaboration: NEID L2 CCFs, order RVs, activity indices, telemetry.

## Reported performance (daily means, RMS in m/s; raw = 2.11)

| method | in-sample | out-of-sample |
|---|---|---|
| Ca II H&K detrend | 1.39 | - |
| H-alpha detrend | 1.48 | - |
| CCF BIS (best classical shape indicator) | 1.66 | - |
| chromatic RV | 2.03 | - |
| DCPCA (CCF) | 1.30 | 1.34 / 1.32 (5 scores), 1.31 / 1.21 (10 scores) |
| FIESTA, 6 features | 1.03 | 1.06 / 1.21 |
| DCGHA, 5 features | 1.29 | 1.15 / 1.11 |
| SCALPELS, 5 features | 0.981 | 0.784 / 0.969 |
| SCALPELS, 10 features | **0.277** | 0.426 / 0.510 (two runs); 0.340-0.422 (4-fold) |

* Photon noise of a daily mean: 0.02-0.07 m/s. NEID instrumental error budget: 0.27 m/s.
* Limiting the data to at most one hour of integration per day raises the SCALPELS residual by only about
  16 % (about 0.4 m/s in cross-validation); it rises faster below 45 minutes.
* The corrections proposed by the different recipes are highly correlated with one another (unlike in the
  EXPRES comparison of Zhao et al. 2022).
* A median slope of RV versus time of day of about -0.24 m/s per hour is seen (over 1 m/s across a day),
  far larger than differential extinction (about 0.06 m/s) and of constant sign through noon; attributed to
  the daily wavelength-drift model.
* Chromatic RV traces long-term changes more than rotational variability.

## Limitations and failure cases reported

* **No planet-injection test** (I searched the text: none). All numbers are residual scatter on a star with
  no planet signal in the heliocentric frame.
* Results are for daily means of at least 75 exposures; with short integrations the wall-clock averaging
  of oscillations, granulation and supergranulation is lost. The authors expect granulation and
  supergranulation to become the limit after SCALPELS.
* SCALPELS degrades as the training sample shrinks (more features needed to reach its plateau).
* DRP v1.3 activity indices have offsets across the shutdown (blaze handling); differential extinction is
  modelled as a grey shift, flagged as inadequate for the far-red orders.
* Temporal lags between RV and indicators are not modelled (purely wavelength-domain study).

## Planet-signal preservation

Not tested. All features are constructed to be shift-insensitive (ACF; projection orthogonal to the
template derivative; Delta RV_k). The regression uses "estimated RVs after subtracting the Doppler shifts
from any known planets", i.e. in-sample fitting to RVs that, for another star, would contain unknown
planets.

## Why this card matters for the collaboration (librarian's remarks)

* It sets the published reference for NEID solar data: 0.28 m/s in-sample, 0.34-0.51 m/s out-of-sample,
  for *daily means*. Our spectra are single 6-minute means (photon noise 11-12 cm/s), so less granulation
  averaging: their integration-time curve says the residual rises quickly below 45 minutes.
* The time-of-day RV slope (-0.24 m/s/h) is an instrumental signal that, with one spectrum per day taken at
  varying times, becomes epoch-to-epoch scatter. It is not a CCF-shape effect; hour angle / time of day /
  zenith angle are candidate regressors (planet-free). This inference is mine; the paper only reports
  the slope.
* The large jump from 5 to 10 SCALPELS features (0.98 -> 0.28 m/s) in-sample, versus 0.43-0.51 m/s
  out-of-sample, shows that in-sample numbers flatter the method; cross-validated prediction is the honest
  figure and also protects planet transfer.

## Newer cards (added 2026-12-23)

* A NEID result validated on held-out blocks: 1.92 -> 0.58 m/s, 0.61 m/s with 56-day blocks left out, without
  regressing the common RV (`lbl_shape_fixed_effects_salzer2025.md`).
* NEID's zero point also stepped in August 2021, inside run 1; the 2022 step is in the ThAr-calibrated orders
  (`instrument_drifts_2023_2026.md`).
