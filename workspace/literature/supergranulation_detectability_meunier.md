# Simulated granulation and supergranulation RVs and Earth-twin detectability (Meunier et al. 2015; Meunier & Lagrange 2019, 2020)

Kind of approach: forward simulation of convective RV time series, sampled like a survey, with planet
injection, detection-rate and mass-precision tests. Companion to `granulation_supergranulation_rv.md`.

## Citations

* Meunier, N., Lagrange, A.-M., Borgniet, S., Rieutord, M. (2015). "Using the Sun to estimate Earth-like planet
  detection capabilities. VI. Simulation of granulation and supergranulation radial velocity and photometric
  time series." A&A 583, A118. doi:10.1051/0004-6361/201525721. (Not read: the journal page refused access and I
  found no arXiv version; bibliographic data checked on Crossref and in two reference lists; numbers below are
  as quoted by Al Moulla et al. 2023, Meunier & Lagrange 2019 and Lakeland et al. 2024.)
* Meunier, N., Lagrange, A.-M. (2019). "Unexpectedly strong effect of supergranulation on the detectability of
  Earth twins orbiting Sun-like stars with radial velocities." A&A 625, L6. doi:10.1051/0004-6361/201935099.
  arXiv:1904.09089. (Full text read.)
* Meunier, N., Lagrange, A.-M. (2020). "The effects of granulation and supergranulation on Earth-mass planet
  detectability in the habitable zone around F6-K4 stars." A&A 642, A157. doi:10.1051/0004-6361/202038376.
  arXiv:2008.11952. (Abstract read.)

## The idea in three sentences

Generate ten-year RV series of oscillations, granulation and supergranulation for a G2 star from solar power
laws, with the supergranulation amplitude bracketed by the 2015 granule/supergranule simulation, then sample
them like a survey and inject a 1 Earth-mass planet at 300 d. Granulation behaves like white noise after binning
and is beaten by more data; supergranulation survives one-hour binning almost intact, produces periodogram
peaks above the false-alarm level at long periods, and keeps detection rates low even with nightly sampling for
ten years. The authors conclude that supergranulation may be the main obstacle to Earth twins around G stars.

## Method and findings

1. 2015 model (as described by the later papers): granules and supergranules evolving over a solar hemisphere
   and a cycle; granulation about 0.8 m/s RMS; supergranulation 0.28-1.12 m/s RMS; averaging over 5 days still
   leaves more than 0.17 m/s (quoted by Al Moulla et al. 2023).
2. 2019 letter: power spectra -> inverse Fourier transform -> 30-s cadence series, binned to one hour, one point
   per night. Granulation falls from 0.83 to 0.39 m/s with the one-hour bins, oscillations to below 0.03 m/s;
   supergranulation stays at about 0.70 m/s ("medium", consistent with the 0.77 m/s fitted to Alpha Cen A by
   Dumusque et al. 2011) or 0.28 m/s ("low").
3. Samplings: 4-month seasonal gap; 20 sets per year of n = 1-12 consecutive nights (200-2400 h in total);
   plus regular 320-point and 1500-point samplings.
4. Detection: local power analysis (planet power 1.3 times the largest stellar peak within 0.75-1.24 P), bootstrap
   FAP, and an extra threshold from the 1 % level of stellar-only power at P > 100 d over 1000 realisations.
5. Mass characterisation: period and phase fixed (transit follow-up), amplitude fitted, 1000 realisations.

## Data products needed

RV time series only; the simulations need solar power-law parameters.

## Reported performance (1 Earth mass, G2 host)

* Detection limits in the habitable zone (275-777 d) fall below 1 Earth mass for granulation alone after
  200-300 h; for medium supergranulation they stay above it for most samplings.
* Detection rate at 300 d: granulation 100 % after 1200 h; medium supergranulation below 60 % even with 3650
  nightly points; low level 100 % only with the best sampling; all components together with 1200 h: 40-60 %.
* Mass scatter, 320 / 1500 points: granulation 31 / 15 %; medium supergranulation 58 / 43 %; low 24 / 17 %;
  oscillations 1-2 %; all components 45-62 % (medium) or 23-39 % (low).
* 2020 (F6-K4): supergranulation degrades mass characterisation much more than granulation; the highest level
  performs very poorly even for K stars, with many false positives; standard FAP estimates can be wrong either way.

## Limitations and failure cases reported

* Supergranulation amplitude uncertain by a factor of four; supergranules assumed to evolve like granules (one
  power law). The 2015 granulation level (0.8 m/s) is about twice the observed one: Lakeland et al. (2024) found
  it overpredicts short-timescale power and used 0.4 m/s.
* No correction tested: supergranulation has no photometric counterpart (contrast below 1 K), and the authors
  consider its line distortions probably too small to exploit; GP methods are left to future work.
* Spurious peaks move between data subsets; using that as a discriminant needs dense sampling.

## Planet-signal preservation

The mass-scatter figures above are the planet-recovery test: with the period known, a K of about 0.1 m/s is
recovered with 23-62 % scatter; in blind searches supergranulation also creates false long-period detections.

## Relevance to NEID solar L2 data (librarian's remark)

Our design (a few hundred 20-min epochs, one per day, five years) is close to their 320-point case, with shorter
integrations. My arithmetic: their 1 Earth mass at 300 d is K = 0.095 m/s; white noise of 0.70 m/s per epoch
and N = 320 gives sigma_K = 0.70 x sqrt(2/320) = 0.055 m/s, i.e. 58 % of K, matching their medium-level result.
That limits the RMS goal and any real detection or mass measurement: 0.20 m/s per epoch requires removing most
of the supergranulation from each epoch. It does not limit our transfer gate, which is measured on the difference
between the outputs with and without the injected planets on the same data (`ALGORITHM_INTERFACE.md`, section 6),
so the stellar noise cancels there; the gate catches corrections that remove or distort planets.
