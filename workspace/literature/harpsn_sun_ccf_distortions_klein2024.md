# CCF distortions split from shifts on the HARPS-N Sun (Klein et al. 2024); mean magnetic field as proxy

Kind of approach: CCF-shape PCA after removing the Doppler direction, linear projection, then Gaussian
processes.

## Citations

* Klein, B., Aigrain, S., Cretignier, M., Al Moulla, K., Dumusque, X., et al. (2024). "Investigating stellar
  activity through eight years of Sun-as-a-star observations." MNRAS 531, 4238. doi:10.1093/mnras/stae1313.
  arXiv:2405.12065. (Full text read, arXiv HTML.)
* Rescigno, F., Mortier, A., Dumusque, X., et al. (2024). "The Mean Longitudinal Magnetic Field and its Uses in
  Radial-Velocity Surveys." MNRAS 532, 2741. doi:10.1093/mnras/stae1634. arXiv:2406.20023. (Full text read, arXiv HTML.)

## The idea in three sentences

Remove from each residual CCF its projection on the derivative of the mean CCF; an SVD of the rest gives time
vectors of pure shape change. CCFs rebuilt from these vectors yield a shape-driven RV, and the observed RV minus
it is the shift-driven RV. This halves the solar scatter and takes out the cycle, but leaves a rotation signal
that the authors model with GPs.

## Algorithm, step by step

1. HARPS-N 5-min spectra 2015-2023 (cloud-free probability > 0.95, airmass < 2.25), daily stacks, normalised,
   cleaned with YARARA V1 but with its activity correction put back: 1880 daily CCFs.
2. C_R = inverse-variance weighted mean CCF; C = CCFs - C_R (epochs x velocities); D = dC_R/dv.
3. C_D = C D D^T/(D^T D); C_S = C - C_D; SVD of C_S gives time vectors U_1..U_k.
4. Keep components with a larger eigenvalue than any found in about 10 matrices of white noise drawn from the
   CCF errors: k = 4.
5. C_par = U U^T C; v_par = Gaussian fit to C_par + C_R; v_perp = v_obs - v_par.
6. Planets: fit v_p with P = I - U U^T applied to (v_obs - v_p), plus a jitter term.
7. GP: quasi-periodic kernel (as printed the length scales are not squared, probably a slip); in the
   multi-series version each series = A G + B G' + C, one latent GP G.

## Data products needed

CCFs, RVs; for the GP also FWHM or S-index. B_l needs SDO images or polarimetry.

## Reported performance (RMS, m/s, in-sample)

| years | v_obs | v_perp | v_par |
|---|---|---|---|
| 2015-2018 | 1.34 | 1.08 | 0.97 |
| 2018-2021.8, minimum | 1.07 | 1.00 | 0.50 |
| 2021.8-2023.7, rise | 1.98 | 1.11 | 1.69 |
| all | 2.05 | 1.06 | 1.76 |

* v_par takes the cycle and most power beyond 100 d; v_perp keeps strong power at the rotation period and
  harmonics. After GPs 0.6-0.8 m/s remain (supergranulation, instrument).
* One GP fits all years of v_perp (white-noise term 0.62) but not of v_obs (1.8). GP of v_perp in the three
  spans: period 26.01, 27.32, 27.36 d; evolution time 18.8, 20.7, 21.9 d; lambda_p 0.18, 0.35, 0.23 (many
  harmonics).
* Without YARARA v_perp has 1.36 m/s, and U_1 follows the half-year and one-year width changes instead of
  activity.
* SOAP2 simulations: 86 % of a spot, 94 % of a facula and 78 % of a mixed signal removed.
* Mean longitudinal field B_l (signed, HMI, 13 years): Spearman with the HMI-model RV 0.02, |B_l| 0.42. Its RMS
  over 27 d follows the smoothed RV (0.77; 0.67 for HARPS-N RVs; S-index and BIS 0.75). In 100-d sets of daily
  points only its GP finds the rotation period at every activity level. It adds the period and the cycle
  envelope, not the RV.

## Limitations and failure cases reported

* Shift and shape directions are not orthogonal: up to 0.1 m/s of activity stays in v_perp in the SOAP2 test.
* Blind to shifts without distortion (supergranulation, meridional flow). Only 7 % gain at minimum.
* The -7.5 d lag between B_l and RV is unstable.

## Planet-signal preservation

* A thousand circular planets in the CCFs (K 0.05-5 m/s, 1-500 d; period and phase known): recovered/injected
  slope 1.03 +- 0.1, worse near P_rot, one year and half a year. Found (within 1 sigma of K, 3 sigma from zero):
  29 % at K = 0.2 m/s, almost none below; 20 % beyond 300 d.
* With 250-1750 random epochs the K error falls as N^-1/2 and is half that of raw RVs.
* K = 0.4 m/s, 100 d, 460 epochs per season: error 0.06-0.07 m/s with v_obs + FWHM in a joint GP, 0.09-0.12 with
  v_perp + GP, 0.12-0.22 with v_obs + GP.

## Relevance to NEID solar L2 data (librarian's remark)

* Steps 2-5 need no timing and run on 500 single L2 epochs; four vectors absorb little of a planet. A cheap
  baseline, close to `dcpca.md`.
* YARARA has no NEID counterpart: remove the annual width terms and era offsets first, or they fill U_1.
* Neighbouring NEID CCF steps are correlated: rebin or inflate the errors as Klein et al. did, or step 4 keeps
  noise.
* The rotation term left in v_perp varies within days; one epoch every few days samples it poorly.
* B_l has no stand-in: NEID measures no polarisation, and Zeeman broadening gives unsigned flux.
