# Results

All figures below come from the test split (44 subjects, 880 slices) with the LDM
sampled at CFG w = 2.0, DDIM 50 steps, seed 42. Source: notebook 10 (main evaluation)
and notebook 11 (controls and ablation).

## Distributional fidelity

| Metric | Overall | AD | CN |
|---|---|---|---|
| KID (Inception) | 0.0301 ± 0.0022 | 0.0234 ± 0.0016 | 0.0365 ± 0.0021 |
| KID (DINOv2) | 10.05 ± 0.43 | 9.21 ± 0.36 | 10.95 ± 0.35 |
| FID (Inception, N = 880) | 48.49 | 56.03 | 60.45 |
| FID (DINOv2, N = 880) | 477.71 | — | — |

KID subsampling: 100 subsets of size 200, seed 42.

**KID is the primary metric.** FID carries an O(1/N) bias that is substantial at
N = 880, so the FID values are reported for comparability with the literature rather
than as the headline claim. The AD/CN asymmetry is consistent across both feature
spaces: AD slices are synthesised slightly closer to the real distribution than CN,
plausibly because atrophy-driven structure is a stronger and more repeatable signal
than the more varied normal anatomy.

## Downstream utility (TSTR)

| Classifier | Subject AUC | Slice AUC | Subject accuracy |
|---|---|---|---|
| TSTR (trained on synthetic) | **0.754** | 0.720 | 0.636 |
| TRTR (trained on real) | **0.810** | 0.750 | 0.727 |
| Gap | 0.056 | 0.030 | 0.091 |

Synthetic training data recovers 93.1 % of the real-data AUC. This is the most
substantively meaningful result in the evaluation: the generated slices carry
diagnostically relevant structure, not just plausible texture.

**Subject-level AUC is the metric to quote.** Slice-level AUC is inflated because
20 slices from one subject are not independent samples; Yagis et al. (2021) measure
roughly 29 % inflation from exactly this leak on ADNI.

![TSTR and TRTR ROC curves, slice-level](../figures/tstr_roc.png)

*This ROC is **slice-level** (AUC 0.720 / 0.750). The headline subject-level figures
are in the table above; no subject-level ROC has been generated.*

## Memorisation

Measured as the ratio of each generated image's distance to its nearest training
image against its distance to its nearest held-out real image, in DINOv2 feature
space. A ratio near 1.0 means the generated image is no closer to training data than
a genuine unseen real image is — the desired outcome. Low ratios indicate copying.

| | Generated (n = 1880) | Real test images (control) |
|---|---|---|
| Severe, ratio < 0.5 | **0 (0.0 %)** | 0 (0.0 %) |
| Flagged, ratio < 1.0 | 1698 (90.3 %) | — |
| Mean ratio | 0.934 | — |
| Median ratio | 0.935 | — |

The 90.3 % flagged figure looks alarming and, read alone, is misleading. Notebook 11a
re-runs the analysis with **equal-sized reference sets** (880 each), which removes a
set-size confound in the original comparison:

| Equal reference sets (880 each) | Flagged (ratio < 1.0) | Severe (ratio < 0.5) | Mean ratio |
|---|---|---|---|
| Real held-out test images | 38.5 % | 0 | 1.031 |
| Generated images | 57.6 % | 0 | 0.993 |

The control is what makes this interpretable. Real, genuinely unseen test images flag
at 38.5 % under the same criterion — so a ratio below 1.0 is common for images the
model has never seen, and the < 1.0 threshold is not by itself evidence of
memorisation. Generated images sit higher (57.6 %, a gap of 19.1 percentage points)
with a mean ratio 3.7 % below the real control, which is a mild distributional shift
toward the training set rather than instance copying.

**The defensible claim is the severe criterion: zero of 1880 generated images are
near-copies of a training image.** Claiming "zero memorisation" without qualification
overstates it; the honest statement is no instance-level memorisation, with a small
measurable shift toward the training distribution.

![Distribution of nearest-neighbour ratios](../figures/memorization_histogram.png)
![Memorisation with equal-sized reference sets](../figures/memorization_control.png)

## Precision and recall

| Feature space | Precision (k = 3) | Recall (k = 3) |
|---|---|---|
| DINOv2 | 0.113 | 0.026 |
| Inception | 0.269 | 0.414 |

This is the weakest result and is reported as such. Low recall in DINOv2 space means
the generated set covers only a narrow region of the real manifold — the model
produces plausible slices but not the full diversity of real anatomy. The gap between
the two feature spaces is large enough that the metric is doing something different in
each; DINOv2, trained on natural images without medical fine-tuning, may simply be a
poor manifold estimator at this sample size. Both readings point to the same
conclusion: **diversity, not per-image realism, is the limiting factor at N = 295.**

## FID∞ extrapolation

Following Chong & Forsyth (CVPR 2020), FID is computed at increasing N and
extrapolated to N → ∞ to remove the finite-sample bias. Inception feature space
throughout (notebook 11a, cell 10: `inception_v3(IMAGENET1K_V1)` with
`fc = nn.Identity()`).

| N | 200 | 350 | 500 | 650 | 800 | 880 |
|---|---|---|---|---|---|---|
| FID | 62.04 | 54.62 | 51.07 | 48.45 | 46.71 | 46.23 |

Extrapolated FID∞ = **42.14** (regression R² = 0.988).

This is the one distributional metric on which the pipeline beats the earlier
baseline: the v1 pipeline's FID was 42.87, so FID∞ 42.14 edges past it while the raw
v2 FID (48.49) does not. Two things to keep straight when quoting that comparison.
42.87 is a **raw** FID, not an extrapolated one. And it was measured on the earlier
224-pixel, unregistered pipeline, so the comparison spans two preprocessing
pipelines — which is the point of it, but should be said rather than left implicit.

The FID∞ fit is built on a regenerated 880-image evaluation set whose raw FID at
N = 880 is **46.23**, not notebook 10's 48.49. Quote 46.23 as the raw partner of
42.14; quote 48.49 alongside the other notebook-10 metrics.

![FID infinity extrapolation](../figures/fid_infinity.png)


## Augmentation ablation

Notebook 11b retrains the LDM with additional data augmentation to test whether
augmentation compensates for the small cohort.

Notebook 11b re-implements the evaluation rather than reusing notebook 10's, and
three of its estimators differ. **Rows are only comparable where the method matches.**

| | Baseline | Augmented retrain | Comparable? |
|---|---|---|---|
| FID∞ (Inception) | 42.14 | 67.85 | ✅ same estimator |
| Precision / recall (Inception, k = 3) | 0.269 / 0.414 | 0.060 / 0.211 | ✅ same estimator |
| Severe memorisation | 0 | 0 | ✅ |
| Best epoch | 95 | 69 | ✅ |
| KID (overall) | 0.0301 (100 × 200) | 0.0556 (100 × 1000) | ⚠️ different subset size |
| TSTR subject AUC | 0.754 (ResNet-18 on images) | 0.748 (logistic regression on Inception features) | ❌ different classifier |

Two of those are easy to get wrong. Precision and recall must be read in **Inception**
space for both columns — comparing the augmented Inception row against the baseline's
DINOv2 row (0.113 / 0.026) makes recall look as though it improves, when like for like
both fall. And the two TSTR figures come from different classifiers, so "essentially
unchanged" is not a claim they can support; the tell is that the ablation's own TRTR is
0.803 where notebook 10's is 0.810 on the same real data.

On the comparable rows augmentation is clearly worse: FID∞ 42.14 → 67.85, with both
precision and recall falling. The conclusion the ablation supports is that
**augmentation does not rescue a small cohort here** — it loses on both axes rather
than trading one for the other. It does not support a claim that augmentation is
harmless.


## Guidance scale

CFG guidance was swept over {1, 2, 3, 4, 5, 7.5} with fixed seeds and w = 2.0
selected. Higher guidance sharpens anatomy but visibly collapses inter-sample
diversity — the same seed produces increasingly similar images as w rises, which is
exactly the wrong trade when diversity is already the binding constraint.

![Guidance scale sweep](../figures/guidance_sweep.png)

*Four of the six swept values (w = 1, 2, 3, 5), AD and CN, seeds 42–44.*

## Reading these numbers

Four labelling traps, each of which will otherwise read as a contradiction:

- **State the feature space.** KID, FID and precision/recall are all reported in both
  Inception and DINOv2 space, and the two are not comparable. FID∞ 42.14 is Inception,
  the partner of raw FID 46.23.
- **State which SSIM/PSNR.** 0.9861 / 38.44 dB is a VAEGAN *reconstruction*
  measurement from notebook 08. The 0.629 / 13.14 dB in notebook 10 is a
  *synthetic-to-nearest-real* measurement — a different quantity entirely.
- **Subject-level, not slice-level.** The headline TSTR/TRTR AUCs are subject-level
  (0.754 / 0.810); the plotted ROC is slice-level (0.720 / 0.750). A subject-level ROC
  has not been generated.
- **Memorisation needs its control.** The 90.3 % flagged figure is meaningless without
  the equal-reference-set control above it.
