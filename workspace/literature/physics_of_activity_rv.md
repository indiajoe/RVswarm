# Physics of solar activity RVs: processes, amplitudes, line-shape fingerprints

Kind of approach: physics background (resolved-Sun reconstructions and forward models); no correction algorithm.

## Citations

* Saar, S. H., Donahue, R. A. (1997). "Activity-related Radial Velocity Variation in Cool Stars." ApJ 485, 319-327.
  doi:10.1086/304392. No arXiv version found. (Abstract read, via OpenAlex; journal data via Crossref.)
* Meunier, N., Desort, M., Lagrange, A.-M. (2010). "Using the Sun to estimate Earth-like planets detection capabilities.
  II. Impact of plages." A&A 512, A39. arXiv:1001.1638. doi:10.1051/0004-6361/200913551. (Full text read.)
* Meunier, N., Lagrange, A.-M., Desort, M. (2010). "Reconstructing the solar integrated radial velocity using MDI/SOHO."
  A&A 519, A66. arXiv:1005.4764. doi:10.1051/0004-6361/201014199. (Full text read.)
* Dumusque, X., Boisse, I., Santos, N. C. (2014). "SOAP 2.0: A tool to estimate the photometric and radial velocity
  variations induced by stellar spots and plages." ApJ 796, 132. arXiv:1409.3594. (Full text read.)
* Milbourne, T. W., Haywood, R. D., Phillips, D. F., Saar, S. H., Cegla, H. M., Collier Cameron, A., et al. (2019).
  "HARPS-N Solar RVs Are Dominated by Large, Bright Magnetic Regions." ApJ 874, 107 (journal title; the arXiv title
  spells out "Radial-Velocity Variations"). arXiv:1902.04184. doi:10.3847/1538-4357/ab064a. (Full text read.)
* Numbers also taken from Haywood et al. 2016/2022 (`sdo_magnetic_flux_proxies.md`) and Collier Cameron et al. 2019
  (`harpsn_solar_telescope_lessons.md`).

## The findings in three sentences

On the Sun the activity RV is dominated by suppression of convective blueshift (CB) in magnetised plage/faculae, a
redshift that never changes sign (contradicted since, see the last section); the brightness (flux) imbalance of rotating spots and faculae is several times smaller
and partly cancels between the two. Suppression grows with local field strength and region size, so a few large regions
dominate at the rotation period while the widespread network adds little there but can drift over hundreds of days.
The two mechanisms leave different fingerprints: the flux effect is antisymmetric about disc-centre crossing and scales
with v sin i; CB suppression changes line asymmetry and width, depends on line depth, and in SOAP 2.0 gives a plage
FWHM excursion more than three times its RV excursion.

## Method and findings

| quantity (Sun) | value | source |
|---|---|---|
| spots, solar-age G star | A_S <~ 5 m/s; A_S proportional to f_S^0.9 v sin i | Saar & Donahue (simple models) |
| simulated cycle 23 rms, whole / low / high activity: spots | 0.34 / 0.09 / 0.48 m/s | Meunier, Desort & Lagrange |
| same: spots + plage flux | 0.33 / 0.08 / 0.42 m/s | same |
| same: CB suppression | 2.38 / 0.44 / 1.39 m/s; cycle amplitude 8-10 m/s | same |
| MDI Ni 6768 A reconstruction, cycle amplitude | about 8 m/s; simulation agrees within 30 % | Meunier, Lagrange & Desort |
| HMI basis functions 2015-18 (rms): flux / CB | 0.21 / 1.69 m/s (0.88 m/s for regions >= 20 microhemispheres) | Milbourne et al. |
| HARPS via Vesta 2011 (scaled): CB / flux | 2.40 / 0.41 m/s rms | Haywood et al. 2016 |

1. Field and size dependence (MDI): the redshift of magnetic pixels rises with |B|: disc-average 83 m/s above 40 G,
   123 m/s above 100 G, 227 m/s only above 500 G, approaching the full blueshift of that line (about 340 m/s) for the
   strongest fields, i.e. about 50 % attenuation on average. Structures above 100 ppm (about 150 Mm2) give 67 % of the
   signal, network-sized ones (< 26 ppm) 14 %.
2. Area threshold (HMI): regions below 20 microhemispheres (60 Mm2) carry almost no power at the rotation period. Counting
   them as CB-suppressing forces a 2.6 m/s drift of the fitted zero point over 800 days, which vanishes with the threshold.
3. SOAP 2.0 ingredients: quiet-Sun and sunspot FTS spectra whose CCFs differ by a 350 m/s redshift and a different
   bisector (the sunspot spectrum stands in for plage too); spot dT = -663 K (contrast 0.54 at 5293 A); plage
   dT = 250.9 - 407.7 cos(theta) + 190.9 cos^2(theta) K (contrast 1.03 at centre to 1.22 at limb); quadratic limb
   darkening. For a plage the CB term is about ten times the flux term. Maximum peak-to-peak RV for an equatorial region
   of S % (v = v sin i in km/s): spot S(1.83 + 9.52v + 0.79v^2 - 0.04v^3), plage S(7.66 + 0.25v + 0.20v^2) m/s; at
   v = 2 km/s and S = 1 % that is about 24 and 9 m/s (my arithmetic). FWHM/RV peak-to-peak > 3 indicates plage, < 3 a
   spot (v sin i <= 8 km/s); amplitudes fall roughly as sin^2(i) and cos^2(latitude).
4. Not in these models (listed by Haywood et al. 2022): Evershed and moat flows, inflows into active regions (up to
   50 m/s locally), sub-pixel flows, Zeeman broadening (their estimate 1.7-3.4 m/s; see `zeeman_rv_reiners2013.md`),
   meridional circulation (1-1.4 m/s peak-to-peak edge-on, as cited).
5. Granulation/supergranulation (briefly; another card): about 0.4 m/s within a day with a 15-minute correlation
   half-life (Collier Cameron et al. 2019); 0.7-0.9 m/s from supergranulation as cited by Dumusque et al. 2026.

## Data products needed

None to apply. To exploit the fingerprints: CCF FWHM and BIS, depth-binned line RVs, activity indices, epoch times.

## Reported performance

Model versus data: MDI reconstruction matches the simulation within 30 % (short-term rms 1.14 m/s observed); HMI model
lowers HARPS-N RV rms 1.65 -> 1.31 m/s (1.21 m/s with the area threshold) and the rotation-period amplitude
0.72 -> 0.24 m/s (0.42 m/s with the threshold). SOAP 2.0 reproduces HD 189733 (spot) and alpha Cen B (plage) variations.

## Limitations and failure cases reported

* Reconstructions use one line (HMI Fe I 6173 A, MDI Ni 6768 A); scale factors of order 1-2 are needed to map them onto
  CCF RVs, and they differ between epochs.
* Residuals of about 1.2 m/s (2015-18) remain and are attributed to supergranulation, network RV, other flows or the
  instrument; the area threshold leaves 0.42 m/s at the rotation period.
* SOAP 2.0 uses one active-region spectrum for both spots and plage and contains no granulation.

## Planet-signal preservation

Physical RV templates contain no planet by construction; leakage arises only through fitted scale factors and shared
long-period power (Meunier et al. and Haywood et al. find 300-400 d power in activity RVs).

## Relevance to NEID solar L2 data (librarian's remark)

2021-2025 covers the rise and maximum of cycle 25, when the simulated spot+plage flux term reaches about 0.4 m/s rms:
above the 0.20 m/s goal, antisymmetric in time and invisible to instantaneous plage proxies. Worth building: a
plage proxy that weights large regions (network has little rotational RV), a separate spot/width term, and depth- or
formation-height-binned RVs (`lbl_line_depth_cretignier2020.md`, `formation_temperature_rv.md`). No physical model
reported here gets below about 0.5 m/s.

## Newer cards (added 2026-12-23)

* The plage RV does change sign: images and 3D models show a redshift near disc centre and a blueshift beyond
  about 60-66 deg from it (`solar_center_to_limb_rv_palumbo2024.md`, `faculae_mhd_rv_kroll2026.md`).
* Fits to HARPS-N solar RVs need about 360 m/s of lost blueshift in plages instead of 190 m/s, so convective
  RVs computed with the older value are about 1.9 times too small
  (`convective_blueshift_plages_meunier2024.md`).
