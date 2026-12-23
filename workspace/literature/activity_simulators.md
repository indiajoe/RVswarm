# Activity simulators as test beds: SOAP 2.0, SOAP-GPU (incl. SDO-driven solar spectra), StarSim, Gilbertson et al. 2020

Kind of approach: forward models producing activity-affected CCFs or spectra with known truth; used to test
mitigation methods and planet recovery, not to correct data.

## Citations

* Dumusque, X., Boisse, I., Santos, N. C. (2014). "SOAP 2.0: A tool to estimate the photometric and radial velocity
  variations induced by stellar spots and plages." ApJ 796, 132. arXiv:1409.3594. doi:10.1088/0004-637X/796/2/132.
  (Full text read.)
* Zhao, Y., Dumusque, X. (2023). "SOAP-GPU: Efficient spectral modeling of stellar activity using graphical processing
  units." A&A 671, A11. arXiv:2301.04259. doi:10.1051/0004-6361/202244568. (Full text read.)
* Zhao, Y., Dumusque, X., Cretignier, M., Al Moulla, K., Ellwarth, M., Reiners, A., Sozzetti, A. (2025). "Precise and
  efficient modeling of stellar-activity-affected solar spectra using SOAP-GPU." A&A 693, A262. arXiv:2412.13500.
  doi:10.1051/0004-6361/202450993. (Full text read, main sections.)
* Herrero, E., Ribas, I., Jordi, C., Morales, J. C., Perger, M., Rosich, A. (2016). "Modelling the photosphere of active
  stars for planet detection and characterization." A&A 586, A131. arXiv:1511.06717. doi:10.1051/0004-6361/201425369.
  (StarSim; abstract read.)
* Gilbertson, C., Ford, E. B., Dumusque, X. (2020). "Toward Extremely Precise Radial Velocities. I. Simulated Solar
  Spectra for Testing Exoplanet Detection Algorithms." RNAAS 4, 59. arXiv:2005.01489. doi:10.3847/2515-5172/ab8d44.
  (Full text read.)
* Granulation simulator GRASS: `granulation_line_sensitivity.md`.

## The idea in three sentences

Tile the visible disc, give every cell a quiet or active (spot or facula) spectrum or CCF shifted by its rotation
velocity and weighted by limb darkening and contrast, and sum; evolving active-region maps then give time series of
photometry, RVs and line shapes or whole spectra. SOAP 2.0 uses observed quiet-Sun and sunspot CCFs; SOAP-GPU uses full
spectra with centre-to-limb bisectors, overlapping and evolving regions and differential rotation; StarSim integrates a
fine surface grid including chromatic effects. Because the activity truth is known and the output contains no planet,
noise or instrument, planets can be injected and recovered under control.

## Algorithm, step by step (what each includes)

1. SOAP 2.0: per-cell CCFs from Kitt Peak FTS quiet-Sun and sunspot atlases (the sunspot one also stands for plage;
   350 m/s CB redshift plus bisector change); spot dT = -663 K, plage dT(mu) law; quadratic limb darkening; Gaussian
   instrumental profile; 300 x 300 cells; outputs flux, RV, BIS, FWHM.
2. SOAP-GPU (2023): spectra over the visible range at R = 115,000, 60 times faster than a spectrum-generating SOAP 2.0
   (which needs about 800 s per quiet-Sun spectrum); an "InfoMap" lets spots sit inside faculae; growth/decay laws;
   differential rotation (14.371 - 2.587 sin^2(latitude) deg/day); Planck-ratio contrast per wavelength; quiet-Sun
   bisectors versus limb angle from observations, active-region bisectors from one line (Fe I 6301.5 A); PHOENIX input
   for F-K dwarfs (tested to 5100 K).
3. SOAP-GPU solar series (2025): one spectrum every 2 days, 2010-2024, as total, flux-only and CB-only outputs (2555 x 3);
   active regions drawn either from the sunspot number with empirical laws (after Borgniet et al. 2015) or from SDO maps;
   quiet-Sun cube from PHOENIX plus observed bisectors or from the IAG atlas (14 limb positions); active bisectors
   shifted by 350 m/s (full suppression assumed). Data on Zenodo, code on GitHub (per the paper).
4. StarSim (abstract): fine grid of surface elements, spectral contributions of spots, faculae and transiting planets;
   inverse fitting of photometry and RVs.
5. Gilbertson et al.: SOAP 2.0 spectra at R > 700,000 of an equator-on Sun with evolving spots only: dT = 605 K;
   log-normal spot sizes and decay rates (3-200 MSH/day) after Borgniet et al.; growth 10-11 times faster than decay;
   109 spots per rotation; latitudes about 15 +- 7 deg; rotation 25.05 d (equator) to 35.0 d (pole); 50 one-year
   series of 730 spectra (two per night) plus 50 years of longer-lived spots; nine years of each released on Zenodo.

## Data products needed

None from NEID to run them; to compare with NEID: R about 110,000 instrumental profile, wavelength grid, epochs, noise.

## Reported performance

* SOAP 2.0 fit to HD 189733 (SOPHIE+MOST): RV residual sd 7.53 -> 5.57 m/s; reproduces a plage-dominated alpha Cen B
  signal that flux-only models cannot.
* SOAP-GPU SDO-driven series against HARPS-N (2040 daily spectra, 2015-2024): RV rms 1.27 -> 0.89 m/s (declining
  phase), 1.99 -> 0.78 m/s (rising), 1.09 -> 0.91 m/s (quiet); strong lines' depth and width changes correlate with the
  observations; the spot-number series reproduces the cycle and rotation periodicities.
* StarSim: reproduces HD 189733 photometry and RVs better than earlier studies (abstract); faculae dominate chromatic
  effects when spot contrast is low.

## Limitations and failure cases reported

* Static quiet photosphere (no granulation or oscillation variability, my reading of the method; GRASS covers
  granulation), no supergranulation, instrument or tellurics: the SOAP-GPU authors warn that methods passing on the
  simulations may fail on real data.
* One active-region bisector for all lines and for spots and faculae; with the Kitt Peak sunspot spectrum, molecular
  bands leak flux effect into CB-only RVs (negative values), so the two cannot be fully separated; IAG input not
  recommended until active-region atlases exist; solar-calibrated physics degrades away from G dwarfs.
* Gilbertson set has no faculae, so it lacks the dominant solar mechanism.
* Observed RV-asymmetry correlations have the opposite sign to SOAP 2.0 predictions (Simola et al., INDEX.md item 9).

## Planet-signal preservation

None of these papers runs an injection-recovery test of a mitigation method; Gilbertson et al. explicitly suggest
injecting planetary Doppler shifts, photon noise, lower resolution and realistic sampling into their spectra.

## Relevance to NEID solar L2 data (librarian's remark)

These simulations cannot be used inside this project: algorithms may use only the NEID L2 files, and the harness
injects the blind planets itself. Their value here is what they teach. The total / flux-only / CB-only outputs say
which part of the activity RV a feature can see: CB suppression changes line shapes and depths, while the flux
effect is antisymmetric in time about disc-centre crossing. Their omissions list what a method tuned on them will
miss: granulation, a pure-shift supergranulation term (0.7-0.9 m/s, `physics_of_activity_rv.md`), tellurics and
instrument drifts. Methods first developed on SOAP-type simulations need separate validation on real data: DCPCA
(`dcpca.md`) left 1.30 m/s on NEID solar data; AESTRA's real-data test is `aestra_ii_neid_sun.md`.

## Newer cards (added 2026-12-23)

* SOAPv4 and its test on the Sun: driven by SDO images it leaves 0.91 m/s of the HARPS-N RVs; it has no limb
  blueshift (`faculae_mhd_rv_kroll2026.md`).
* StarSim as a training set for a network: 12.9 % of the RMS left in simulations, 52.5 % on eps Eri
  (`gram_schmidt_ccf_nn_blancopozo2026.md`).
