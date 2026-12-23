# Chromatic RV indicators: differential RVs between wavelength chunks (Feng et al. 2017) and the CARMENES chromatic index (Tal-Or et al. 2018)

Kind of approach: RV-level noise proxies built from per-order or per-chunk RVs; the wavelength dependence of the
apparent RV used as a planet-free regressor and as a diagnostic of what causes it.

## Citations

* Feng, F., Tuomi, M., Jones, H. R. A., Barnes, J., Anglada-Escude, G., Vogt, S. S., Butler, R. P. (2017). "Color
  Difference Makes a Difference: Four Planet Candidates around tau Ceti." AJ 154, 135. doi:10.3847/1538-3881/aa83b4.
  arXiv:1708.02051. (Full text read.)
* Tal-Or, L., Zechmeister, M., Reiners, A., Jeffers, S. V., Schoefer, P., Quirrenbach, A., Amado, P. J., Ribas, I.,
  Caballero, J. A., et al. (25 authors) (2018). "The CARMENES search for exoplanets around M dwarfs: Radial-velocity
  variations of active stars in visual-channel spectra." A&A 614, A122. doi:10.1051/0004-6361/201732362.
  arXiv:1803.02338. (Full text read.)
* Jeffers, S. V., Barnes, J. R., Schoefer, P., et al. (2022). "The CARMENES search for exoplanets around M dwarfs:
  Benchmarking the impact of activity in high-precision radial velocity measurements." A&A 663, A27.
  arXiv:2203.00415. (Abstract read.)
* CRX definition: Zechmeister et al. 2018, see `serval_crx_dlw.md`. NEID solar chromatic RV: see `neid_solar_ford2024.md`.

## The idea in three sentences

A Keplerian shifts all wavelengths by the same velocity, so the difference between RVs measured from two wavelength
chunks of one spectrum contains no planet, only wavelength-dependent stellar, instrumental or atmospheric signal.
Feng et al. regress the RVs on several such "differential RVs", jointly with Keplerians and a moving-average red-noise
term; Tal-Or et al. use the slope of order RV against ln(lambda) (CRX) to diagnose spot-driven activity. The sign and
size of a chromatic signal say something about its origin, but spots, Zeeman broadening, line-formation differences,
the instrument and the atmosphere all produce one.

## Algorithm, step by step

Feng et al. (HARPS, TERRA order RVs of tau Ceti, 8880 RVs 2003-2013):
1. Split the 72 order RVs into n equal contiguous groups; error-weighted mean per group and epoch -> "aperture"
   series nAP1..nAPn (1AP1 = all orders).
2. Differential RVs D_m = RV(group m+1) - RV(group m), n-1 of them, normalised to zero mean and unit variance.
   Differences of neighbouring D_m approximate a second derivative in wavelength.
3. Model each RV series as trend + offset + sum c_k x (S-index, BIS, FWHM) + sum d_m D_m + MA(q) term with
   exponential smoothing + white jitter + Keplerians, all fitted together (adaptive MCMC).
4. Select n and q by BIC-estimated Bayes factor (threshold 150). Chosen for tau Ceti: MA(4) + 8 differential RVs
   (9 groups). Using all 71 differentials made the residuals noisier.
5. Instrument proxy: the same differential RVs from 172 other HARPS stars, averaged at the nearest epochs; their
   differences carry no Keplerian of those stars.

Tal-Or et al.: SERVAL per-order RVs; CRX = slope of the straight line fitted to order RV versus ln(lambda) in each
spectrum; per star, F-test of a linear RV-CRX (and RV-dLW, RV-H-alpha) relation.

## Data products needed

Per-order RVs with errors (NEID L2 has them), or spectra for one's own chunk RVs; activity indices optional.

## Reported performance

* Feng: before modelling, periodograms of the blue, middle and red thirds disagree; after including differential RVs
  the residual periodograms agree, the blue and red thirds gaining most. The cross-star proxy implies a wavelength-
  dependent HARPS instrumental bias of at least 0.244 (+0.083/-0.035) m/s, stronger in blue orders. Four candidate
  signals (20.0, 49.3, 160, 642 d) with mean K below 0.5 m/s were claimed. No residual-RMS figure, no injection test.
* Tal-Or: 287 M dwarfs; of 31 "active RV-loud" stars (RV scatter > 10 m/s, v sin i > 2 km/s), RV-CRX correlation
  significant in 10 and marginal in 7, all 10 anti-correlated (smaller RV scatter in the red), as predicted for cool,
  low-contrast spots; dLW significant in 1 star, H-alpha marginal in 4.
* Jeffers et al.: CRX correlates strongly with the spot-induced RV of EV Lac from Doppler imaging; removing that RV
  improves mass sensitivity by a factor of at least 3.
* NEID Sun, daily means (Ford et al. 2024, via `neid_solar_ford2024.md`): blue-minus-red chromatic RV lowers the
  RMS only from 2.11 to 2.03 m/s and follows long-term more than rotational variation.

## Limitations and failure cases reported

* About half of the active M dwarfs show no chromaticity; Tal-Or et al. list cancelling spot patterns, higher spot
  contrast and Zeeman broadening, which grows to the red (`zeeman_rv_reiners2013.md`). A flare on EV Lac moved all
  orders by about 50 m/s at unchanged CRX: not every activity signal is chromatic.
* Feng: more differential RVs add noise; one-hour binning altered both signal and noise; line-profile central moments
  correlated with RV at >= 0.5 m/s, but odd moments seemed to contain the Keplerian, so they are not planet-free.
* Both papers concern stars whose activity differs from the plage-dominated Sun.

## Planet-signal preservation

A pure Doppler shift cancels in any difference of chunk RVs, so differential RVs and CRX are planet-free to first
order (Feng's argument). Feng et al. fit Keplerians jointly with the noise model; neither paper runs injection tests.

## Relevance to NEID solar L2 data (librarian's remark)

* Physics: spot flux contrast falls towards the red; Zeeman broadening grows towards the red; convective-blueshift
  suppression in plage, the main solar term (plage about 90 % of jitter for slow rotators, Fischer et al. 2016), has
  no continuum-contrast lever and enters through line depth and formation height, which differ from order to order
  (`lbl_line_depth_cretignier2020.md`, `formation_temperature_rv.md`). The weak NEID result fits plage dominance.
* The instrument and atmosphere are chromatic too: NEID order precision degrades at both ends (low blue flux; fewer
  lines and more tellurics in the red, Lin et al. 2022); residual tellurics in red orders follow water vapour
  (`tellurics_and_microtellurics.md`); differential extinction should be larger in the blue, where atmospheric
  extinction is stronger (my inference; Lin et al. 2022 note that it changes line shapes, not just the RV). Regress the differential RVs on WVAPOR, airmass and hour angle before reading them as stellar.
* Noise budget (my arithmetic): 6 cm/s per epoch split into 9 equal-information groups gives about 18 cm/s per group
  and 25 cm/s per difference, comparable to the 0.20 m/s target; so use few, broad chunks (or PCA of the centred
  order-RV matrix, `serval_crx_dlw.md`) and choose their number by cross-validation, as Feng's 71-differential
  result warns.

## Newer cards (added 2026-12-23)

* 215 M dwarfs: `chromaticity_carmenes_jeffers2025.md`. Two line families with opposite spot response:
  `anticorrelated_line_families_larue2025.md`. In NEID data, RV differences across 530 nm carry a calibration
  step at the 2022 restart (`instrument_drifts_2023_2026.md`).
