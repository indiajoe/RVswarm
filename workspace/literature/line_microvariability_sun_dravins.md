# Solar line strengths and shifts by line class: 3D models and HARPS-N (Dravins et al. 2023, 2024, 2026)

Kind of approach: measurement and 3D modelling of line groups (species, ionisation, strength, wavelength); no RV
correction.

## Citations

"Solar photospheric spectrum microvariability", full texts read (arXiv HTML):

* I. Dravins, D., Ludwig, H.-G. (2023). "Theoretical searches for proxies of radial-velocity jittering." A&A
  679, A3. doi:10.1051/0004-6361/202347142. arXiv:2308.10937.
* II. Dravins, D., Ludwig, H.-G. (2024). "Observed relations to magnetic activity and radial-velocity
  modulation." A&A 687, A60. doi:10.1051/0004-6361/202449707. arXiv:2404.08035.
* III. Dravins, D., Ludwig, H.-G., Steffen, M., Allende Prieto, C., Koesterke, L. (2026). "Radial velocities and
  line profiles in magnetic active-region granulation." A&A 710, A30. doi:10.1051/0004-6361/202659512.
  arXiv:2604.13166.

## The findings in three sentences

Quiet granulation shifts all photospheric lines in phase, by 1-2 m/s on the full disc, with amplitudes that
differ by 0.1-0.2 m/s between line classes (I). In HARPS-N solar spectra photospheric equivalent widths (EW)
changed by less than 1 % from 2016 to 2018, most for blue Fe II, with opposite signs within the Mg b triplet and
within the Balmer series (II). Strongly magnetic granulation makes lines narrower and more symmetric and turns
the convective blueshift into a redshift (III).

## Method and findings

I: CO5BOLD box, 5.6 x 5.6 Mm, 19-20 snapshots, LTE. Line shift = x0 of the fit y0 - a exp[-0.5 (|x-x0|/W)^c];
box values divided by 150-200 for the full disc. Jitter grows with line strength, is largest for Fe II (435 nm)
and falls to the red (Fe I at 430, 520, 670 nm); the largest group difference is strong Fe I at 520 nm minus
weak Fe I at 670 nm. Low-excitation lines jitter more at disc centre, less near the limb. RV does not follow
brightness, line width or line shape, and follows depth only weakly, in the strongest lines. Proposal: fit one
jitter series with class-dependent amplitudes (only plotted) to the group RVs.

II: 1000 spectra at airmass 1.0036-1.0120 from three summers; EW between fixed limits relative to pseudocontinua
placed symmetrically, normalised to the 3-year mean. Change with rising S-index:

| lines (air, nm) | EW change |
|---|---|
| Fe II 435-475, 14 segments | weaker, largest of the iron groups |
| Fe I 430-445 and 520-535, 12 segments | weaker |
| Fe I 670-685, 10 segments | inconclusive (noise) |
| Fe I, 10 lines around the G-band (429.84-431.33) | stronger |
| Mn I, 16 hyperfine-split lines, 511-644 | weaker, about 0.3 %, less than Fe |
| Mg b1, b2, b3 | about half a per cent; b1 opposite to b2, b3 |
| Mg I 457.1 | none |
| H-alpha, H-beta, H-gamma | weaker (large), unclear, stronger |
| Na D1, D2 | about 1 %, but follows water vapour |

Against RV: the same with more scatter (no coefficients). Fe II segments start at 441.3471, 441.6671, 449.1253,
450.8127, 451.5013, 452.0091, 454.1394, 457.6147, 458.2660, 462.0217, 465.6846, 466.6664, 467.0010, 473.1288
(0.02-0.07 nm wide; all limits: II, Appendix B).

III: 2400 G box. Full-disc shift, quiet to magnetic: mean of ordinary lines -308 to +130 m/s; Fe II 465.6981
-530 to +137. From their Table 1 (my arithmetic) the change averages +530 m/s for six Fe II and Cr II lines,
+411 for 21 neutral lines and is negative (-16 to -582) for Mg b, the Na D cores and the Ca IRT flanks. For
ordinary lines it is 211 + 0.74 x quiet blueshift (r = 0.81), so not proportional to it.

## Data products needed

RVs and EWs of line groups; a typed line list.

## Reported performance

No corrected RV. HARPS-N noise hid differential group RVs; about 10 cm/s per group is needed.

## Limitations and failure cases reported

* I: box p-modes remain; without them weak lines jitter more (`granulation_72_lines_lagae2026.md`).
* II: yearly trends of one declining phase only. The table seems to swap the limits of b1 and b3
  (516.6461-516.8454 for b1 518.3).
* III: one strong field (1600 G is more typical), no Zeeman splitting; the strongest lines are poorly modelled.

## Planet-signal preservation

EWs and RV differences between groups ignore a Doppler shift; not tested by injection.

## Relevance to NEID solar L2 data (librarian's remark)

* Planet-free candidates per epoch: RV(Fe II) - RV(Fe I); RV(ordinary) - RV(Mg b, Ca IRT flanks), which plage
  moves in opposite directions; EW of Fe II, Mn I; EW ratios b1/b2, H-alpha/H-gamma; Mg I 457.1 as null test.
  Unproven below yearly timescales. NEID wavelengths are vacuum: convert.
* My arithmetic: 1 % coverage of the 2400 G model changes RV(Fe II) - RV(neutral) by 1.2 m/s; granulation gives
  0.1-0.2 m/s, near the photon noise of a line group (0.06 m/s for the full spectrum).
