# ADNI Compliance

This document records how this repository stays inside the ADNI Data Use Agreement
(DUA). It is written so that a reviewer, a supervisor, or the ADNI Data and
Publications Committee can check the claim quickly rather than take it on trust.

The controlling documents are the
[ADNI Data Use Agreement](https://adni.loni.usc.edu/wp-content/themes/adni_2023/documents/ADNI_Data_Use_Agreement.pdf)
and the
[ADNI Manuscript Citations guidance](https://adni.loni.usc.edu/wp-content/uploads/how_to_apply/ADNI_Manuscript_Citations.pdf).
Where they conflict with anything here, they win.

## What this repository contains

| Included | Not included |
|---|---|
| Preprocessing, training, and evaluation code | Any ADNI image, in any format or resolution |
| Notebooks with **outputs stripped** | Notebook cell outputs (they rendered real slices) |
| Model-generated (synthetic) sample images | Real, augmented, or reconstructed ADNI slices |
| Aggregate metric plots and summary statistics | Participant-level tables, manifests, or split files |
| Cohort composition as counts (295 = 118 AD + 177 CN) | Subject IDs, RIDs, Image IDs, or diagnosis labels per subject |
| Documentation and hyperparameters | Trained model weights |

## Clause-by-clause

**Clause 1: no re-identification.**
No code in this repository attempts to link subjects to external identifiers. The
pipeline consumes de-identified NIfTI files and emits aggregate metrics.

**Clause 3: no further disclosure of data.**
Nothing in this repository discloses ADNI data. `.gitignore` blocks `*.nii`, `*.nii.gz`,
`*.dcm`, `*.npy`, and `*.csv`; `scripts/check_no_data.py` runs as a pre-commit hook and
as a CI job and fails the build if any of them, or any executed notebook output, is
staged. The guard is deliberately fail-closed: a new data extension has to be added to
an allowlist, not remembered.

The same guard scans text files, notebooks and scripts for ADNI participant
identifiers. It matches subject IDs of the form NNN_S_NNNN even when a suffix follows
the final digit, which is the form the identifier takes inside a slice filename, and
Image Data IDs of five to seven digits, because ADNI-1 identifiers are five digits and
ADNI-1 subjects are the bulk of this cohort.

**Clause 4: manuscript review.**
Manuscripts using ADNI data must be submitted to the ADNI Data and Publications
Committee before journal submission. This applies to any paper that cites this
repository. It is a step in the publication workflow, not something this repository
can satisfy on its own.

**Clause 5: derived datasets.**
Derived datasets containing participant-level data must be submitted to the ADNI study
PI, who decides whether they may be distributed. This is why the following are absent
even though they would be convenient for reproducibility:

- the train/val/test split manifest (subject ID to diagnosis to split)
- per-subject QC metrics and registration logs
- the slice manifest

The split is instead **regenerable**: notebook 06 produces the identical
204/47/44 partition from `MultilabelStratifiedShuffleSplit` stratified on diagnosis
and site with `seed = 42`. Reproducibility is preserved without redistributing
participant-level data.

**Trained weights** are also withheld. Weights trained on ADNI are a derived artefact
of participant data, and the conservative reading of clause 5 is that releasing them
publicly is a question for the study PI rather than a unilateral decision. If weights
are wanted later, ask first.

**Clause 8: annual reporting.**
Data use must be reported annually. Making this repository public does not change that
obligation.

**Appendix A: AI tools.**
The DUA flags third-party AI tools as a data-sharing risk. Generative AI assisted with
code and documentation in this project. No ADNI imaging data, participant-level table,
or subject identifier was uploaded to or processed by any third-party AI service. This
is stated explicitly in the README so the distinction is on the record rather than
inferred.

## Synthetic images

`figures/` contains model-generated slices. The position taken here is that synthetic
output is not participant data and is therefore distributable, supported by the
memorisation analysis: it compares each generated image's distance to its nearest
training image with its distance to its nearest held-out real image, and no generated
image falls below the severe-similarity threshold (nearest-neighbour ratio < 0.5) that
would mark it as a near-copy of a training image. The analysis and its control
condition are reported in the paper; the code that produces them is in notebooks 10
and 11a.

Figures that composite real and synthetic images side by side (nearest-neighbour
panels, real-vs-generated comparisons, augmentation examples) are excluded, since they
contain real ADNI slices regardless of what else is in the frame.

## Required acknowledgement

Any publication, presentation, or repository derived from this work must carry the
ADNI acknowledgement. The current required wording is reproduced verbatim in the
README. Check the ADNI Manuscript Citations PDF for the live version before
submitting; the wording is revised periodically.

Papers must additionally carry the by-line marker
"for the Alzheimer's Disease Neuroimaging Initiative*" with the standard footnote.

## If something does leak

The DUA requires unauthorised disclosure to be reported within 15 days of becoming
aware of it. If ADNI data reaches this repository's history, rewriting the branch is
not sufficient on its own: GitHub retains unreferenced objects and forks, so the
repository should be made private and the incident reported.

## Pre-publication checklist

- [ ] `python scripts/check_no_data.py --all` passes on the full tree
- [ ] `git log --stat` shows no data file ever committed, including in early history
- [ ] All notebook outputs are empty
- [ ] `figures/` contains no real ADNI slice
- [ ] ADNI acknowledgement present and matching the current official wording
- [ ] Manuscript submitted to the ADNI DPC (if a paper cites this repository)
- [ ] Repository visibility change is deliberate and timed with the publication plan
