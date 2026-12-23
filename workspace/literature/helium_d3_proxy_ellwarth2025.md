# He I D3 line index (5877 Angstrom) as a proxy of solar magnetic activity: EXPRES Sun (Ellwarth et al. 2025)

Kind of approach: spectroscopic activity index from one chromospheric line; correlations only, no RV correction.

## Citations

* Ellwarth, M., Llama, J., Zhao, L. L., Brewer, J. M., Szymkowiak, A., Roettenbacher, R. M., Sikora, J. T.,
  Polanski, A. S., Saar, S. H. (2025). "The He I D3 Line as a Proxy for Magnetic Activity using EXPRES Solar
  Observations." arXiv:2510.27059, journal not checked. (Full text read, arXiv HTML.)
* Wang, Y., Osborne, C., Li, J., Leenaarts, J., Ji, H., Fletcher, L., de la Cruz Rodriguez, J. (2026). "The
  potential of the He I D3 5876 A line for diagnosing chromospheric flares." A&A, doi:10.1051/0004-6361/202661855.
  arXiv:2612.12592. (Full text read, arXiv HTML.)

## The findings in three sentences

He I D3 is a weak absorption line that is typically absent in quiet regions and deepens as solar activity rises.
An index over a 0.24 A wide window in daily mean EXPRES solar spectra follows the unsigned magnetic flux
(Spearman 0.94) and the SDO-derived RV (0.93) more closely than the S-index and H-alpha from the same spectra.
The advantage needs high S/N, and the correlation is weak in the quiet years.

## Method and findings

Definition of the index (all wavelengths vacuum, in Angstrom = A):

1. EXPRES solar feed, R = 137,500, exposures ended at S/N 500 (about 180 s), 899 days from October 2020 to March
   2025; tellurics divided out with SELENITE (`tellurics_and_microtellurics.md`).
2. Average the spectra of each day (S/N 400-1300, mean 800).
3. Master = median of all spectra, pixel by pixel.
4. Fit a straight line to the continuum around D3 in each spectrum and bring it to the level of the master (fit
   intervals not given).
5. Index = integral of master / daily spectrum over 5877.22-5877.46 A. A deeper line gives a larger index.

The window holds five of the six components (5877.2272, 5877.2423, 5877.2433, 5877.2536, 5877.2687 A; the sixth,
5877.5950 A, lies outside). The feature sits about 0.05 A redward of the strongest component; the authors blame
the overlap of components. An unidentified line blended with water lies inside the window at 5877.34 A.

Wang et al. follow a C3.6 flare with the Swedish Solar Telescope and a flare model: on the ribbon D3 was in
emission, while a nearby granulation pixel kept a steady absorption. The model predicts a few seconds of extra
absorption first (contrast 10-49 %), which was not seen.

## Data products needed

Spectra near 5877 A with a clean telluric correction, and a master spectrum. SDO data served only for
comparison.

## Reported performance

| Spearman rho, daily means | He D3 | H-alpha | S-index |
|---|---|---|---|
| unsigned magnetic flux (SDO/HMI) | 0.94 | 0.91 | 0.80 |
| RV derived from SDO images | 0.93 | 0.90 | 0.78 |

* He D3 against flux by year, 2020 to 2025: 0.26 (p = 0.12), 0.54, 0.76, 0.64, 0.84, 0.82.
* Single exposures: 0.78 (flux) and 0.76 (RV). On the days that have an S-index the 0.94 is unchanged.
* Precision: scatter of single exposures within a day 0.00015 at minimum, up to 0.0003 near maximum; signal
  about 0.001 where the S-index and H-alpha change by about 0.01. If the index is in A, 0.001 is a 0.4 % flux
  change in the window; photon noise per NEID epoch would be about 0.02 % (my arithmetic).
* Rotation period from yearly periodograms: 24.9 +- 1.3 d.
* No lag against flux or RV was examined, and no direct correlation with the S-index is given.

## Limitations and failure cases reported

* The RVs are model values from SDO images, not EXPRES velocities; nothing was corrected with the index.
* Within single years rho is lower, so part of the 0.94 is the rise of the cycle (my reading).
* S/N above about 800 and high resolution are recommended; the line is weak and blended with tellurics.
* A flare fills the line in and so lowers the index while activity is high (my inference from Wang et al.).

## Planet-signal preservation

A flux ratio in a fixed solar-frame window; a 1 m/s shift is 2e-5 A (my arithmetic). Not tested by injection.

## Relevance to NEID solar L2 data (librarian's remark)

* Works per epoch: 16 frames should give S/N of about 1500 here, above the 800 asked for. Shift to the solar
  frame first (500 m/s = 0.01 A). The window lies in echelle orders 104 and 105 (0-based index 69 and 68).
* Main risk: AESTRA II dropped 5875-5990 A in NEID data because water lines could not be cleaned
  (`tellurics_and_microtellurics.md`). Regress the index on `WVAPOR` and `ZENITH` before using it, and compare
  with the DRP indices `HeI_1` and `HeI_2`.
* rho = 0.93 still leaves about 37 % of the scatter (sqrt(1 - rho^2), my arithmetic): one regressor among
  several.
