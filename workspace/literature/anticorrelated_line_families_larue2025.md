# Two anti-correlated line families from per-line spot contrast: EV Lac, SPIRou + SOPHIE (Larue et al. 2025)

Kind of approach: line-by-line RVs grouped by a physical line property (spot-to-photosphere contrast, from
model spectra); activity cancelled by balancing two groups of opposite sign.

## Citations

* Larue, P., Delfosse, X., Carmona, A., Meunier, N., Artigau, E., Bellotti, S., et al. (36 authors) (2025).
  "Chromaticity of stellar activity in radial velocities: Anti-correlated families of lines on the M dwarf EV
  Lac with SPIRou and SOPHIE." A&A 701, A216. doi:10.1051/0004-6361/202554963. arXiv:2509.17911. (Full text
  read, arXiv HTML; figures not seen.)

## The idea in three sentences

A dark spot distorts a disc-integrated line only as far as the absolute line depth differs between spot and
photosphere: lines weaker in the spot shift the usual way, lines stronger in the spot the opposite way. On EV
Lac (M3.5 V) about half of the near-infrared lines are of the second kind, so the activity RV nearly cancels
there. Choosing the line list so that both families weigh the same should cancel the rest.

## Algorithm, step by step

1. Line-by-line RVs (LBL 0.63.002, `lbl_artigau2022.md`) without its statistical line rejection; lines with an
   abnormal mean error removed by hand.
2. Contrast of a line: C = (D_phot / D_spot) x (F_phot / F_spot), with D = (continuum - minimum) / continuum and
   F = continuum flux, the mean of the two ends of the line window, from PHOENIX spectra: photosphere 3300 K,
   spot first 3000 K.
3. C > 1: normal sign; C = 1: no RV signal; C < 1: reversed sign ("anti-contrast").
4. Zeeman: drop lines with effective Lande factor (VALD) above 1.2.
5. Spot temperature: for 2800 to 3200 K in steps of 100 K, RVs from lines with C in [1.05, 4], [1/1.05, 1.05]
   and [1/4, 1/1.05]; fit sinusoids at half the rotation period (4.36 d); a line of amplitude against log C
   gives the C of zero signal, ideally 1. Result: slightly above 3200 K.
6. Balance (at 3200 K): split the lines at C_neutral; weight = C / error for C > 1, (1/C) / error for C < 1;
   discard the C_cut % most extreme lines, then the most extreme lines of the heavier family until the two sums
   of weights agree; merge and compute the RV. Scan both parameters for the lowest RMS.

## Data products needed

Spectra and line-by-line RVs. External: PHOENIX model spectra, Lande factors.

## Reported performance (RMS in m/s, seasons 2020 and 2021)

* LBL pipeline: 95.7 in the optical (387-694 nm, mean error 2.8), 6.3 in the infrared (950-2350 nm, mean error
  2.1): a factor of 15, where earlier spot simulations allow at most 5.
* Infrared families (3000 K spot): 7180 lines with C > 1.05 give 13.7; 9464 lines with C < 0.95 give 19.1;
  anti-correlated (no coefficient given).
* Correction (infrared): 8.70 (mean error 3.50) for all lines with Lande factor up to 1.2; nearly 1 m/s less at
  the best setting (C_neutral 1.03, about 25% of lines removed). The Lande cut itself had gained 0.22.
* My comparison: LBL with its own line rejection has 6.3 in the same seasons, below the "corrected" 7.7 (8.70
  minus 1). Not discussed there.

## Limitations and failure cases reported

* In-sample: both parameters are chosen by the RMS that is reported; most settings raise it.
* Zeeman effect: expected to grow as wavelength squared, but lines with Lande factor > 1.2 and C in [0.75,
  1.333] gave no conclusion (35 lines in the optical; molecular lines lack Lande factors).
* Convection is not modelled. The authors recall that similar opposite-sign lines of Alpha Cen B
  (`lbl_line_depth_cretignier2020.md`, `formation_temperature_rv.md`) were ascribed to inhibited convection.
* In the optical almost no line has C < 1 on this star, so the authors expect no use there.
* Lines with C near 1 still carry signal (imperfect model spectra). One star; no faculae.

## Planet-signal preservation

Not tested. Any weighted mean of line RVs with weights summing to one keeps a planet in full (my remark); only
the search for minimum RMS is a risk.

## Relevance to NEID solar L2 data (librarian's remark)

* Carries over: the algebra, which needs no time sampling. Choose line weights w_i with sum w_i = 1 and
  sum w_i s_i = 0, where s_i is the response of line i to an activity mode; one condition per mode.
* Breaks: spot contrast is the small term on the Sun (`physics_of_activity_rv.md`); inhibited convection, the
  large one, moves most lines the same way. A solar second family would be cool-formed line cores.
* Model spectra are external. Substitute: get s_i by regressing each line's RV on a shift-free proxy (Ca II H&K,
  CCF shape) in some blocks of days, and test on others.
* The authors expect the formula to work for faculae with a hotter spectrum; not tried.
