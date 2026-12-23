# Granulation in 72 simulated solar lines: RV, line-strength and depth jitter by line type (Lagae et al. 2026)

Kind of approach: 3D simulation and spectral synthesis; line-by-line sensitivity to granulation; no correction.

## Citations

* Lagae, C., Frame, G., Cegla, H. M., Witzke, V., Holzreuter, R., Shelyag, S., Watson, C., Shapiro, A. (2026).
  "Towards understanding stellar variability at the sub m/s level: granulation-induced variability across the
  optical spectrum." MNRAS 551, stag1412. doi:10.1093/mnras/stag1412. arXiv:2608.02240. (Full text read,
  arXiv HTML.)
* Vukadinovic, D., Sowmya, K., Vasilyev, V., Witzke, V., Collier Cameron, A. (2026). "Metallicity does not
  reorder line-to-line sensitivity to granulation in solar-like stars." ApJ 1013, 46. doi:10.3847/1538-4357/aeb6d5. arXiv:2610.11763.
  (Full text read.)
* Anna John, A., Al Moulla, K., Rescigno, F., San Nicolas Martinez, C., Collier Cameron, A., Wilson, T.,
  Meunier, N., Sulis, S. (2026). "Connecting Granulation and Magnetic Activity in Radial Velocities: ..." Cool
  Stars 23. doi:10.5281/zenodo.22025729. arXiv:2608.24969. (Full text read; a discussion summary, no new
  results.)

## The findings in three sentences

Without p-modes, shallow and high-excitation lines have the largest granulation RV jitter and strong lines the
largest equivalent-width (EW) jitter. EW is anti-correlated with the RV in all 72 lines, line depth only in
strong ones, and most lines vary in phase. On the full disc the EW signal is about 0.001 mA per line, far below
single-line errors.

## Method and findings

* MURaM box without magnetic field (9 x 9 x 5 Mm, 129 snapshots, 30 s apart); LTE, R = 500,000; 5500-5600 and
  6100-6200 A (air); mu = 0.2-1.0; 11 elements (line list: their Appendix A).
* p-mode removal: each pixel is classed as granule top, outer granule or lane (logistic regression on RV, EW,
  continuum); I(t) = sum_c f_c(t) <I_c>, with filling factors f_c(t) and time-averaged class profiles <I_c>.

| rms jitter in the box | weak lines | strong lines | Spearman with depth ; excitation |
|---|---|---|---|
| RV, disc centre (m/s) | 20-40 | 15-25 | -0.8 ; 0.76 |
| RV, mu = 0.4 (m/s) | 30-50 | 11-40 | -0.77 ; 0.58 |
| EW, disc centre (mA) | 0.03-0.18 | 0.14-1.0 | 0.87 ; not given |
| EW, mu = 0.4 (mA) | 0.01-0.30 | 0.12-1.05 | 0.79 ; -0.14 |

* log gf does not matter (-0.17); trends with wavelength or ionisation are not quantified.
* With p-modes left in, strong lines jitter more at disc centre, as in `line_microvariability_sun_dravins.md`.
* Best shape measure: EW. Its Spearman with RV is below -0.6 for every line and tends to -1, with a steeper
  slope, for strong lines. Depth-RV is below -0.75 for depths above 0.75 but -0.6 to 0.05 for depths below 0.5
  (disc centre; at mu = 0.4 depth fails for three weak lines only).
* 48 Fe I and Ca I lines share nearly the same filling factors; the shallowest lines differ most.
* Vukadinovic: artificial iron-like lines at 629.953 nm. Ionised lines shift more than neutral ones; EW jitter
  does not separate them. Larger velocities alone raise the shift jitter, hardly the EW jitter. The line ranking
  largely holds from M/H = -1.0 to 0.5 and from centre to limb.
* Open questions (Anna John): how granulation and magnetic field interact; supergranulation has no known
  indicator and seems to evolve faster at high activity; no single technique will do; use planet-free inputs and
  common solar test sets.

## Data products needed

Per-line EWs, depths and RVs; excitation potentials.

## Reported performance

* No RV is corrected. Quoted from earlier work: rms cut by up to 60 % without noise, at most 10 % at S/N 1000
  with thousands of lines (`magnetoconvection_simulations.md`).
* Full-disc EW jitter 0.001 and 0.0013 mA (Fe I 6151, 6173), about 150 times below disc centre; single-line
  error 0.214-0.285 mA at R = 190,000, S/N 400: sigma_W = 1.5/SNR sqrt(FWHM dx) or lambda sqrt(n_pix)/(R SNR).
  They suggest co-adding several hundred strong lines.

## Limitations and failure cases reported

* No magnetic field or supergranulation, one hour; GRASS (cited, not read) found no such trends.
* One sentence of the conclusions says strong lines also vary more in RV, against abstract and results.
* With centre-of-gravity RVs the depth trend is weak (-0.43).

## Planet-signal preservation

EW and depth ignore a Doppler shift; not tested.

## Relevance to NEID solar L2 data (librarian's remark)

* Per epoch: common EW mode of strong lines, or RV(shallow) - RV(strong). My arithmetic: at S/N 2200 one line
  gives 0.03 mA, so 0.0013 mA needs about 500 lines for S/N = 1 and a continuum stable to 1e-5.
* Activity changes EWs by 0.3 % or more over the cycle (Dravins), some 200 times the granulation term, so an EW
  regression finds activity first.
