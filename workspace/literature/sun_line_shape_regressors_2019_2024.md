# Line-shape regressors: bisector PCA (Deming+ 2023), kernel regression (Lanza+ 2019), moments (Barnes+ 2024)

Kind of approach: shape features of single lines or of the CCF, with linear or kernel regression of the RV.

## Citations

* Deming, D., Llama, J., Fu, G. (2023). "Precise Radial Velocities Using Line Bisectors." AJ 167, 34. doi:10.3847/1538-3881/ad109f.
  arXiv:2312.03068. (Full text read, arXiv HTML.)
* Lanza, A. F., Collier Cameron, A., Haywood, R. D. (2019). "Reducing activity-induced variations in a
  radial-velocity time series of the Sun as a star." MNRAS 486, 3459. doi:10.1093/mnras/stz1055.
  arXiv:1904.05608. (Full text read.)
* Barnes, J. R., Jeffers, S. V., Haswell, C. A., Damasso, M., Del Sordo, F., Liebing, F., Perger, M.,
  Anglada-Escude, G. (2024). "Identifying activity induced RV periodicities and correlations using Central Line
  Moments." MNRAS 534, 1257. doi:10.1093/mnras/stae2125. arXiv:2409.10306. (Full text read.)

## The idea in three sentences

Activity changes line shapes and a planet does not, so shape measures can be fitted next to a constant velocity
offset, or used to predict the RV. Deming et al. decompose the bisectors of single solar lines into principal
components, Lanza et al. regress the solar RV on one CCF number with weights local in time and in that number,
and Barnes et al. replace the bisector span by the central moments of the CCF. Only Lanza et al. give a solar
scatter before and after, and only Deming et al. inject a planet.

## Algorithm, step by step

Deming (Sun, SOLIS/ISS, R = 300,000, daily, cycle 24; 21 lines, 17 of them at 537.683-539.762 nm):

1. Bisector = midpoint of the two flanks at each flux level, after 18-fold Fourier interpolation; core from a
   parabola within +-0.004 nm; subtract a straight line (whether its constant is kept is unclear). Errors = flux
   noise / slope. Span = core minus turning point of a polynomial of degree 2-4.
2. PCA of all bisectors of a line; fit each as offset + k components, raising k from 3 until the scatter of the
   offsets stops falling (3-12). The offset is the line RV.
3. Inverse-variance mean over 19 lines.

Lanza (HARPS, sunlight reflected by Vesta, late 2011, 25 nightly means; not HARPS-N):

1. x = contrast, FWHM, BIS, Delta-V or V_asy(mod) of the CCF (`bisector_asymmetry_indicators.md`), log R'HK, or
   SDO flux |B| or filling factor.
2. At each epoch k minimise sum_i [RV_i-b0-b1(x_i-x_k)]^2 exp{-[(x_i-x_k)/h_x]^2-[(t_i-t_k)/h_t]^2};
   prediction = b0. h_t = 4.56 d for every x.

Barnes (F = 1 - normalised CCF, at velocity v): M0 = mean F; M1 = sum(F v)/sum(F); M2 =
sqrt[sum(F(v-M1)^2)/sum(F)]; M3 = sum(F((v-M1)/M2)^3)/sum(F), the skewness; M4 = the same with power 4, minus 3.
Cut the wings first (AU Mic: below 28.7 % of the profile). Spot and facula simulations at R = 115,000.

## Data products needed

High-S/N line profiles or CCFs; epoch times (kernel).

## Reported performance

* Lanza, in-sample, standard deviation from 2.969 m/s to: V_asy(mod) 0.932, |B| 1.037, FWHM 1.116, filling
  factor 1.185, Delta-V 1.193, BIS 1.267, log R'HK 1.491, contrast 1.554. The fits use nu = 8-10 parameters for
  25 points; scaled by sqrt[25/(25-nu)] they become 1.2-2.0 m/s (my arithmetic).
* Deming: 10 of 21 spans in their table (11 in the text) change by more than 3 sigma when the mean field reaches
  6 G, 9 of them towards symmetry (Fe I 539.318: by 5.0 +- 0.7 of 40.6 m/s). An injected 9 cm/s, 1-yr signal
  came back as 8.7 +- 1.0 cm/s from 19 lines binned in phase; one line alone scatters by 1.7 m/s. No RMS.
* Barnes: RV correlates about 3 % better with M3 than with BIS for simulated spots (v sin i 5 km/s), 4.6 % for
  AU Mic.

## Limitations and failure cases reported

* Lanza: V_asy(mod) overfits; the authors prefer |B|. Needs dense sampling.
* Deming: spectra were aligned to a solar atlas before the injection, so real RV shifts, solar or planetary,
  were probably removed (my reading). A water line at 539.367 nm pulls Fe I 539.318 in July-August (Kitt Peak).
* Barnes: with faculae and v sin i of 1-2 km/s the RV-M3 correlation changes sign; the time derivative of M2 is
  steadier. Seeing rotation in M2 or M3 takes a CCF S/N of 10,000 at solar minimum, 2000-5000 at maximum. No
  solar data.

## Planet-signal preservation

Shape inputs ignore a shift. Deming's test passes at one period. A 4.56-d time kernel can absorb planets (my
remark).

## Relevance to NEID solar L2 data (librarian's remark)

* With epochs days apart the time kernel holds about two points: keep only the kernel in x, cross-validated.
* Offset + PCA works per epoch and line, but activity shifts without a shape change stay in the offset.
* M2-M4 and M1 - RV come free with the CCF; remove the yearly width terms from M2 first.
