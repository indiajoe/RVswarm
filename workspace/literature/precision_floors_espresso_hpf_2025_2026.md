# Noise floors of RVs and line strengths: ESPRESSO (Figueira et al. 2025) and HPF (Arendtsz et al. 2026)

Kind of approach: measured RV noise floors by timescale; correction of throughput drifts in line strengths.

## Citations

* Figueira, P., Faria, J. P., et al. (2025). "A comprehensive study on radial velocity signals using ESPRESSO:
  Pushing precision to the 10 cm/s level." A&A 700, A174. doi:10.1051/0004-6361/202553869.
  arXiv:2507.07514. (Full text read, arXiv HTML, except appendices A, B, F.)
* Arendtsz, R., Terrien, R. C., et al. (2026). "Exploring the precision limits of activity tracer measurements
  in spectra from the Habitable Zone Planet Finder." arXiv:2612.17626, submitted. (Full text read, arXiv HTML.)

## The findings in three sentences

In quiet tau Ceti (K0V) p-modes explain the scatter within a night and average down to 4 cm/s, but nightly means
scatter by 67 cm/s, and a rotation GP leaves a white jitter of 40 cm/s over 3.5 yr. That is below the 58-65 cm/s
which the solar power spectrum predicts for supergranulation. In HPF spectra, throughput drifts change
equivalent widths by 1-2 % and hide activity; a smoothed ratio to a reference spectrum removes most of it.

## Method and findings

ESPRESSO (370-788 nm), RVs by CCF or template matching (TM; TMr = red detector):
1. p-modes: sinusoids at nu_max +- m dnu/2, random phases, Gaussian envelope of FWHM 10 dnu, sampled like the
   exposures. nu_max ~ M R^-2 Teff^-1/2, dnu ~ M^1/2 R^-3/2, amplitude ~ (L/M)^0.7, scaled from 2.1 mHz, 0.100
   mHz, 30 cm/s at M 1.10, R 1.29, L 1.71, 5808 K.
2. Granulation: sinusoids of amplitude sqrt(PSD df), PSD = A/(1 + (tau f)^2); solar A = 4.11e2 (m/s)^2/Hz, tau =
   0.911 h; supergranulation 2.79e4, 13.3 h.
3. Nightly means: quasi-periodic GP + jitter + trend.

HPF (seven M dwarfs, 810-1280 nm), per echelle order:
1. De-blaze, divide by the median; resample target B to the grid of reference A (the star's first spectrum).
2. Ratio A/B, pixels beyond 3 sigma set to 1, Gaussian filter with sigma = 50 pixels; B_cor = B x smooth(A/B).
3. EW = sum (1 - F) dlambda in a 1-A window; error from 10000 noise draws.
4. Keep lines whose EW range is > 10x that of a telluric model and that lack power at 1 yr. Bluest twelve
   (vacuum A): Ti I 8428.82, 8677.76, 8685.37, 8694.72; Fe I 8470.73, 8516.41, 8677.13, 8691.01, 8807.04,
   8826.64, 8840.86; Mg I 8809.18.

## Data products needed

Order spectra, variance, blaze; a telluric model for the line choice.

## Reported performance

| cm/s, TM RVs | tau Ceti, 15 x 40 s | HD 102365 (G6V), 7 x 100 s |
|---|---|---|
| exposure: photon noise | 8.9 | 11.8 |
| night: measured scatter / p-mode model | 41.0 / 42 | 61.0 / 49 |
| nightly mean: p-modes left | 4 | 8 |
| nightly mean: granulation, supergranulation models | 20-22, 58-64 | 25-27, 66-71 |
| 4 yr: measured rms | 67 | 152 |
| 4 yr: rotation GP, white jitter (m/s) | 0.44, 0.44 | 1.2, 1.02 |

* tau Ceti jitter by year: 32, 38, 23, 57 cm/s, cause unclear; slope 30 cm/s per year, called instrumental but
  0.07 +- 0.10 m/s in the red.
* HD 102365: half the variance follows FWHM and contrast (r = 0.7); rms 127 cm/s in the red.
* Telluric correction: rms -2 to -3 cm/s (TM), -6 to -8 (TMr); the change has peaks at 1 yr and its fractions.
* HPF within 1 h: EW scatter often > 1 % for 0.1 % formal error; up to 3.2x photon noise before, 1.5x after,
  most lines 1.1-1.2x; season offsets removed too. Raw drift 2019-2022: up to 1 % along an order, alike in two
  stars and the lamp, tied to detector channels; same-day flats leave 0.3 %; none after a 2022 readout upgrade.

## Limitations and failure cases reported

The 40 cm/s is the white term of an in-sample GP, not a corrected rms (my note). One-year precision: 20-30 cm/s
(abstract), 25-30 (conclusions). FWHM and contrast may follow a slow change of resolution. HPF: origin of the
drifts unproven; the filter also removes real broad changes.

## Planet-signal preservation

No injections. tau Ceti: posterior samples allow at most 1.7 Earth masses up to 100 d. HPF: not tested on RVs.

## Relevance to NEID solar L2 data (librarian's remark)

* p-mode recipe for the Sun, 16 x 55 s: about 3 cm/s per epoch (my run, which also returns their 4 and 8).
* tau Ceti suggests less supergranulation than `granulation_supergranulation_rv.md`; but it is cooler, seen
  pole-on, and its rms before the GP would allow the predicted value.
* Apply the ratio step before any line-strength index, with one reference for all eras (median spectrum in the
  solar frame). 50 NEID pixels are only 31 km/s and would remove 10 % of a normal line's change, a third or more
  of that in Ca II H&K or H-alpha cores (my arithmetic): filter wider, mask broad lines. DRP v1.3 index steps
  (`neid_solar_ford2024.md`) hint at them in NEID.
