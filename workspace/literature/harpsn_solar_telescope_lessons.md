# Lessons from ten years of the HARPS-N solar telescope: extinction, systematics, activity relations, residual floor

Kind of approach: instrument and data-set papers of the closest analogue to NEID solar (daily disc-integrated Sun with
an integrating-sphere feed); data-quality and correction recipes, not an activity-removal method.

## Citations

* Dumusque, X., Glenday, A., Phillips, D. F., Buchschacher, N., Collier Cameron, A., Cecconi, M., et al. (2015).
  "HARPS-N Observes the Sun as a Star." ApJL 814, L21. arXiv:1511.02267. doi:10.1088/2041-8205/814/2/L21. (Abstract read.)
* Collier Cameron, A., Mortier, A., Phillips, D., Dumusque, X., Haywood, R. D., Langellier, N., et al. (2019). "Three
  years of Sun-as-a-star radial-velocity observations on the approach to solar minimum." MNRAS 487, 1082-1100.
  arXiv:1904.12186. doi:10.1093/mnras/stz1215. (Full text read.)
* Dumusque, X., Cretignier, M., Sosnowska, D., Buchschacher, N., Lovis, C., Phillips, D. F., et al. (2021). "Three
  years of HARPS-N high-resolution spectroscopy and precise radial velocity data for the Sun." A&A 648, A103.
  arXiv:2009.01945. doi:10.1051/0004-6361/202039350. (Full text read, main sections.)
* Dumusque, X., Al Moulla, K., Cretignier, M., Buchschacher, N., Segransan, D., Phillips, D. F., et al. (2026). "A
  decade of solar high-fidelity spectroscopy and precise radial velocities from HARPS-N." A&A 706, A231.
  arXiv:2510.27635 (public; v1 of 2025-10-31, "version after first reviewing round"). doi:10.1051/0004-6361/202557132.
  (Full text of arXiv v1 read; the journal version may differ.)

## The findings in three sentences

Sub-m/s solar RVs need explicit corrections for differential extinction across the disc, the Earth's orbital and
viewing geometry, calibration-lamp ageing, drift-reference failures, blaze and ghost changes, and a strict cloud
filter. A linear fit to a chromospheric index then removes the cycle (1.1 m/s daily, 0.41 m/s 30-day smoothed) but not
rotation-scale activity: log R'HK correlates only moderately there, and line-shape indicators lag the RV by days.
The remaining floor of about 0.5-1 m/s is attributed to supergranulation and instrument systematics, and HARPS-N and NEID
disagree by 1.3 m/s rms over three years through a slow trend.

## Method and findings

1. Quality filter (CC2019): per day, fit instrumental magnitude in one order against airmass with a linear extinction law
   plus jitter, inside a Bayesian two-population (good/bad) mixture model; keep points by membership probability (>= 0.9
   in the decade paper; >= 0.99 used by Hobbs et al. 2026). Partial cloud cover produces RM-like errors of hundreds of
   m/s; Saharan dust ("calima") raises the extinction to 0.15-0.40 mag/airmass but leaves usable data.
2. Differential extinction: an extinction gradient across the disc weights the approaching or receding limb, giving
   `dv = (7u-15) eps sin(phi) / (20(3-u)) v_eq` for solid rotation (u = limb darkening, eps = fractional brightness
   difference across a radius from the extinction coefficient and the airmass difference between limbs, phi = angle
   between rotation axis and vertical); full version with differential rotation and orbital motion in their Eq. 29.
   It is nearly linear in airmass, 2-3 m/s over an uninterrupted day; centre-to-limb CB variation only adds a constant.
3. Frames: heliocentric RVs via an ephemeris (the barycentric reflex is a 12 m/s, about 13-month sinusoid); the FWHM
   shows 6-month and 1-year terms from the changing apparent v sin i, corrected with
   `F_sid^2 = F_obs^2 - gamma^2 R^2 [(w_sun - w_earth)^2 sin^2 i - w_sun^2]`, best gamma = 1.04; contrast rescaled to keep
   CCF area.
4. Timescales: 5-min exposures average p modes; the residual intraday noise (about 0.4 m/s) decorrelates with a 15-min
   half-life and is independent after about 2 h; 15-min exposures halve the autocorrelation amplitude relative to 5 min.
5. Instrument (2021, 2026): new DRS cut day-to-day scatter 1.27 -> 1.07 m/s; wavelength-solution noise 0.49 m/s; Th
   line curation and a lamp-ageing correction bring the wavelength solution to < 0.75 m/s peak-to-peak over 13 years;
   Fabry-Perot drift failures of > 1 m/s per day (2018-19); offsets of 1.21 m/s (fibre change) and 0.86 m/s (cryostat
   change); cryostat contamination changes the blaze and ghosts, which bias CCF weights and the Ca II index; daily
   stacks are limited to S/N about 950 by the ten daily flat fields. 30 % of 173,793 spectra rejected.
6. Activity: BIS follows facular regions for 3-4 rotations; FWHM follows spots; CCF area has a secular trend without
   rotational signal, tentatively linked to the magnetic network (CC2019).

## Data products needed

Spectra, CCFs, RVs, Ca II index, flux time series, airmass, pointing geometry, calibrations.

## Reported performance

* 2014 prototype: 0.50 m/s rms over a few hours; weekly rms halved to 0.60 m/s with photometry-based (FF') correction.
* CC2019: photon noise < 0.43 m/s per 5 min; day-to-day zero-point scatter about 0.4 m/s; an active-region passage
  adds about 5 m/s; RV leads FWHM by about 1 d and BIS by about 3 d, so instantaneous RV-BIS correlation is near zero.
* Dumusque 2021: RV vs log R'HK R = 0.93 on 30-day smoothed series, 0.57 on the short-term remainder.
* Decade: median photon noise 0.28 m/s; median intraday rms 0.49 m/s (NEID 0.47); decade rms 2.95 m/s; after a linear
  Mg II fit 1.1 m/s daily (1.12 with log R'HK) and 0.41 m/s (0.44) after 30-day smoothing; remaining peaks at 585 d
  (0.18 m/s) and 895 d (0.21 m/s). HARPS-N minus NEID daily RVs: 1.3 m/s rms, 0.79 m/s after removing a 100-day running
  mean, about 0.6 m/s at low activity and up to 1.5 m/s at high activity.

## Limitations and failure cases reported

* Unexplained systematics in 2022-23 residuals; the lamp-ageing scaling fitted on solar data (15.83) differs from the
  lamp-change value (19.95); the filter assumes extinction stable within a day.
* The HARPS-N/NEID trend may reflect different activity sensitivity (order weighting of the same G2 mask) or
  instrument drift.
* Line-shape proxies fail instantaneously because of the 1-3 day lags (CC2019).

## Planet-signal preservation

None of these papers performs an injection test. The decade paper quotes 0.21 m/s as the largest residual periodogram
amplitude for P > 150 d (about 2.5 Earth masses at one year) and notes that 30-day smoothing removes power below 150 d.

## Relevance to NEID solar L2 data (librarian's remark)

Analogues exist for every step: NEID telemetry gives flux and airmass for a mixture-model filter and an extinction
correction (see `neid_solar_ford2024.md` for NEID's own time-of-day slope). Correct FWHM for the annual v sin i term
before using it. Cycle-scale index fits leave about 0.4 m/s even after smoothing, so long-period planets (to 400 d)
share the band with the activity residuals. The HARPS-N/NEID trend warns that a correction learned on one instrument's
CCF weighting may not transfer.

## Newer cards (added 2026-12-23)

* Two artefacts in these RVs: a 202-d residual of almost 2 m/s peak to peak after detector warm-ups, and an
  offset of about 1.4 m/s after the gap of late 2017 (`convective_blueshift_plages_meunier2024.md`).
