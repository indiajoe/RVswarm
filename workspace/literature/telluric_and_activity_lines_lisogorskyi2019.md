# Telluric contamination and a list of 345 activity-sensitive lines in Alpha Cen B (Lisogorskyi et al. 2019)

Kind of approach: data vetting + line selection; micro-telluric contamination as a hidden RV error.

## Citation

* Lisogorskyi, M., Jones, H. R. A., Feng, F. (2019). "Activity and telluric contamination in HARPS
  observations of Alpha Centauri B." MNRAS 485, 4804. arXiv:1902.10711.

## The idea in three sentences

In ten years of HARPS spectra of Alpha Cen B, part of the RV scatter is not stellar: water-vapour lines
that are not masked shift relative to the stellar lines through the year and bias the RVs of individual
orders. Measuring the strength of a clean water line in every spectrum gives a contamination proxy against
which per-order RVs can be tested, so that affected orders or spectra can be dropped. Separately, dividing
spectra by a low-activity template reveals 345 lines whose flux or shape changes with activity.

## Algorithm, step by step

Telluric part:
1. Proxy: equivalent width of the H2O line at 6543.9 A (deep, no strong stellar neighbour), with its
   position tracked through the year (it moves by +-0.47 A in the barycentric frame); check with a second
   water line at 6548.6 A (r = 0.96 between the two).
2. Stellar template for that region from the driest spectra (EW < 0.002, humidity < 10 %); subtract it
   before measuring the telluric EW.
3. For every echelle order: order RV minus a smooth model of the binary motion, versus the water EW,
   binned (100 bins of 167 points). Orders whose RV trends with EW are flagged.
4. Remove flagged orders from the RV and reject the most contaminated spectra.

Activity part:
5. Relative spectra (high activity / low activity), visual inspection; measure EW and asymmetry changes of
   each candidate line and correlate with Ca II H&K -> list of 345 lines (their Appendix A).

## Data products needed

Spectra, per-order RVs, a water-vapour proxy. In our setting `ds.scalar('WVAPOR')` (the DRP telluric
model's fitted water column) and `ds.order_rv` allow step 3 directly, without measuring a water line.
The NEID flux is already telluric-divided, so what remains is the *residual* of that correction.

## Reported performance

* Discarding about 5 % of the data gives a data set with RMS improved by a factor of 2 (abstract).
* Removing affected orders reduces the disagreement between orders from about 4 m/s to 2 m/s.
* 345 activity-sensitive lines with varied behaviour (core flux, wings, width, asymmetry), spread over
  most orders; not all correlate with Ca II H&K.

## Limitations and failure cases reported

* One star, one instrument; the binary motion had to be modelled out first.
* The water proxy says nothing about O2 bands or about telluric lines too weak to see.
* Line identification is partly visual.
* The line list was built for a K1 dwarf.

## Planet-signal preservation

Dropping orders or spectra with a planet-blind criterion (water column) does not bias a planet. Order
RV *differences* versus water column are planet-free.

## Relevance (librarian's remark)

Our problem brief lists telluric contamination varying with water column and with the annual +-0.5 km/s
frame shift among the expected nuisances; Ford et al. (2024) also saw small changes when using line lists
with more or less aggressive telluric avoidance. A regression of (order RV - mean RV) on WVAPOR, ZENITH
and the barycentric velocity is the direct analogue of this paper's test.
