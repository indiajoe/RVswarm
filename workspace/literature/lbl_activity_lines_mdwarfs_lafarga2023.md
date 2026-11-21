# Line-by-line activity sensitivity and inactive-line RVs in M dwarfs (Lafarga et al. 2023)

Kind of approach: line-by-line RVs; classification of lines by correlation with several activity
indicators; RV from "inactive" lines only.

## Citation

* Lafarga, M., Ribas, I., Zechmeister, M., Reiners, A., Lopez-Gallifa, A., Montes, D., Quirrenbach, A.,
  Amado, P. J., Caballero, J. A., et al. (2023). "The CARMENES search for exoplanets around M dwarfs.
  Line-by-line sensitivity to activity in M dwarfs." A&A 674, A61. arXiv:2302.07916.

## The idea in three sentences

Compute an RV for every line of a CCF mask in CARMENES visible spectra of six active M dwarfs, and
correlate each line's RV series with three activity proxies: the total RV, the CCF bisector span (BIS) and
the chromatic index (CRX). Lines with correlation near zero and small RV scatter are "inactive"; lines with
extreme correlation are "active". Recomputing the stellar RV from inactive lines only lowers the scatter
by factors of 2 to 5; active lines amplify the activity signal.

## Algorithm, step by step

1. Line list from the star's CCF mask (built from a co-added template, so lines are those actually present).
2. Per-line RV: fit of each line's small CCF / profile in each spectrum (their section 3.2), with errors.
3. Total RV: weighted average of line RVs ("LAV RV").
4. For each line: Pearson R of RV_line(t) with (a) total RV, (b) BIS, (c) CRX; p-values.
5. Inactive sets: |R| <= R_cut with R_cut from 0.1 to 0.4, **and** weighted RV scatter of the line below a
   limit (150-300 m/s), because noisy lines have R near 0 only through lack of information.
   Active sets: R > 0.4, 0.6, 0.8 with total RV (or R < -0.4 ... for BIS and CRX, which anti-correlate).
6. Recompute the averaged RV with each set; examine scatter and periodograms.
7. Compare the selected lines between stars.

## Data products needed

Spectra, a mask, indicators (BIS and CRX are both computable from NEID CCFs and `order_rv`).

## Reported performance

* Four most active stars (RV scatter 37-100 m/s): minimum scatter with |R| <= 0.1-0.3 and scatter cut;
  reduction by about 5 times for YZ CMi and 2-3 times for the other three; the best sets hold only
  100-200 lines (mid M) or about 400 lines (early M).
* Selecting on correlation with the total RV gives the lowest scatter in three of the four stars.
* More restrictive sets raise the scatter again (photon noise takes over).
* **The same line is not equally (in)sensitive in different stars**: line lists do not transfer.

## Limitations and failure cases reported

* Selection bias at low S/N: R is biased towards zero for noisy lines; the active-line selection relies on R
  alone.
* Star-specific lists; needs strong, well-sampled activity signals to classify lines.
* Using the total RV as the proxy presupposes that the RV is activity-dominated (true for these stars,
  whose signals are tens of m/s; not safe for a star with unknown planets of comparable amplitude).
* M-dwarf spectra are dense with blends; "line" RVs are RVs of blends.

## Planet-signal preservation

A fixed line subset preserves a shift. BIS- and CRX-based classification is planet-blind (both are
shift-invariant), whereas total-RV-based classification is not; the paper shows that the latter gives the
lowest scatter, which is exactly what one expects if it also suppresses any non-activity signal. No
injection test was found in the sections I read.

## Relevance (librarian's remark)

For this collaboration the useful part is the pair of planet-blind proxies (BIS, CRX) for ranking lines,
and the explicit warning that lists do not transfer between stars - so lists must be learned on the NEID
solar data themselves.
