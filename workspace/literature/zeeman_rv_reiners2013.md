# Radial-velocity signature of Zeeman broadening: scaling with field, wavelength and Lande factor (Reiners et al. 2013)

Kind of approach: physical model of how magnetically sensitive lines produce apparent RV; basis for
selecting or weighting lines by magnetic sensitivity (g_eff * lambda).

## Citation

* Reiners, A., Shulyak, D., Anglada-Escude, G., Jeffers, S. V., Morin, J., Zechmeister, M., Kochukhov, O.,
  Piskunov, N. (2013). "Radial velocity signatures of Zeeman broadening." A&A 552, A103.
  doi:10.1051/0004-6361/201220437. arXiv:1301.2951.

## The idea in three sentences

A co-rotating magnetic region broadens the local line profile by Zeeman splitting; because the region
sits at a particular rotational velocity, the disc-integrated line becomes asymmetric and its centroid
moves, even with no temperature contrast. The apparent RV scales as the filling factor times
(B * lambda)^2 for weak fields (and with the line's Lande factor), so the effect grows towards the red -
opposite to the temperature-contrast effect of spots. Lines with small g_eff (the paper highlights CO
lines in the K band) are nearly immune and can serve as references.

## Model, step by step

1. Toy model: one line with Lande g = 1, a spot of filling factor f with field B and no temperature
   contrast on a rotating star; compute the line-barycentre shift over a rotation.
   Result: `dv_toy = const * f * (B * lambda)^2` for B below about 1 kG; saturation above.
2. Full model: polarised radiative transfer with atomic and molecular Zeeman splitting, 0.5-2.3 micron,
   model atmospheres for cool stars; RV measured from the synthetic spectra for (a) a magnetic spot,
   (b) a cool and magnetic spot, (c) a change of the mean field between epochs.
3. Observational check: HARPS spectra of the active M dwarf AD Leo; RV amplitude per wavelength chunk.

## Data products needed (to exploit the idea)

Line-by-line or chunk RVs plus Lande factors and wavelengths of the lines (atomic data, e.g. from VALD;
must be typed in with citation under this collaboration's rules). Then: RV of high-(g_eff lambda) lines
minus RV of low-(g_eff lambda) lines is a planet-free differential, by the same logic as
shallow-minus-deep (see `lbl_line_depth_cretignier2020.md`). This construction is my suggestion; the
paper itself is a modelling study.

## Reported results

* A spot field of about 1000 G produces an RV amplitude comparable to that of a temperature contrast of
  about 1000 K.
* With f = 1 %, v sin i = 2 km/s and B about 1 kG, the Zeeman signal alone exceeds 1 m/s; it is about four
  times larger at 1000 nm than at 500 nm; it has the same sign as the cool-spot signal.
* The signal does not depend on magnetic polarity (intensity spectra), so opposite polarities do not cancel.
* Changes of the *average* (non-localised) field by 100 G produce only about 10 cm/s of random jitter and
  no systematic signal.
* AD Leo: the RV amplitude does not decrease towards longer wavelength within the HARPS range.

## Limitations and failure cases reported

* Modelling paper; quantitative amplitudes depend on the assumed field geometry and spot temperatures.
* When spots are very cool they contribute little flux, and the Zeeman contribution shrinks.
* For the Sun, v sin i is about 2 km/s and facular fields are of order 1 kG with small filling factors:
  by the paper's toy scaling the Zeeman RV is plausibly at the tens of cm/s to 1 m/s level, i.e. relevant
  at our precision - my extrapolation, not a number from the paper.

## Planet-signal preservation

Not applicable to the model. A differential RV between high- and low-sensitivity line groups is
planet-free by construction.

## Related

`zeeman_unsigned_flux_lienhard2023.md` (uses the symmetric broadening signature as an indicator);
`lsd_line_selection_bellotti2022.md` (tests Lande-factor-based line selection on M dwarfs: little gain).

## Newer cards (added 2026-12-23)

* Lines with high and with near-zero Lande factor for a differential RV:
  `magnetic_line_lists_rittipruk2026.md`. AD Leo and EV Lac again: `chromaticity_carmenes_jeffers2025.md`,
  `anticorrelated_line_families_larue2025.md`.
