# Networks that return the Doppler shift of solar spectra (Gomez-Vargas et al. 2026; Colwell et al. 2023)

Kind of approach: supervised extraction of the shift (not of the activity RV) from compressed HARPS-N
solar spectra with injected planets; convolutional networks without time information.

## Citations

* G26: Gomez-Vargas, I., Dumusque, X., Zhao, Y., Al Moulla, K., Cretignier, M. (2026). "Modeling Doppler Shifts
  in Radial-Velocity Data with Deep Learning toward Earth-mass Exoplanet Detection." A&A 712, A31.
  doi:10.1051/0004-6361/202659375. arXiv:2606.18464 (v1, 16 Jun 2026). Code: doppleriann.
* C23: Colwell, I., Timmaraju, V., Venkataram, H. S., Wise, A. (2023). "Deep-learning based measurement of
  planetary radial velocities in the presence of stellar variability." arXiv:2304.04807 (v3, 9 May 2023, marked
  "Draft, unsubmitted"; published later as AJ 169, 24, doi:10.3847/1538-3881/ad8a65, not read). (Both: full text
  read, arXiv HTML.)

## The idea in three sentences

Shift real solar spectra by known velocities and train a network to return that velocity, so that it learns
which changes are Doppler and which are not. G26 compress each daily spectrum into a 9 x 9 "shell"; C23 use
15-pixel windows around 250 lines. The error per epoch stays several times larger than the planets sought, which
come out of periodograms of 400 to 3500 epochs.

## Algorithm, step by step

G26
1. 2036 daily spectra (2015-2024), cleaned with YARARA but with its activity correction put back; only 31,066
   pixels, inside a mask of well-modelled lines (KITCAT).
2. Injection to first order: flux change = v dF0/dv, F0 = mean spectrum.
3. Flux shell: bin the pixels in the plane (F0, dF0/dv), 9 x 9 cells; cell = mean flux difference from F0,
   times the weight sum [(dF0/dv)/sigma_F]^2. Temperature shell: the same with the formation temperature T_1/2
   of each pixel (solar table, ARVE code) and dT/dv; how the flux of one epoch enters is not clear to me.
4. Network: two 1-D convolutions along the gradient axis (filters, width: (256,5),(512,5); for flux
   (128,3),(256,3)), dense layer of 512, SELU, dropout 0.2. Outputs: CCF RV and injected shift; loss = sum of
   the two MSEs; Adam, rate 0.0002 (flux 0.002), batch 128 (256), early stopping (patience 40); output = mean
   of 100 dropout passes.
5. Training: 35 planets (K 0.1-5 m/s, P 20-100 d) x 1636 spectra. Tests: 400 random days held out; 5-fold
   cross-validation, random days; oldest 400 days held out.
6. Detection: power within 5 % of the true period above the 0.1 % false-alarm level in >= 70 % of 10 phases.

C23
7. 34550 five-minute spectra (2015-2018), RASSINE normalisation, sinc interpolation, 420-690 nm; each shifted 60
   times by a random velocity within +-1000 m/s.
8. Four convolutions (width 3) + three dense layers, lines as input channels. 80/10/10 % split by random time
   stamps. A training-set offset is removed.

## Data products needed

Normalised spectra on one grid, their mean, errors; a formation-temperature table for the best version.

## Reported performance

* Error of the shift per epoch, unseen data. G26, temperature / flux shells: 0.7808-0.7844 / 0.815-0.824 (400
  days held out), 0.8244-0.8258 / 0.894-0.898 (5-fold); unit not printed, m/s implied. C23: RMSE 1.2069 m/s (250
  best lines), 1.3430 m/s (250 lines left by pruning).
* Smallest planet. G26, temperature: 0.20 m/s above the false-alarm level, 0.25 m/s as highest peak (5-fold,
  10-550 d); 0.35 m/s from the 400 days, random or oldest (P < 400 d). C23: 0.2 m/s at 50 d (pruned lines).
* Error of K: G26 below 30 % for most planets; C23 8.8 %, against 80 % from the uncorrected RVs.
* Neither paper gives the RMS of the solar RVs before and after a correction.

## Limitations and failure cases reported

* Random splits put neighbouring days (C23: minutes) into training and test.
* G26: phase errors around 0.3 cycles; circular single planets only; Algorithm 2 and section 4.2 disagree on
  the planets injected in 5-fold training.
* C23: poor result for 1 m/s at 10 d; 44 spectra with large errors dropped.

## Planet-signal preservation

The output is the planet, but only |error| of K is given, no transfer factor. A network this noisy may shrink
small shifts: check the slope of output against input.

## Relevance to NEID solar L2 data (librarian's remark)

* The scatter per epoch is no better than with the shell CNN that predicts activity (0.66 m/s,
  `shell_cnn_zhao2024.md`). With 500 epochs expect the 400-day limit, not the 5-fold one.
* A shift adds v times a fixed pattern s (binned dF0/dv), so the best linear estimate needs no network: weights
  C^-1 s / (s' C^-1 s), C = covariance of the 81 cells over epochs, pass any shift in full (mine).
* T_1/2 is external; flux shells cost about 5 cm/s in detection limit. No YARARA.
