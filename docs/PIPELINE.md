# Pipeline

Stage-by-stage detail for the eleven notebooks. Each heading names the notebook that
implements it. Hardware notes reflect the original runs; notebooks 01 to 07 ran on
Windows 11 with WSL2 Ubuntu and an NVIDIA RTX 3060, notebooks 08 to 11 on Google
Colab Pro.

## 01a: scan variant selection

ADNI ships multiple preprocessing variants of the same acquisition. Selecting
inconsistently across subjects introduces a systematic confound that no amount of
model capacity fixes, so variants are chosen by a fixed priority order rather than by
whatever the download happened to contain.

Preferred variant: MPR; GradWarp; B1 Correction; N3, available for 97.6 % of the
cohort. Where it is unavailable, the next-closest variant is chosen by documented
priority and recorded.

One scan per subject, baseline or earliest available visit.

## 01b: manifest consolidation

Builds the unified 295-subject manifest: subject identifier, diagnosis, acquisition
site, variant chosen, and file path. Downstream notebooks read only this manifest, so
the cohort is defined in one place.

The manifest is participant-level ADNI derived data and is not distributed. See
[`ADNI_COMPLIANCE.md`](ADNI_COMPLIANCE.md).

## 02: brain extraction

HD-BET (Isensee et al. 2019), a learned skull-stripping model, in preference to
classical BET. Classical methods leave residual skull and dura inconsistently across
subjects, and a generative model trained on inconsistent masks learns the
inconsistency as anatomy.

GPU inference, approximately 10 to 20 s per volume.

## 03: MNI152 registration

Affine registration to the MNI152 1 mm template (ANTs / SimpleITK).

Affine rather than non-linear is a deliberate choice. Non-linear warping to a template
would remove much of the inter-subject anatomical variation that the generative model
is supposed to learn, including the ventricular enlargement and hippocampal atrophy
that distinguish AD from CN. Affine registration standardises position, orientation,
and scale while leaving morphology intact.

## 04: quality control

Post-registration QC filtering on registration quality metrics and intensity
statistics. Subjects failing QC are excluded, and the exclusion is logged rather than
silently dropped.

QC matters more here than in a discriminative pipeline: a classifier can learn to
ignore a badly registered volume, but a generative model will faithfully reproduce the
artefact.

## 05: coronal slice extraction

20 coronal slices per subject at variable density rather than uniform spacing:

- 7 slices densely sampled through the hippocampal region
- 4 slices through the posterior cingulate / precuneus
- the remainder as sparse reference coverage across the volume

The dense regions are the ones where AD-related atrophy is most diagnostic. Uniform
sampling spends the same budget on regions that carry little diagnostic signal.

Output: 256 × 256, min-max normalised to [0, 1].

## 06: subject-level split

`MultilabelStratifiedShuffleSplit`, stratified jointly on diagnosis and acquisition
site, 70/15/15, `seed = 42`, giving 204 train / 47 val / 44 test subjects.

Two properties matter.

The split is subject-level, not slice-level. Splitting 5900 slices randomly would put
slices from the same brain in both train and test, inflating every downstream metric.
Yagis et al. (2021) measure roughly 29 % AUC inflation from exactly this leak on ADNI.

Site is a stratification variable. Scanner manufacturer and site effects are learnable
and can dominate the diagnostic signal (Kushol et al. 2023). Stratifying on site
prevents an accidental site/diagnosis correlation across splits.

The split file is not distributed but is exactly reproducible from this notebook:
same cohort, same seed, same partition.

## 07: pre-training QA

Visual checks before any training run: per-split sample grids, intensity distributions
across splits, per-slice statistics, edge-slice inspection, and AD-vs-CN visual
comparison.

The cost of finding a preprocessing error here is minutes. The cost of finding it
after a 3.8-hour A100 training run is 3.8 hours.

## 08: stage 1, VAEGAN

`AutoencoderKL` (MONAI), channels (64, 128, 256, 512), 4 levels, compressing
256 × 256 × 1 to 32 × 32 × 8 (f = 8).

Two-phase training schedule:

- Phase 1 (epochs 0 to 39): reconstruction losses only, L1 + LPIPS + MS-SSIM + KL.
- Phase 2 (epochs 40 onward): the PatchGAN adversarial term is added.

Introducing the discriminator from epoch 0 destabilises training before the
autoencoder has learned useful reconstruction; the delay lets the adversarial term
sharpen an already-working reconstruction rather than fight it.

Best epoch 70 of 100. Latent scale factor 0.1852 (= 1/5.40), computed from the
empirical latent standard deviation and required for the diffusion stage to operate on
a unit-variance-like latent.

## 09: stage 2, conditional LDM

`DiffusionModelUNet` (MONAI), channels (128, 256, 256), ~39.1 M parameters, operating
entirely in the 32 × 32 × 8 latent space.

Conditioning is via cross-attention on a class embedding: CN = 0, AD = 1,
unconditional = 2. The unconditional token is what makes classifier-free guidance
possible. During training the label is dropped to the unconditional token with
probability 0.15, and at inference the conditional and unconditional predictions are
extrapolated apart by the guidance scale.

Best epoch 95 of 121.

The `clip_sample=False` requirement. `DDIMScheduler` defaults to `clip_sample=True`,
which clips the predicted sample to [-1, 1] at every denoising step. That assumption
holds for pixel-space diffusion on normalised images. It is wrong for latent diffusion
when the VAE latent range is wider, here roughly [-48.7, 34.4], and clipping destroys
the distribution. The failure is silent: training losses look healthy and only the
samples reveal it.

## 10: evaluation

KID and FID in both Inception and DINOv2 feature spaces, improved precision and recall
(Kynkäänniemi et al. 2019), TSTR/TRTR downstream classification, and per-image
nearest-neighbour memorisation analysis.

## 11a: memorisation control and FID∞

Re-runs memorisation with equal-sized reference sets, correcting a set-size confound
in notebook 10, and adds a real-test-image control condition. Adds FID∞ extrapolation
(Chong & Forsyth 2020).

## 11b: augmentation ablation

Retrains the LDM with additional augmentation to test whether augmentation compensates
for cohort size. The notebook re-implements parts of the notebook 10 evaluation rather
than reusing it, and several estimators differ between the two, so only the quantities
computed the same way in both runs can be compared. The comparison itself is reported
in the paper.
