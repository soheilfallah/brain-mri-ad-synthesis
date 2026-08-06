#!/usr/bin/env python3
"""
Task 01b — Data consolidation
=============================
Takes the one-row-per-subject manifest from `01a_variant_selection.py` and:

  1. Copies the 295 selected NIfTI volumes into `<ADNI_ROOT>/raw_mri/{AD,CN}/`
     under a clean, uniform filename;
  2. Writes a reduced manifest describing the copied tree;
  3. Verifies the copy before reporting success.

This moves roughly 100 GB. Budget disk space for both copies — the source tree is
left untouched.

Run environment: WSL2 Ubuntu on Windows (ADNI data on an external drive).
Edit the PATHS block below, or set ADNI_ROOT, for your setup.

Input : <ADNI_ROOT>/work/manifest_v2_unique_subjects.csv  (from 01a)
Output: <ADNI_ROOT>/raw_mri/{AD,CN}/ADNI_<subject_id>_I<image_id>.nii[.gz]
        <ADNI_ROOT>/raw_mri/manifest_v2.csv

This script never deletes anything. Once the copy verifies, it lists the directories
in your source tree that have become redundant so you can remove them yourself.

Copy failures are counted on stdout and detailed in a local `copy_errors.csv`; that
file contains subject identifiers, so keep it outside any repository.
"""

import os
import shutil

import pandas as pd

# ---- Paths ------------------------------------------------------------------
# Edit these for your local setup, or set ADNI_ROOT in the environment.
ADNI_ROOT = os.environ.get("ADNI_ROOT", "/mnt/e/ADNI")

MANIFEST_IN  = os.path.join(ADNI_ROOT, "work", "manifest_v2_unique_subjects.csv")
OUTPUT_DIR   = os.path.join(ADNI_ROOT, "raw_mri")
OUTPUT_AD    = os.path.join(OUTPUT_DIR, "AD")
OUTPUT_CN    = os.path.join(OUTPUT_DIR, "CN")
MANIFEST_OUT = os.path.join(OUTPUT_DIR, "manifest_v2.csv")
ERROR_LOG    = os.path.join(OUTPUT_DIR, "copy_errors.csv")

# Directories the original offered to delete after a successful copy. Listed for
# reference only — this script never deletes anything.
RECLAIMABLE_AFTER_VERIFICATION = [
    os.path.join(ADNI_ROOT, "ADCN"),
    os.path.join(ADNI_ROOT, "filtered_visits"),
    os.path.join(ADNI_ROOT, "HD_BET"),
    os.path.join(ADNI_ROOT, "work"),
]


# ---- Load manifest ----------------------------------------------------------
if not os.path.exists(MANIFEST_IN):
    raise SystemExit(
        f"Not found: {MANIFEST_IN}\n"
        "Run 01a_variant_selection.py first, and check ADNI_ROOT."
    )

df = pd.read_csv(MANIFEST_IN)
print(f"Manifest: {len(df)} subjects "
      f"({(df['label'] == 'CN').sum()} CN, {(df['label'] == 'AD').sum()} AD)")

os.makedirs(OUTPUT_AD, exist_ok=True)
os.makedirs(OUTPUT_CN, exist_ok=True)
print(f"Output: {OUTPUT_DIR}/{{AD,CN}}")


# ---- Copy with clean naming -------------------------------------------------
print(f"Copying {len(df)} NIfTI files (this moves roughly 100 GB)...")

new_paths = []
errors = []          # (subject_id, message) — written to ERROR_LOG, never printed

for _, row in df.iterrows():
    src     = row["nifti_path"]
    label   = row["label"]          # AD or CN
    subject = row["subject_id"]
    img_id  = row["image_id"]

    # Clean filename: ADNI_<subject_id>_I<image_id>.nii[.gz]
    ext = ".nii.gz" if os.path.basename(src).endswith(".nii.gz") else ".nii"
    dst = os.path.join(OUTPUT_AD if label == "AD" else OUTPUT_CN,
                       f"ADNI_{subject}_I{img_id}{ext}")

    try:
        shutil.copy2(src, dst)
        new_paths.append(dst)
    except OSError as exc:
        # Aggregate only: the subject ID goes to the local error log, not stdout.
        new_paths.append("")
        errors.append((subject, str(exc)))

    count = len(new_paths)
    if count % 50 == 0 or count == len(df):
        print(f"  copied {count}/{len(df)}")

print(f"Copied: {len(df) - len(errors)}  |  failed: {len(errors)}")
if errors:
    pd.DataFrame(errors, columns=["subject_id", "error"]).to_csv(ERROR_LOG, index=False)
    print(f"  failure detail written to {ERROR_LOG} (contains subject IDs — keep it "
          "outside any repository)")


# ---- Write the reduced manifest ---------------------------------------------
df["new_path"] = new_paths
manifest = df[["subject_id", "image_id", "label", "visit",
               "preprocessing", "new_path"]].copy()
manifest.to_csv(MANIFEST_OUT, index=False)
print(f"Manifest written: {MANIFEST_OUT}")


# ---- Verify -----------------------------------------------------------------
ad_files = os.listdir(OUTPUT_AD)
cn_files = os.listdir(OUTPUT_CN)
expected_ad = int((df["label"] == "AD").sum())
expected_cn = int((df["label"] == "CN").sum())

verified = (len(ad_files) == expected_ad
            and len(cn_files) == expected_cn
            and not errors)

print(f"AD: {len(ad_files)}/{expected_ad}  |  CN: {len(cn_files)}/{expected_cn}")

if verified:
    print(f"Verification passed: all {len(ad_files) + len(cn_files)} files copied.")
    print("\nThe source directories below are now redundant. This script does not "
          "delete them — check the copy yourself, then remove them manually if you "
          "want the space back:")
    for folder in RECLAIMABLE_AFTER_VERIFICATION:
        if os.path.exists(folder):
            print(f"  {folder}")
else:
    print("Verification FAILED — counts do not match, or copies errored.")
    print("  Do not delete anything from the source tree. Fix the errors and re-run;")
    print("  shutil.copy2 will overwrite the partial copies.")
    raise SystemExit(1)
