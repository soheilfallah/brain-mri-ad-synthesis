# Code Provenance

Every notebook here is the code that was actually run to produce the published
results, with outputs stripped. This document records the correspondence so a reviewer
can check it rather than take it on trust.

## Notebooks

Each repository notebook was compared against the executed original by parsing the
JSON and hashing every cell's source. All eleven match cell for cell, with only
outputs, execution counts and Colab metadata removed.

Two carry one deliberate edit each. `06_subject_level_split.ipynb` and
`10_evaluation_synthesis.ipynb` had a real ADNI subject ID appearing in an example
comment; both were replaced with placeholders (`NNN_S_NNNN`, `ADNI_NNN_S_NNNN_Ixxxxx`).
No executable code was touched.

| Notebook | Code cells | Source lines |
|---|---|---|
| `02_brain_extraction.ipynb` | 10 | 505 |
| `03_mni152_registration.ipynb` | 19 | 804 |
| `04_quality_control.ipynb` | 14 | 805 |
| `05_slice_extraction.ipynb` | 12 | 807 |
| `06_subject_level_split.ipynb` | 22 | 662 |
| `07_data_qa_visual_checks.ipynb` | 17 | 469 |
| `08_vaegan_training.ipynb` | 18 | 880 |
| `09_ldm_training.ipynb` | 19 | 1142 |
| `10_evaluation_synthesis.ipynb` | 16 | 1487 |
| `11a_memorization_control.ipynb` | 14 | 440 |
| `11b_augmentation_ablation.ipynb` | 19 | 582 |

`09_ldm_training.ipynb` is the one worth stating explicitly, since the conditional LDM
is the core contribution: it matches the executed training notebook in **all 37 cells**
(19 code, 18 markdown) by per-cell hash. Its configuration is independently
corroborated by the saved checkpoint — `unet_ema_best.pt` holds 39,105,544 parameters,
which is the "39.1 M" quoted in `HYPERPARAMETERS.md`, and the class embedding holds
exactly 3 × 64 floats, matching the three-token cross-attention conditioning.

## Scripts

The three preprocessing scripts were edited for publication. The selection, copy and
manifest logic is unchanged and produces identical output; the edits remove
machine-specific paths, remove console output that would have printed participant
identifiers, and make paths overridable by environment variable.

| Script | Note |
|---|---|
| `01a_variant_selection.py` | Cohort selection. Retains the acceptance gates (one row per subject, ≥ 80 % on preprocessing Priority 1 or 2, ≥ 100 subjects per class, all files present). |
| `01b_consolidate.py` | Copies the selected volumes and writes the manifest. It does **not** delete anything from your source tree; redundant directories are listed at the end of a verified run for you to remove yourself. |
| `01c_cohort_report.py` | Aggregate cohort report. Counts and percentages only — no per-subject row is written. |

`figures/style/` holds the shared matplotlib house style used to render the metric
plots at journal quality. `scripts/nbextract.py` prints a notebook's code cells.

## Figures

| Figure | Produced by |
|---|---|
| `tstr_roc.png` | notebook 10 |
| `memorization_histogram.png` | notebook 10 |
| `memorization_control.png` | notebook 11a |
| `fid_infinity.png` | notebook 11a |
| `synthetic_samples.png` | composed from notebook 09 samples |
| `guidance_sweep.png` | composed from notebook 09 samples |

Every figure was opened and checked. All six show model-generated images or aggregate
plots; none contains a real ADNI slice. The last two were laid out separately for
presentation, so their compositing code is not in this repository — the samples they
show come from notebook 09.

## What is not reproducible from this repository alone

Stated plainly, because a reader will otherwise assume otherwise:

- **The data.** ADNI access is yours to obtain; see [`DATA_ACCESS.md`](DATA_ACCESS.md).
- **The split.** Not shipped as a file, but notebook 06 regenerates the identical
  204/47/44 partition deterministically (`seed = 42`).
- **Trained weights.** Withheld — see [`ADNI_COMPLIANCE.md`](ADNI_COMPLIANCE.md).
- **A subject-level ROC.** The headline TSTR/TRTR AUCs are subject-level, but the
  plotted ROC is slice-level. This is flagged at the figure in
  [`RESULTS.md`](RESULTS.md).
- **Cohort composition.** The 295 = 118 + 177 split and the 97.6 % preferred-variant
  figure are asserted in code and reproduced by `01c_cohort_report.py` from your own
  download; the manifest that would evidence them directly is participant-level data
  and is withheld by design.

## Verification

`scripts/check_no_data.py --all` passes on the full tree. It checks that no data,
weight or participant identifier is present, that every notebook is free of outputs,
execution counts, attachments, and Colab identity metadata, and that only allowlisted
file types appear. It is fail-closed: an unrecognised extension has to be explicitly
permitted, not remembered.

One limit worth knowing: the guard cannot tell a synthetic-only figure from one
compositing real and synthetic images. That rule is enforced by review — every figure
here was checked by eye.
