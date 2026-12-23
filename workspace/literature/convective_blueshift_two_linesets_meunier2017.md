# Separating the convective-blueshift-inhibition RV with two line sets of different depth (Meunier et al. 2017; tested by Miklos et al. 2020)

Kind of approach: formation-depth / line-depth binned RVs with a two-component physical model solved
algebraically; includes a published negative result on real solar data.

## Citations

* Meunier, N., Lagrange, A.-M., Borgniet, S. (2017). "A new method of correcting radial velocity time series
  for inhomogeneous convection." A&A 607, A6. arXiv:1708.03458. (Article number as I recall it.)
* Miklos, M., Milbourne, T. W., Haywood, R. D., Phillips, D. F., Saar, S. H., Meunier, N., Cegla, H. M.,
  Dumusque, X., Langellier, N., Maldonado, J., et al. (2020). "Testing the Spectroscopic Extraction of
  Suppression of Convective Blueshift." ApJ 888, 117. doi:10.3847/1538-4357/ab59d5. arXiv:1910.09038.

## The idea in three sentences

Solar activity RV has two parts: a "photometric" part from spots and plages breaking the rotational
symmetry (RV_sppl) and a larger part from inhibition of convective blueshift in plages (RV_conv). The
second scales with each line's convective blueshift, which depends on line depth, while the first (and any
planet) is the same for all lines. Two RV series from two line sets with different mean blueshift
therefore give two equations in two unknowns per epoch.

## Algorithm, step by step

1. Line sets: S0 = a large reference set; S1 = lines in a restricted depth (flux) range with a different
   mean convective blueshift. Blueshift ratio `alpha = DeltaV_1 / DeltaV_0`.
2. Model: `RV_0(t) = RV_sppl(t) + RV_conv(t)`, `RV_1(t) = RV_sppl(t) + alpha * RV_conv(t)`.
3. If alpha is known: `RV_conv(t) = (RV_1 - RV_0) / (alpha - 1)`, `RV_sppl(t) = RV_0 - RV_conv`.
4. If alpha is unknown, estimate it from the series under one of several assumptions, e.g.
   (1) mean of RV_sppl is zero; (2) RV_sppl and RV_conv are uncorrelated; (3) slope of RV_1 versus RV_0;
   others in their Table 3.
5. Corrected RV = RV_0 - RV_conv (contains RV_sppl + planets).
6. Choice of S1 is optimised for the trade-off between lever arm |alpha - 1| and photon noise, since the
   noise of RV_conv is the noise of (RV_1 - RV_0) amplified by 1/|alpha - 1|.

## Data products needed

RVs from two (or more) line sets = line-by-line RVs + line depths. Nothing external.

## Reported performance

* Meunier et al. (simulated solar-cycle RV series built from resolved-Sun reconstructions; amplitude about
  8 m/s over the cycle): with full sampling, power at 100-500 d falls by a factor of 100 if the RV noise
  is below 30 cm/s; detection limits below 1 Earth mass at 480 d need RV noise below 15 cm/s, very good
  instrumental stability and realistic granulation noise.
* Miklos et al. (2.5 years of HARPS-N solar data near activity minimum): **the method fails** - no
  physically meaningful alpha or RV_conv; e.g. assumption (1) gives alpha = 0.79 and 1.26 for two choices of
  S1 with RV_sppl scatter of 3.5-3.6 m/s (worse than the input); assumption (2) does not converge.

## Limitations and failure cases reported

* The estimators of alpha assume RV_conv dominates the variability; near solar minimum it does not.
* The inversion amplifies everything that is not RV_conv: photon noise, instrumental systematics that
  differ between line sets (the two sets sample different parts of the detector and spectrum), and
  activity components not in the model.
* Two components are too few: Miklos et al. conclude that additional activity contributions and
  instrumental variation must be modelled; Al Moulla et al. (2022) later show opposite-sign behaviour of
  cool-formed line cores that a single alpha cannot describe.
* The chromatic dependence of RV_sppl is neglected.

## Planet-signal preservation

Exact in the model: the planet enters RV_0 and RV_1 equally, cancels in RV_1 - RV_0 and therefore is
absent from RV_conv; the corrected series keeps it with transfer 1 regardless of alpha. The cost is
noise amplification, not signal loss.

## Librarian's remark

The regression version of the same idea - regress RV_0 on the planet-free difference (RV_1 - RV_0)
instead of dividing by a physical (alpha - 1) - is what Cretignier et al. (2020) did successfully. It
avoids the need to know alpha and shrinks the correction when the difference is noise-dominated, at the
cost of a biased (attenuated) coefficient.

## Newer cards (added 2026-12-23)

* RVs of whole lines showed no dependence on depth in HARPS-N solar spectra, which weakens the two-line-set
  idea; a slope against depth from line bottoms follows the plage area
  (`convective_blueshift_plages_meunier2024.md`).
* In a 2400 G model the shift in plage is not proportional to the quiet blueshift, as the algebra here assumes
  (`line_microvariability_sun_dravins.md`).
