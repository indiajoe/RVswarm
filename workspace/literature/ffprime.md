# The FF' method: activity RV from a flux-like series, its square and its time derivative (Aigrain, Pont & Zucker 2012), and its solar tests

Kind of approach: time-domain regression of RV on F(t)·F'(t) and F(t)^2 built from one flux-like activity series; two or three free coefficients.

## Citations

* Aigrain, S., Pont, F., Zucker, S. (2012). "A simple method to estimate radial velocity variations due to stellar activity using photometry." MNRAS 419, 3147-3158. arXiv:1110.1034. doi:10.1111/j.1365-2966.2011.19960.x. (Full text read.)
* Haywood, R. D., Collier Cameron, A., Unruh, Y. C., Lovis, C., Lanza, A. F., Llama, J., et al. (2016). "The Sun as a planet-host star: proxies from SDO images for HARPS radial-velocity variations." MNRAS 457, 3637-3651. arXiv:1601.05651. doi:10.1093/mnras/stw187. (Full text read; FF'-related findings only.)
* Haywood, R. D., Milbourne, T. W., Saar, S. H., Mortier, A., Phillips, D., Charbonneau, D., et al. (2022). "Unsigned magnetic flux as a proxy for radial-velocity variations in Sun-like stars." ApJ 935, 6. arXiv:2005.13386. doi:10.3847/1538-4357/ac7c12. (Section V, section VIII.2 and appendix C read.)
* FF' + GP on CoRoT-7 (Haywood et al. 2014): `quasi_periodic_gp.md`; FF' inside the latent-GP framework: `multidimensional_gp.md`.

## The idea in three sentences

For a small spot, the projected area F(t) varies as the cosine of the rotation phase while the line-of-sight velocity of the spotted surface varies as the sine, which is proportional to dF/dt; so the flux-blocking RV is about -F·F'·R*/f and the convective-blueshift suppression in the surrounding magnetic region is about +F^2·(dVc·kappa)/f. Both terms follow from the light curve alone, without the rotation period. In practice they are regressors with free scale factors; on the Sun and on CoRoT-7 the F^2 (convective) term dominates.

## Algorithm, step by step

1. Flux series Psi(t). Unspotted level Psi0 = Phi_max + k·sigma (sigma = light-curve scatter, k = 1 by default for active stars) or fitted; f = (Psi0 - Phi_min)/Psi0. Psi0 and f are degenerate: fit at most one.
2. F = 1 - Psi/Psi0 and F' = -Psi'/Psi0. The derivative must come from smoothed data: a non-linear filter of length about P_rot/10 for dense data (6 points, about 10 h, for MOST), or GP regression for sparse data (used for daily solar TSI).
3. dRV_rot = (Psi'/Psi0)(1 - Psi/Psi0)·R*/f; dRV_c = (1 - Psi/Psi0)^2·(dVc·kappa)/f. Interpolate both to the RV epochs.
4. Fit dRV = A·dRV_rot + B·dRV_c + RV0 (Haywood et al. 2014 form), optionally plus a GP and Keplerians. Equivalent generic form (Rajpaul et al. 2015): dRV = Vr·F·F' + Vc·F^2.
5. Solar variant (Haywood et al. 2022): F = TSI, F' from a squared-exponential GP fitted on an over-sampled grid plus central differences; the FF' term is divided by the total magnetic filling factor and fitted together with a linear term in the unsigned flux.

## Data products needed

One flux-like activity series, simultaneous with the RVs and sampled densely relative to P_rot so that its derivative is defined; R* only sets the scale (absorbed into the coefficients).

## Reported performance

* Spot-model simulations (100 d, 0.05 d cadence, noise-free): residual RMS reduced by more than 50 % in 54 % of the 20-spot runs but in only 16 % of the 200-spot runs; power at the fundamental and first harmonic often cut by about 80 %.
* HD 189733 (MOST + SOPHIE): orbit-residual RMS 9.4 -> 6.6 m/s, reduced chi^2 14.45 -> 6.58, power at the rotation frequency down about tenfold; same as a far more complex spot model. In-sample.
* Synthetic solar TSI and RVs (Meunier et al. 2010b; not real RVs): residual RMS about 0.06 m/s (low activity) and 0.5 m/s (high activity).
* CoRoT-7 (Haywood et al. 2014): rms 0.46 m/s for the rotational term and 1.82 m/s for the convective term; FF' alone left correlated residuals that needed a GP.
* Sun via Vesta (HARPS, 98 spectra, 37 nights, 2011; Haywood et al. 2016): FF' not applied; the two RV terms were built from SDO/HMI images, rms 2.40 m/s (convective) and 0.41 m/s (flux imbalance). Spot and facular Doppler imbalances are only partly anti-correlated (Spearman -0.69): faculae are not co-spatial with spots, so light curves predict convective suppression incompletely.
* SDO/HMI-modelled solar RVs over cycle 24 (Haywood et al. 2022): unsigned-flux fit 2.33 -> 0.89 m/s; adding the TSI-based FF' term gives 0.85 m/s; the FF' term has rms about 0.2 m/s (about 0.02 m/s if the spot filling factor alone is used); residuals still correlated, in particular at cycle maximum. In-sample.

## Limitations and failure cases reported

* Light curves are almost blind to odd longitudinal spot multipoles of order three and higher, which still move the RV: any photometry-based predictor over-predicts high even harmonics and under-predicts high odd ones.
* First-order only when several active regions are visible; fails for rapidly evolving regions.
* Limb darkening and the photometric effect of faculae are ignored; F' contains the derivative of limb darkening, so F·F' and F^2 carry a spurious limb-darkening-like damping (Haywood et al. 2022, appendix C; correction proposed, untested).
* Differentiation amplifies noise: dense sampling or smoothing is required.

## Planet-signal preservation

The regressors are computed from F only, so they contain no Doppler signal when F is photometry or a shift-invariant spectral index. With two or three coefficients fitted to the RVs, the capacity to absorb a planet is small except at periods where F·F' or F^2 themselves have power (rotation and harmonics, cycle trend). The 2012 paper has no injection test; see `quasi_periodic_gp.md` for the CoRoT-7 injection.

## Relevance to NEID solar L2 data (librarian's remark)

* No photometry is allowed, so F must be spectroscopic. Plage-tracking candidates in the L2 files: Ca II H&K index (but Haywood et al. 2016 found log R'HK only weakly correlated with the solar RV over 2-3 rotations and visibly shifted by a few days), the depth metric D(t) (`depth_metric_siegel2022.md`: D-based FF' gave Alpha Cen B 2.67 -> 1.18 m/s with dense sampling) and the Zeeman proxy (`zeeman_unsigned_flux_lienhard2023.md`). A plage index behaves like the F^2 term rather than like F.
* Because the convective term dominates on the Sun, FF' with a spectroscopic F reduces in practice to a linear or quadratic regression on a plage proxy plus a small derivative term. To first order a·F(t) + b·F'(t) = a·F(t + b/a) (my Taylor expansion), so the derivative term is also a way to absorb the 1-3-day lead of the solar RV over indicators (`time_lagged_indicator_regression.md`).
* With a few hundred epochs over 5 years and at most one per day, finite differences of an index will be noisy; a GP fitted to the index alone (planet-free) is the natural interpolator, as in Aigrain et al. (appendix B) and Haywood et al. (2022).
* 2021-2025 covers the rise and maximum of cycle 25; Haywood et al. (2022) found FF' least adequate at cycle maximum.

## Newer cards (added 2026-12-23)

* The F^2 term has no reversal towards the limb, the measured plage RV has one
  (`solar_center_to_limb_rv_palumbo2024.md`). A physical kernel with FF' as a limiting case:
  `fenrir_physical_gp_hara2025.md`.
