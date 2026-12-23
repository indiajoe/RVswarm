# SCALPELS — projecting RVs out of the subspace of CCF-autocorrelation shape changes

Kind of approach: CCF shape, data-driven, shift-invariant representation + linear projection.

## Citations

* Collier Cameron, A., Ford, E. B., Shahaf, S., Aigrain, S., Dumusque, X., Haywood, R. D., Mortier, A.,
  Phillips, D. F., et al. (2021). "Separating planetary reflex Doppler shifts from stellar variability in
  the wavelength domain." MNRAS 505, 1699-1717. arXiv:2011.00018. https://arxiv.org/abs/2011.00018
* Anna John, A., Collier Cameron, A., Wilson, T. G. (2022). "The impact of two non-transiting planets and
  stellar activity on mass determinations for the super-Earth CoRoT-7b." MNRAS 515, 3975. arXiv:2206.14216.
  (SCALPELS + GP + nested sampling on a real active star; first use of the combination later called TWEAKS.)
* Anna John, A., Collier Cameron, A., Faria, J. P., Mortier, A., Wilson, T. G., et al. (2023). "Sub-m/s upper
  limits from a deep HARPS-N radial-velocity search for planets orbiting HD 166620 and HD 144579."
  MNRAS 525, 1687. arXiv:2308.01348. (TWEAKS = Time and Wavelength-domain stEllar Activity mitigation using
  KIMA and SCALPELS.)

## The idea in three sentences

The autocorrelation function (ACF) of a CCF does not change when the CCF is translated, so the ACF time
series records *shape* changes only and is blind to a true Doppler shift. A principal-component (SVD)
decomposition of the ACF time series gives a small set of orthonormal time-domain vectors (one coefficient
per observation) that describe how the profile shape varied. The measured RV series is projected onto
those vectors: the projected part is called "shape-driven" (activity, instrument), the remainder
"shift-driven" (planets + noise).

## Algorithm, step by step (after Appendix C of Collier Cameron et al. 2021)

Inputs: CCF array `C[m obs, l velocity bins]` on a common velocity grid; RVs `v_obs[m]`; RV errors.

1. (Solar case only) put the CCFs in the heliocentric frame; the paper shows the ACF is almost unchanged by
   this (the column variance of the difference between barycentric and heliocentric ACFs is 2.5-4.5 orders
   of magnitude below the ACF variance), i.e. the ACF really is shift-invariant in practice.
2. For each observation compute the circular autocorrelation
   `A(i, t_j) = sum_i' C(v_i', t_j) * C(v_{(i'-i) mod l}, t_j)`; normalise each row to mean 1. The CCF
   window must contain enough flat pseudo-continuum either side of the dip that the wrap-around is harmless.
3. Subtract the mean ACF (over time) and take the SVD `A - <A> = U_A diag(S_A) V_A^T`. Columns of `U_A`
   are orthonormal vectors of length m (one number per observation).
4. Outlier rejection: in each column of `U_A`, flag points more than 6 MAD from the column median; an
   observation flagged in any column is dropped (886 -> 853 solar days). Recompute the SVD.
5. Rank selection by leave-one-out cross-validation: hold out each ACF row in turn, redo the SVD on the
   others, reconstruct the held-out row's coefficients from the retained eigenvectors, and keep column k only
   while MAD(U_k - U_k_reconstructed) / MAD(U_k_reconstructed) stays well below 1 (k_crit ~ 25 for the Sun).
6. Response coefficients: `alpha = U_A^T (v_obs - <v_obs>)` (inverse-variance weighted mean subtracted first).
7. Re-order the columns by the decrease in chi^2 of the residual RV they produce (not by singular value),
   and keep the number of columns that minimises chi^2 of the residual (13 for the HARPS-N Sun; results
   insensitive for 6 < k < 13).
8. Shape-driven velocity `v_par = U_A U_A^T (v_obs - <v_obs>)`; shift-driven velocity
   `v_perp = v_obs - <v_obs> - v_par`.
9. Simultaneous fit when candidate periods are known: build `F = [cos w_k t, sin w_k t]` for each period,
   project it with the same operator `P_perp = I - U_A U_A^T`, and solve the weighted least squares
   `(F_perp^T S^-1 F_perp) theta = F_perp^T S^-1 v_perp`. This corrects the amplitude loss that the
   projection inflicts on any signal not orthogonal to `U_A`.
10. TWEAKS variant (Anna John et al. 2022, 2023): the leading `U_A` columns are passed as linear
    decorrelation vectors into the `kima` trans-dimensional nested sampler together with Keplerians and an
    optional quasi-periodic GP, so the planet model and the shape model are fitted jointly.

The paper measures its own RVs from the CCFs by a first-order Taylor (derivative-of-mean-profile) fit
(their Appendix B); these agree with the HARPS-N DRS velocities to 4.4 cm/s RMS.

## Data products needed

* A CCF per observation on a fixed velocity grid (the summed CCF; per-order or per-mask CCFs are suggested
  as an extension in their section 5.3.5), and the RV + error for each observation.
* Nothing else: no spectra, no activity indices, no timing information (the method is time-order blind).

In our NEID setting: `ds.ccf()` (804 bins of 0.25 km/s, about +-100 km/s, so plenty of continuum),
`ds.rv_pipeline`. Note that NEID CCFs are in the observatory frame per the data description; the
shift-invariance of the ACF is exactly what makes that tolerable, but the finite window makes the
invariance approximate (authors' own caveat).

## Reported performance

* HARPS-N Sun, 853 daily 15-minute means over 5 years: RMS 1.76 m/s (raw) -> 1.25 m/s (shift-driven);
  residuals pass an Anderson-Darling normality test and look temporally uncorrelated. Using whole-day
  averages instead of one 15-minute block gives 1.08 m/s.
* Four injected sinusoids with K = 40 cm/s (P = 7.1, 27.1, 101.5, 213.6 d): all four recovered in the
  simultaneous fit with K = 0.43-0.45 m/s and sigma_K ~ 6.5 cm/s. In the blind periodogram of `v_perp`
  one spurious peak (185 d, 0.435 m/s) of the same size as the planets remained.
* HD 166620 / HD 144579 (HARPS-N, a decade): with SCALPELS U-vectors as decorrelators, detection limits
  down to about 54 cm/s (Anna John et al. 2023, abstract).
* Independent comparison: Zhao, Ford & Tinney (2022) quote the same 1.76 -> 1.25 m/s (29 % reduction).

## Limitations and failure cases reported

* Projection biases signals: anything in the RV series that is not orthogonal to the retained `U_A` columns
  is partly absorbed, planets included ("biased down"); with finite, irregular sampling no Keplerian is
  exactly orthogonal to the basis. Hence the simultaneous fit of step 9.
* Shape components are not only stellar: focus changes, cryostat warm-ups, the annual change of apparent
  solar rotation (FWHM modulation from Earth's orbital eccentricity and solar obliquity) all get their own
  components. Good for cleaning, but more components are needed than simulations suggest (Davis et al. 2017
  needed 4-5).
* The ACF is insensitive to shifts, so it cannot see activity-induced effects that look like a pure shift
  of every line (e.g. shape-preserving convective-blueshift changes, granulation). Residual floor of
  1.25 m/s in daily 15-minute data is attributed largely to granulation / supergranulation.
* Velocity outliers (bad drift) are not detected by the ACF clipping and need separate treatment.
* Tested with near-daily cadence; behaviour with sparse cadence explicitly listed as untested.
* Overfitting risk: low-variance components correlate with RV by chance; needs the CV rank cut.

## Planet-signal preservation

By construction: the regressors are computed from a shift-invariant quantity, so an injected Doppler shift
does not enter the basis. Leakage happens only through chance non-orthogonality between the planet's time
series and the basis; it grows with the number of retained components relative to the number of epochs
(roughly k/m of a random signal's variance is absorbed by projecting onto k random directions - this is my
arithmetic, not a number from the paper). The authors' remedy is to fit planets and shape model together.

## Notes for this collaboration (librarian's remarks, not from the papers)

* With about 500 epochs and 13 retained vectors, blind projection would remove of order 13/500 = 2.6 % of
  a random signal's variance (about 1.3 % of its amplitude) - well inside the 0.8-1.2 gate - provided the
  vectors themselves do not contain the planet (they should not).
* Not verified by me: the exact normalisation of the ACF in the public code.
* For SCALPELS applied to NEID solar data (0.28 m/s in-sample, 0.34-0.51 m/s out-of-sample, daily means),
  see `neid_solar_ford2024.md`.

## Newer cards (added 2026-12-23)

* A simpler relative without the autocorrelation, on eight years of HARPS-N solar CCFs:
  `harpsn_sun_ccf_distortions_klein2024.md`.
