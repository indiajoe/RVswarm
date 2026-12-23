# Line-by-line granulation sensitivity from 3D MHD (Sowmya et al. 2025; Vasilyev et al. 2026) and the modelling limits of formation temperatures (Palumbo 2025)

Kind of approach: line selection and weighting from 3D MHD spectral synthesis, plus a critique of the 1D
formation-temperature (T_1/2) tools used to group lines by depth. Theory only; no RV correction demonstrated.

## Citations

* Vasilyev, V., Sowmya, K., Shapiro, A. I., Kostogryz, N., Vukadinovic, D., Witzke, V., Bhatia, T., Collier
  Cameron, A., Gizon, L., Solanki, S. K. (2026). "Sensitivity of spectral lines to granulation: from the Sun to
  K-type stars." Accepted by ApJ (volume not verified). arXiv:2605.20344 (public, v1 19 May 2026). (Full text read.)
* Sowmya, K., Shapiro, A. I., Vasilyev, V., Witzke, V., Collier Cameron, A., Solanki, S. K. (2025). "Sensitivity
  of spectral lines to granulation: The Sun." Accepted by ApJ (volume not verified). arXiv:2509.09824. (Full text
  read; abstract-level summary already in `granulation_line_sensitivity.md`.)
* Palumbo, M. L. III (2025). "The Limits of Line Broadening: Modeling Stellar Spectra and Formation Temperatures
  at High Resolution." Accepted by ApJ (volume not verified). arXiv:2512.09861 (public, v2 7 Jul 2026). Code:
  FormationTemps.jl. (Full text read.)
* Related: `formation_temperature_rv.md` (Al Moulla et al. 2022, 2024).

## The idea in three sentences

Sowmya et al. replace a time series of 3D snapshots by the spread of line properties over 1024 sub-areas of a
single MURaM snapshot and rank lines by two sensitivities: scatter of the centre-of-gravity velocity (sigma_v)
and fractional scatter of equivalent width (S_W). Neutral lines vary mainly in strength and singly ionised lines
mainly in position; Vasilyev et al. find the split widens in G9 and K4 dwarfs and that, for Fe II, sigma_v rises
with the RV-weighted formation temperature, i.e. lines whose Doppler information comes from deeper, hotter layers
jitter more. Palumbo shows that such formation temperatures shift by up to hundreds of K with the choice of
intensity or flux and of broadening treatment, so they must be computed carefully and read loosely.

## Method and findings

1. MURaM box-in-a-star runs with small-scale-dynamo fields: Sun (9 x 9 x 5 Mm), G9 (5257 K), K4 (4593 K).
2. MPS-ATLAS, LTE, 1.5D rays, disc centre only; Fe I and Fe II (plus Ti I, Ti II in 2025) lines from VALD
   between about 400 and 530 nm, synthesised at R = 2,000,000.
3. 512 x 512 columns binned to 32 x 32 spaxels; per spaxel the depression-weighted centre of gravity and the
   EW; sigma_v = c sigma(lambda_COG)/lambda_COG, S_W = sigma_W/W. Spatial-for-temporal substitution checked with
   45 snapshots over 1.1 h (K-S test).
4. Artificial lines (65 neutral, 58 ionised; E_low 0-6 eV, log gf 0 to -5) at 629.95 nm to separate parameters.
5. (2026) T_1/2 per wavelength from the cumulative contribution function of the horizontally averaged atmosphere
   (with its mean velocity), averaged over the line with weights |df/dv|.
6. Palumbo: Korg.jl synthesis; rotation and radial-tangential macroturbulence applied by convolving the flux
   versus explicit disc integration of local intensities, for several vsini, zeta_RT and R; T_1/2 from the
   disc-centre intensity versus the flux contribution function.

## Data products needed

A line list with species, ionisation stage, E_low, log gf, and per-epoch line RVs, EWs and depths from the
spectra. T_1/2 additionally needs a synthesis code and model atmosphere.

## Reported performance

* Sun: Fe I has the larger S_W, Fe II the larger sigma_v; Ti lines more extreme. Neutral lines: S_W rises for
  weaker and low-E_low lines; sigma_v rises weakly for weaker lines and more with E_low. Ionised: both rise with
  E_low. Disc-centre results are argued to hold for the disc (mu < 0.6 is under 20 % of the projected area).
* G9/K4: sigma_v falls, more for Fe I; Fe II keeps a large sigma_v and gains S_W; solar S_W does not predict K4
  values, so solar line lists are not portable. Recommended: up-weight Fe I with low sigma_v and S_W, down-weight
  weak Fe II.
* Neither paper quantifies a disc-integrated RV gain; sigma_v is a local spatial RMS (Vasilyev et al. quote a
  30 cm/s spread between the most and least variable lines from GRASS II).
* Palumbo: convolution gives flux errors of order 1 % or more at R above 10^4 and higher vsini, but only several
  K of T_1/2 error for a solar-like star (a few tens of K at worst); using the disc-centre intensity instead of
  the flux contribution function, as Al Moulla et al. (2022) did, makes T_1/2 too hot by up to hundreds of K in
  the continuum and dozens in cores, with line-dependent shape. Equal T_1/2 does not imply equal contribution
  function.

## Limitations and failure cases reported

* One snapshot, disc centre, LTE; ergodicity assumed; no active regions, no time series, no observed-data test
  (planned: HARPS-N mask lines and high-cadence RVs). Vasilyev et al.'s T_1/2 is disc-centre-based and they point
  to Palumbo's flux formalism for disc-integrated work.
* Palumbo: 1D plane-parallel LTE cannot reproduce 3D convective centre-to-limb changes; NLTE-sensitive lines
  should be rejected.

## Planet-signal preservation

Line weights or masks fixed from physics (not from the RV series) preserve a Doppler shift exactly; RV
differences between line families are planet-free.

## Relevance to NEID solar L2 data (librarian's remark)

For the Sun the 2026 paper adds the T_1/2 ordering; its K-dwarf results do not matter here. Two data-only proxies
follow: per-epoch RV of Fe II (or weak, high-E_low) lines minus that of strong, low-E_low Fe I lines, and the
per-epoch EW scatter of Fe I lines (see `granulation_line_sensitivity.md`; untested on NEID). Gains are not
predicted by either paper and apply only to granulation, 0.22-0.29 of our 0.70-0.94 m/s per-epoch convective
noise (`granulation_supergranulation_rv.md`). Any T_1/2 binning (`formation_temperature_rv.md`) should use the
flux contribution function with disc-integrated broadening.

## Newer cards (added 2026-12-23)

* The same method for faculae: `faculae_mhd_rv_kroll2026.md`. 72 lines compared:
  `granulation_72_lines_lagae2026.md`.
