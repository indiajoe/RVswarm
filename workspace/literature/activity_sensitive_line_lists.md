# Finding activity-sensitive lines from flux (depth) variability: Wise 2018, Ning 2019, Thompson 2017/2020

Kind of approach: line selection / new indicators from line-strength changes (not line RVs).

## Citations

* Wise, A. W., Dodson-Robinson, S. E., Bevenour, K., Provini, A. (2018). "New Methods for Finding
  Activity-sensitive Spectral Lines: Combined Visual Identification and an Automated Pipeline Find a Set of
  40 Activity Indicators." AJ 156, 180. doi:10.3847/1538-3881/aadd94. arXiv:1808.09009.
* Ning, B., Wise, A., Cisewski-Kehe, J., Dodson-Robinson, S., Fischer, D. (2019). "Identifying
  Activity-sensitive Spectral Lines: A Bayesian Variable Selection Approach." AJ 158, 210.
  doi:10.3847/1538-3881/ab441c. **Not read**: the journal page could not be fetched; listed for completeness.
* Thompson, A. P. G., Watson, C. A., de Mooij, E. J. W., Jess, D. B. (2017). "The changing face of Alpha
  Centauri B: probing plage and stellar activity in K dwarfs." MNRAS 468, L16. (Not read; summarised via
  the 2020 paper.)
* Thompson, A. P. G., Watson, C. A., Haywood, R. D., Costes, J. C., de Mooij, E., Collier Cameron, A.,
  et al. (2020). "The spectral impact of magnetic activity on disc-integrated HARPS-N solar observations:
  exploring new activity indicators." MNRAS 494, 4279. arXiv:2004.09830.

## The idea in three sentences

Besides Ca II H&K and H-alpha, many ordinary photospheric lines change their core flux or depth with
activity. They can be found empirically by correlating each line's core flux with a known activity index
(Wise et al.), by Bayesian variable selection (Ning et al.), or by dividing high-activity spectra by a
low-activity template and looking for "pseudo-emission" features (Thompson et al.). The resulting lines
give new activity indicators, or a list of lines to exclude or down-weight in RV extraction.

## Algorithm, step by step

Wise et al. (2018):
1. HARPS spectra of an active star (Epsilon Eri) with clear rotational modulation of the S-index.
2. For each line, measure the core flux (and the "half-depth range") in every spectrum; correlate with
   the S-index (Kendall's tau); inspect plots order by order -> 193 lines of interest.
3. Automated check on a quieter star (Alpha Cen B): keep lines with |tau| >= 0.5 and with periodogram power
   at the rotation period -> 39 lines whose core flux tracks the S-index (the abstract quotes "> 40").
   Fe I 5250 A (magnetically sensitive) shows a strong correlation of its half-depth range with the S-index.

Thompson et al. (2020), Sun with HARPS-N:
1. Use the 2-D (order-by-order) spectra; stack per day in the solar frame.
2. Choose low-activity days (by log R'HK and by resolved-disc filling factors) to build a master template per
   order; divide high-activity stacks by it -> "relative spectra".
3. Remove an instrumental etaloning ripple that becomes visible at this S/N (period varying along the
   order), by fitting it.
4. Identify pseudo-emission features (line cores filling in) and measure their strength; correlate with
   log R'HK and with facular and spot filling factors.
5. Trailed relative spectra show the features drifting redward over half a rotation.

## Data products needed

High-S/N spectra, a continuum normalisation, an activity index (available from the L2 files: `CaIIHK`
etc.). Thompson et al. used SDO images to *interpret* the features (not allowed as an algorithm input
here, and not needed to compute relative spectra).

## Reported performance

* These papers do not report corrected-RV scatter. They report indicators and line lists.
* Thompson et al. (2020): pseudo-emission features correlate well with log R'HK and with the facular filling
  factor, weakly or not with spot filling factor and with H-alpha/Na D/He I indices; they respond to a
  facular region rotating into view when no spot is present.
* Siegel et al. (2022) later built the depth metric on this idea (see `depth_metric_siegel2022.md`), and
  Cretignier et al. (2021) show per-pixel flux correlations with the S-index of |R| > 0.4 in Alpha Cen B.

## Limitations and failure cases reported

* Selection by correlation with an S-index inherits the S-index's lag with respect to RV (Collier Cameron
  et al. 2019, as cited by Siegel et al. 2022).
* Relative spectra at S/N of thousands expose instrumental patterns (etaloning) of the same size as the
  stellar features; these must be modelled first.
* A flux change in a line does not by itself imply an RV change (Dumusque 2018 makes this point): symmetric
  depth changes shift the RV only through blends and asymmetries.
* Line lists are star-specific (K dwarfs vs the Sun).

## Planet-signal preservation

Core flux and depth are shift-invariant if the line is located before measuring (or the window is wide
enough); relative spectra must be formed after aligning to the template, otherwise a shift produces an
antisymmetric (derivative-shaped) residual, which is distinguishable from the symmetric filling-in.
Used as regressors, a handful of depth indices carry little capacity to absorb a planet.

## Newer cards (added 2026-12-23)

* Newer lists: `magnetic_line_lists_rittipruk2026.md`. Behaviour of solar line classes:
  `line_microvariability_sun_dravins.md`. Correct throughput drifts before measuring line strengths:
  `precision_floors_espresso_hpf_2025_2026.md`.
