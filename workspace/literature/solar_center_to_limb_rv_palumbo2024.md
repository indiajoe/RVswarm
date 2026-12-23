# RV of quiet Sun, network, plage and spots against disc position, and over the cycle (Palumbo et al. 2024)

Kind of approach: measurement on the resolved Sun (SDO); physics background, no correction method.

## Citations

* Palumbo, M. L. III, Saar, S. H., Haywood, R. D. (2024). "Characterizing Solar Center-to-Limb Radial-Velocity
  Variability with SDO." ApJ 973, 11. doi:10.3847/1538-4357/ad445a. arXiv:2404.16747. (Full text read, arXiv HTML.)
* Sen, A., Rajaguru, S. P. (2023). "Dynamics of photospheric magnetic flux distribution and variations in solar
  RVs - a study using HARPS-N solar and SDO observations." ApJ 956, 145. doi:10.3847/1538-4357/acf7ca.
  arXiv:2309.05428. (Full text read, arXiv HTML.)

## The findings in three sentences

Magnetic regions are redshifted against the quiet Sun near disc centre, but the excess shrinks outwards and
becomes a blueshift near the limb. Of all region types plage area follows the solar RV best (Spearman about
0.75). Weak internetwork fields hold 20-25 % of the magnetic flux at high activity and over 50 % near minimum,
change little over the cycle, and may cause RV power at 7-10 d.

## Method and findings

1. Palumbo: HMI (Fe I 6173 A) and AIA 1700 A images, six per day, 2012-2015, 8312 epochs, mu >= 0.1 (mu = cosine
   of the limb angle). Velocities corrected for spacecraft, rotation and meridional flow.
2. Classes: active = radial |B| > 24 G/mu; umbra = intensity < 0.45, penumbra 0.45-0.89 of quiet Sun; bright
   active patches of >= 20 microhemispheres (60 Mm2) = plage, smaller = network.
3. Intensity-weighted mean velocity per class and mu bin; excess = class minus quiet Sun in the same bin (m/s):

| mu | quiet Sun | network excess | plage excess | umbra excess | penumbra excess |
|---|---|---|---|---|---|
| 0.95 | 8.57 | 129.50 | 160.66 | 225.24 | 256.74 |
| 0.75 | -44.72 | 105.17 | 111.50 | 215.56 | 224.75 |
| 0.55 | -42.22 | 59.81 | 49.58 | 159.09 | 115.11 |
| 0.45 | -21.66 | 37.01 | 19.24 | 110.51 | 47.32 |
| 0.35 | 20.31 | 9.67 | -16.70 | 44.70 | -31.76 |
| 0.25 | 95.06 | -22.74 | -56.14 | -65.30 | -128.93 |
| 0.15 | 213.95 | -53.76 | -82.47 | -161.60 | -216.29 |

4. Spread between epochs, centre to limb: plage 30 to 125 m/s, network 14.31 to 49.57 m/s; spots hundreds of
   m/s. It follows the spread in field strength.
5. Sen & Rajaguru: HMI 45-s magnetograms, 24 per day, 2015-2018; non-spot patches below 60 Mm2 split at 56 G/mu
   into network and internetwork; daily areas and fluxes against HARPS-N RVs on 609 days.
6. Flux ranges: internetwork 0.8-1.2e23 Mx, network 0.5-1.3e23, spots plus plage up to 6.5e23. On 28 Nov 2015
   plage covered 1.81 %, network 0.94 %, internetwork 3.23 %, spots 0.03 % of the disc.

## Data products needed

SDO images (external).

## Reported performance

* Spearman with RV: plage area about 0.75, internetwork area about 0.6; areas do better than fluxes; 1700 A
  intensity 0.77, log R'HK 0.75. log R'HK flattens at the largest plage areas, UV does not.
* Neither paper gives m/s per class in the integrated RV. My arithmetic (table, Palumbo's limb darkening): a
  plage of 0.1 % of the hemisphere adds 0.36 m/s at mu 0.95, 0.18 at 0.75, 0.05 at 0.55, -0.02 at 0.25; the
  areas of 28 Nov 2015, spread evenly, give 1.7 m/s (plage) and 0.8 m/s (network).

## Limitations and failure cases reported

* One line; others have other curves. The table holds no brightness (flux) effect.
* Class velocities do not simply scale to a measured RV: for a toy spot plus plage the weighted mean, a Gaussian
  fit and a parabola in the line core give 2.81, 2.94 and 3.16 m/s.
* Network plus internetwork area depends on the data: 4.17 % with 45-s images, 1.85 % after 4x4 binning. HMI
  sees about a third of the internetwork flux.
* That internetwork causes the 7-10 d power is a conjecture; most of those peaks have FAP 1-10 %.
* The HARPS-N RVs contain a detector artefact that affects such correlations
  (`convective_blueshift_plages_meunier2024.md`).

## Planet-signal preservation

Not applicable.

## Relevance to NEID solar L2 data (librarian's remark)

* Images are not allowed, but the curves show what a proxy must do: the plage term peaks at disc centre and
  changes sign about 66 deg from it (my interpolation). Ca II H&K, with its own limb behaviour, cannot follow
  that exactly.
* Plage velocity at disc centre scatters by about 20 % between epochs: plage area alone cannot predict a 2 m/s
  signal to better than about 0.4 m/s (my inference). A line-based measure of the lost blueshift is needed.
* Network adds a slowly changing offset half as large as the plage term: one Ca II coefficient cannot serve
  both.
* The choice of RV estimator alone shifts activity RVs by 13-35 cm/s: fix one and keep it.
