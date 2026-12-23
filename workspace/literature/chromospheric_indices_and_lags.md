# Chromospheric indices as RV proxies: RV-index relations, what each index traces, lags and hysteresis

Kind of approach: activity indices (Ca II H&K, H-alpha, Na D, Ca IRT) as regressors; solar and HARPS FGK relations;
data-driven decomposition of the Ca II H&K profile.

## Citations

* Lovis, C., Dumusque, X., Santos, N. C., Bouchy, F., Mayor, M., Pepe, F., Queloz, D., Segransan, D., Udry, S. (2011).
  "The HARPS search for southern extra-solar planets. XXXI. Magnetic activity cycles in solar-type stars: statistics and
  impact on precise radial velocities." arXiv:1107.5325 (submitted to A&A; no journal version found in Crossref).
  (Full text read, selected sections.)
* Maldonado, J., Phillips, D. F., Dumusque, X., Collier Cameron, A., Haywood, R. D., Lanza, A. F., et al. (2019).
  "Temporal evolution and correlations of optical activity indicators measured in Sun-as-a-star observations." A&A 627,
  A118. arXiv:1906.03002. doi:10.1051/0004-6361/201935233. (Full text read, sections 3.4-4.)
* Cretignier, M., Pietrow, A. G. M., Aigrain, S. (2024). "Stellar surface information from the Ca II H&K lines - I.
  Intensity profiles of the solar activity components." MNRAS 527, 2940-2962. arXiv:2310.15926. (Abstract read.)
* Cretignier, M., Hara, N. C., Pietrow, A. G. M., Zhao, Y., Yu, H., Dumusque, X., Sozzetti, A., Lovis, C., Aigrain, S.
  (2024). "... II. Defining better activity proxies." MNRAS 535, 2562-2584. arXiv:2411.00557. (Full text read, main
  sections.)
* Meunier, N., Delfosse, X. (2009). "On the correlation between Ca and Halpha solar emission and consequences for stellar
  activity observations." A&A 501, 1103-1112. arXiv:0905.4037. (Abstract read.)
* Meunier, N., Lagrange, A.-M., Cuzacq, S. (2019). "Activity time series of old stars from late F to early K. IV.
  Limits of the correction of radial velocities using chromospheric emission." A&A 632, A81. arXiv:1911.05319.
  (Abstract read.)
* Other solar numbers: other g2 cards. Collier Cameron et al. (2019) has no RV-log R'HK analysis (checked).

## The findings in three sentences

Over the cycle the solar RV follows Ca II H&K closely and a linear index fit removes most of it, but on rotation
timescales the correlation is weak to moderate (Spearman 0.18-0.57). Ca II emission mixes plage, network and spot
contributions with chromospheric centre-to-limb behaviour, whereas the RV comes from photospheric CB suppression in large
regions, and the migration of activity belts makes the RV-index relation loop over the cycle (hysteresis). On the Sun
H-alpha is partly anti-correlated with Ca II at low activity, Na D is uncorrelated, and RV leads FWHM by about 1 d and
BIS by about 3 d, whereas no significant lag between RV and the S-index was found.

## Method and findings

| data | RV versus Ca II | source |
|---|---|---|
| 304 HARPS FGK stars, 7 yr | cycles cause up to about 25 m/s; sensitivity per unit of 10^5 R'HK (linear, not log): C_RV = 19.04 + 3.20e-2 T + 4.5e-6 T^2 + 17.8[Fe/H] + 24.3[Fe/H]^2 m/s, T = Teff - 5400 K; lower for cooler stars; Sun (A = 0.26) predicted 8.2 m/s semi-amplitude | Lovis |
| simulated Sun 1996-2002 | total RV vs Ca index r = 0.89 | Meunier, Desort & Lagrange 2010 |
| HARPS via Vesta, 2011 | Spearman 0.18-0.26 | Haywood 2016 |
| HARPS-N 2015-18 | Spearman 0.40 +- 0.03; stronger at higher activity | Maldonado |
| HARPS-N 2015-18 | R = 0.93 (30-day smoothed), 0.57 (short-term part) | Dumusque 2021 |
| HARPS-N 2015-25 | linear log R'HK fit: 2.95 -> 1.12 m/s daily, 0.44 m/s smoothed | Dumusque 2026 |
| NEID 2021-24 | Ca HK detrending 2.11 -> 1.39 m/s | `neid_solar_ford2024.md` |

What each index traces:
* S-index, cycle 24: 70 +- 12 % plage, 26 +- 12 % network, 4 +- 4 % spots, each with a distinct Ca II K core profile
  and centre-to-limb variation (Cretignier I). log R'HK follows the total filling factor including network (Spearman
  0.88), not the large-region coverage that drives the RV (Milbourne et al. 2019).
* Cretignier II, PCA/ICA of the H&K profile time series: in a three-component solar model the first component is close to
  plage; recovering the second needs continuum S/N > 200 at 4000 A, the third > 1000. On HARPS alpha Cen B: F1 tracks
  the S-index (R = 0.996); F2 (emission near the K1 minima, no cycle) fitted with F1 season by season cut RV rms by about
  30 % (2010-12) and the rotation signal 2.0 -> 1.0 (F1) -> 0.50 m/s (F1+F2) in the text (1.7 -> 1.2 -> 0.7 m/s in the
  figure caption). A third component was a ghost; fitting H and K jointly exposes such systematics.
* H-alpha: plage emission versus filament absorption sets the Ca-H-alpha correlation, which varies with timescale and
  cycle phase (Meunier & Delfosse 2009). On HARPS-N 2015-18, H-alpha, H-beta, H-gamma and He I are anti-correlated with
  S (|rho| 0.3-0.5), H-epsilon positively; H-delta and Na I D show no significant correlation (Maldonado).
* Ca IRT: no solar result in the sources read; on HD 26965 lagged Ca IRT detrending removed 57.6 % of rotation power
  (`neid_lbl_lag_depth_burrows2024.md`).

Lags and hysteresis:
* Rotation: RV leads FWHM by about 1 d and BIS by about 3 d (Collier Cameron et al. 2019); Haywood 2016 saw log R'HK
  shifted by "a few days" (not quantified); Maldonado (S vs RV) and Haywood 2022 (HMI RV, flux, S) found no significant
  lag; HD 26965: 4.7-6.7 d.
* Cycle: at a given Ca II level the RV differs between rising and declining phases, sign set by inclination (reversal
  about 60 deg from pole-on), from belt migration and different projection effects; seen in the Sun (Meunier et al.
  2019). Haywood 2022: loops between RV, S and |B| in cycle 24; phase-split fits help little.

## Data products needed

L2 indices; 3930-3970 A spectra with variances for profile proxies; epoch times.

## Reported performance

See above; index-only solar results stop at 1.1-1.4 m/s per day.

## Limitations and failure cases reported

* Ghosts contaminate Ca II H&K on HARPS/HARPS-N; NEID DRP v1.3 indices jump across the 2022 shutdown (Ford et al. 2024).
* Low core S/N; F2 has no physical interpretation; coefficients change between seasons.
* Lovis sensitivities come from sinusoidal cycle fits to RVs still containing planets.

## Planet-signal preservation

Indices are line-core fluxes, insensitive to sub-m/s shifts; leakage is by collinearity. A cycle-shaped index can absorb
long-period planets; season-by-season coefficients absorb anything slower than a season unless planets are fitted
jointly; lagged regressors widen the affected band. None of these papers injects planets.

## Relevance to NEID solar L2 data (librarian's remark)

Use linear R'HK (Lovis) and let the coefficient vary with activity level; NEID covers the rise to maximum, so the
hysteresis loop is not closed. The S-index showed no lag on the Sun, FWHM and BIS do (1-3 d), which daily sampling only
partly resolves. Check the S/N near 3934-3968 A in a 20-minute epoch before trying profile components. Give H-alpha a
free sign; Na D looks unpromising.

## Newer cards (added 2026-12-23)

* log R'HK flattens at the largest plage areas (`solar_center_to_limb_rv_palumbo2024.md`). Meridional flow
  adds a slow RV that Ca II does not follow (`convective_blueshift_plages_meunier2024.md`).
* He I D3 follows the magnetic flux better than the S-index in EXPRES solar spectra:
  `helium_d3_proxy_ellwarth2025.md`. Throughput drifts and index precision:
  `precision_floors_espresso_hpf_2025_2026.md`.
* HARPS-N solar equivalent widths with wide bands: H-alpha absorption weakens as the S-index rises while
  H-gamma strengthens, unlike the two indices here (`line_microvariability_sun_dravins.md`).
