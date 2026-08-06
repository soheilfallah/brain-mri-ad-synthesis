#!/usr/bin/env python3
"""
Task 01c — Cohort report for the consolidated dataset
=====================================================
Summarises the consolidated `raw_mri/` tree produced by `01b_consolidate.py`:
subject counts per class, size on disk, file formats, and the distribution of
preprocessing variants and visit codes.

This is the step that produces the aggregate cohort table quoted in
`docs/HYPERPARAMETERS.md` (295 subjects, 118 AD / 177 CN, 97.6 % on the preferred
preprocessing variant). Every number it emits is a count or a percentage over the
whole cohort — no per-subject row is written.

Run environment: WSL2 Ubuntu on Windows (ADNI data on an external drive).
Edit the PATHS block below, or set ADNI_RAW_MRI_DIR, for your setup.

Input : raw_mri/{AD,CN}/*.nii[.gz] and raw_mri/manifest_v2.csv
        (both produced by 01b_consolidate.py)
Output: REPORT_raw_mri_dataset.md

Note: the "Manifest columns" table in the generated report shows the *shape* of each
field, never a real value — an ADNI subject ID or Image ID is participant-level data.
`scripts/check_no_data.py` fails the build if a real identifier appears anywhere.
"""

import os
from datetime import datetime

import pandas as pd

# ---- Paths ------------------------------------------------------------------
# Edit these for your local setup, or set ADNI_RAW_MRI_DIR in the environment.
RAW_MRI_DIR = os.environ.get("ADNI_RAW_MRI_DIR", "/mnt/e/ADNI/raw_mri")

AD_DIR     = os.path.join(RAW_MRI_DIR, "AD")
CN_DIR     = os.path.join(RAW_MRI_DIR, "CN")
MANIFEST   = os.path.join(RAW_MRI_DIR, "manifest_v2.csv")
REPORT_OUT = os.path.join(RAW_MRI_DIR, "REPORT_raw_mri_dataset.md")


def folder_size_gb(path):
    """Total size of the files directly inside `path`, in GB."""
    total = 0
    for f in os.listdir(path):
        fp = os.path.join(path, f)
        if os.path.isfile(fp):
            total += os.path.getsize(fp)
    return total / (1024 ** 3)


def nifti_extension(filename):
    """Return '.nii.gz' or '.nii' for NIfTI files, else the plain suffix."""
    if filename.endswith(".nii.gz"):
        return ".nii.gz"
    if filename.endswith(".nii"):
        return ".nii"
    return os.path.splitext(filename)[1]


print(f"Scanning {RAW_MRI_DIR} ...")

for required in (AD_DIR, CN_DIR, MANIFEST):
    if not os.path.exists(required):
        raise SystemExit(
            f"Not found: {required}\n"
            "Run 01a_variant_selection.py then 01b_consolidate.py first, and check "
            "RAW_MRI_DIR / ADNI_RAW_MRI_DIR."
        )

ad_files = sorted(os.listdir(AD_DIR))
cn_files = sorted(os.listdir(CN_DIR))
ad_size  = folder_size_gb(AD_DIR)
cn_size  = folder_size_gb(CN_DIR)

df = pd.read_csv(MANIFEST)
preproc_counts = df["preprocessing"].value_counts()
visit_counts   = df["visit"].value_counts()

extensions = {}
for f in ad_files + cn_files:
    ext = nifti_extension(f)
    extensions[ext] = extensions.get(ext, 0) + 1

# Cross-check the tree against the manifest before reporting either.
if len(df) != len(ad_files) + len(cn_files):
    print(
        f"WARNING: manifest lists {len(df)} subjects but the tree holds "
        f"{len(ad_files) + len(cn_files)} files "
        f"(AD {len(ad_files)}, CN {len(cn_files)}). The report below describes the "
        "tree; the two should agree after a clean 01b run."
    )

# ---- Write report -----------------------------------------------------------
report = f"""# Cohort report — consolidated raw MRI

- **Date**: {datetime.now().strftime('%Y-%m-%d %H:%M')}
- **Location**: `<RAW_MRI_DIR>`

## Folder structure

```
<RAW_MRI_DIR>/
|-- AD/               ({len(ad_files)} NIfTI files, {ad_size:.2f} GB)
|-- CN/               ({len(cn_files)} NIfTI files, {cn_size:.2f} GB)
`-- manifest_v2.csv
```

## Dataset summary

| Metric | Value |
|--------|-------|
| Total subjects | {len(df)} |
| AD subjects | {len(ad_files)} |
| CN subjects | {len(cn_files)} |
| CN:AD ratio | {len(cn_files) / max(len(ad_files), 1):.2f}:1 |
| Total size on disk | {ad_size + cn_size:.2f} GB |

## File format

| Extension | Count |
|-----------|-------|
"""

for ext, count in extensions.items():
    report += f"| {ext} | {count} |\n"

report += """
## Preprocessing variants selected

| Preprocessing | Count | % |
|---------------|-------|---|
"""

for desc, count in preproc_counts.items():
    report += f"| {desc} | {count} | {count / len(df) * 100:.1f}% |\n"

report += """
## Visit distribution

| Visit | Count | % |
|-------|-------|---|
"""

for visit, count in visit_counts.items():
    report += f"| {visit} | {count} | {count / len(df) * 100:.1f}% |\n"

report += """
## Selection criteria applied

Each subject has exactly **one** MRI scan, selected by:

1. **Best preprocessing** (priority order):
   - GradWarp + B1 Correction + N3 (best)
   - GradWarp + N3
   - GradWarp + B1 Correction
   - GradWarp only
2. **Earliest visit**: baseline > screening > m06 > m12 > ...
3. **Original scan preferred**: MPR over MPR-R

## Manifest columns

Examples show the *shape* of each field, not real values — an ADNI subject ID or
Image ID is participant-level data and is not reproduced here or anywhere else in
this repository.

| Column | Description | Example |
|--------|-------------|---------|
| subject_id | ADNI subject ID | `NNN_S_NNNN` |
| image_id | ADNI Image Data ID | `NNNNN` |
| label | Diagnosis (AD or CN) | `CN` |
| visit | Visit code | `bl` |
| preprocessing | Applied corrections | `MPR; GradWarp; B1 Correction; N3` |
| new_path | Path to the NIfTI file | `<RAW_MRI_DIR>/CN/ADNI_<subject_id>_I<image_id>.nii` |

## What comes next

This consolidated dataset feeds notebook 02 (HD-BET brain extraction), where each
volume is skull-stripped with GPU acceleration.
"""

with open(REPORT_OUT, "w") as f:
    f.write(report)

print(f"Report written: {REPORT_OUT}")
print(f"  {len(df)} subjects | AD {len(ad_files)} | CN {len(cn_files)} | "
      f"{ad_size + cn_size:.2f} GB on disk")
