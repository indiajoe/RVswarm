# The NEID L2 solar data, as seen through the harness

Facts below were measured on real files; treat them as reliable.

## Observations

* Sun-as-a-star through the NEID solar feed (integrating sphere, HR fibre), `OBSTYPE=Eng`,
  `OBJECT=Sun`. The instrument takes 55 s exposures at about 93 s cadence. **Each spectrum you
  are given is the mean of 16 consecutive exposures spanning about 20 to 25 minutes**
  (header scalar `NCOMBINE`: 16, but 14 for about one spectrum in six; read it, do not
  assume it), which integrates over several periods of the 5-minute p-mode oscillations and
  part of the granulation signal. The frames were aligned after the barycentric correction,
  interpolated onto the wavelength grid of the first frame and averaged: `wave` is that
  frame's grid (see "Reference frame"). The photon-noise RV uncertainty of
  such a spectrum is about 0.06 m/s, well below the 0.20 m/s goal, so the scatter you
  have to remove is almost entirely stellar and instrumental. The properties below were
  checked on earlier sample files that combined 4 frames; for 16 frames expect the S/N
  per pixel to be about four times that of a single exposure (about 2200 near 660 nm;
  single exposure: about 550; not yet measured on 16-frame files).
* **What the header-derived values mean for a combined spectrum** (checked on sample files):
  - `time`, `ssb_z` and the `OBSJD` scalar are those of the FIRST of the combined frames.
    The effective mid-time is about 10 to 12 minutes later for 16 frames. `ssb_z` is the correct one for the
    wavelength grid you are given.
  - `rv_pipeline`, `rv_pipeline_sum`, `order_rv`, the CCF arrays, and the other numeric
    header scalars are the MEAN over the combined frames. A Gaussian refit of the averaged
    CCF reproduces `rv_pipeline` to about 1 mm/s.
  - `rv_pipeline_err` is the mean single-frame value divided by sqrt(`NCOMBINE`): about
    0.06 m/s for 16 frames. The raw scalars `DVRMSMOD`, `EFWHMMOD`, `EBISMOD` and `EXTSNR` are still
    single-frame means (about 0.245 m/s and S/N 510), not values for the combined spectrum.
  - `EXPTIME` is the single-frame exposure time (55 s), not the total.
  - The `AIRMASS` scalar is the pointing of the idle night-time telescope and says nothing
    about the Sun. Use `ZENITH` (solar zenith angle, degrees) instead. `ZENITH` is the mean over the
    combined frames, so it belongs to the middle of the whole exposure. That is about 18 minutes
    after `time`: `time` is the first frame's BJD_TDB, which for the Sun lies about 7 minutes before
    the clock time at the telescope (`OBSJD`, UTC, the start of the first frame), because the light
    needs 8 minutes from the Sun. For hour angles and zenith angles use `OBSJD` plus half the
    length of the whole exposure (about 11 minutes for 16 frames), not `time`.
  - The activity-index table is the mean over the combined frames too: its errors are the
    single-frame errors divided by sqrt(`NCOMBINE`) (checked on the frames of 2025-10-25).
* **The flux is already telluric-corrected** (divided by the DRP telluric model), and no
  telluric model arrays are provided. In saturated telluric cores (for example the O2 A
  band near 7600-7630 A) the division leaves wild values: mask such regions yourself.
* **Sampling: about 500 such spectra over about five years**, drawn at random by the human
  scientists, with gaps of days between the observing days. Most days have a single
  spectrum; about a third have two to four, mostly one to two hours apart (development data:
  345 spectra on 236 days, 77 of them with more than one). That is no within-day time
  series: methods that rely on dense sampling in time (intra-day modelling, nightly binning,
  short-timescale filters) have nothing to work with, and data-driven models must be fitted
  on a few hundred spectra.
* Calibration fibre: etalon simultaneously. Wavelength solution: LFC + ThAr with a
  daily drift model (`WAVECAL=LFCplusThAr`, `DRIFTFUN=dailymodel0`).
* The numbers quoted in the sections below were measured on single 55 s exposures
  (S/N per pixel near 550 nm about 350-400, photon RV uncertainty about 0.27 m/s).

## Index convention -- every index in these documents is 0-based

**All order, pixel, velocity-step and observation indices in the project documents and
in the `SolarDataset` API count from 0**, as in Python and C. Order indices run 0 ... 121,
pixel indices 0 ... 9215, velocity steps 0 ... 803, observations 0 ... `n_obs`-1.

* Fortran and Julia arrays count from 1 by default. An order "index 60 (0-based)" is
  element 61 there. Convert explicitly at the language boundary and say so in a comment.
* The **echelle order number** `m` (173 ... 52) is a physical label, not an index. It
  decreases as the order index increases: `m = 173 - index` (0-based index), and
  `ds.physical_order[index]` gives it. When precision matters, name an order by `m` or
  by wavelength as well as by index.
* NumPy arrays are stored row by row (C order): in an array of shape `[122, 9216]` the
  pixel index varies fastest. Fortran and Julia store column by column, so the same
  memory seen from there has shape `(9216, 122)`.
* When you write an index anywhere (proposal, specification, code comment, notes),
  state its base: "order index 60 (0-based)". Ranges in these documents are inclusive
  unless written as a Python slice.

## Spectral format

* 122 extracted orders x 9216 pixels. Order index 0 (0-based) is echelle order 173
  (~370 nm), index 121 is echelle order 52 (~1.1 micron). Order `m` is centred near
  613000/m Angstrom and spans about lambda/52.
  Examples (0-based order index = wavelength range): 10 = 3730-3797 A; 30 = 4245-4327 A;
  60 = 5373-5476 A; 90 = 7315-7455 A; 110 = 9637-9822 A.
* Flux is in electrons, not blaze-corrected; `blaze` is the blaze function; `var` the
  variance. Bluest orders have low S/N (0-based order index 10: S/N ~ 3 per pixel;
  index 30: ~80; index 60: ~280; index 90: ~450).
* Wavelengths are vacuum, in the observatory rest frame. Neighbouring orders overlap.
  A few pixels per order are NaN.
* The DRP's telluric model arrays are not available (the flux is already corrected with
  them); `WVAPOR` and `ZENITH` are the model's fitted water column and zenith angle.

## Reference frame -- read this before using spectra

The line-of-sight velocity of the telescope relative to the Sun changes by roughly
100 m/s per hour (Earth rotation) and by up to +-500 m/s over the year (orbital
eccentricity). The DRP's CCF RVs (`rv_pipeline`, `order_rv`) are already in the
heliocentric frame: the DRP (using barycorrpy) removes the observer's motion and the
reflex motion of the Sun caused by all solar-system planets. No real planetary signal
is left in them, so every variation in the un-injected pipeline RVs is solar activity
or instrumental noise.

**The wavelengths `wave` are in the observatory frame; `wave * (1 + ssb_z)` is in the
heliocentric frame.** The factor removes the whole of the observer's motion and the Sun's own
reflex motion. Always apply it before you compare spectra: `ssb_z` is a small number (up to
4.5e-6), but it stands for velocities between -1340 and +90 m/s. No further correction for
the observer's motion is needed. Measured on 25 averaged spectra spread over five years, the
positions of the solar lines vary by 320 m/s (rms) in `wave`, in step with `ssb_z`, and by
2.9 m/s in `wave * (1 + ssb_z)`, like `rv_pipeline`; the difference from `rv_pipeline` does not
depend on `ssb_z`. (Earlier versions of this document said that some of the motion remains.
That was wrong.) Telluric lines stay fixed in `wave` and move in the heliocentric frame.

## Warning: line widths vary with the seasons although the velocities are corrected

The barycentric correction removes the observer's motion and the Sun's reflex motion from
the **velocities**. It does not, and cannot, remove a change in the **shape** of the
disc-integrated lines that comes from the viewing geometry:

* The rotational broadening seen from Earth depends on the Sun's apparent rotation,
  `v sin i`. Earth's orbital angular velocity changes through the year (eccentric orbit),
  which changes the apparent (synodic) rotation rate with a **one-year** period.
* The Sun's rotation axis is tilted by 7.25 degrees to the ecliptic pole, so the
  inclination `i` under which we see it changes, and with it `sin i`, with a **half-year**
  period (`sin i` is largest twice a year).

So the CCF FWHM (`FWHMMOD`, `CCFFWHMMOD`), the CCF contrast, and the width and depth of
every line in the spectra carry a deterministic modulation at periods of half a year and
one year that is neither stellar activity nor instrumental. Collier Cameron et al. (2019,
MNRAS 487, 1082) describe it for the HARPS-N solar telescope. Its size has not been
measured on this data set; a rough estimate from the geometry is a few m/s in a FWHM of
about 7 km/s (several parts in 10^4). Measure it rather than trusting that estimate.

Consequences:

* An algorithm that uses line width, contrast or any width-sensitive shape indicator as
  an activity proxy imports this half-year / one-year signal into its correction unless
  it removes it first. Those periods lie inside the range where hidden planets are
  injected (120 to 400 days), so a careless treatment can add a false signal there or
  absorb a real one.
* It may be modelled from the observation time with textbook formulae for Earth's orbit
  and the solar rotation elements (inclination 7.25 degrees, longitude of the ascending
  node of the solar equator about 75.76 degrees at J2000), which the rules allow. A free
  sinusoid fitted in time at those periods is not the same thing: it also removes
  planets with similar periods.
* The effect is a property of observing the Sun from Earth. It would not exist for
  another star, so a method should not come to depend on it.

## Pipeline CCFs

* G2 ESPRESSO mask, 804 velocity steps of 0.25 km/s from about -100 to +100 km/s,
  per order, in electrons. The summed-CCF minimum sits near -0.64 km/s, FWHM about 7.07 km/s,
  BIS about -48 m/s.
* **The mask covers less of the spectrum than NEID does.** 77 orders have a CCF: 0-based order
  indices 11-69, 71-78, 80-84, 90-92, 94 and 95, from about 3750 to 7930 A. All other orders have
  none: their CCF is zero and their `order_rv` is NaN, although `order_weight` is positive in 29
  of them (10, 70, 79, 85-89, 93, 96-115). Select orders by their CCF or by a finite
  `order_rv`, never by their weight alone.
* To use the wavelengths outside the mask, build a line list for them from the spectra and
  compute the CCFs or line velocities yourself. The bluest and reddest orders have too little
  flux for a good RV.
* `rv_pipeline` (the DRP's CCFRVMOD) is the centre of a Gaussian with an offset, fitted to the
  weighted SUM of the order CCFs (a refit reproduces it to 2 mm/s). It is not the weighted mean
  of `order_rv`. The weights change by a few per cent from epoch to epoch, so that each order's
  share of the sum stays the same (to about 0.1 %) when the colour of the light changes.
* The drift correction and the zero points are the same for all `order_rv` and for `rv_pipeline`.
  So neither can make their differences change with time; what does is the Sun, the atmosphere
  or the instrument acting differently on different wavelengths.
* `FITMODV0`, `FITMODV2` and `FITMODV3` are the offset (counts), the standard deviation (km/s) and
  the amplitude (counts, negative) of that fit. The depth of the CCF is -`FITMODV3`/`FITMODV0`.

## Changes of the wavelength calibration

The headers document two changes of the calibration that moved the zero points of many orders:
their `order_rv`, CCFs and wavelengths do not continue across them. `rv_pipeline` steps as well,
because it is the weighted mean of the orders.

| | change 1 | change 2 |
|---|---|---|
| lies between the spectra of | 2022-06-09 and 2022-11-06 | 2024-06-18 and 2025-02-06 |
| boundary to use in code (BJD) | 2459806.5 | 2460584.5 |
| headers | new master wavelength solution: `MDSPFILE` neidMaster_HR_Wavelength20210218_v003 -> 20221214_v001; ThAr solutions with 10 instead of 7 terms | new fibre of the laser comb: `LFCPCFSN` VIS0004 -> ESO002_20240823; new drift reference: `DRIFTREF` ...20201216_v002 -> ...20240902_v001; wavelength solutions of 18 orders based on the comb instead of the ThAr lamp |
| orders that moved (0-based index) | those calibrated with the ThAr lamp, 11-57 (below 5330 A) | 40-57 (4609-5284 A), the ones switched to the comb |
| size, for orientation | -30 to +26 m/s per order; `rv_pipeline` about -1 m/s | -6 to +24 m/s per order; `rv_pipeline` about +3 m/s |

* The orders from index 58 (5330 A) on are calibrated with the laser comb throughout and did not
  move against each other (median change 0.1 m/s at most), so they can serve as the reference.
* The sizes are differences between orders, in which a planet cancels, measured on the development
  data. Measure them in the same way in your code; do not copy these rounded numbers.
* Both boundaries lie in gaps of the data. They are the only dates an algorithm may contain.
* You decide whether to correct for the changes: with a fixed offset (`ALGORITHM_INTERFACE.md`,
  section 5, says how), by using only orders that did not move, or not at all. Line shapes and
  indicators measured in the moved orders can step as well.
* Other changes in the headers left no step: a new comb fibre in April 2022 and in autumn 2025,
  and new ThAr lamps (at most 5 m/s in five orders in August 2021).

**Two more effects are real, but the headers do not document them.** So no fixed offset may be
applied for them. You may give the orders less weight or leave them out, by a criterion that your
code measures itself in the differences between orders, without any date in the code:

* Since change 2 the orders 40-57 are unstable from day to day: 8 % of their daily values are off by
  more than 5 m/s (before: 0.1 %), some by up to 20 m/s. The worst is index 40 (4609 A), on a third
  of the days. These orders carry about 41 % of the weight of `rv_pipeline`.
* On 2025-12-15 all orders calibrated with the ThAr lamp below 4600 A (index 11-39) were too high by
  3 to 28 m/s, most in the far blue. On 2025-12-20 those below 4100 A still were. The data end there.

## Activity indices available via `ds.activity(name)`

`CaIIHK`, `HeI_1`, `HeI_2`, `NaI`, `Ha06_1`, `Ha06_2`, `Ha16_1`, `Ha16_2`, `CaI_1`,
`CaI_2`, `CaIRT1`, `CaIRT2`, `CaIRT3`, `NaINIR`, `PaDelta`, `Mn539`, each also as
`<name>_tellcorr`, plus `CCFFWHMMOD`, `CCFBISMOD`. Typical per-exposure uncertainties
are 1e-4 to 4e-4.

## Known nuisance signals to expect

* p-modes (~5 min, ~0.5-1 m/s per exposure), granulation (minutes-hours),
  supergranulation (~1-2 days, a few tens of cm/s) -- largely shape-less.
* Rotationally modulated activity (~27 d and harmonics) and its slow evolution over
  the rise of Solar Cycle 25.
* Half-year and one-year modulation of line widths (FWHM, contrast) from the changing
  apparent rotation of the Sun: see the warning above.
* Differential atmospheric extinction across the solar disc (airmass / hour-angle
  dependent, largest at high airmass), telluric contamination varying with water
  column and with the annual +-0.5 km/s frame shift, instrumental drifts,
  detector-level effects, occasional calibration regime changes.

## The toy data used by `run_tests`

Normally about a hundred real NEID spectra of the same kind as the evaluation data, picked
by the human scientists apart from the evaluation data; a test uses about 10 of them
unless the algorithm asks for more (ALGORITHM_INTERFACE.md section 7). If none are configured: a
synthetic Sun with the same array shapes and names (random line list, Gaussian CCFs,
simple correlated activity). Either way it is for checking that code runs. It says
nothing about what works on the full data set.
