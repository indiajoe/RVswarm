# Literature library — stellar-activity mitigation in extreme-precision RVs

57 cards, built in two steps:

* **2026-11-15**, by the first trial's librarian, on two of the eight topics in `config/swarm.yaml`: 28 cards on
  CCF-shape methods and on line-by-line, line-selection, formation-depth and Zeeman-line methods.
* **2026-11-21**, added at the human maintainers' request to cover the other six topics: 29 cards on the physics
  of solar activity RVs and magnetic proxies; chromospheric and chromatic indicators and their lags; time-domain
  models (FF', Gaussian processes, frequency-domain diagnostics); pixel-level data-driven and machine-learning
  models; granulation, supergranulation and oscillations; instrument, tellurics and the solar feeds; benchmarks,
  challenges and reviews. Written by Claude with web access to arXiv, ADS, Crossref and journal pages.

Every card has the same sections: citations; the idea; the algorithm; data products; reported performance;
limitations; planet-signal preservation; relevance to NEID solar L2 data. Each card says whether the full text or
only the abstract was read and marks what was not verified. Sentences labelled "my remark", "my arithmetic", "my
inference" or "librarian's remark" are the librarians' own, not claims of the cited papers. All sources are
published articles or public arXiv preprints.

Where to start: what moves the solar RV (`physics_of_activity_rv.md`, `sdo_magnetic_flux_proxies.md`); what is
left in one 20-minute epoch (`granulation_supergranulation_rv.md`); what has been done on NEID solar data
(`neid_solar_ford2024.md`, `aestra_ii_neid_sun.md`, `lbl_iterative_datadriven.md`, `neid_solar_feed.md`).

## 1. Physics of solar activity RVs (background, no correction method)

| card | one line |
|---|---|
| [physics_of_activity_rv.md](physics_of_activity_rv.md) | Saar & Donahue 1997; Meunier et al. 2010 (two papers); SOAP 2.0; Milbourne et al. 2019: suppression of convective blueshift in plage dominates (simulated cycle-23 rms 2.38 m/s against 0.33 m/s for the flux effect); regions below 20 microhemispheres add little rotational RV; a plage FWHM excursion exceeds 3x its RV excursion. |
| [sdo_magnetic_flux_proxies.md](sdo_magnetic_flux_proxies.md) | Haywood et al. 2016, 2022; Milbourne et al. 2019, 2021; Ervin et al. 2022 (NEID): unsigned magnetic flux tracks RV (R = 0.92; 2.33 -> 0.89 m/s on HMI-modelled RVs) but leaves 0.56-1.02 m/s; spots and network break the mapping; K = 0.1 m/s at 300 d not recovered. External data: read it for which spectroscopic proxies are worth building. |
| [activity_simulators.md](activity_simulators.md) | SOAP 2.0, SOAP-GPU (2023, 2025), StarSim, Gilbertson et al. 2020: what each models and omits (granulation, supergranulation, instrument); SDO-driven spectra match HARPS-N RVs to 0.78-0.91 m/s. |

## 2. CCF shape: shift-invariant representations + regression

| card | one line |
|---|---|
| [scalpels.md](scalpels.md) | Collier Cameron et al. 2021: SVD of the CCF autocorrelation function (translation-invariant); project RVs out of the leading time-domain vectors; simultaneous planet fit. HARPS-N Sun 1.76 -> 1.25 m/s. |
| [fiesta.md](fiesta.md) | Zhao & Tinney 2020; Zhao, Ford & Tinney 2022: per-Fourier-mode RVs of the CCF minus the bulk RV, and mode amplitudes, as multi-scale shape indicators; PCA + Lasso (+ lags). HARPS-N Sun 1.89 -> 0.94 m/s. |
| [dcpca.md](dcpca.md) | Davis et al. 2017; Jones et al. 2017/2022: project out the template-derivative (Doppler) direction, PCA of the rest; scores as indicators. NEID Sun (CCF variant) 2.11 -> 1.30 m/s. |
| [hermite_gaussian_hgrv_safe.md](hermite_gaussian_hgrv_safe.md) | Holzer et al. 2021 (HGRV, SAFE); Ford et al. 2024 (DCGHA): shift = first Hermite-Gaussian term, shape = the other low orders; F-test detector; Gauss-Hermite CCF features. |
| [ccf_neural_regression.md](ccf_neural_regression.md) | de Beurs et al. 2022: ridge / dense / CNN regression of activity RV on re-centred residual CCFs, no timing. HARPS-N Sun 1.85 -> 1.11 m/s; linear = CNN. |
| [ccf_nn_indicators_mcwilliam2026.md](ccf_nn_indicators_mcwilliam2026.md) | McWilliam et al. 2026: the same CNN on six years of HARPS-N solar CCFs plus indicators: test set 1.471 -> 0.955 (CCF only) -> 0.933 m/s; spectrum-derived extras add at most about 2 %; external SDO flux and irradiance give 0.86 m/s; K = 0.40 m/s at 400 d recovered as 0.39. |

## 3. CCF shape: scalar indicators

| card | one line |
|---|---|
| [bisector_asymmetry_indicators.md](bisector_asymmetry_indicators.md) | Queloz et al. 2001 (BIS); Boisse et al. 2011 (V_span, rotation harmonics); Figueira et al. 2013 (bi-Gaussian, V_asy); Lanza et al. 2018 (kernel regression). The classical baseline. |
| [skew_normal_ccf.md](skew_normal_ccf.md) | Simola et al. 2019: skew-normal CCF fit gives RV, width and skewness in one fit; five-term linear activity model; 10-15 % gains. |

## 4. Between CCF and spectrum

| card | one line |
|---|---|
| [shell_pca.md](shell_pca.md) | Cretignier, Dumusque & Pepe 2022: bin flux differences in (flux, flux-gradient) space; PCA orthogonalised against the analytic Doppler shell; time-domain decorrelation. Alpha Cen B 2.44 -> 1.73 m/s. |
| [shell_cnn_zhao2024.md](shell_cnn_zhao2024.md) | Zhao, Y. et al. 2024: CNN on Doppler-free shells predicting RV, FWHM and BIS jointly; cross-validated. HARPS-N Sun (after YARARA) 0.82 -> 0.66 m/s; 0.2 m/s detection threshold. |
| [serval_crx_dlw.md](serval_crx_dlw.md) | Zechmeister et al. 2018: chromatic index (slope of order RVs vs ln lambda) and differential line width (second-derivative projection of residuals). |

## 5. Line-by-line RV extraction frameworks

| card | one line |
|---|---|
| [lbl_dumusque2018.md](lbl_dumusque2018.md) | Dumusque 2018: per-line template-matching RVs; lines insensitive to activity give 1.6x lower activity signal at 1.9x the photon noise (Alpha Cen B). |
| [lbl_artigau2022.md](lbl_artigau2022.md) | Artigau et al. 2022: lines = intervals between template maxima; mixture-model robust mean per epoch; per-line second-derivative width indicator. |
| [lbl_iterative_datadriven.md](lbl_iterative_datadriven.md) | Pandey et al. 2026 (FLARES): greedy, metric-guided elimination of lines on 383 NEID solar days: 2.01 m/s (all lines) -> 1.12 m/s (24 lines), in-sample, no injection test; 24 lines would carry about 0.75 m/s of photon noise per 20-min epoch (librarian's arithmetic). |
| [pairwise_gp_rajpaul2020.md](pairwise_gp_rajpaul2020.md) | Rajpaul, Aigrain & Buchhave 2020: template-free pairwise GP alignment of spectra in sub-order chunks; data-driven rejection of contaminated chunks. HD 127334 1.77 -> 1.21 m/s. |
| [yarara.md](yarara.md) | Cretignier et al. 2021, 2023: flux-domain cleaning of spectral time series; PCA on line-by-line RVs centred across lines; Keplerians fitted jointly. Documents a 50 % planet-absorption failure and its cure. |

## 6. Line selection and line-strength indicators

| card | one line |
|---|---|
| [activity_sensitive_line_lists.md](activity_sensitive_line_lists.md) | Wise et al. 2018; Ning et al. 2019 (not read); Thompson et al. 2017, 2020: lines whose core flux tracks activity; "pseudo-emission" in relative spectra tracks faculae on the Sun. |
| [spectral_ratio_indicators.md](spectral_ratio_indicators.md) | Costes et al. 2026; Hobbs et al. 2026: features in active/quiet ratio spectra; feature amplitude + velocity regressors give Alpha Cen B seasonal rms 0.9-1.1 m/s against 1.8-2.9 m/s with log R'HK (in-sample); Fe I 4377 A (vacuum) tracks the SDO facular filling factor (R 0.59-0.93); planets of >= 5 m/s partly absorbed. |
| [depth_metric_siegel2022.md](depth_metric_siegel2022.md) | Siegel et al. 2022: weighted mean normalised depth of the 5 % most activity-sensitive lines; used in FF'/GP models. Alpha Cen B 2.67 -> 1.02 m/s. |
| [lsd_line_selection_bellotti2022.md](lsd_line_selection_bellotti2022.md) | Bellotti et al. 2022: selection by depth / wavelength / Lande factor gives < 10 %; random sub-mask search gives > 50 % (M dwarfs); injected planets partly attenuated. |
| [lbl_activity_lines_mdwarfs_lafarga2023.md](lbl_activity_lines_mdwarfs_lafarga2023.md) | Lafarga et al. 2023: classify lines by correlation of line RV with total RV, BIS, CRX; inactive-line RVs cut scatter 2-5x in active M dwarfs; lists do not transfer between stars. |
| [telluric_and_activity_lines_lisogorskyi2019.md](telluric_and_activity_lines_lisogorskyi2019.md) | Lisogorskyi, Jones & Feng 2019: water-line proxy vs per-order RVs exposes telluric bias; 345 activity-sensitive lines in Alpha Cen B. |

## 7. Formation depth / formation temperature / convective blueshift

| card | one line |
|---|---|
| [lbl_line_depth_cretignier2020.md](lbl_line_depth_cretignier2020.md) | Cretignier et al. 2020: activity RV amplitude scales with inverse line depth; shallow-minus-deep RV as a planet-free proxy. Alpha Cen B 3.12 -> 1.42 (one proxy) -> 0.84 m/s (two). |
| [formation_temperature_rv.md](formation_temperature_rv.md) | Al Moulla et al. 2022, 2024: RVs of line segments binned by synthesis-derived formation temperature; hot and cool bins respond with opposite sign. |
| [convective_blueshift_two_linesets_meunier2017.md](convective_blueshift_two_linesets_meunier2017.md) | Meunier et al. 2017: two line sets, two unknowns (convective and photometric RV); Miklos et al. 2020: fails on HARPS-N solar-minimum data. |
| [neid_lbl_lag_depth_burrows2024.md](neid_lbl_lag_depth_burrows2024.md) | Burrows et al. 2024: NEID line-by-line RVs of HD 26965; indicators lag RV by 5-7 d; depth-dependent line RV amplitudes. |

## 8. Zeeman-sensitive lines

| card | one line |
|---|---|
| [zeeman_rv_reiners2013.md](zeeman_rv_reiners2013.md) | Reiners et al. 2013: apparent RV from Zeeman broadening scales as f (B lambda)^2; about 1 kG spot fields rival 1000 K contrasts; grows to the red. |
| [zeeman_unsigned_flux_lienhard2023.md](zeeman_unsigned_flux_lienhard2023.md) | Lienhard et al. 2023 (+ MM-LSD 2022): fit a second-derivative-shaped residual weighted by d (lambda g_eff)^2 over ~4000 lines -> proxy of unsigned magnetic flux; r = 0.91 with SDO flux, 0.78 with RV over 3 yr. |

## 9. Chromospheric and chromatic indicators; time lags

| card | one line |
|---|---|
| [chromospheric_indices_and_lags.md](chromospheric_indices_and_lags.md) | Lovis et al. 2011; Maldonado et al. 2019; Cretignier et al. 2024 I-II; Meunier & Delfosse 2009; Meunier et al. 2019: solar RV vs Ca II R = 0.93 over the cycle but Spearman 0.18-0.57 on rotation timescales; S-index 70 % plage, 26 % network; H-alpha partly anti-correlated; hysteresis over the cycle; H&K profile components cut an Alpha Cen B rotation signal 2.0 -> 0.5 m/s. |
| [chromatic_rv_indicators.md](chromatic_rv_indicators.md) | Feng et al. 2017: RV differences between order groups as planet-free regressors, fitted jointly with Keplerians; Tal-Or et al. 2018: RV-CRX anti-correlation in 10 of 31 active M dwarfs (spots); NEID Sun: chromatic RV lowers the daily rms only 2.11 -> 2.03 m/s (plage is hardly chromatic). |
| [time_lagged_indicator_regression.md](time_lagged_indicator_regression.md) | Solar RV leads FWHM by about 1 d and BIS by about 3 d (Collier Cameron et al. 2019), log R'HK by 1.5 +- 0.5 d (Hara et al. 2022); explicit-lag, derivative and multi-output-GP remedies; no solar RMS or injection test of a lag model published. |

## 10. Time-domain models: FF', Gaussian processes, frequency-domain diagnostics

| card | one line |
|---|---|
| [ffprime.md](ffprime.md) | Aigrain et al. 2012: RV = a F F' + b F^2 from one flux-like series; on the Sun the convective F^2 term dominates (2.40 vs 0.41 m/s, Haywood et al. 2016) and the FF' term adds little (0.89 -> 0.85 m/s); here F must be a spectroscopic proxy. |
| [multidimensional_gp.md](multidimensional_gp.md) | Rajpaul et al. 2015: one latent GP and its derivative shared by RV and indicators; pyaneti II, GLOM, S+LEAF 2, GP regression networks; K = 0.28 m/s recovered in SOAP tests; HARPS-N Sun 1.93 -> 1.03-1.18 m/s jointly, 0.69 m/s RV-only (absorbs signal). Planet-safe variant: predict the activity RV from the indicators alone. |
| [quasi_periodic_gp.md](quasi_periodic_gp.md) | Haywood et al. 2014 QP kernel; celerite; Nicholson & Aigrain 2022; Langellier et al. 2021: HARPS-N Sun 1.65 -> 1.14 m/s in-sample, 5 sigma only for K > 1 m/s at 100-500 d. Subtracting a GP mean conditioned on the RVs also removes planets near P_rot, its harmonics and beyond about 150 d (librarian's inference). |
| [frequency_domain_diagnostics.md](frequency_domain_diagnostics.md) | RV-indicator coherence, stacked BGLS, apodised sine periodogram, l1 periodogram, false inclusion probability: tests of whether a periodicity is activity and whether a correction keeps planets; free noise models beat indicator-fixed ones (418 vs 510 errors per 1000 systems). |

## 11. Pixel-level data-driven and machine-learning models of spectra

See also `dcpca.md`, `yarara.md`, `shell_pca.md` and `shell_cnn_zhao2024.md`.

| card | one line |
|---|---|
| [wobble.md](wobble.md) | Bedell et al. 2019: per-order log-flux model = shifted stellar template + airmass-scaled low-rank tellurics, all learned from the data; a Doppler extractor with a time-invariant star (no activity correction); star/telluric separation needs barycentric spread the Sun lacks. |
| [ssof_gilbertson.md](ssof_gilbertson.md) | Gilbertson et al. 2026 (SSOF, NEID): wobble successor with LSF, GP priors and a Doppler-orthogonal stellar basis; photon-limited errors 2-6x below the NEID CCF pipeline; activity reduced, not removed; a 5+5-component model partly absorbed a real planet (HD 3651 b). |
| [aestra.md](aestra.md) | Liang, Winn & Melchior 2024: auto-encoder latent + RV network trained on +-3 m/s augmentation shifts + latent-neighbour zero point; simulations only: 3.38 -> 0.46 m/s (N = 1000), 0.73 m/s at N = 100. |
| [aestra_ii_neid_sun.md](aestra_ii_neid_sun.md) | Liang et al. 2026 (preprint): AESTRA on ~29,000 NEID solar exposures; latent -> MLP activity RV fitted jointly with candidate sinusoids; 238 of 500 injections (2.5-400 d, K 0.1-0.7 m/s) recovered at zero false positives against 9 for indicator detrending, 13 of them with K < 0.3 m/s; no corrected-RV RMS reported. |
| [vision_transformer_detection.md](vision_transformer_detection.md) | Gavankar et al. 2026: a ViT classifies 100-epoch stacks of depth-binned NEID solar CCFs with injected Keplerians into period and K bins; about twice the Lomb-Scargle success below 1 m/s; period accuracy 86 % (shuffled) vs 54 % (time-ordered); a detector, not a correction. |

## 12. Granulation, supergranulation and oscillations

| card | one line |
|---|---|
| [granulation_supergranulation_rv.md](granulation_supergranulation_rv.md) | Al Moulla et al. 2023; O'Sullivan et al. 2025; Lakeland et al. 2024: solar granulation 0.31-0.37 m/s (knee about 45-55 min), supergranulation 0.68-0.89 m/s (knee 0.55-1.6 d, changing over the cycle); per 20-min epoch 0.22-0.29 and 0.66-0.89 m/s remain (librarian's arithmetic). |
| [supergranulation_detectability_meunier.md](supergranulation_detectability_meunier.md) | Meunier et al. 2015; Meunier & Lagrange 2019, 2020: simulated supergranulation 0.28-1.12 m/s, about 0.7 m/s survives 1-h bins; a 1 Earth-mass planet at 300 d is measured with 45-62 % mass scatter from 320 points; no correction known. |
| [oscillations_and_observing_strategy.md](oscillations_and_observing_strategy.md) | Dumusque et al. 2011; Chaplin et al. 2019; Luhn et al. 2023, 2026; NEID/KPF: about 10 min of integration handles solar p-modes (<= 0.07 m/s left per 20-min epoch); only several visits per day average granulation down; one epoch per day leaves white convective noise. |
| [magnetoconvection_simulations.md](magnetoconvection_simulations.md) | Cegla et al. 2013, 2018, 2019; Frame et al. 2025, 2026: EW, tuned bisectors and V_asy remove 50-70 % of the granulation RV without noise, only 8-11 % with 1000 lines at S/N 1000; R = 70,000 halves the bisector gains. |
| [granulation_line_sensitivity.md](granulation_line_sensitivity.md) | Palumbo et al. 2024 (GRASS II); Sowmya et al. 2025: per-line bisector diagnostics of granulation, recoverable only by binning similar lines; <= 30 % predicted gain; neutral vs ionised lines respond differently. |
| [granulation_sensitivity_and_line_formation.md](granulation_sensitivity_and_line_formation.md) | Sowmya et al. 2025; Vasilyev et al. 2026; Palumbo 2025: neutral lines vary in strength, ionised lines in position; Fe II jitter rises with formation temperature; formation temperatures biased by up to hundreds of K if disc-centre intensity replaces flux; no RV gain quantified. |
| [granulation_gp_and_temperature_binned_rvs.md](granulation_gp_and_temperature_binned_rvs.md) | Anna John et al. 2025; Al Moulla 2025 (ARVE); O'Sullivan & Aigrain 2024; Sulis et al. 2023: granulation GP kernels need minute cadence; RVs from intermediate-formation-temperature lines scatter least and keep planets exactly. |

## 13. Instrument, tellurics and the solar feeds

| card | one line |
|---|---|
| [neid_solar_feed.md](neid_solar_feed.md) | Lin et al. 2022; Zhao et al. 2023 (ESSP III); Rubenzahl et al. 2023: NEID solar-feed design; commissioning daily rms 0.66 m/s (good days) / 0.41 m/s (best); calibration eras (2022 fire, 2024 etalon pause); instruments agree to 15-40 cm/s within a day; HARPS-N vs NEID daily means 1.3 m/s rms (0.79 m/s after a 100-d running mean). |
| [harpsn_solar_telescope_lessons.md](harpsn_solar_telescope_lessons.md) | Dumusque et al. 2015, 2021, 2026; Collier Cameron et al. 2019: differential extinction 2-3 m/s over a day, FWHM correction for the apparent v sin i, cloud filter, instrument systematics; an index fit leaves 1.1 m/s daily, 0.41 m/s 30-d smoothed over a decade. |
| [tellurics_and_microtellurics.md](tellurics_and_microtellurics.md) | Cunha et al. 2014; Wang et al. 2022; Leet et al. 2019 (SELENITE): micro-telluric bias up to 0.5-1 m/s in G-star simulations; 0.02-0.03 m/s over the NEID band after ideal correction, but 0.45 / 0.97 m/s uncorrected in R / I; residuals coherent with water vapour, airmass and barycentric velocity. |

## 14. Benchmarks, challenges and reviews

| card | one line |
|---|---|
| [neid_solar_ford2024.md](neid_solar_ford2024.md) | Ford et al. 2024: NEID solar daily means, 2.11 m/s raw; Ca HK 1.39, BIS 1.66, DCPCA 1.30, FIESTA 1.03, DCGHA 1.29, SCALPELS 0.277 in-sample / 0.34-0.51 m/s out-of-sample. No injection test. |
| [essp_comparison_zhao2022.md](essp_comparison_zhao2022.md) | Zhao, L. et al. 2022: 22 methods on EXPRES data; none reliably sub-m/s on active stars; methods disagree on what they remove. |
| [rv_fitting_challenge.md](rv_fitting_challenge.md) | Dumusque 2016, 2017: reliable recovery needs K/N >= 7.5; Bayesian moving-average model best. PLATO RV data challenge (Cretignier et al. 2026) on HARPS-N solar spectra: no team within 10 % on K (most 20-25 %); reliability boundary 0.30 m/s up to 80 d, about 0.8 m/s at 400 d. |
| [reviews_and_roadmaps.md](reviews_and_roadmaps.md) | Fischer et al. 2016; Crass et al. 2021; Meunier 2021; Hara & Ford 2023: stellar variability is the main obstacle; granulation 0.4-0.8 and supergranulation 0.3-1.1 m/s rms; validate with spectrum-level injection and block cross-validation, not by RMS. |

## Headline solar numbers collected in one place (RMS, m/s)

| data | raw | best reported | method | caveat |
|---|---|---|---|---|
| HARPS-N Sun, daily 15 min, 5 yr | 1.76 | 1.25 | SCALPELS | in-sample; 1.08 with whole-day means |
| HARPS-N Sun, daily, 3 yr | 1.89-2.00 | 0.94 | FIESTA + long/short split + lags | in-sample; no injection test |
| HARPS-N Sun, daily, 3 yr | 1.85 | 1.11 | linear or CNN on residual CCF | cross-validated |
| HARPS-N Sun, daily, 6 yr | 1.47 | 0.93 | CNN on re-centred CCF + CCF moments | test set (percentile scatter); 0.86 with external SDO flux + irradiance |
| HARPS-N Sun, daily, 8.5 yr, YARARA-cleaned | 0.82 | 0.66 | shell CNN | cross-validated |
| HARPS-N Sun, daily, 10 yr | 2.95 | 1.1 (0.41 after 30-d smoothing) | linear Mg II or log R'HK fit | in-sample; cycle-scale only |
| HARPS-N Sun, daily, about 800 d | 1.65 | 1.14 | quasi-periodic GP | in-sample |
| HARPS-N Sun, daily, 2015-2018 | 1.93 | 1.03-1.18 | GP regression network with one indicator | in-sample |
| NEID Sun, daily means (>= 75 exposures), 3.5 yr | 2.11 | 0.277 | SCALPELS, 10 features | in-sample; 0.34-0.51 out-of-sample; about 0.4 with <= 1 h per day |
| NEID Sun, daily, 383 days 2021-2025 | 2.01 | 1.12 | 24 lines chosen by FLARES | in-sample; no injection test |
| HMI-modelled solar RVs, cycle 24 | 2.33 | 0.89 | unsigned magnetic flux | model RVs from external data |

No published result reaches 0.20 m/s on solar data with planet preservation demonstrated.

## Noise left in one 20-minute epoch (librarian's arithmetic)

From the published HARPS / HARPS-N power spectra and kernels (`granulation_supergranulation_rv.md`,
`oscillations_and_observing_strategy.md`), for one 16-frame, about 20-minute NEID epoch, before any activity,
instrument or telluric term:

| component | m/s per epoch |
|---|---|
| photon noise | 0.06 |
| p-mode oscillations | <= 0.07 |
| granulation | 0.22-0.29 |
| supergranulation | 0.66-0.89 |
| total | 0.70-0.94 |

Epochs a day apart are nearly uncorrelated in these terms, so time-domain models cannot remove them; only
information inside each epoch's spectrum can. Reaching 0.20 m/s per epoch therefore means removing most of the
supergranulation from single spectra, which no published method does, and no spectroscopic supergranulation
indicator is known. These amplitudes are in tension with the 0.34-0.51 m/s out-of-sample result of Ford et al.
(2024) on NEID daily means: either the HARPS-N amplitudes are inflated by instrument terms, or CCF shape carries
part of the supergranulation signal. This can be tested on our data. Note that this noise does not enter the
transfer gate, which is measured on the difference between outputs with and without the injected planets on the
same data (`ALGORITHM_INTERFACE.md`, section 6); it limits the RMS.

## Open problems that the literature itself identifies

1. **Signals with no shape signature.** After shape-based cleaning, residuals of 0.3-1.2 m/s remain and are
   attributed to granulation and supergranulation (Collier Cameron et al. 2021; de Beurs et al. 2022; Ford et al.
   2024; Zhao, Y. et al. 2024; McWilliam et al. 2026: 0.84-0.99 m/s with wavelength-solution drift). Meunier &
   Lagrange (2019) judge the line distortions of supergranulation probably too small to use; O'Sullivan et al.
   (2025) call for direct supergranulation indicators. Line-shape diagnostics of granulation work in noise-free
   simulations (50-70 %) but give below about 10 % with realistic noise (Cegla et al. 2019; Frame et al. 2026); the
   line-level gain is predicted to be at most about 30 % (Palumbo et al. 2024). YARARA V2 adds that a non-Doppler
   effect can also have a pure-shift component that shape methods cannot see.
2. **A floor near 0.5-1 m/s even with resolved-Sun information.** HMI-based models leave 1.21 m/s (Milbourne et al.
   2019) and 0.56-1.02 m/s (Haywood et al. 2022); SDO-driven simulated spectra match HARPS-N to 0.78-0.91 m/s
   (Zhao et al. 2025); GP regression stalls at 1.14 m/s (Langellier et al. 2021). The causes named are
   supergranulation, unmodelled flows (Evershed, moat, inflows), Zeeman broadening and the instrument.
3. **Planet preservation is rarely measured, and time-domain decorrelation does absorb planets.** YARARA V2 lost half
   of a 122-day planet with 13 regressors on 380 epochs; shells lost up to 13 %; de Beurs et al. recovered an
   injected K 30 % high; a complex SSOF model partly removed a real planet; the unsigned-flux model could not recover
   K = 0.1 m/s at 300 d (Haywood et al. 2022); in the RV fitting challenge flexible noise models absorbed planets
   near the rotation period and drift polynomials absorbed long periods; Ford et al. (2024) and FIESTA II have no
   injection test. The recurring recommendation is to fit planets and the nuisance model simultaneously, and
   methods without such a fit understate their K errors (Cretignier et al. 2026).
4. **In-sample versus out-of-sample.** SCALPELS on NEID: 0.277 m/s in-sample, 0.34-0.51 m/s on disjoint data (Ford
   et al. 2024); FLARES selects and evaluates on the same days; a ViT drops from 86 % to 54 % accuracy when
   validation respects time order (Gavankar et al. 2026); McWilliam et al. chose their best model on data including
   the training days. Cross-validation must split by blocks of days, not single epochs (Hara & Ford 2023).
5. **Methods disagree with each other.** The ESSP found poorly correlated corrections between methods on EXPRES
   stars; Ford et al. (2024) found highly correlated corrections among four CCF methods on NEID solar data. What
   each method removes, and whether it is stellar, is not established.
6. **Time lags of unclear origin.** On the Sun the RV leads FWHM by about 1 d and BIS by about 3 d (Collier Cameron
   et al. 2019) and log R'HK by 1.5 +- 0.5 d (Hara et al. 2022), but Maldonado et al. (2019) found no significant
   lag between the S-index and the RV, and SDO-based RV, flux and S-index show none (Haywood et al. 2022). On
   HD 26965 the indicators lag by 4.7-6.7 d (Burrows et al. 2024). Lag models need dense sampling; none has been
   tested at sub-m/s on the Sun.
7. **Non-stationarity over the cycle.** RV against S-index and magnetic flux shows hysteresis between the rising
   and declining phases (Meunier et al. 2019; Haywood et al. 2022); coefficients change from season to season
   (Cretignier et al. 2024; Costes et al. 2026); correlations strengthen with activity (Maldonado et al. 2019); the
   supergranulation time-scale changes about threefold over the cycle (O'Sullivan et al. 2025). NEID 2021-2025
   covers the rise to the maximum of cycle 25.
8. **Spots and network.** The flux-blocking RV of spots is antisymmetric in time and uncorrelated with plage proxies;
   FF' needs photometry (Haywood et al. 2022; Milbourne et al. 2021); the simulated spot-plus-plage flux term
   reaches about 0.4 m/s at high activity (Meunier et al. 2010). The network carries magnetic flux and Ca II
   emission but little rotational RV, and a proxy that weights large regions is missing (Milbourne et al. 2019;
   Cretignier et al. 2024).
9. **Instrumental and observational signals share the shape space.** Focus changes, cryostat warm-ups, lamp
   changes, the annual and semi-annual modulation of the apparent solar line width, a -0.24 m/s per hour intra-day
   slope on NEID, differential extinction (2-3 m/s over a day on HARPS-N), micro-tellurics coherent with water
   vapour and barycentric velocity (one-year systematics up to 58 cm/s on ESPRESSO), calibration eras and a
   1.3 m/s rms HARPS-N - NEID trend all appear in the same components as activity (Collier Cameron et al. 2019,
   2021; Zhao et al. 2022, 2023; Lienhard et al. 2023; Ford et al. 2024; Lisogorskyi et al. 2019; Allart et al. 2022;
   Dumusque et al. 2026).
10. **Sparse cadence and S/N.** SCALPELS was tested with near-daily sampling and worsens quickly below 45 minutes
    of integration per day on NEID; shells need S/N > 250; Ca II H&K profile components need continuum S/N > 200
    and > 1000 for the second and third (Cretignier et al. 2024); GP hyperparameters degrade with few points
    (Nicholson & Aigrain 2022); coherence needs more than about 100 points (Dodson-Robinson et al. 2022).
11. **Line selection is fragile.** Lists do not transfer between stars (Lafarga et al. 2023; Vasilyev et al. 2026);
    correlation-based selection is biased for noisy or shallow lines (Burrows et al. 2024; Lafarga et al. 2023);
    selecting lines or chunks by the RMS of the resulting RVs cannot distinguish activity from planets (Bellotti et
    al. 2022; Rajpaul et al. 2020; Pandey et al. 2026 untested); physical-parameter cuts alone give < 10 %
    (Bellotti et al. 2022).
12. **Incomplete physics of line-to-line differences.** Cool-formed line cores move opposite to the mean RV (Al
    Moulla et al. 2022); the two-component convective/photometric model fails at solar minimum (Miklos et al.
    2020); observed RV-asymmetry correlations have the opposite sign to SOAP 2.0 predictions (Simola et al. 2019);
    formation temperatures shift by up to hundreds of K with modelling choices (Palumbo 2025); simulated
    granulation amplitudes range from 0.10 to 0.8 m/s against 0.31-0.37 m/s observed.
13. **Unexplained ranking of CCF methods.** On identical NEID CCFs, ACF-based SCALPELS outperforms
    derivative-projection PCA, Fourier-phase and Gauss-Hermite features by a factor of 3.7-4.7 in-sample (Ford et
    al. 2024); the paper does not explain why.
14. **Simulation-to-real gap.** AESTRA reached 0.46 m/s on SOAP-type simulations without granulation, tellurics or
    instrument, and its NEID follow-up reports detections but no corrected RMS; Perger et al. (2023) found smaller
    gains on real data than in simulation; the SOAP-GPU authors warn that methods passing on simulations may fail on
    real data.

## Not verified / gaps in this library

Each card lists its own unverified items; the main ones:

* Read only as abstracts (or not at all, cited second-hand): Ning et al. 2019; Thompson et al. 2017; Palumbo et
  al. 2022; Nardetto et al. 2006; Bouchy et al. 2001; Azzalini 1985; Saar & Donahue 1997; Meunier et al. 2015 (no
  access; all its numbers second-hand); Meunier & Lagrange 2020; Cegla et al. 2013, 2018; Frame et al. 2025;
  Dravins et al. 2021; StarSim (Herrero et al. 2016); Cretignier et al. 2024 paper I; O'Sullivan & Aigrain 2024;
  Sulis et al. 2023; Perger et al. 2021, 2023; Melchior et al. 2023; Jeffers et al. 2022; Allart et al. 2022;
  Rubenzahl et al. 2023; Dumusque et al. 2015; GRASS II. Maldonado et al. 2019: sections 3.4-4 only. FIESTA I:
  journal abstract page only.
* Journal references not verified on the journal page: Siegel et al. 2022; Meunier et al. 2017 (article number);
  Ford et al. 2024 (no journal reference found; arXiv:2408.13318); AESTRA (article number 23 from a reference
  list); Gavankar et al. 2026, McWilliam et al. 2026 and Pandey et al. 2026 (volume and DOI only); Jones et al.
  2022 (from citing papers); Lakeland et al. 2024 and O'Sullivan & Aigrain 2024 (from a reference list); volumes of
  papers listed as accepted (Vasilyev et al. 2026, Sowmya et al. 2025, Palumbo 2025, Gonzalez et al. 2026, Frame et
  al. 2025, 2026, Al Moulla 2025); Lovis et al. 2011 and Crass et al. 2021 have no journal version; Meunier 2021's
  published form is unconfirmed.
* Preprints without refereed versions: O'Sullivan et al. 2025 (arXiv:2506.23693); Liang et al. 2026, AESTRA II
  (arXiv:2606.13574), the only source for some NEID data-quality dates.
* Read on arXiv only, journal versions not compared: Haywood et al. 2022 (v1 of 2020), Hara et al. 2022 (FIP),
  Dumusque et al. 2026, Costes et al. 2026, Hobbs et al. 2026, Cretignier et al. 2026, Gilbertson et al. 2026 (SSOF).
* Numbers that disagree inside their sources: Ervin et al. 2022 (60 vs 65 cm/s); Cretignier et al. 2024 II (2.0/1.0/
  0.5 vs 1.7/1.2/0.7 m/s); Fischer et al. 2016 (4 of 20 vs 4 of 28); Cretignier et al. 2026 (S/N 450 vs 540); Luhn
  et al. 2026 (oscillation kernel 0.17 m/s quoted, 0.56 m/s implied by its parameters); Meunier 2021 summarises the
  RV fitting challenge differently from Dumusque et al. 2017 (`reviews_and_roadmaps.md`).
* Not checked: whether NEID L2 wavelengths are in air or in vacuum (matters for `spectral_ratio_indicators.md`).
* Seen in searches but not read, no card: Rescigno & Al Moulla 2025 (formation-temperature range); Guo et al. 2022
  (arXiv:2202.06094); Figueira et al. 2025 (arXiv:2507.07514, ESPRESSO 10 cm/s study); a thesis on Gaussian-process
  modelling of HARPS-N solar line profiles; an EPSC 2026 abstract on machine-learning recovery of injected signals
  in NEID solar data.
