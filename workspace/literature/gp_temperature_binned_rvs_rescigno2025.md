# Quasi-periodic GPs on temperature-binned solar RVs at high and low activity (Rescigno & Al Moulla 2025)

Kind of approach: measurement. RVs from spectral segments in a range of formation temperature T_1/2, each range
fitted with its own Gaussian process; no planet model, no finished correction.

## Citations

* Rescigno, F., Al Moulla, K. (2025). "Gaussian process regression of temperature-dependent radial velocities."
  MNRAS 536, 3601. doi:10.1093/mnras/stae2806. arXiv:2501.02959. (Full text read, arXiv HTML; figures not seen, and
  the RMS and the posteriors of each range are only in figures.)
* T_1/2 method: `formation_temperature_rv.md`. Related: `granulation_gp_and_temperature_binned_rvs.md`.

## The findings in three sentences

Solar RVs from the cool to intermediate range 4000-4750 K scatter less than RVs from the whole spectrum, before
and after subtracting a GP, at high and low activity, "if only by a small margin". Between ranges the GP
amplitude and the dominant harmonic change; the evolution time does not. No range gets below about 50 cm/s, even
though each GP is subtracted from the data it was fitted to.

## Method and findings

1. HARPS-N Sun, 18 July 2015 to 16 July 2018, heliocentric, cleaned with YARARA with the activity correction put
   back, one spectrum per day (655). Two windows of 140 days with about 100 days of data: high activity 5 June
   to 23 October 2016, low activity 20 February to 10 July 2018.
2. T_1/2 of a wavelength: temperature at which the cumulative contribution function reaches 50% (PySME, MARCS,
   VALD; T_eff 5770 K, log g 4.40); 4094 to 5501 K over 390-690 nm. Low in line cores, high in wings, falling
   to the red. Badly synthesised lines are dropped (criterion not given).
3. RV of a range: template matching (ARVE code) of only those segments against a master spectrum.
4. Ranges are nested, not disjoint: 4000-5500 K; upper limit lowered in 250 K steps to 4000-4250 K; lower limit
   raised to 5250-5500 K. That makes 11 series per window.
5. Kernel: k = A^2 exp[-dt^2/tau^2 - sin^2(pi dt/P)/mu^2] + beta^2 delta_ij. No factors of 2: tau = sqrt(2) l_e
   and mu = sqrt(2) l_p of `multidimensional_gp.md` (my algebra). Small mu = many harmonics.
6. Priors, equal for all series: A U[0, 20] m/s; tau U[0, 140] d; P N(27, 10) d; mu U[0, 1]; beta N(mean RV
   error, 0.2) m/s. 100 MCMC chains of 50,000 steps, 10,000 burn-in; posterior medians used.

| parameter | between ranges | high against low activity |
|---|---|---|
| A | grows as ranges narrow; minimum at 4000-4750 K | larger in every range |
| tau | 30 to 40 d everywhere | unchanged |
| P | multi-peaked in some extreme ranges | sharper and longer, but within errors |
| mu | no trend stated | smaller; at low activity a tail to the upper limit |
| beta | larger in hottest and coldest | similar; bimodal in several |

7. At high activity hot ranges peak at the rotation period, cool ones at half of it. Hot ranges correlate
   strongly (less so at low activity) with the convective RV from SDO images; this falls towards cool ranges and
   becomes a fairly strong anti-correlation in the coolest. With the photometric RV, r is about 0.3 at most.

## Data products needed

Spectra and a T_1/2 map from spectral synthesis; daily series for the GP. SDO only for the interpretation.

## Reported performance

At high activity the raw RMS exceeds 1 m/s in every range and falls below 1 m/s after the GP (in-sample). The
floor of about 50 cm/s is ascribed to granulation and supergranulation. A residual peak at 8 to 10 d, common to
most series, is unexplained.

## Limitations and failure cases reported

* The two coolest ranges improve most with the GP but still end above 4000-4750 K.
* A bimodal beta, or mu at its limits, means that signal and noise were confused.
* Two short windows. Nested ranges share lines, so they are not independent (my remark).

## Planet-signal preservation

Not tested. A range RV is an ordinary Doppler measurement and keeps a planet; RV minus a GP fitted to the same
RVs does not (my remark, see `quasi_periodic_gp.md`).

## Relevance to NEID solar L2 data (librarian's remark)

* Carries over: RVs from 4000-4750 K segments, epoch by epoch, planet-safe; and hot-minus-cool RV as a
  shift-free proxy of the convective part.
* Breaks: the GP. 500 epochs in five years are about 38 per 140 d (my arithmetic) against their 100, and the fit
  would absorb planets. tau of 30-40 d (l_e of 21-28 d by step 5) can still be a prior for a noise model.
* T_1/2 needs synthesis, which L2 lacks. Stand-in: flux level inside the line (low = cool) with line depth;
  4000-4750 K then means cores and inner wings of the stronger lines (my reading).
* Daily means average granulation better than single 20-min epochs, so expect a higher floor.
