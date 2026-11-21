# Spectral Ratio Analysis (SRA): indicators from active/quiet spectrum ratios; Fe I 4376/4377 A as a facular tracer

Kind of approach: line-level activity indicators from ratio spectra; RV regression on feature amplitude and velocity;
forward-model fit of the facular filling factor.

## Citations

* Costes, J. C., Watson, C. A., de Mooij, E., Hobbs, K. L., Yaptangco, D. C. S., Unruh, Y. C., Bedell, M., Meunier, N.,
  Mitchell, T. D. (2026). "Spectral Ratio Analysis: probing of a new suite of stellar activity indicators as a tool for
  astrophysical noise mitigation." MNRAS 550 (2), stag1173 (per Crossref). arXiv:2607.06339. doi:10.1093/mnras/stag1173.
  Public. (Full text read.)
* Hobbs, K. L., Watson, C. A., Costes, J. C., Unruh, Y., Yaptangco, D. C., Sowmya, K., et al. (2026). "The Fe I 4377 A
  Line as a Solar Faculae Indicator: Insights from Spectral Ratio Analysis." MNRAS 551 (2), stag1462 (per Crossref).
  arXiv:2607.29455. doi:10.1093/mnras/stag1462. Public. (Full text read.)
* Precursors Thompson et al. 2017, 2020: see `activity_sensitive_line_lists.md`.

## The idea in three sentences

Divide a high-activity spectrum by a low-activity template of the same star in its rest frame (not shifted by the
activity-affected CCF RVs): hundreds of lines show features, mostly apparent emission (the line is shallower in the
active spectrum). A Gaussian fit to each feature per night gives an amplitude, which follows the activity level, and a
centroid velocity, which follows where active regions sit on the rotating disc; their means beat log R'HK, FWHM and
BIS as RV regressors by up to a factor two (Costes). On the Sun the change of one temperature-sensitive resonance line,
Fe I 4377 A in vacuum wavelengths, recovers the SDO facular filling factor (Hobbs).

## Algorithm, step by step

Costes et al. (14 HARPS G2-K6 stars, log R'HK < -4.80, cycle range > 0.05 dex, data before the 2015 fibre upgrade):
1. Mask tellurics (SkyCalc model, 5 km/s windows, about 8 % of pixels).
2. Rest frame from barycentric correction, secular acceleration and refitted known planets only.
3. Spline to one grid; weighted nightly and seasonal means (S/N >= 150 and >= 500).
4. Normalise orders, divide by the least active season; drop nights less active than it (about 20 %); flatten with a
   15-pixel Gaussian filter.
5. Remove "ripples" (0.05-1 %, 0.5-2 A periods): GLS period, then one sinusoid with frequency scaled by lambda_n/lambda
   (their Eq. 1); a thin-film fit gives an optical path of 1.5e7 A (about 1 mm of glass). Halves the scatter.
6. Features on the stack of the three most active seasons: pixels > 2 sigma clustered in 4-pixel windows, Gaussian fit,
   FWHM >= 2.5 km/s, shift within +-4.5 km/s.
7. Per night fit each feature; summarise as weighted means (medians worked better) -> A_SRA, v_SRA.
8. Per season `RV = b1 + b2 A_SRA + b3 v_SRA`, against `RV = a1 + a2 L + a3 L^2` (L = log R'HK); random forests too.

Hobbs et al. (HARPS-N solar telescope, June-August 2016 and May-July 2022):
1. Quality flag >= 0.99, airmass < 1.5, |extinction RV correction| < 10 cm/s, S/N >= 100 in orders 40-49;
   heliocentric frame; daily stacks (S/N 600-900); template day 2017-07-23. Ratio and ripple removal as above.
2. Fit 4377.0-4377.5 A (vacuum) per day by reduced chi^2 grids: PHOENIX quiet 5800 K plus a 5800-6300 K, log g 4.0
   facular spectrum with filling factor 1-10 % (template 1 %) and a +-2.5 km/s shift; or MURaM quiet-Sun and
   100/200/300 G facular boxes synthesised with MPS-ATLAS at ten limb angles.

## Data products needed

Rest-frame spectra with variances, a low-activity template, per-epoch S/N. Everything is in the L2 files.

## Reported performance

* Costes, alpha Cen B, three seasons: CCF RV rms 3.1/2.2/3.0 m/s; quadratic log R'HK 1.8/2.1/2.9; quadratic FWHM
  1.6/2.0/2.4; SRA 1.1/0.9/1.0 m/s. v_SRA swings +-300 m/s with rotation, R > 0.8 with RV. Across 14 stars SRA wins
  for nightly S/N above about 300; v_SRA is the most important random-forest input for 8 stars (11 with medians);
  unchanged under deliberate +-5 m/s misalignment. Amplitudes correlate with log R'HK (seasonal R typically > 0.7),
  less for earlier types.
* Hobbs: Pearson R with SDO facular filling factor 0.587-0.643 (PHOENIX) and 0.786-0.927 (MURaM); facular
  contrast 200-400 K; filling factor about 1.5 % at low and 5.5 % at high activity; follows all-pixel SDO coverage at
  high activity, large regions only at low activity.

## Limitations and failure cases reported

* Costes: in-sample, three parameters per season, no cross-validation; needs S/N > 300 and good sampling; ripple origin
  unknown; two summaries discard most information; link of v_SRA to CB suppression speculative.
* Hobbs: one line; temperature and filling factor degenerate (PHOENIX); limb angle not constrained (fits prefer
  mu 0.3-0.5, SDO faculae lie at 0.8-1.0); a pre-feature trough only PHOENIX reproduces; spectra not corrected for
  differential extinction; no velocity information from the single-line fit.

## Planet-signal preservation

Costes injected 100-d signals into alpha Cen B: at K = 2 and 1 m/s only the SRA residuals show the planet; 0.5 m/s is
lost either way; at 5 m/s the planet is partly absorbed and at 10 m/s it vanishes from the SRA residuals, because an
uncorrected Doppler shift makes S-shaped ratio features that the indicators fit. Alignment must not use RVs that may
hold planets; the authors warn against blind use. Hobbs make no RV or planet test.

## Relevance to NEID solar L2 data (librarian's remark)

The Sun is the easy case: heliocentric alignment needs no measured RV. If planets are injected into the spectra,
K <= 0.25 m/s is far below the +-5 m/s misalignment that left the indicators unchanged, though nobody tested
cross-validated SRA regressions on planet recovery; if injected into RVs only, SRA inputs are planet-free. The line
(Costes' strongest feature at 4375.9 A; that it is Hobbs' 4377 A vacuum line is my inference from the air-vacuum shift
of about 1.2 A here) lies inside NEID's range: a one-line depth index is cheap to try next to
Thompson-style features and the depth metric (`depth_metric_siegel2022.md`). Check whether NEID L2 wavelengths are air
or vacuum, look for ripples first, and expect small v_SRA on the Sun (v sin i about 2 km/s) at R about 110,000.
