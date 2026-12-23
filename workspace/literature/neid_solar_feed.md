# The NEID solar feed: design, data, early RVs, differential extinction, and cross-instrument solar comparisons

Kind of approach: instrument and data papers; a catalogue of Sun-as-a-star systematics, not a mitigation method.

## Citations

* Lin, A. S. J., Monson, A., Mahadevan, S., Ninan, J. P., Halverson, S., Nitroy, C., Bender, C. F., Logsdon, S. E.,
  Kanodia, S., Terrien, R. C., Roy, A., Luhn, J. K., et al. (30 authors) (2022). "Observing the Sun as a Star:
  Design and Early Results from the NEID Solar Feed." AJ 163, 184. doi:10.3847/1538-3881/ac5622. arXiv:2112.05711.
  (Full text read.)
* Collier Cameron, A., Mortier, A., Phillips, D., et al. (2019). "Three years of Sun-as-a-star radial-velocity
  observations on the approach to solar minimum." MNRAS 487, 1082. arXiv:1904.12186. (Sect. 2.4 and abstract read.)
* Zhao, L. L., Dumusque, X., Ford, E. B., Llama, J., Mortier, A., Bedell, M., et al. (40 authors) (2023). "The
  Extreme Stellar-signals Project. III. Combining Solar Data from HARPS, HARPS-N, EXPRES, and NEID." AJ 166, 173.
  doi:10.3847/1538-3881/acf83e. arXiv:2309.03762. (Full text read.)
* Dumusque, X., Al Moulla, K., Cretignier, M., et al. (2026). "A decade of solar high-fidelity spectroscopy and
  precise radial velocities from HARPS-N." A&A 706, A231. arXiv:2510.27635. (Abstract and Sect. 4.2 read.)
* Rubenzahl, R. A., Halverson, S., Walawender, J., et al. (2023). "Staring at the Sun with the Keck Planet Finder."
  PASP 135, 125002. arXiv:2311.05129. (Abstract read.)
* Liang, Y., Winn, J. N., Melchior, P., Lu, S., Tran, Q. H. (2026). "AESTRA II." arXiv:2606.13574, submitted to AJ,
  not refereed. (Full text read; used here only for its NEID data-quality section.)
* Davies et al. 2014, MNRAS 441, 3009 (BiSON differential extinction; abstract read). Ford et al. 2024: see
  `neid_solar_ford2024.md`.

## The idea in three sentences

A 75-mm lens, an integrating sphere and a 45-m fibre feed disc-integrated sunlight into NEID through the calibration
path; 55-s exposures are taken for about 6 h on every clear day since December 2020 and reduced by the standard CCF
pipeline with a solar barycentric correction. Commissioning gave 0.66 m/s (good days) and 0.41 m/s (best days) RMS
of daily means, an upper bound on instrument stability that still contains solar signals. Because the Sun is resolved
and observed through the day, differential extinction, clouds, morning drift transients and calibration-regime
changes are specific systematics; simultaneous data from other spectrographs help to separate them from the Sun.

## Method and findings

* Hardware: achromatic doublet (f = 200 mm), 2-inch PTFE sphere, the same 105-um fibre type as NEID's HE mode,
  commercial tracker with quadrant-sensor guiding (3.2 arcsec RMS in clear sky), pyrheliometer as cloud monitor. The
  light bypasses the WIYN telescope, tip-tilt and ADCs; the etalon runs simultaneously in the calibration fibre.
* Operations: 16:31-22:30 UT; cadence 83 s (93 s before 24 Aug 2021); liquid-nitrogen fill at 17:00 UT; solar
  elevation 20-50 deg at the start of the day and 35-82 deg at noon, depending on season.
* Pipeline: barycorrpy solar mode removes the observer's motion and the Sun's reflex motion due to the planets; the
  DRP drift model for solar data was added in v1.1.2; the CCF mask is the ESPRESSO G2 list (to about 785 nm).
* Differential extinction (Collier Cameron et al. 2019): the airmass difference across the disc, times the daily
  extinction coefficient (from S/N versus airmass), gives a brightness gradient; projected on the solar rotation axis
  it biases the RV, redshifting it in the morning; analytic correction for limb darkening, differential rotation and
  Earth's orbital motion; amplitude 2-3 m/s over a full day at La Palma, almost linear in airmass. Lin et al.: the
  real effect is a line-shape change, so a grey RV offset is an approximation.
* NEID eras and cuts (ESSP III; AESTRA II, partly after Ford et al. 2024): morning drift transients of about 2 m/s
  after the nitrogen fill; Contreras fire shutdown 13 Jun - 30 Nov 2022, afterwards a new RV zero point and new
  wavelength-calibration products; hardware anomalies 2-27 Oct 2021, 5-27 Feb and 18-31 Mar 2023; eclipses 14 Oct 2023
  and 8 Apr 2024; regular solar observing paused on 1 Jul 2024 when the etalon became unavailable, resumed in 2025.
  Etalon 440-930 nm (simultaneous), laser comb about 500-930 nm (not simultaneous). Clouds: low pyrheliometer flux
  goes with RV offsets (partial obscuration of the disc).

## Data products needed

NEID L2 spectra, CCFs, RVs and indices; header airmass, exposure-meter and pyrheliometer flux, PWV.

## Reported performance

* Lin (DRP v1.0, Dec 2020 - Apr 2021): good days 1.14 / 0.89 / 0.66 m/s (single / 5.6-min bins / daily);
  clearest 10 % of days 1.07 / 0.76 / 0.41 m/s; most orders about 1 m/s daily RMS; p-modes recovered.
* ESSP III (29 days, May-June 2021, airmass < 2.2): pairwise agreement within 15-30 cm/s beyond photon and binning
  errors; NEID minus EXPRES slope of about 73 cm/s per hour after 21 UT (sunset), neither correcting differential
  extinction; a 30-50-min, about 85 cm/s oscillation in HARPS attributed to dust on its dome; day-to-day offsets of
  50-60 cm/s, probably inflated by differential extinction (about 50 cm/s at airmass 2.2).
* KPF vs NEID: agreement at 30-40 cm/s over several hours. HARPS-N vs NEID daily means (3 yr): difference RMS
  1.3 m/s, 0.79 m/s after a 100-day running mean; a drift before the 2022 shutdown; median intra-day RMS 0.49 vs
  0.47 m/s; possibly different sensitivity to the magnetic cycle through order weighting.

## Limitations and failure cases reported

The solar feed is outside NEID's error budget and skips the telescope, so night-time systematics are not sampled;
the drift model was built for night data; differential extinction reverses between sunrise and sunset; the small
solar barycentric range hinders telluric separation; commissioning numbers used aggressive day-level filtering.

## Planet-signal preservation

Not a method. Solar-system planets must be removed with the ephemeris (ESSP III does this at the wavelength level).
Corrections in airmass, hour angle and cloud flags are planet-blind.

## Relevance to NEID solar L2 data (librarian's remark)

* With one 20-min epoch per day at varying time and airmass, intra-day effects (Ford: -0.24 m/s per hour; ESSP III:
  0.73 m/s per hour near sunset; extinction 2-3 m/s per day at La Palma) become epoch-to-epoch scatter: regress on
  hour angle and airmass, or restrict to a fixed window.
* Treat pre-fire, post-fire and post-2024 data as separate calibration regimes with free offsets; an offset per era
  can absorb power of planets with periods comparable to the eras (hundreds of days).
* The 15-40 cm/s intra-day agreement between instruments is a realistic floor for instrument-plus-pipeline errors
  over hours; daily-level differences are larger.

## Newer cards (added 2026-12-23)

* NEID's unexplained step of August 2021, the size of the 2022 step per calibration source, and the 3.86 m/s
  between the 2025 NEID and EXPRES solar RVs: `instrument_drifts_2023_2026.md`.
