# Magnetoconvection simulations of disc-integrated granulation and the line-shape diagnostics that track its RV (Cegla et al. 2013, 2018, 2019; Frame et al. 2025, 2026)

Kind of approach: forward modelling (3D MHD + radiative transfer, tiled over a rotating star) to find line-shape
observables that correlate with the granulation RV; simulations only.

## Citations

* Cegla, H. M., Shelyag, S., Watson, C. A., Mathioudakis, M. (2013). "Stellar Surface Magneto-convection as a
  Source of Astrophysical Noise. I. Multi-component Parameterization of Absorption Line Profiles." ApJ 763, 95.
  doi:10.1088/0004-637X/763/2/95. arXiv:1212.0236. (Abstract read.)
* Cegla, H. M., Watson, C. A., Shelyag, S., Chaplin, W. J., Davies, G. R., Mathioudakis, M., et al. (2018).
  "... II. Center-to-limb Parameterization of Absorption Line Profiles and Comparison to Observations." ApJ 866,
  55. doi:10.3847/1538-4357/aaddfc. arXiv:1807.11423. (Abstract read.)
* Cegla, H. M., Watson, C. A., Shelyag, S., Mathioudakis, M., Moutari, S. (2019). "... III. Sun-as-a-Star
  Simulations and Optimal Noise Diagnostics." ApJ 879, 55. doi:10.3847/1538-4357/ab16d3. arXiv:1903.08446.
  (Full text read.)
* Frame, G., Cegla, H. M., Witzke, V., Lagae, C., Palumbo, M. L., Shelyag, S., et al. (2025). "Towards
  understanding stellar variability at the sub m/s level: Isolating granulation signals in synthetic spectral
  lines." Accepted by MNRAS (volume not verified). arXiv:2504.17011. (Abstract read.)
* Frame, G., Cegla, H., Lagae, C., Witzke, V., Watson, C., Shelyag, S., et al. (2026). "Synthetic disk-integrated
  absorption lines isolating stellar granulation for high-precision RV studies." Accepted by MNRAS (volume not
  verified). arXiv:2603.04382. (Full text read.)
* Dravins, D., Ludwig, H.-G., Freytag, B. (2021). "Spatially resolved spectroscopy across stellar surfaces. V."
  A&A 649, A17. doi:10.1051/0004-6361/202039997. arXiv:2103.04996. (Abstract read.)
* Gonzalez, E., Palumbo, M. L., Mahadevan, S., Ford, E. B., et al. (2026). "Shadowing the Sun I: Testing
  Synthetic Granulation Spectra with NEID Solar Eclipse Observations." Accepted by ApJ. arXiv:2611.03898.
  (Abstract read.) Empirical line-level counterpart (GRASS II): `granulation_line_sensitivity.md`.

## The idea in three sentences

Reduce 3D MHD granulation line profiles to a few surface components (granules, lanes, bright points) with
filling-factor distributions, tile them over a limb-darkened rotating disc, and integrate to obtain thousands of
noise-free Sun-as-a-star profiles with known granulation RV. Regress that RV on line-shape observables and
subtract. Without noise, equivalent width, tuned bisector measures, V_asy and a brightness proxy remove 50-70 %
of the granulation RMS; with realistic photon noise the gain drops below about 10 %.

## Method and findings

* Cegla 2019: MURaM boxes (200 G mean field, 12 x 12 Mm), Fe I 630.2 nm with 1D transfer; four components with
  non-parametric filling-factor distributions at limb angles 0-80 degrees; solid-body vsini 2 km/s; 1000
  instantaneous disc integrations; RV from cross-correlation; diagnostics: depths, FWHM, BIS (standard and
  region-tuned), curvature, V_b, A_b, bi-Gaussian, V_asy(mod), EW, line-area brightness proxy; linear
  decorrelation; Gaussian instrumental profiles at R = 70,000, 140,000, 190,000; vsini up to 10 km/s.
* Frame 2026: MURaM + MPS-ATLAS at R = 2,000,000, three components interpolated to any limb angle (code DISCO),
  9-Mm tiles, four Fe I lines (525.0, 615.2, 617.3, 627.1 nm), 1000 realisations each; regression on EW, depth
  and FWHM trained and tested on separate sets; photon noise per pixel; multi-line spectra made by replicating a
  line N times and cross-correlating.

## Data products needed

High-S/N profiles of many lines or CCFs: EW, depth, bisector and asymmetry measures. EW does not need the
absolute continuum.

## Reported performance

* Granulation RV RMS in the models: 0.10 m/s (Cegla 2019; 3-4 times below the quiet Sun, attributed to the
  strong field); 0.16 (strong line) to 0.21 m/s (weak line) (Frame 2026; magnetic effects ignored).
* Cegla 2019, intrinsic resolution, RMS reduction: tuned BIS 61 %, tuned curvature 62 %, V_asy 58 %, EW 54 %,
  brightness 53 %, A_b 48 %, absolute depth 36 %; standard BIS and FWHM increase the scatter; correlations of
  |r| about 0.7 give no gain. At R = 70,000 many gains halve (tuned BIS 11 %, V_asy 49 %); at 140,000 little
  loss (tuned BIS 52 %); EW and brightness are resolution-independent. vsini 4 km/s: only EW and brightness work.
* Frame 2026, noise-free: tuned BIS 30 % (strong lines) and 13 % (weak); EW 50-60 % (r about -0.9); depth about
  10 %; FWHM none; combined regression 62-72 %, nearly independent of R from 70,000 to 190,000. With noise: single
  lines need S/N above 100,000; 1000 strong lines at S/N 1000 give 8-11 %.
* Gonzalez 2026 (NEID eclipse, 22 lines): synthetic-line residual 13.47 m/s for Fe I 543.4 nm, 2.90 m/s after
  refitting the centre-to-limb convective blueshift; 5.2 m/s weighted over lines.
* Dravins 2021: in a solar 3D model the RV jitter correlates with line-depth fluctuations (no number in abstract).

## Limitations and failure cases reported

* Instantaneous, noise-free realisations without time evolution; one to four Fe I lines; LTE, 1D or 1.5D transfer.
* Field strength 200 G (too strong) versus none; amplitudes depend on it.
* Tuned bisector regions are narrow and line-specific, fragile to resolution and noise; Frame's optimal regions
  differ from those of GRASS II for the same lines.
* No supergranulation, p-modes, activity or instrument; Frame cites Sulis et al. (2023) failing to isolate RV
  versus CCF-shape correlations in ESPRESSO data.

## Planet-signal preservation

The diagnostics are shift-invariant, so they carry no planet; but the regression coefficients are fitted on RVs
that would contain any planet. Not tested in these papers.

## Relevance to NEID solar L2 data (librarian's remark)

NEID (R about 110,000) lies between Cegla's 70,000 (gains halved) and 140,000 (small loss); EW-type measures do
not care. Even the noise-free ceiling of 60-70 % would bring granulation from 0.22-0.29 to about 0.08-0.12 m/s
per epoch (my arithmetic), and these models contain no supergranulation (0.66-0.89 m/s per epoch), so they
cannot show that 0.20 m/s is reachable. Frame et al. give no RV precision for their best noisy case, so I
cannot map their 8-11 % onto our 6 cm/s epochs; an out-of-sample regression of RV on many-line EW and depth
indices per epoch is the direct test.

## Newer cards (added 2026-12-23)

* Which lines carry the granulation signal, 72 lines compared: `granulation_72_lines_lagae2026.md`. Line
  classes in quiet and magnetic granulation: `line_microvariability_sun_dravins.md`.
