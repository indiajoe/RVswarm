# FLARES: greedy, metric-guided line selection for line-by-line RVs of NEID solar data (Pandey et al. 2026)

Kind of approach: line-by-line RVs plus data-driven iterative line selection that minimises the RMS of the
combined RV series; in-sample, NEID Sun.

## Citations

* Pandey, K., Ford, E. B., Salzer, J. M., Cisewski-Kehe, J., Zhao, L. L., Gupta, A. F., Palumbo, M. L., III,
  Terrien, R. C., et al. (2026). "Improving the Precision of Line-by-Line Radial Velocities: A Data-Driven
  Iterative Algorithm for Spectral Line Selection." AJ 172 (article number not verified).
  doi:10.3847/1538-3881/aeb7dd. arXiv:2606.29552 (v1, 28 Jun 2026, public, CC BY 4.0). (Full text read,
  arXiv HTML, apart from the last ~6,000 characters.) Author lists differ: arXiv v1 names 20 authors, the AAS
  figure-database record 23 (adding C. F. Bender, S. E. Logsdon, H. Zhang, in a different order).
* This is the preprint flagged but unread in INDEX.md; the full title ends "... for Spectral Line Selection".

## The idea in three sentences

Measure an RV for each of ~2,800 vetted lines in daily-combined NEID solar spectra and form the daily RV as a
fixed-weight mean over a chosen subset of lines. FLARES builds the subset by elimination: at each step it
draws candidates from both extremes of 14 line properties (activity correlation, autocorrelation at 30 and
365 d, atomic data, S/N, wavelength, detector position, depth, width), tries removing each, and permanently
drops the one whose removal lowers the RMS most. The minimum along the path is 1.12 m/s with 24 lines,
against 2.01 m/s for all lines.

## Algorithm, step by step

1. Data: NEID solar spectra 1 Feb 2021 - 8 Sep 2025, DRP v1.4, in three runs (149, 170 and 64 days; 383 days;
   ~87,800 exposures), excluding the Contreras-fire interval up to 1 Dec 2022; per-run cuts on mean
   pyrheliometer and exposure-meter flux.
2. Each day's exposures combined with a Matern-5/2 GP; each order normalised by its 95th-percentile flux;
   orders 55-173.
3. Per line: 15-pixel window, least-squares Gaussian plus continuum fit; RV from the fitted centre against
   the VALD rest wavelength; uncertainty from 100 photon-noise realisations; per-run mean removed.
4. Daily RV: weighted mean with one fixed weight per line (10th percentile over days of its inverse
   variance, normalised); error sqrt(sum W^2 sigma^2).
5. Vetting: 3,830 line/order pairs -> 2,809 after a two-pass filter (lines redward of order 85 and many in
   orders 114-134 removed).
6. FLARES loop: for each metric take the N_pool largest and N_pool smallest values (N_pool = 10, or 10 % of
   the remaining lines once fewer than 100 remain); draw one line from each pool (28 candidates); remove the
   one whose removal gives the lowest RMS of the daily RVs, even if every removal raises it; repeat down to
   one line; report the minimum.
7. Robustness: 100 Monte Carlo repetitions with different random draws.

## Data products needed

High-S/N spectra with variances and wavelength solutions; a line list with atomic data (VALD); per-line
correlation with Ca II H&K and autocorrelation of line RVs; detector pixel; time stamps.

## Reported performance (all on the same 383 days; no held-out evaluation)

* All lines: 2.012 m/s (line-by-line) against 2.129 m/s for a CCF following Ford et al.; photon limit
  ~0.05 m/s for all lines and ~0.2 m/s for the best 20-30 lines.
* Random subsets: best 2.011 m/s at ~1956 lines. Depth bins: shallowest ~2.3 m/s, deepest ~1.7 m/s.
* Ranking lines by their own RV RMS: 1.457 m/s at 27 lines; FLARES on depth alone: 1.630 m/s at ~150 lines.
* FLARES: 1.122 m/s with 24 lines; Monte Carlo best ~1.150 m/s with ~25 lines; run-to-run spread
  <= 0.01 m/s down to ~300 lines and <= 0.1 m/s at the minimum; Jaccard overlap of the best 20-30 lines ~0.6.
* One metric category at a time: morphology 1.25, atomic 1.29, instrumental 1.32, damping 1.36, activity
  ~1.5 m/s.
* Selected lines are deep (best 100: depth >= 0.7), high-S/N, central on the detector (pixels 2000-7000),
  redder, weakly correlated with Ca II H&K, wider, with Lande factors near 1.5.

## Limitations and failure cases reported

* Greedy: may discard lines whose variations cancel those of other lines; results depend on random draws.
* Residual ~1.1 m/s is far above the photon limit; 14 metrics do not capture all variability.
* Tested only on high-S/N daily solar averages; behaviour at lower S/N or sparser sampling unknown.
* Run 3 suffers from PCF-related wavelength-calibration problems; the reddest orders are telluric-contaminated.

## Planet-signal preservation

Not tested: no injections and no out-of-sample evaluation in the paper. Librarian's remark: a pure Doppler
shift moves every line equally, so dropping lines cannot remove a planet in expectation; but picking 24 of
2,809 lines by minimising the RMS of the very series being cleaned is a vast search on 383 points and can
shrink any variance in that series, a planet's included (compare the attenuation of injected planets under
sub-mask search in `lsd_line_selection_bellotti2022.md`).

## Relevance to NEID solar L2 data (librarian's remark)

* Same instrument and star. That removing activity-sensitive lines gives most of the gain agrees with
  `lbl_dumusque2018.md` and `activity_sensitive_line_lists.md`.
* Photon noise at our cadence: a daily combination averages ~230 exposures (87,842/383); a 16-exposure
  epoch has about sqrt(230/16) ~ 3.8 times more noise per line, so the 24-line set would carry roughly
  0.75 m/s of photon noise per epoch - far above the 0.20 m/s target (my arithmetic, assuming sqrt scaling).
  At our S/N the selection must trade activity sensitivity against photon noise, which FLARES does not do.
* The 1.12 m/s is in-sample: an adaptation must select lines on one block of days, evaluate on another,
  and be checked with injected planets in every period band.

## Newer cards (added 2026-12-23)

* An overlapping team keeps all lines and regresses each line's RV on its own shape: NEID Sun 0.58 m/s, 0.61
  m/s with 56-day blocks held out, against 1.12 m/s here (`lbl_shape_fixed_effects_salzer2025.md`).
