# Line-by-line RVs and selection of activity-insensitive lines (Dumusque 2018)

Kind of approach: line-by-line (LBL) RV extraction; line selection by correlation with the activity signal.

## Citation

* Dumusque, X. (2018). "Measuring precise radial velocities on individual spectral lines. I. Validation of
  the method and application to mitigate stellar activity." A&A 620, A47. arXiv:1809.01548.
* RV-per-line estimator from Bouchy, F., Pepe, F., Queloz, D. (2001), A&A 374, 733 (cited by Dumusque; not
  read by me).

## The idea in three sentences

Measure the RV of every spectral line separately by matching a small window around the line to a high-S/N
master spectrum. Individual lines respond very differently to activity: some follow the activity signal
with large amplitude, some are anti-correlated, many show nothing. Averaging only the insensitive lines
lowers the activity signal at the price of more photon noise.

## Algorithm, step by step

1. Correct each 2-D spectrum for blaze and normalise the colour (divide by a 5th-order polynomial per
   spectrum so that all spectra have the same spectral energy distribution).
2. Master spectrum: shift all spectra to the stellar rest frame (remove barycentric motion and known
   companions), stack, oversample (to 10 m/s steps).
3. Line list: positions from the K5 CCF mask (lines absent in the star are rejected later by their errors).
4. For line i in spectrum j take a 16-pixel window (0.17-0.30 A on HARPS). Doppler-shift the master to the
   expected velocity (barycentric + known orbits) so that the remaining shift is far below one pixel
   (820 m/s), interpolate it on the observed wavelengths, and solve the linear least squares
   `S_ji(lambda) = A [ S_ref,i(lambda) + (dS_ref,i/dlambda) dlambda ]` for A and A*dlambda with weights from
   photon noise (sqrt of raw flux, before blaze correction) plus read noise. `RV_ij = c * dlambda / lambda`;
   errors from the covariance matrix.
5. Cleaning: subtract the DRS RV from each line's RV; two passes of 6-sigma clipping on the per-line chi^2
   within an observation; two passes of 6-sigma clipping on the line RVs (keeping points consistent with the
   median within 6 error bars); further rejection of bad lines.
6. Stellar RV = inverse-variance weighted mean of the line RVs.
7. Activity sensitivity of line i = Pearson R between RV_i(t) and the all-line RV(t) during a season in
   which activity dominates the RV (Alpha Cen B, 2010). "Insensitive" = |R| < 0.2 (2951 lines);
   "sensitive" = R > 0.6 (489 lines). Recompute the weighted mean on each subset.

## Data products needed

Extracted spectra with uncertainties and wavelength solution, blaze, a line list. In our setting:
`ds.spectrum()` (`flux`, `var`, `blaze`, `wave`, `ssb_z`).

## Reported performance

* Validation: LBL RVs agree with the HARPS DRS for Tau Ceti, Alpha Cen B and HD 10180 (six planets
  recovered with parameters within 1 sigma).
* Reveals night-to-night offsets of 0.4 m/s RMS caused by the instability of the daily HARPS wavelength
  solution; corrected by using a single wavelength solution.
* Alpha Cen B 2010 (about 5 m/s rotational signal): RV from the 2951 insensitive lines has a standard
  deviation 1.6 times smaller than all lines; these lines hold 26.6 % of the RV information, so photon noise
  rises by 1.9. RV from the 489 sensitive lines has twice the standard deviation of the all-line RV (16.5 %
  of the information, photon noise x 2.5). One line (5602.91 A) shows 60 m/s peak-to-peak.

## Limitations and failure cases reported

* Per-line precision is poor (about 10 m/s at best even for Alpha Cen B), so correlations are noisy and the
  classification needs a star and a season with strong, well-sampled rotational modulation.
* Some activity signal remains in the "insensitive" selection.
* Photon-noise penalty of a factor of about 2.
* Lines near detector stitching boundaries and order edges are affected by wavelength-solution errors.
* The sensitivity proxy is the star's own RV during an active season - on a star with planets the planet
  signal would contaminate the proxy (my remark; the paper used a season dominated by activity).

## Planet-signal preservation

Every line is shifted identically by a planet, so any fixed-weight average of line RVs preserves a planet
with transfer exactly 1. The danger is only in *choosing* the weights from the same data: selecting lines
by low correlation with the total RV favours lines whose noise happens to cancel the RV signal (planet
included). A selection that is fixed before seeing the data, or cross-validated, avoids this.
