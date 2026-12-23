# RVs binned by line-formation temperature (Al Moulla et al. 2022, 2024)

Kind of approach: line-by-line / pixel-by-pixel RVs grouped by photospheric formation height from
spectral synthesis.

## Citations

* Al Moulla, K., Dumusque, X., Cretignier, M., Zhao, Y., Valenti, J. A. (2022). "Measuring precise radial
  velocities on individual spectral lines. III. Dependence of stellar activity signal on line formation
  temperature." A&A 664, A34. doi:10.1051/0004-6361/202243276. arXiv:2205.07047.
* Al Moulla, K., Dumusque, X., Cretignier, M. (2024). "Measuring precise radial velocities on individual
  spectral lines. IV. Stellar activity correlation with line formation temperature." A&A 683, A106.
  arXiv:2312.10836.

## The idea in three sentences

Different parts of one line form at different heights: the core high (cool), the wings near the continuum
deep (hot). Using spectral synthesis, every wavelength point is assigned the temperature T_1/2 at which
half of the emergent flux has been contributed, and template-matching RVs are computed separately for
groups of pixels in different T_1/2 ranges. Activity affects the temperature bins differently (even with
opposite sign), whereas a planet shifts them all equally.

## Algorithm, step by step

1. Synthesis: PySME with a 1-D plane-parallel model atmosphere and a VALD line list gives, for each
   wavelength, the source function and opacity on an optical-depth grid. Cumulative contribution function
   `C(tau_lambda) ~ integral_0^tau S exp(-tau') dtau'`, normalised to its last point; convert tau -> T with
   the model T(tau); T_1/2 = temperature where C = 0.5 (linear interpolation). Done for every pixel of the
   master spectrum.
2. Line selection: unblended lines whose observed and synthetic profiles agree (flux residual criteria,
   their section 3.2); 770-780 lines survive for the Sun.
3. Divide the full T_1/2 range (Sun: 4095-5457 K) into N equal bins, N = 1..4. For each line, the pixels
   falling in a bin form a "segment" (core = coolest bin; hotter bins = two symmetric wing pieces).
   Segments with fewer than 3 pixels are dropped.
4. RV of each segment in each spectrum by first-order template matching against the master (Bouchy et al.
   2001 formalism, as in Dumusque 2018) -> array [N_spec, N_line, N_temp] with uncertainties.
5. Curate: iterative 4-sigma clipping of RVs and (upper side only) of uncertainties; reject segment time
   series with > 5 % outliers or with z = RMS / median error < 2.
6. Inverse-variance weighted mean over lines for each bin -> [N_spec, N_temp] RV series.
7. (2024 paper) convective blueshift of line cores of the master spectrum versus core T_1/2 as a
   consistency check; spectra nightly stacked and cleaned with YARARA first.

## Data products needed

Spectra and a master spectrum; **external** synthesis (stellar parameters, model atmosphere, atomic line
list) to compute T_1/2. Under this collaboration's rules a typed-in line list with citation is allowed,
but a spectral-synthesis code and model atmosphere are not among the default packages; line depth and
position within the line profile (normalised flux level) are the data-only substitutes
(see `lbl_line_depth_cretignier2020.md`).

## Reported performance

* HARPS-N Sun, 105 daily spectra over 4 active months of 2016: RMS for one bin 1.25 m/s; two bins 1.17
  (cool) / 1.32 (hot); three bins 1.69 / 1.22 / 1.39 m/s. The coolest bin shows a signal *anti-correlated*
  with the total RV and stronger power at half the rotation period; the hottest bins correlate best with the
  simulated convective-blueshift-inhibition component (SOAP-GPU fed with simultaneous solar images).
* HARPS-N Sun, 607 daily spectra over 3 years: the coolest and hottest bins are dominated by the magnetic
  cycle with opposite signs; intermediate bins are least affected at low frequency.
* 2024 paper, 12 stars G2V-M1V at S/N about 100-300: hot (near-continuum) parts generally correlate with the
  S index, cool (core) parts generally anti-correlate; convective blueshift of line cores is linear in
  T_1/2 with a slope that steepens with effective temperature.
* Neither paper reports a final corrected-RV RMS or an injection-recovery test (none found in the text I
  read); they establish the differential signal, not a finished correction.

## Limitations and failure cases reported

* Depends on the accuracy of 1-D LTE synthesis; the strongest lines (whose cores populate the coolest bin)
  need non-LTE; synthesis gets less reliable for cooler stars.
* The cool-bin behaviour is not explained by the convective-blueshift simulation; a lag has to be invoked to
  match the flux effect - physics incomplete.
* Segment RVs are noisy: the first paper needed S/N > 1000 (Sun, Alpha Cen B); the second needed nightly
  stacking and YARARA cleaning.
* Few lines populate extreme bins (16 % of lines in the coolest of three bins).

## Planet-signal preservation

All bins share the planet's shift, so differences between bin RVs are planet-free regressors and any
fixed linear combination of bin RVs with weights summing to one has planet transfer 1. This is the cleanest
route to planet-safe activity regressors in the line-by-line family. In the 2024 paper known planets
above a few m/s were removed by YARARA before the analysis.

## Librarian's remark

"Hot bin minus cool bin" is a generalisation of the wing-versus-core bisector idea applied per line with
physically motivated grouping; with NEID solar S/N (about 1150 per pixel at 660 nm in the 4-exposure mean)
the segment RVs should be measurable. Guess, not from the papers.

## Newer cards (added 2026-12-23)

* Solar RVs by formation temperature at high and low activity: `gp_temperature_binned_rvs_rescigno2025.md`.
  Temperature shells as network input: `deep_learning_solar_spectra_gomezvargas2026.md`.
