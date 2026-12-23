# Convective blueshift lost in plages, tested on HARPS-N; slow RVs from meridional flows (Meunier et al. 2024)

Kind of approach: measurement (plage-map model fitted to solar RVs; blueshift per line); no correction method.

## Citations

* Meunier, N., Lagrange, A.-M., Dumusque, X., Sulis, S. (2024). "Confrontation between modelled solar integrated
  observables and direct observations I. Radial velocities and convective blueshift." A&A 687, A303. doi:10.1051/0004-6361/202449146.
  arXiv:2405.10680. (Full text read, arXiv HTML.)
* Meunier, N., Lagrange, A.-M. (2020). "Radial-velocity variations due to meridional flows in the Sun and
  solar-type stars: impact on exoplanet detectability." A&A 638, A54. doi:10.1051/0004-6361/201937354. arXiv:2004.10611.
  (Full text read, arXiv HTML.)

## The findings in three sentences

Plage maps reproduce three years of HARPS-N RVs to about 1 m/s only if plages lose about 360 m/s of convective
blueshift (CB): nearly all of it, and twice the 190 m/s assumed before. The old value rested on MDI's Ni 6768 A
line, whose blueshift is unusually small. Supergranulation, instrument artefacts and perhaps a slow trend
remain; meridional flows could cause the trend (1-1.4 m/s peak to peak over a cycle, Sun edge-on).

## Method and findings

1. 603 days, July 2015 - July 2018. SDO/HMI per day: spots = intensity < 0.80 of quiet Sun; plage and network =
   |B| > 55.7 G, at least 4 pixels.
2. Fit `RV = RV_sppl + alpha RV_conv + beta t/1000 + k` (RV_sppl: spot and plage contrast; RV_conv: 190 m/s,
   vertical, in every plage). Slopes for 28-d bins and for the daily remainder:

| days | slope, 28-d bins | slope, remainder | alpha | beta (m/s per 1000 d) |
|---|---|---|---|---|
| all | 1.85 +- 0.02 | 1.91 +- 0.05 | 1.774 +- 0.005 | -0.42 +- 0.01 |
| before the gap of late 2017 | 1.45 +- 0.03 | 1.98 +- 0.05 | 1.944 +- 0.006 | 1.37 +- 0.02 |

3. Adopted factor 1.89: 359 m/s vertical, 254 m/s disc-integrated. A size law 148 A^0.0607 m/s (A in ppm of the
   hemisphere) fits equally well.
4. Blueshift against depth d: line-bottom position (polynomial fit) minus laboratory wavelength for 1341 Fe, Ti
   and Ni lines (d > 0.1); Gaussian mean per 0.1 bin of d; fit gamma (547.01 d^3 + 179.24) + constant. Mean over
   the G2 mask -267 m/s (weights d) or -222 (d^2); HMI's Fe 6173 A -257; Ni 6768 A -129, against -338 for its
   depth.
5. gamma fitted day by day falls as plage area grows and shows the rotation period and its half (FAP < 0.1 %).
6. Template-matched RVs of whole lines show no dependence on depth, unlike line bottoms (contrast
   `lbl_line_depth_cretignier2020.md`).
7. Meridional flow: yearly flow profiles 1986-2009 integrated over the disc. Edge-on rms 0.46 m/s (cycle 22),
   0.71 (cycle 23), 0.59-0.80 with other flow data; largest in the declining phase (lag about 2.5 years, also
   called ill-defined).

## Data products needed

SDO maps (external) for the model; for gamma, spectra and a line list.

## Reported performance (in-sample)

* Residual rms 0.94 m/s (full fit before the gap), 0.87 m/s (daily remainder); the authors expect much
  supergranulation in it.
* A 202-d residual of almost 2 m/s peak to peak, attributed to detector warm-ups; also in BIS, not in the
  S-index.
* An offset of about 1.4 m/s after the gap.

## Limitations and failure cases reported

* Trend, offset and size law are degenerate: beta changes sign with the days used.
* RV trends differ in sign between orders and follow the continuum slope, so the slow RV amplitude is doubtful.
* Some RV peaks are missed: plages of equal size seem to differ. Lost CB fraction from gamma: 1.25 +- 0.23 (55
  G) or 0.58 +- 0.09 (23 G).
* Only the cycle-scale flow change is significant. A lagged S-index lowers the 0.71 only to 0.58 m/s.

## Planet-signal preservation

No correction, no injection. gamma is a slope against depth, so a common shift cancels (my inference).

## Relevance to NEID solar L2 data (librarian's remark)

* NEID also uses a G2 ESPRESSO mask: expect a similar amplitude. Maps are not allowed; Ca II H&K and gamma can
  stand in. For changes in time gamma needs no laboratory wavelengths (use each line's own mean position) and
  works on single epochs, but its noise is not quoted. Measure line bottoms, not whole-line RVs.
* Meridional flow follows no magnetic index in phase and barely changes line shape (BIS rms up to 0.14 m/s).
  Their yearly values for 1997-2001, a rising phase like ours, scatter by 0.51 m/s rms (my arithmetic). If real,
  that exceeds 0.20 m/s; only a slow trend term, harmful to long-period planets, would remove it.
* The yearly tilt of the solar axis adds a 180-d term of 0.23 m/s peak to peak, inside our planet-injection
  band.
* Detector servicing made a false 202-d signal: compare NEID residuals with service dates.
