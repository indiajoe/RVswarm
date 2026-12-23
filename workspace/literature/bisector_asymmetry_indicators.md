# Bisector and asymmetry indicators of the CCF: BIS, V_span, bi-Gaussian Delta-V, V_asy, kernel regression

Kind of approach: CCF shape, scalar indicators + (kernel-)linear decorrelation. The classical baseline.

## Citations

* Queloz, D., Henry, G. W., Sivan, J. P., Baliunas, S. L., Beuzit, J. L., Donahue, R. A., Mayor, M.,
  Naef, D., Perrier, C., Udry, S. (2001). "No planet for HD 166435." A&A 379, 279. arXiv:astro-ph/0109491.
  (Bisector inverse slope of the CCF.)
* Boisse, I., Bouchy, F., Hebrard, G., Bonfils, X., Santos, N., Vauclair, S. (2011). "Disentangling between
  stellar activity and planetary signals." A&A 528, A4. arXiv:1012.1452. (V_span; harmonics of P_rot.)
* Figueira, P., Santos, N. C., Pepe, F., Lovis, C., Nardetto, N. (2013). "Line-profile variations in
  radial-velocity measurements. Two alternative indicators for planetary searches." A&A 557, A93.
  doi:10.1051/0004-6361/201220779. arXiv:1307.7279. (Bi-Gaussian fit, V_asy.)
* Lanza, A. F., Malavolta, L., Benatti, S., et al. (2018). "The GAPS Programme with HARPS-N at TNG. XVII.
  Line profile indicators and kernel regression as diagnostics of radial-velocity variations due to stellar
  activity in solar-like stars." A&A 616, A155. (Definitions, V_asy(mod), kernel regression.)

## The idea in three sentences

The bisector of the CCF (midpoints between the blue and red wing at equal flux) keeps its shape under a
Doppler shift but tilts when a spot or plage distorts the profile. Scalar summaries of the tilt (BIS,
V_span, Delta-V, V_asy) therefore flag, and can be used to regress out, shape-driven RV. They are the
simplest shift-insensitive features and the baseline every newer CCF method is compared with.

## Algorithm, step by step

Indicators (per observation, from the summed CCF):

1. **BIS** (Queloz et al. 2001): compute the bisector; `BIS = <V_top> - <V_bottom>`, the mean bisector
   velocity in an upper and a lower depth range. Queloz et al. define the two ranges graphically; the
   implementation described by Lanza et al. (2018) normalises the CCF by its continuum, splits the depth D
   into 100 levels, interpolates each wing quadratically, and uses 10-40 % of D (top) and 60-90 % of D
   (bottom).
2. **V_span** (Boisse et al. 2011): two Gaussian fits, one to the upper part of the CCF
   (|v| > 1 sigma from centre) and one to the lower part (|v| < 1 sigma plus |v| > 3 sigma);
   `V_span = RV_high - RV_low`. More robust than BIS at low S/N.
3. **Delta-V** (Nardetto et al. 2006, as used by Figueira et al. 2013 and Lanza et al. 2018): fit a Gaussian
   and a bi-Gaussian (different widths on the two sides; 4 parameters: depth, centre, FWHM, asymmetry);
   `Delta-V = RV_Gauss - RV_biGauss`.
4. **V_asy** (Figueira et al. 2013): difference of the RV information content (flux-gradient weighted,
   after Bouchy et al. 2001) between the red and blue wings, averaged over depth levels. Lanza et al.
   (2018) introduce a modified version, V_asy(mod), because the original depends on the RV itself.
5. **FWHM** and **contrast** of the Gaussian fit complete the usual set.

Using them:

6. Linear decorrelation: fit `RV = planets + a*BIS + b*FWHM (+ ...)`.
7. Harmonic model (Boisse et al. 2011): three sinusoids at P_rot, P_rot/2, P_rot/3 fitted with the planets;
   removes about 90 % of the simulated spot-induced jitter amplitude. Needs P_rot and dense sampling.
8. Kernel regression (Lanza et al. 2018): local linear regression of RV on an indicator x with Gaussian
   weights in both x and time, `W = exp{-[(x_i-x_k)/h_x]^2 - [(t_i-t_k)/h_t]^2}`; bandwidths by
   leave-one-out cross-validation. Allows the RV-indicator relation to be non-linear and to drift in time.

## Data products needed

Summed CCF; `ds.scalar('BISMOD')`, `ds.scalar('FWHMMOD')`, `ds.activity('CCFBISMOD')`,
`ds.activity('CCFFWHMMOD')` already exist for NEID; the others can be computed from `ds.ccf()`.

## Reported performance

* HD 166435 (ELODIE): bisector span anti-correlated with a 3.8-day, about 83 m/s RV signal; the bottom of
  the CCF moves about 50 % more than the RV semi-amplitude. The "planet" was a spot.
* HARPS-N Sun, 3 years (numbers from Zhao, Ford & Tinney 2022, their Table 1): linear BIS + FWHM model
  2.00 -> 1.34 m/s; with long/short time-scale split 1.18 m/s; with lags 1.89 -> 1.04 m/s.
* Lanza et al. (2018), 15 quiet solar-like stars (HARPS-N): kernel regression useful in 47 +- 18 % of stars
  (1 % significance), where it halves the RV standard deviation; best indicators BIS (27 %), FWHM (13 %),
  V_asy(mod) (13 % of cases).

## Limitations and failure cases reported

* For slow rotators (v sin i below the instrumental resolution, as for the Sun) the BIS response is weak
  and noisy; Lanza et al. recommend R >= 10^5.
* The RV-BIS relation for a single spot is a tilted figure-of-eight loop, not a line: there is a phase lag
  (about 3 d between RV and BIS, 1 d for FWHM on the Sun; Collier Cameron et al. 2019 as quoted by Zhao et
  al. 2022), so instantaneous linear decorrelation leaves signal. With several spots the anti-correlation is
  only resolved with good sampling (Boisse et al. 2011).
* BIS is unreliable at low S/N; V_asy as originally defined depends on the RV zero point.
* Indicators see instrumental profile changes as well as stellar ones.
* Convective-blueshift suppression in plage, dominant for the Sun, changes the RV with a weaker asymmetry
  signature than a dark spot does.

## Planet-signal preservation

All indicators are differences of velocities measured on the same CCF, hence shift-invariant. With one to
three regressors the absorption of a planet by chance correlation is small; the kernel regression with a
short time bandwidth h_t is more dangerous because it acts like a high-pass filter in time and can absorb
long-period planets (my remark; not quantified by the authors).

## Not verified

The original formula of V_asy and the Nardetto et al. (2006) paper (I read the abstract of Figueira et al.
and the definitions restated by Lanza et al. only). The 10-40 % / 60-90 % limits are those stated by Lanza
et al. (2018); other pipelines use 55-90 % for the lower range.

## Newer cards (added 2026-12-23)

* Bisector PCA of single solar lines, kernel regression on the Sun and central line moments:
  `sun_line_shape_regressors_2019_2024.md`. NEID's FWHM steps between instrument eras:
  `instrument_drifts_2023_2026.md`.
