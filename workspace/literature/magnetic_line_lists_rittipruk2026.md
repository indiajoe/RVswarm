# Magnetically sensitive line lists: sunspot spectra (Rittipruk et al. 2026) and eps Eri (Jiang et al. 2023)

Kind of approach: line selection (scored empirical lists) for building indicators or down-weighting lines; no RV
test.

## Citations

* Rittipruk, P., Jones, H. R. A., Sithajan, S., Martin, W., Errmann, R., Lyubchik, Y. (2026). "New optical list
  of magnetically sensitive atomic lines based on spot and photosphere spectra of the Sun." Accepted by ApJ,
  journal not checked. arXiv:2612.07006. (Full text read, arXiv HTML.)
* Jiang, S., Roy, A., Halverson, S., Bender, C. F., Selgas, C., Otor, O. J., Mahadevan, S., Stefansson, G., et
  al. (2023). "Revisiting epsilon Eridani with NEID: Identifying New Activity-Sensitive Lines in a Young K Dwarf
  Star." AJ 167, 9. doi:10.3847/1538-3881/ad0b0b. arXiv:2311.10677. (Abstract, line selection and
  Table 2 read.) Data cube: doi:10.5281/zenodo.10085919.

## The idea in three sentences

Compare each line in the quiet photosphere with the same line in a sunspot and score how much it broadens and
how much its core fills in (Z-index). The same score on synthetic spectra that differ only in temperature
(T-index) warns of thermal responses; lines with Z >= 1 and Z > T form the list. Jiang et al. instead correlate
depth, FWHM and integrated flux of lines in NEID spectra of the young K dwarf eps Eri with activity indicators.

## Algorithm, step by step

1. Spectra: Kitt Peak FTS atlases of photosphere and umbra (R = 480,000, telluric-corrected); EXOhSPEC (R =
   70,000) means of the 5 darkest and of 25 spot exposures and of 30 quiet ones (one spot, June 2021).
2. Gaussian fit in a window of 2.5 line widths: FWHM and core flux; relative change (spot - quiet)/quiet.
3. Points per data set: FWHM change 15-50 % = 1, above 50 % = 2; core-flux change 10-25 % = 1, above 25 % = 2;
   else 0. Z = S_FTS + ceil[(S_5 + S_25)/2], so 0-8.
4. T: the same points for SYNTHE spectra of 5250 K (FTS) or 5550 K (EXOhSPEC) against 5777 K.
5. Lines at 3950-6670 Angstrom (A) with depth 0.10-0.90, prominence above 10 %, neighbours more than 25 samples
   (0.05-0.17 A) away, seen in both regions, no molecular line within 0.075 A; flagged as blended if the mean
   width exceeds 50 % of the line spacing, dropped above 100 %.

Of 3796 candidates 2617 could be scored, 1542 pass, 39 have Z >= 6. All unblended ones with Z >= 6 and T <= 1,
in A, with Lande factor (all but Mn I also show Stokes V above 5 sigma in plage atlases):

* Fe I: 6302.493 (2.49; Z = 8), 4438.342 (2.49; Z = 7), 4704.948 (2.49; Z = 7), 4480.137 (1.17), 4669.171
  (1.92), 5225.526 (2.25), 5250.209 (3.00), 5391.459 (1.41), 5483.098 (1.86), 5543.935 (1.61), 5562.705 (1.54),
  5712.131 (2.01), 5775.080 (1.42), 6151.617 (1.84), 6475.624 (1.90), 6481.869 (1.50), 6663.441 (1.50).
* Others: Mn I 4070.280 (3.32), Zn I 4722.153 (1.75), Fe II 5425.249 (1.24), 6149.246 (1.35), 6456.380 (1.18),
  Cr II 5237.322 (1.34), Sc II 5641.001 (1.50), 5657.896 (1.49), 5669.042 (1.49).
* Fe I from older lists, Z = 5, T <= 1: 4635.846, 4690.138, 4967.897, 5044.211, 5247.050, 6200.312, 6219.280,
  6232.640, 6246.318.
* Insensitive (factor -0.01, -0.02): Fe I 5434.523 (Z = 0, T = 2), 5691.496.

Rittipruk et al. do not say air or vacuum; theirs are air values (inferred: Dravins et al. 2026 list Fe I 525.0209 nm
as air). The full table exists only as machine-readable Table 4 of the ApJ version.

Jiang: 32 NEID epochs of eps Eri in six months, about 11,500 lines; Gaussian fit within 0.2 A of the centre; a line
counts if its depth, FWHM and integrated flux all follow the S-index (rule |tau| >= 0.4, yet Table 2 has 0.29 for
one FWHM), after a check by eye. The nine, in A, VACUUM: Fe I 4604.23, 4731.01, 4941.07, 5111.84 (blend), 5508.31;
V I 4828.80, 4833.78; Mn I 5434.05, 6018.31 (blend). |r| of depth with the S-index: 0.66-0.91.

## Data products needed

A typed line list; per-line widths, core fluxes or RVs.

## Reported performance

No RV or time-series test. 10 of 78 published magnetic or activity lines score Z = 0. I recomputed Z from the
printed changes: 111 of 117 entries agree, the rest sit on a threshold. Jiang: 4 of the nine
lines are not in the list of Wise et al. 2018 (`activity_sensitive_line_lists.md`); the authors advise to drop all
nine from RV masks.

## Limitations and failure cases reported

* Z is an empirical score, not proof of a magnetic origin; T depends on the models; Z = 0 does not mean
  insensitive.
* My remarks: umbra is not plage, which dominates solar RVs. Ionised lines weaken in cool gas, and T assumes
  5250 K although 4000 K is quoted for umbrae, so some high Z may be thermal. Check all lines, 6302.493 too, for
  telluric O2 and water.

## Planet-signal preservation

Fixed lists absorb nothing; widths, core fluxes and RV differences between line groups ignore a Doppler shift.
Not tested.

## Relevance to NEID solar L2 data (librarian's remark)

* Per epoch: mean width or RV of sensitive minus insensitive lines of similar depth, or a short list for the fit
  in `zeeman_unsigned_flux_lienhard2023.md`. Convert the air values to vacuum first (+1.15 to
  +1.84 A, my arithmetic); those of Jiang et al. are vacuum.
* The scores describe pure spot light; on the full disc they shrink with the spot or plage coverage, so average
  many lines.
