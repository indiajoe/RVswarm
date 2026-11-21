# Line-list selection for least-squares deconvolution: parametric versus randomised (Bellotti et al. 2022)

Kind of approach: line selection (sub-masks) for a multi-line RV estimator; includes a direct test of
Zeeman-sensitivity (Lande factor) selection, and a planet-injection test.

## Citation

* Bellotti, S., Petit, P., Morin, J., Hussain, G. A. J., Folsom, C. P., Carmona, A., Delfosse, X.,
  Moutou, C. (2022). "Mitigating stellar activity jitter with different line lists for least-squares
  deconvolution: Analysis of a parametric and a randomised line selection." A&A 657, A107.
  arXiv:2110.10633.

## The idea in three sentences

When RVs come from LSD (one mean profile deconvolved from thousands of lines), the line mask can be
restricted at will. The paper asks whether restricting it by physical line parameters - depth,
wavelength, magnetic sensitivity - reduces activity jitter, and compares this with a brute-force random
search over sub-masks ranked by the RV scatter they give. The random search wins by a wide margin; the
parametric cuts barely help.

## Algorithm, step by step

Parametric selection: build sub-masks by thresholds in line depth, in wavelength, or in effective Lande
factor (low-g_eff versus high-g_eff lines); run LSD; measure RV and its RMS.

Randomised selection:
1. From the full mask (about 3300 lines) draw `n_sample = 50` lines at random, run LSD on every spectrum of
   a training season, compute the RV RMS of that sub-mask.
2. Repeat until every line has been drawn at least `n_stop = 100` times (about 9000 sub-masks).
3. Rank sub-masks by RMS. Take those below the 10th, 5th and 1st percentile; within each group count how
   often each line appears, and build a "best" sub-mask from the most frequently drawn lines
   (1133, 385 and 58 lines in the EV Lac example).
4. Apply the trained sub-mask to other epochs / the full time series.
5. Mirror image: the highest-RMS group gives a mask of activity-sensitive lines that enhances the
   rotational modulation.

## Data products needed

Spectra, a line mask with depths (and Lande factors for the parametric test), an LSD or CCF code.

## Reported performance (ESPaDOnS / NARVAL, active M dwarfs EV Lac, AD Leo, DS Leo)

* Parametric selection (depth, wavelength, Lande factor): RV RMS reduction below 10 %. In particular,
  selecting magnetically insensitive lines does not remove the jitter.
* Randomised selection: > 50 % RMS reduction, for all three activity levels.
* Injection test (P = 10 d planets of 60, 90 and 120 m/s injected in all spectra; masks trained on the
  densest season, applied to 57-93 spectra over about a decade): the best sub-masks cut the RMS by > 43 %
  and raise the periodogram power at the injected period. For the 60 m/s case on EV Lac the fitted
  residual semi-amplitude is 37-44 +- 22 m/s with the trained sub-masks, versus 53 +- 28 m/s for the full
  telluric-cleaned mask - consistent with the injected value only within large errors.
* Very shallow lines (10 % deep) degrade precision; always use the same mask for a whole time series,
  because changing the mask shifts the RV zero point.

## Limitations and failure cases reported

* The criterion is the RV RMS itself: it cannot tell activity from planets.
* Trained masks are epoch- and star-specific; portability to other epochs is examined in their appendix.
* Photon noise of the instruments (about 30 m/s stability for NARVAL) is far from the EPRV regime;
  M dwarfs with 100-250 m/s jitter are a different regime from the Sun.
* The best 1st-percentile mask uses only 58 lines.

## Planet-signal preservation

Fixed-mask LSD preserves a shift exactly; the hazard is the selection. Minimising total RMS selects
line sets whose errors anti-correlate with whatever is in the RVs, planets included. The injection test
shows recovered amplitudes that are low (roughly 60-75 % of the injected value in the weakest case, with
large uncertainties). A planet-blind criterion (e.g. RMS of sub-mask RV minus full-mask RV, or
cross-validation on held-out epochs) is the fix suggested by this reading; the authors instead train on
one season and apply to others.
