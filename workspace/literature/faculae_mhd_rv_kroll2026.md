# Facular RV from 3D MHD by disc position and line (Kroell et al. 2026); SOAPv4 on the Sun (Barka et al. 2026)

Kind of approach: forward models (MHD spectra; SOAPv4 driven by SDO images); no correction method.

## Citations

* Kroell, F., Sowmya, K., Shapiro, A. I., Collier Cameron, A., et al. (2026). "Decoding the Radial Velocity
  Signatures of Solar Faculae with 3D MHD Simulations." ApJ 1005, 86. doi:10.3847/1538-4357/ae71d1. arXiv:2605.22615. (Full text read,
  arXiv HTML.)
* Cristo, E., Faria, J. P., Santos, N. C., et al. (2025). "SOAPv4: A new step toward modeling stellar signatures
  in exoplanet research." A&A 702, A84. doi:10.1051/0004-6361/202555184. arXiv:2510.08319. (Full text read, arXiv HTML.)
* Barka, A., Cristo, E., Santos, A. R. G., et al. (2026). "Modelling solar radial velocities and photometric
  variability with SOAPv4." A&A 707, A265. doi:10.1051/0004-6361/202557827. arXiv:2603.21413. (Full text read,
  arXiv HTML.)

## The findings in three sentences

Faculae shift lines to the red near disc centre and, beyond about 60 deg from it, to the blue: magnetic lanes
strengthen downflows, but seen obliquely they expose hot granule walls moving towards us. Rotation adds a
brightness term, so the RV of a crossing is asymmetric and peaks before the central meridian, and its size and
shape differ from line to line. SOAPv4 matches HARPS-N RVs to 0.91 m/s with one of three plage maps; neither
SOAPv4 paper compares CCF shapes with the Sun.

## Method and findings

1. Kroell: MURaM boxes, quiet Sun and faculae (200 G mean field); MPS-ATLAS spectra at mu 0.1-1.0 of 42 Fe I and
   18 Fe II unblended lines (4390-5296 A, vacuum), averaged in time so that p-modes cancel; no Zeeman effect.
2. Equatorial patch of 15 deg radius (2.8 % of the disc) on a star rotating at 2 km/s. RV = mean of centre of
   gravity, Gaussian fit and derivative projection, relative to the quiet Sun.
3. Fe I 4390: local shift between about 90 m/s (near the centre) and -100 m/s (near the limb), zero near mu 0.5;
   whole-Sun RV during the crossing -0.5 to 8 m/s.
4. Parts: vertical flows give a redshift (except at mu 0.1), horizontal flows a blueshift, both symmetric in
   time; brightness times rotation is antisymmetric (red on the approaching half). They do not add linearly.
5. Lines: the stronger the line, the steeper the change across the disc and the nearer to the centre its sign
   change. Lines differ most while the patch is on the receding half.
6. RV scales about linearly with area; patches at latitude 60 deg or more give only blueshifts.
7. SOAPv4: every disc cell gets a quiet or active spectrum (or CCF), shifted by rotation and lost blueshift
   (CB). Barka: Kitt Peak quiet-Sun and umbra spectra, the umbra also standing for faculae; contrast -663 K
   (spots), 250.9 - 407.7 mu + 190.9 mu^2 K (faculae); CB fully lost, 350 m/s times projection; 534 days,
   2015-2018.

## Data products needed

Simulated spectra or SDO images (external).

## Reported performance (Barka: standard deviation of HARPS-N minus model, m/s)

| plage map | DRS RVs | ARVE | YARARA |
|---|---|---|---|
| AIA 1700 A, morphological filter | 0.91 | 1.00 | 1.05 |
| HMI, field above 24 G/mu | 1.40 | 1.61 | 1.69 |
| HMI + filter | 1.54 | 1.77 | 1.85 |

The RV step at the 2017/18 fibre change was removed first; no scatter of the raw RVs is quoted. BIS and FWHM
were checked only against SOAP 2.0.

## Limitations and failure cases reported

* Kroell: one field strength, one hour of simulated Sun, single lines; only the phase lead is compared with the
  Sun, qualitatively; amplitudes per line only in figures.
* Barka: HMI areas exceed AIA areas (slope 2.84), so those models overshoot at high activity; round regions, one
  spectrum for umbra, penumbra and faculae, no granulation. As used here SOAPv4 lacks the limb blueshift (my
  remark).
* The MHD shift of Fe I 4390 at disc centre is about half of HMI's (`solar_center_to_limb_rv_palumbo2024.md`)
  and a quarter of what fits HARPS-N (`convective_blueshift_plages_meunier2024.md`): unexplained (my remark).

## Planet-signal preservation

Not tested. A planet moves all lines equally, faculae do not.

## Relevance to NEID solar L2 data (librarian's remark)

* The models cannot be inputs, but the line physics works on single epochs: RV differences between strong and
  weak lines are planet-free and depend on disc position, so they may supply the phase that activity indices
  lack. Try strong minus weak Fe I, and Fe I minus Fe II.
* By log gf - E_low (my ranking) their strongest Fe I lines are 4995.52080, 4680.14801, 4485.47222 A, the
  weakest 4440.87659, 4608.93012, 4903.53164 A (vacuum, as in NEID files). Extend both groups: a few lines are
  too noisy.
* Plage RV changes sign near the limb, so no positive index (Ca II, |B|) can follow it exactly.
