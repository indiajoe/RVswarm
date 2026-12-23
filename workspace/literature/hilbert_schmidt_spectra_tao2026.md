# Time-weighted low-rank model of a spectral time series: Hilbert-Schmidt decomposition (Tao et al. 2026)

Kind of approach: data-driven basis for time-varying spectra, an alternative to PCA. Tested on one noise-free
simulated starspot; no RVs, no planets, no real data.

## Citations

* Tao, K., Loredo, T., Ruppert, D. (2026). "Modeling time series of high-resolution spectra using the asymmetric
  Hilbert-Schmidt decomposition with application to radial velocity exoplanet searches." Journal not checked.
  arXiv:2611.34786 (v1, 25 Nov 2026). (Full text read, arXiv HTML.)
* It builds on the PCA work of Davis et al. 2017 and Jones et al.: see `dcpca.md`.

## The idea in three sentences

PCA treats the spectra of a star as interchangeable draws and ignores when they were taken. The Hilbert-Schmidt
decomposition (HSD) treats them as samples of one smooth function F(lambda,t) and looks for the best sum of
products "spectral function x time function", in the least-squares sense over wavelength and time. In practice
it is an SVD in which each epoch is weighted by the time interval it stands for.

## Algorithm, step by step

1. Model: F(lambda,t) = psi_0(lambda) + sum_(b=1..B) c_b psi_b(lambda) chi_b(t); psi_0 = time average
   (1/T) int F dt; int psi_b^2 dlambda = int chi_b^2 dt = 1. ("Speclets" psi_b, "modulators" chi_b.)
2. With Fc = F - psi_0 the optimum solves c_b chi_b(t) = int Fc psi_b dlambda and c_b psi_b(lambda) =
   int Fc chi_b dt; so psi_b is an eigenfunction of K(l',l) = int Fc(l',t) Fc(l,t) dt, eigenvalue c_b^2.
3. Replace the integrals by trapezoid sums with weights v_l (wavelength) and w_m (time): w_m is half the gap
   before plus half the gap after epoch m; the first and last epochs have one half-gap.
4. Build A_lm = sqrt(v_l) sqrt(w_m) Fc(lambda_l,t_m) and take its SVD. Singular values = c_b; psi_b(lambda_l) =
   left vector / sqrt(v_l); chi_b(t_m) = right vector / sqrt(w_m). With equal v_l and w_m this is PCA.
5. Doppler shift: NOT separated by the decomposition. The paper only states how it would be used:
   Y_k = F(lambda,t_k) - z_k lambda dF/dlambda + noise (their Eq. 9), where the redshift z_k multiplies the
   derivative of the modelled activity spectrum. It describes the earlier recipe that forces the components to
   be orthogonal to the mean derivative, but does not apply it.

## Data products needed

Continuum-normalised spectra on a common grid in the rest frame of the star, and the epochs.

## Reported performance

Simulation: SOAPv4, solar FTS spectra, one equatorial spot of 1 % of the surface, 27644 wavelengths around
Ca II H and K, 496 phases over one rotation, no noise. Truth = decomposition of all 496 phases; test = 50
random subsets of the phases.

* Spectral functions 1-4: error smaller than with PCA in every case, by an order of magnitude or more
  (abstract).
* Rebuilding the whole time series with three or four components: error about ten times smaller than PCA, about
  three times with only 42 phases; no difference with all 496.
* PCA errors peak inside absorption lines and while the spot is in view.
* The third component changes sign as the spot crosses the disc and moves lines like a Doppler shift.
* First trials with other spot sizes and latitudes give very similar spectral functions (no numbers).

## Limitations and failure cases reported

* No noise, faculae, granulation, instrument or second rotation; no RV correction was attempted.
* The trapezoid rule is linear interpolation in time; for coarse sampling a smoother rule may be better.
* The optimum is one of flux error, not of RV error; the authors suggest a criterion based on the derivative.
* A joint fit of basis and orbit may not be identifiable for a single star.

## Planet-signal preservation

Not tested. A planet is itself a product of a spectral function (lambda dF/dlambda) and a time function, so it
enters the components like any activity (my inference). Project the derivative out first, as in `dcpca.md`.

## Relevance to NEID solar L2 data (librarian's remark)

* Cheap to try: multiply each centred epoch by sqrt(w_m) before any SVD of spectra, shells or CCFs.
* The gain rests on dense, noise-free sampling of one rotation. Our epochs are about 3.7 d apart on average (my
  arithmetic) with longer gaps; an epoch beside a long gap gets a large weight and brings its own granulation
  and noise with it. Cap w_m and add inverse-variance weights, which the paper does not treat (my advice).
* Better components need not give better RVs: PCA of NEID CCFs left 1.30 m/s (`dcpca.md`).
* If the spectral functions are as universal as the authors hope, they can be learned on one block of days and
  applied to another; that is worth testing with held-out blocks.
