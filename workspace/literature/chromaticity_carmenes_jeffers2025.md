# Chromatic index against RV in 215 M dwarfs: how often activity RVs depend on wavelength (Jeffers et al. 2025)

Kind of approach: measurement (CRX-RV relation across a survey) plus the simplest correction, one linear
planet-free regressor. Sequel to Tal-Or et al. 2018 (`chromatic_rv_indicators.md`).

## Citations

* Jeffers, S. V., Barnes, J. R., Schoefer, P., Reffert, S., Bejar, V. J. S., Quirrenbach, A., et al. (25
  authors) (2025). "The CARMENES search for exoplanets around M dwarfs: Understanding the wavelength dependence
  of radial velocity measurements." A&A 696, A27. doi:10.1051/0004-6361/202347510. arXiv:2510.25334. (Full text
  read, arXiv HTML; figures not seen.)

## The findings in three sentences

In about one M dwarf in six the chromatic index CRX (slope of order RV against ln wavelength) follows the RV,
nearly always with negative sign, as expected of dark spots whose contrast fades to the red. Subtracting a
straight line in CRX lowers the RV rms by up to 3.89 times, best for mid-M dwarfs with rotation periods of days
and stable spots. Most stars show no usable relation, and the sample contains no Sun-like star.

## Method and findings

1. CARMENES visible channel (520-960 nm), telluric-corrected; order RVs from SERVAL; nightly zero points
   removed; 215 M dwarfs with more than 25 spectra. The near-infrared channel was too imprecise to be used.
2. CRX: per spectrum, fit v_o = a + b ln(lambda_o) over the orders; CRX = b (m/s per Np). "CRX-gradient" =
   slope of CRX against RV over a star's spectra (1/Np). "CRX-length" is just the RV range (10th to 90th
   percentile).
3. Pearson r of CRX and RV: strong (|r| >= 0.7) in 21 stars, moderate (0.5-0.7) in 18. The paper calls these
   39 stars "approximately 17%" (39/215 is 18 %, my arithmetic). Two have r > 0. By eye, 13 form a tight line.
4. Gradients of the 13: -2.65 to -3.70 (8 stars), -4.6 to -17 (4), -1.16 (1). At -3 per Np, a 1 m/s excursion
   differs by 1.8 m/s between 520 and 960 nm (my arithmetic).
5. The slowest rotators have the smallest RV range per v sin i and at most moderate r. The gradient correlates
   with neither r nor RV range nor spot contrast. CRX correlates with the CCF bisector in 13 of the 39.
6. Correction: subtract the RV predicted by the linear CRX-RV fit. Which variable is regressed is not stated.
7. Sun-like stars were not measured. The paper only notes that convective blueshift matters more in G and K
   than in M dwarfs. Its spot law from Doppler imaging, dT = 0.47 T_phot - 926.97 K, gives about 1800 K for a
   photosphere of 5800 K (my arithmetic).

## Data products needed

Per-order RVs with errors and order wavelengths.

## Reported performance (rms before / after, fitted and measured on the same spectra)

* 1RXS J050156.7+010845 3.89; YZ CMi and EV Lac 3.25; more than 2.0 in 9 stars (10 in its table). For 13 of the
  39 no factor is listed. Absolute rms values are only in figures.
* Authors' fit: factor = -18.51 r - 14.48 for r < -0.80, and -1.98 r + 0.04 for r > -0.80.
* My check: 23 of the 26 listed factors lie within 10 % of 1/sqrt(1 - r^2), the in-sample result of any
  least-squares line. So |r| = 0.5 buys 15 % and |r| = 0.7 a factor of 1.4.

## Limitations and failure cases reported

* Gaps longer than the life of active regions mix different spot patterns and bias the fit.
* A phase lag between CRX and RV can bend the line into a tilted figure of eight.
* The sign can change with wavelength range or epoch: AD Leo has a positive slope with HARPS, a negative with
  CARMENES (cited by Jeffers et al., not read).
* The steepest gradients (latest spectral types) may be artefacts of low blue flux. The scatter around the
  line in the 26 other stars is not understood.
* The conclusions call the 39 stars low to moderately active; the text calls the best three very active.

## Planet-signal preservation

An achromatic shift leaves CRX unchanged. One injection into EV Lac before correction (Cardona Guillen et al.
2023, cited, not read): planets about 2.5 times less massive become detectable; recovered K not given.

## Relevance to NEID solar L2 data (librarian's remark)

* Carries over: CRX is instantaneous, so isolated epochs suffice, and one regressor absorbs little planet.
* Breaks: the Sun is a slow rotator (moderate r at best in this paper) dominated by plage, not spots. On NEID
  daily means a blue-minus-red RV gives 2.11 -> 2.03 m/s (`neid_solar_ford2024.md`), i.e. |r| about 0.27 (my
  arithmetic), below the paper's threshold of 0.5.
* Going from 2 to 0.2 m/s with one linear proxy needs |r| = 0.995 (my arithmetic), so CRX can only be one
  regressor among several.
* As the sign may change with wavelength, use a few broad chunks rather than one slope, and judge the gain
  on held-out blocks of days.
