# Granulation and supergranulation in Sun-as-a-star RVs: measured amplitudes, timescales, and what survives averaging

Kind of approach: measurement (power-spectrum and Gaussian-process fits to HARPS, HARPS-N and NEID solar
RVs); sets the convective noise floor that any per-epoch correction has to beat.

## Citations

* Al Moulla, K., Dumusque, X., Figueira, P., Lo Curto, G., Santos, N. C., Wildi, F. (2023). "Stellar signal
  components seen in HARPS and HARPS-N solar radial velocities." A&A 669, A39. doi:10.1051/0004-6361/202244663.
  arXiv:2211.04251. (Full text read.)
* O'Sullivan, N. K., Aigrain, S., Cretignier, M., Lakeland, B., Klein, B., Dumusque, X., et al. (2025).
  "Measuring the Sun's radial velocity variability due to supergranulation over a magnetic cycle."
  MNRAS 541, 3942. doi:10.1093/mnras/staf1168. arXiv:2506.23693. (Full text read.)
* Lakeland, B. S., Naylor, T., Haywood, R. D., Meunier, N., Rescigno, F., Dalal, S., et al. (2024). "The
  magnetically quiet solar surface dominates HARPS-N solar RVs during low activity." MNRAS 527, 7681
  (as cited by O'Sullivan et al. 2025; DOI not checked). arXiv:2311.16076. (Full text read.)
* Al Moulla, K. (2025). "ARVE: Analyzing Radial Velocity Elements. I. The Code." Accepted by A&A (volume not
  verified). arXiv:2507.18869. (Section 4 read: NEID and HARPS-N timescales.)
* Dumusque, X., Al Moulla, K., Cretignier, M., et al. (2026). "A Decade of Solar High-Fidelity Spectroscopy and
  Precise Radial Velocities from HARPS-N." A&A 706, A231. arXiv:2510.27635. (Abstract read.)
* Rincon, F., Rieutord, M. (2018). "The Sun's supergranulation." Living Rev. Sol. Phys. 15, 6.
  doi:10.1007/s41116-018-0013-5. arXiv:1005.5376v2. (Abstract read; physics only.)
* Simulations (Meunier et al. 2015; Meunier & Lagrange 2019, 2020): see `supergranulation_detectability_meunier.md`.

## The findings in three sentences

Once p-modes, active regions and cloudy data are removed, solar RVs on hour-to-day timescales are dominated by
granulation (0.31-0.37 m/s, power-spectrum knee near 45-55 min) and supergranulation (0.68-0.89 m/s, knee at
0.55-1.6 d). Supergranulation does not average down within a day and its timescale changes by a factor of about 3
over the cycle in HARPS-N data. Below a sunspot number of about 40 this quiet-Sun term is the largest in the budget.

## Method and findings

* Al Moulla et al.: HARPS/HELIOS (376 days, 30-s exposures, 1-min cadence) plus HARPS-N (745 days, 5-min
  exposures); cloudy points rejected with a mixture model on the airmass-magnitude relation; merged velocity
  power spectrum fitted with photon-noise constant + Lorentzian (p-modes) + two Harvey laws A/(1+(tau nu)^2)
  (exponent fixed at 2) + rotation harmonics and daily aliases.
* O'Sullivan et al.: HARPS-N 2015-2023, 107,602 five-minute spectra; active regions removed either with an
  SDO/HMI model or with YARARA (flux vs S-index decorrelation); two SHO kernels (Q = 1/sqrt 2, PSD falling as
  nu^-4, tau = 2 pi/omega_0, same definition as Al Moulla) plus white jitter, MCMC on 4-week chunks.
* Lakeland et al.: structure functions of HARPS-N minus SDO activity model, matched by rescaling the simulated
  components of Meunier & Lagrange (2019); repeated with NEID (DRP v1.1, 2021-2022).

## Data products needed

Dense intra-day RVs for granulation, many consecutive days for supergranulation, and an activity model.

## Reported performance (Sun, RMS in m/s; tau = 2 pi/omega_0)

| study | granulation | supergranulation | tau gran ; tau SG |
|---|---|---|---|
| Al Moulla 2023 | 0.31 | 0.68 | 0.91 h ; 13.3 h |
| O'Sullivan 2025, YARARA / SDO, whole cycle | 0.33 / 0.34 | 0.75 / 0.83 | 0.031-0.037 d ; 1.05 / 1.46 d |
| O'Sullivan 2025, minimum (YARARA / SDO) | 0.33 | 0.73 / 0.78 | SG 1.27 / 1.60 d |
| O'Sullivan 2025, start of cycle 25 | 0.33 / 0.35 | 0.74 / 0.89 | SG 0.61 / 0.80 d |
| Lakeland 2024 | 0.37 | 0.86 | - |

Also: p-modes 0.73 m/s in 30-s exposures (Al Moulla); quiet-Sun RMS about 1 m/s, constant over the cycle and
uncorrelated with log R'HK and unsigned flux (Lakeland); HARPS-N median daily RMS 0.49 m/s (Dumusque 2026).
Supergranules: 30-35 Mm cells, 24-48 h lifetimes, 300-400 m/s horizontal and 20-30 m/s vertical flows (Rincon &
Rieutord).

## Limitations and failure cases reported

* Supergranulation timescale anti-correlated with sunspot number (O'Sullivan); ARVE's 10-day fits to HARPS-N
  and NEID instead find it lengthening with the S index (weak, r = 0.32). Unresolved.
* 4-week fits scatter by up to 10x in tau beyond the error bars; supergranulation is not stationary.
* YARARA may remove part of the supergranulation if it correlates with the S index; SDO misses small regions.
* Instrument terms overlap: HARPS-N night-to-night calibration errors of ~0.5 m/s are quoted; NEID solar RVs
  needed an intra-day differential-extinction trend (Lakeland). NEID and HARPS-N quiet-Sun structure functions
  agree within 10 %.

## Planet-signal preservation

Not applicable (measurement papers; no correction is proposed).

## Relevance to NEID solar L2 data (librarian's remark)

My arithmetic (latent models above; an epoch = 16 x 55-s frames at 83-s cadence, readout from Luhn et al. 2026):

| component | latent | 20-min epoch | 6-h daily mean |
|---|---|---|---|
| granulation, Harvey (Al Moulla) / SHO (O'Sullivan) | 0.31 / 0.33 | 0.22 / 0.27-0.29 | 0.07 / 0.08-0.09 |
| supergranulation, Harvey / SHO | 0.68 / 0.73-0.89 | 0.66 / 0.73-0.89 | 0.46 / 0.64-0.81 |

With p-modes (<= 0.07) and photon noise (0.06), one epoch carries 0.70-0.94 m/s of convective noise. Reaching
0.20 m/s needs granulation cut to about 0.12 m/s and supergranulation to about 0.13 m/s (80-85 % amplitude
removal); no published method does that (see `magnetoconvection_simulations.md`). Consecutive daily epochs are
almost independent (SHO correlation -0.04 to 0.00 at 1 d), so time-domain models cannot help. Tension: Ford et
al. 2024 (`neid_solar_ford2024.md`) report 0.34-0.51 m/s out-of-sample on NEID daily means (about 0.4 with
<= 1 h per day), below these supergranulation estimates; either the HARPS-N amplitudes are inflated by
instrument terms, or CCF shape carries part of the supergranulation signal. Testable on our data.

## Newer cards (added 2026-12-23)

* tau Ceti with ESPRESSO keeps a white jitter of about 40 cm/s after a rotation GP, below the 58-65 cm/s that
  the solar supergranulation model predicts: `precision_floors_espresso_hpf_2025_2026.md`.
