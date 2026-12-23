# Orthogonal CCF shape coefficients and a time-aware network, CANSTAR (Blanco-Pozo et al. 2026)

Kind of approach: CCF shape in a fixed orthonormal basis; a network trained only on simulated spotted stars
predicts the activity RV from the coefficient time series. Two active stars, no Sun.

## Citations

* Blanco-Pozo, J., Perger, M., Anglada-Escude, G., Ribas, I., Baroch, D., Lafarga, M., Morales, J. C.,
  Porqueras-Leon, O., Stucki, S., Vallmanya Poch, D. (2026). "Mitigating stellar radial velocity jitter using
  orthogonal activity indices and a time-aware neural network." A&A 710, A194. doi:10.1051/0004-6361/202659683.
  arXiv:2605.04587 (v2, 14 May 2026). (Full text read, arXiv HTML.)

## The idea in three sentences

Expand each normalised CCF on an orthonormal basis that starts with the derivative of the mean CCF: the shift
then has its own coefficient l, and the others describe shape only. l is planet plus activity shift kappa, which
no basis can separate. A network learns kappa(t) from the shape coefficients of simulated stars, using the
epochs before and after each observation.

## Algorithm, step by step

1. O(v,t) = 1 - CCF/continuum, one sample per detector pixel; template T(v) = time average; T' from a spline.
2. O = c0 + c1 T + l T' + sum_(n>=2) g_n G_n, with G_n(x) = exp(-x^2/2) H_n(x) / sqrt(2^n n! sqrt(pi)),
   x = (v - v0)/sigma from a Gaussian fit to T, H_0 = 1, H_1 = 2x, H_(n+1) = 2x H_n - 2n H_(n-1). For
   double-humped M-dwarf CCFs the G_n come from a two-Gaussian fit.
3. Gram-Schmidt, T' first: f_N = F_N - sum_n <B_n,F_N> B_n, B_N = f_N/|f_N| (Eq. 16 prints B_N in the sum, a
   misprint in my reading). Coefficients a_n(t) = <O(t), B_n>; RV = -l/|T'| (mine).
4. Error^2 of a_n = sum over v of (B_n dO)^2 + (O dB_n)^2; dB_n by finite differences in the fit.
5. Training: 500,000 StarSim time series per star (spots with facular rings, PHOENIX spectra, white noise at
   the observed error/RMS ratio), 80/10/10 % training/validation/test, z-scored.
6. CANSTAR: series of c1 and g_n as channels (c0 dropped: sensitive to normalisation) -> 4 convolutional layers
   (128 filters, width 3) -> 4 transformer encoder layers (2 heads) -> linear layer -> kappa(t). Adam, MSE.
   Not given: learning rate, batch size, handling of uneven time stamps. Control network (FCN): 6 dense layers
   of 1024 units that see one epoch at a time.
7. Prediction = median over 5 networks x 1000 noise draws, times a scale alpha fitted on the star (0.9 for
   eps Eri); with a planet present, alpha and the orbit are fitted together by MCMC.

## Data products needed

CCFs with errors. Training needs a star simulator and model spectra (external).

## Reported performance (percentages = RMS after / before; on real data only alpha is fitted)

* Simulated test sets, eps Eri / TZ Ari, 15 coefficients: noise-free CANSTAR 3.7 / 3.3 %, FCN 12.7 / 4.9 %;
  realistic noise 12.9 / 35.7 % and 38.8 / 49.1 %. With 7 coefficients, noise-free: 5.9 / 3.9 %.
* eps Eri (HARPS, 66 nightly means in 88 d, 5 coefficients): 4.69 -> 2.46 m/s (52.5 %); an earlier CNN
  (Perger et al. 2023) left 67 %.
* TZ Ari (M5, CARMENES, 92 spectra, 3 coefficients), planet subtracted: 10.79 -> 6.71 m/s (62.4 %); 33.4 % in
  the densely sampled last season. K = 19.89 +3.13 -1.98 m/s; with a GP 19.91 +4.08 -2.59.
* Sinusoids added to the eps Eri RVs: K good to 10 % from 2.51 +- 0.43 m/s; uncorrected 3.99 +- 0.18.
* c1 follows the contrast, g2 the FWHM, g3 the BIS; g3 correlates best with l.

## Limitations and failure cases reported

* The simulated spot-plus-ring regions do not suit the facula-dominated Sun (authors); no granulation.
* Simulated and real results differ widely (12.9 against 52.5 %): 1-D spectra, uncorrelated noise.
* For sparsely observed stars the authors recommend methods without time context.
* Tables 5 and 6 print identical variance shares for the two stars, in conflict with the text.

## Planet-signal preservation

The inputs are orthogonal to T', so shift-free to first order. The test signals were added to the RVs, not the
CCFs: leakage into the coefficients is untested, as is any K below 0.5 m/s.

## Relevance to NEID solar L2 data (librarian's remark)

* Steps 1-4 work on L2 CCFs. The basis is nearly DCGHA (`hermite_gaussian_hgrv_safe.md`), which left 1.29 m/s
  on NEID daily means: the basis alone will not reach the goal.
* Steps 5-7 break our rules (external simulator). Substitute: cross-validated ridge regression of l on the
  shape coefficients of the same and neighbouring epochs.
* 500 epochs in five years are about 7 per 27-d rotation, like eps Eri here (8; my arithmetic) but irregular;
  time context can help with rotating regions, not with granulation.
* c1 and g2 carry the half-year and one-year modulation of the solar line width: model it first.
