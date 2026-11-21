# Vision Transformer that detects planets in NEID solar CCF time series (Gavankar et al. 2025)

Kind of approach: supervised deep learning for detection, not correction; a Vision Transformer classifies
stacks of 100 epochs of depth-binned CCFs into period and amplitude bins, trained on Keplerian shifts
injected into real NEID solar CCFs.

## Citations

* Gavankar, A., Mittal, T., Ninan, J. P., Hanasoge, S. (2026). "Machine Learning for Radial Velocity
  Analysis. I. Vision Transformers as a Robust Alternative for Detecting Planetary Candidates." AJ 171
  (article number not verified). doi:10.3847/1538-3881/ae1115. arXiv:2510.07034 (v1, 8 Oct 2025, "accepted
  for publication in AJ"). (Full text read, arXiv HTML.) Volume, year and DOI from the AAS figure database;
  the arXiv page carries no journal reference.

## The idea in three sentences

Real NEID solar CCFs (activity plus instrument, no planets) serve as the noise: 100 epochs are drawn, a
Keplerian is injected by translating each epoch's CCFs, and the stack of epochs, one row per epoch, is
treated as an image. A Vision Transformer that uses each row as a patch is trained to put the image into a
period bin and a semi-amplitude bin, each with a "no planet" class, and so learns implicitly which
row-to-row changes are periodic translations and which are activity-like shape changes. Its output, a
candidate period and amplitude class, is compared with the highest Lomb-Scargle peak.

## Algorithm, step by step

1. Data: NEID solar feed, Dec 2020 - Jun 2022 (~19 months), high-resolution mode; cloud screening on the
   pyrheliometer (6-minute rolling standard deviation against a monthly template, cut at 3 W/m^2); S/N < 300
   removed; 3-sigma clipping on the pipeline RV; blaze-normalised; heliocentric correction (barycorrpy);
   four consecutive exposures averaged to suppress p-modes.
2. Vector per epoch (the authors' own CCFs, not the pipeline's): ESPRESSO G2V mask lines split into 10 depth
   bins, one CCF per bin; the first seven trimmed to 100 pixels (+-12.5 km/s), the last three to 140 pixels
   (+-17.5 km/s); profiles of seven activity-sensitive lines appended; 1722 values; 35,757 vectors in all.
3. Training sample: 100 epochs drawn at random, either "ordered" (real time stamps) or "shuffled" (synthetic
   time stamps over 1-2 years); a 4-6 month annual gap masked; a Keplerian (radvel) with P log-uniform
   12-365 d, K 0.05-3 m/s, e 0-0.6 and uniform argument of periastron, applied as a shift of each row; the
   first row subtracted from the others -> a 99 x 1722 image.
4. Network: ViT with rows as patches, linear embedding, positional encoding, multi-head self-attention and an
   MLP; two softmax heads: period (10 logarithmic bins over 12-365 d, plus "no planet") and K (5 linear bins,
   plus "no planet"); equal-weight cross-entropy; SGD at learning rate 1e-3. Layer counts, heads, embedding
   size and K bin edges are not given.
5. Training: 840,000 training and 500,000 validation samples assembled from 26,777 training and 6,949
   validation vectors; pre-training on shuffled samples, then fine-tuning on ordered ones at a lower
   learning rate; ~46 h on one RTX A4000 GPU.
6. Validation sets: V1 shuffled; V2 ordered, rescaled times; V3 ordered, original times, 2,031 vectors from
   days used in neither training nor V1/V2; M: odd months for training, even months for validation, with the
   first and last two days of each month removed.
7. Baseline: the highest Lomb-Scargle peak within 12-365 d mapped to its period bin, with no false-alarm
   threshold.

## Data products needed

Spectra (to recompute depth-binned CCFs and activity-line profiles), time stamps, the pipeline RV for
clipping, pyrheliometer data for cloud screening.

## Reported performance (classification accuracy on held-out days)

* Shuffled (V1): period 86 %, K 76 %; period accuracy rises from ~40 % in the lowest K bin to ~94 % in the
  highest.
* Ordered: V3 period accuracy 19 % before fine-tuning and 54 % after; M 33 % -> 55 %; V2 39 %; V3 K accuracy
  74 % after fine-tuning.
* About twice the Lomb-Scargle success rate below ~1 m/s; Lomb-Scargle is better above ~1.7 m/s.
* Abstract: reliable detection down to 0.65 m/s and identification down to 0.35 m/s; I did not find where in
  the body these limits are derived (not verified).
* "No planet" inputs: ~91 % of period predictions fall below 45 d (over half in the lowest bin) and ~80 % of K
  predictions in the lowest bin; class accuracy ~20 %, i.e. spurious candidates are common.
* No corrected RVs and no RMS are produced.

## Limitations and failure cases reported

* Does not reliably reject non-planetary signals; on ordered data its predictions cluster near the ~25-d
  solar rotation period; fine-tuning helps above ~35 d, shorter periods stay weak.
* 19 months of data give few independent ordered sequences: over-fitting risk, long-term activity absent.
* Fixed at 100 epochs; another number of epochs requires retraining.
* The Lomb-Scargle comparison is not matched in false-alarm rate.
* Planned: fine-tuning on simulations (SOAP-GPU, StarSim), a classifier for activity-driven periodogram
  peaks, red/blue CCFs, and a toolset called ViPer-RV.

## Planet-signal preservation

Not applicable: nothing is subtracted. The relevant lesson is the injection design: planets are pure
translations of real solar CCFs, time-ordered and shuffled sampling are both tested, and validation days are
disjoint from training days but come from the same 19 months. The amplitude output is a coarse bin, so an
amplitude-ratio criterion such as 0.8-1.2 cannot be evaluated.

## Relevance to NEID solar L2 data (librarian's remark)

* Not a correction method, so it cannot meet the RMS target; at most a diagnostic, and its high spurious rate
  under "no planet" makes it unsuitable as a judge of planet preservation.
* The fall from 86 % (shuffled) to 54 % (time-ordered) measures how much the temporal coherence of solar
  activity hurts. Any model validated on shuffled times or random-day splits will look better than it is;
  validate on contiguous blocks, especially for our 100-400 d bands.
* 35,757 four-exposure vectors were needed for training; a few hundred 20-minute epochs cannot train a ViT.
  The representation (10 depth-binned CCFs plus activity-line profiles) can be recomputed from L2 spectra and
  used as features for small linear models (cf. `lbl_line_depth_cretignier2020.md`).
* Its spurious predictions near 25-35 d recall that solar rotation and its harmonics mimic planets in our
  2-400 d range.
