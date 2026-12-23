# Granulation at the line level: line-dependent sensitivity, bisector diagnostics, binning similar lines

Kind of approach: line-by-line / line-selection ideas aimed at granulation (the "shape-less" noise that
CCF-shape methods leave behind); simulation-based.

## Citations

* Palumbo, M. L., Ford, E. B., Gonzalez, E. B., Wright, J. T., Al Moulla, K., Schlichenmaier, R. (2024).
  "GRASS II: Simulations of Potential Granulation Noise Mitigation Methods." AJ 168, 46.
  doi:10.3847/1538-3881/ad4c6d. arXiv:2405.07945. (Abstract read; full text not retrieved.)
* Palumbo, M. L., Ford, E. B., Wright, J. T., Mahadevan, S., Wise, A. W., Lohner-Bottcher, J. (2022).
  "GRASS: Distinguishing Planet-induced Doppler Signatures from Granulation with a Synthetic Spectra
  Generator." AJ 163, 11. (Not read; cited in the GRASS II abstract as Palumbo et al. 2022.)
* Sowmya, K., Shapiro, A. I., Vasilyev, V., Witzke, V., Collier Cameron, A., Solanki, S. K. (2025).
  "Sensitivity of spectral lines to granulation: The Sun." arXiv:2509.09824. (Abstract read.)

## The idea in three sentences

Granulation changes line shapes too, only very slightly: at high resolution and S/N, bisector summary
statistics of individual lines correlate strongly with the granulation-driven RV of that line, with a
strength that differs from line to line. At the resolution and S/N of current spectrographs the
correlation vanishes for single lines but can in principle be recovered by binning lines that respond
alike. Independently, 3-D MHD simulations show that lines of neutral species respond to granulation mainly
in strength and lines of singly ionised species mainly in central wavelength, which suggests masks
tailored by granulation sensitivity.

## Method, step by step

GRASS II:
1. Empirical model: disc-resolved, time-resolved solar observations of 22 lines; synthesise disc-integrated,
   time-varying profiles for those lines (rotation, limb effects, convective variability).
2. For each line: measure the anomalous RV and bisector statistics (bisector inverse slope and others) in
   the simulated series; correlate.
3. Degrade to realistic resolution and S/N; show the correlation disappears for single lines.
4. Bin lines "similarly affected by granulation"; decorrelate RV against the binned bisector statistic.

Sowmya et al. (2025):
1. MURaM 3-D radiative MHD simulation of near-surface convection; emergent spectra with MPS-ATLAS.
2. Show that spatial variability across the simulation box at one instant reproduces the temporal
   variability, which makes the computation cheap.
3. Per-line sensitivity of strength and of central wavelength to granulation, for neutral and singly
   ionised species.

## Data products needed

To apply: line-by-line RVs and per-line (or group-averaged) bisector statistics at very high S/N;
ionisation stage and species of each line (atomic data). No published recipe yet for real disc-integrated
data at R about 110,000.

## Reported performance

* GRASS II, best case (high S/N, many binned lines): at most about 30 % reduction of the granulation RMS;
  the achievable reduction is limited mainly by spectral resolution; the authors predict that
  ultra-high-resolution spectrographs (ESPRESSO, PEPSI) should resolve the convective variability.
* Sowmya et al.: granulation amplitudes up to about 1 m/s are quoted as the scale of the problem; clear
  dichotomy between neutral (strength varies) and ionised (wavelength varies) lines.

## Limitations and failure cases reported

* Simulations only; based on 22 lines (GRASS II) or on a simulation box (Sowmya et al.).
* At NEID-like resolution the per-line signal is not recoverable without binning, and the ceiling is a
  30 % reduction even in the best case.
* Granulation decorrelates in tens of minutes: with one 6-minute observation per day, each epoch samples an
  independent realisation and nothing can be learned from time correlation.

## Planet-signal preservation

Bisector statistics are shift-invariant; a mask restricted to low-sensitivity lines preserves a shift.

## Relevance (librarian's remark)

After activity is removed, published solar residuals sit at 0.3-0.7 m/s and are attributed to
granulation and supergranulation (see `neid_solar_ford2024.md`, `shell_cnn_zhao2024.md`). The only
line-level handle the literature offers is the one above, with a modest predicted gain. Whether
differential RVs between neutral and ionised line groups (planet-free by construction) carry a usable
granulation signal in 6-minute NEID solar spectra is, as far as I found, untested.

## Newer cards (added 2026-12-23)

* Another 3D model of 72 lines finds trends with depth and excitation that GRASS does not show:
  `granulation_72_lines_lagae2026.md`.
