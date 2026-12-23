# SDO/HMI magnetic proxies of solar RVs: unsigned flux, filling factors, size thresholds

Kind of approach: resolved-Sun (SDO/HMI) reconstruction and proxy studies. Not usable as input here; read for what
they say about which spectroscopic proxies are worth building.

## Citations

* Haywood, R. D., Collier Cameron, A., Unruh, Y. C., Lovis, C., Lanza, A. F., Llama, J., et al. (2016). "The Sun as a
  planet-host star: proxies from SDO images for HARPS radial-velocity variations." MNRAS 457, 3637-3651.
  arXiv:1601.05651. doi:10.1093/mnras/stw187. (Full text read.)
* Haywood, R. D., Milbourne, T. W., Saar, S. H., Mortier, A., Phillips, D., Charbonneau, D., Collier Cameron, A.,
  Cegla, H. M., Meunier, N., Palumbo, M. L. (2022). "Unsigned Magnetic Flux as a Proxy for Radial-velocity Variations
  in Sun-like Stars." ApJ 935, 6. arXiv:2005.13386. doi:10.3847/1538-4357/ac7c12. (Full text of arXiv v1 read.)
* Milbourne et al. (2019), ApJ 874, 107 (details in `physics_of_activity_rv.md`). (Full text read.)
* Milbourne, T. W., Phillips, D. F., Langellier, N., Mortier, A., Haywood, R. D., Saar, S. H., et al. (2021).
  "Estimating Magnetic Filling Factors from Simultaneous Spectroscopy and Photometry: Disentangling Spots, Plage, and
  Network." ApJ 920, 21. arXiv:2105.09113. doi:10.3847/1538-4357/ac1266. (Full text read.)
* Ervin, T., Halverson, S., Burrows, A., Murphy, N., Roy, A., Haywood, R. D., et al. (2022). "Leveraging Space-based Data from the Nearest Solar-type Star to Better Understand
  Stellar Activity Signatures in Radial Velocity Data." AJ 163, 272. arXiv:2204.09014. doi:10.3847/1538-3881/ac67e6.
  (Full text read.)

## The findings in three sentences

The intensity-weighted, disc-averaged unsigned line-of-sight flux |B_obs| follows activity RVs much better than Ca II
H&K or photometry, because both are dominated by plage CB suppression and both are foreshortened alike. The mapping is
not one-to-one: network regions carry flux but little rotational RV, spot flux-blocking RV is antisymmetric and
uncorrelated with |B_obs|, and over the cycle RV, |B_obs| and Ca II show hysteresis. Even with perfect resolved-Sun
information the residuals stay at 0.56-1.2 m/s.

## Method and findings

1. HMI images (one Fe I 6173 A line, six spectral points) are corrected for spacecraft motion, rotation and limb
   darkening; pixels are classed quiet, plage, network or spot by field and intensity thresholds (Hobbs et al. 2026,
   following these papers: |B| > 24 G, I > 0.89 I_quiet for faculae) and a 20-microhemisphere area cut.
2. Basis velocities: dv_conv (velocity of magnetic pixels relative to quiet Sun) and dv_phot (rotation times brightness
   contrast); RV model `RV = A dv_phot + B dv_conv + RV0`. Fitted B = 1.85 +- 0.27 (HARPS 2011), 0.93 +- 0.11
   (HARPS-N 2015-18), 1.42 +- 0.11 (NEID 2020-21): the single-line HMI signal must be rescaled per instrument and epoch.
3. Proxy: `|B_obs| = sum(|B_ij| I_ij) / sum(I_ij)`; linear model `RV = alpha |B_obs|/<|B_obs|> + RV0`, optionally plus
   an FF' term from irradiance.
4. Milbourne et al. 2021 invert the problem: S-index plus total irradiance give f_spot, f_plage, f_network (blackbody
   contrasts; the HMI-based fit gives dT_plage = 32 +- 1 K, dT_network = 79 +- 2 K) via a linear method or a small
   neural network; then `RV = A f_spot df_spot/dt + B f_spot + C f_plage + D f_network + RV0`. Fits give C > D; the
   network term is consistent with zero with the neural-network estimates.

## Data products needed

Resolved SDO images (not allowed here); for substitutes see the remark.

## Reported performance

* Haywood 2016 (HARPS spectra of sunlight off Vesta, 98 exposures over 37 nights, late 2011, near maximum): RV vs
  |B_obs| Spearman 0.80 and dv_conv vs |B_obs| 0.87 (second half of the run); RV vs log R'HK only 0.18-0.26.
* Haywood 2022 (8 years of HMI-derived RVs, cycle 24; note: the RVs are reconstructed from HMI, not measured by a
  spectrograph): R = 0.92 with |B_obs|, 0.75 with S-index, 0.46 with irradiance; linear |B_obs| model 2.33 -> 0.89 m/s
  (62 %); 0.56 m/s in a quiet 600-day stretch, 1.02 m/s in an active one; +FF' 0.85 m/s; separate rising/declining-phase
  coefficients 0.83 m/s; no significant time shift between RV, |B_obs| and S-index.
* Milbourne 2021 (HARPS-N): estimated filling factors cut RV rms 1.64 -> 1.02 m/s, a further 0.41 m/s (quadrature)
  beyond traditional indicators; a network fed S-index and irradiance gives 0.96 m/s on held-out data, HMI filling
  factors 0.91 m/s.
* Ervin 2022 (NEID commissioning, Dec 2020 - May 2021, solar minimum; facular coverage 1.5-3 %, spots <= 0.026 %): NEID
  RV rms 0.8 m/s; HMI dv_conv rms 0.62 m/s, dv_phot 0.06 m/s; good-weather days: Spearman 0.43 between NEID RV and
  |B_obs|, 0.29 with the HMI model RV; linear |B_obs| detrending about 80 -> 60 cm/s (text; the figure caption says
  65); CCF area and contrast correlate with |B_obs| at about 0.5 (area negatively); depth-split and Wise et al. masks
  show no stronger link to |B_obs|.

## Limitations and failure cases reported

* At cycle maximum the |B_obs| model leaves smooth rotational residuals: spot flux-blocking RV and |B_obs| are
  uncorrelated (R = 0.08); FF' needs photometry and removes little.
* Unmodelled: Evershed and moat flows, inflows, sub-pixel flows, Zeeman broadening, meridional circulation.
* HMI velocities drift beyond a few days; thresholds change the filling factors.
* Hysteresis over the cycle (Appendix A of Haywood 2022; see `chromospheric_indices_and_lags.md`).
* Milbourne 2021 needs simultaneous photometry; Ervin 2022 covers five low-activity months only.

## Planet-signal preservation

Haywood 2022 injected circular planets (P = 300.38 d; K = 0.5, 0.3, 0.1 m/s) into the HMI RVs sampled six months per
year (1456 daily points) and fitted Keplerian + |B_obs| model jointly (MCMC, 0.9 m/s effective noise): K = 0.5 and
0.3 m/s recovered within 1 sigma (periods biased low by up to 3 sigma); K = 0.1 m/s not recovered, the preferred solution
being a 335-d, 0.3 m/s activity signal. RV and |B_obs| both show significant 200-400 d power, so a single regressor
can still alias long-period planets.

## Relevance to NEID solar L2 data (librarian's remark)

Spectroscopic stand-ins, by strength of evidence: (1) a Zeeman-broadening estimate of unsigned flux,
`zeeman_unsigned_flux_lienhard2023.md` (r = 0.91 with HMI flux over three years); (2) facular line-depth features such
as Fe I 4376/4377 A (`spectral_ratio_indicators.md`); (3) Ca II H&K profile components
(`chromospheric_indices_and_lags.md`); (4) CCF area and contrast (Ervin 2022), which also follow the slowly varying
network (Collier Cameron et al. 2019). Lessons: weight large regions over network, add a separate spot term, let
coefficients change with cycle phase, expect about 0.5 m/s from a flux proxy alone. Single 20-minute epochs keep the
magnetoconvection noise that Haywood 2022 put at 1.1 m/s rms for daily sampling (citing Meunier et al. 2015).

## Newer cards (added 2026-12-23)

* Velocities per region type and limb angle: `solar_center_to_limb_rv_palumbo2024.md`. The choice of plage map
  alone moves the scatter of HARPS-N minus model from 0.91 to 1.40 m/s (`faculae_mhd_rv_kroll2026.md`).
