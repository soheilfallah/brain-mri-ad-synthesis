#!/usr/bin/env python3
"""
Task 01 — Preprocessing Variant Selection
=========================================
Selects one best preprocessing variant per subject from the ADNI master CSV.

Selection priority:
  1. GradWarp + B1 Correction + N3  (best; ~97.6% of the cohort)
  2. GradWarp + N3
  3. GradWarp + B1 Correction
  4. GradWarp only
  5. Fallback (no known correction)

For ties: prefer baseline/screening visits over follow-ups; prefer MPR over MPR-R.

Run environment: WSL2 Ubuntu on Windows (ADNI data on /mnt/e/).
Edit the PATHS block below for your setup.

Input : final_dataset_map.csv  (ADNI metadata export)
Output: manifest_v2_unique_subjects.csv  (one row per subject)
        REPORT_01_variant_selection.md

Acceptance gates (project checkpoint CP1). The script does not exit non-zero on
failure — it records pass/fail in the report so the run is auditable:
  * one row per subject (subject_id unique)
  * >= 80 % of subjects on preprocessing Priority 1 or 2   (achieved: 100 %;
    Priority 1 alone accounts for 97.6 %, which is the figure quoted in the methods)
  * >= 100 subjects in each of CN and AD                   (achieved: 177 / 118)
  * every selected NIfTI present on disk

Note: this script deliberately reports missing files in aggregate only. An ADNI NIfTI
path embeds the subject identifier, so printing example paths would disclose
participant-level data.
"""

import os
from datetime import datetime
import pandas as pd

# ---- Paths ------------------------------------------------------------------
# Edit these for your local setup.
CSV_INPUT    = "/mnt/e/ADNI/filtered_visits/final_dataset_map.csv"
WORK_DIR     = "/mnt/e/ADNI/work"
MANIFEST_OUT = os.path.join(WORK_DIR, "manifest_v2_unique_subjects.csv")
REPORT_OUT   = os.path.join(WORK_DIR, "REPORT_01_variant_selection.md")


def win_to_wsl(path_str):
    """Convert a Windows path from the CSV to its WSL2 equivalent under /mnt/e/.
    The CSV references D:\\... but the data lives on E:\\, so all drive letters
    collapse to /mnt/e/."""
    path_str = str(path_str).strip()
    if len(path_str) >= 2 and path_str[1] == ":":
        rest = path_str[2:].replace("\\", "/")
        return f"/mnt/e{rest}"
    return path_str


def get_preprocessing_priority(desc):
    """Lower number = better preprocessing pipeline (see module docstring)."""
    desc = str(desc).strip()
    has_n3       = "N3" in desc
    has_b1       = "B1 Correction" in desc
    has_gradwarp = "GradWarp" in desc
    if has_gradwarp and has_b1 and has_n3: return 1
    if has_gradwarp and has_n3:            return 2
    if has_gradwarp and has_b1:            return 3
    if has_gradwarp:                       return 4
    return 5


def get_visit_priority(visit):
    """Baseline (bl) < screening (sc) < mXX follow-ups by month number."""
    v = str(visit).strip().lower()
    if v == "bl": return 0
    if v == "sc": return 1
    if v.startswith("m"):
        try:
            return 2 + int(v[1:])
        except ValueError:
            return 999
    return 999


def get_mpr_preference(desc):
    """Prefer original MPR acquisitions over MPR-R repeats."""
    desc = str(desc).strip()
    if desc.startswith("MPR-R"): return 1
    if desc.startswith("MPR"):   return 0
    return 2


os.makedirs(WORK_DIR, exist_ok=True)

# Load source metadata.
df = pd.read_csv(CSV_INPUT)
print(f"Loaded {len(df)} rows, {df['Subject'].nunique()} unique subjects")

# Rank each row on three independent keys, then pick the best row per subject.
df["preproc_priority"] = df["Description"].apply(get_preprocessing_priority)
df["visit_priority"]   = df["Visit"].apply(get_visit_priority)
df["mpr_preference"]   = df["Description"].apply(get_mpr_preference)

df_sorted = df.sort_values(
    by=["Subject", "preproc_priority", "visit_priority", "mpr_preference"],
    ascending=[True, True, True, True],
)
df_selected = df_sorted.drop_duplicates(subset="Subject", keep="first").copy()

print(f"Selected {len(df_selected)} unique subjects")
class_counts = df_selected["Group"].value_counts()
print(class_counts.to_string())

# Translate paths and verify every selected file exists on disk.
df_selected["nifti_path"] = df_selected["NewPath"].apply(win_to_wsl)
df_selected["file_exists"] = df_selected["nifti_path"].apply(os.path.isfile)
n_exist   = int(df_selected["file_exists"].sum())
n_missing = len(df_selected) - n_exist
print(f"Files present: {n_exist}/{len(df_selected)}  (missing: {n_missing})")

if n_missing:
    # Aggregate only. The original printed the first five missing paths, which
    # would disclose subject identifiers — see the module docstring.
    missing_by_label = (
        df_selected.loc[~df_selected["file_exists"], "Group"]
        .value_counts()
        .to_dict()
    )
    print(
        f"WARNING: {n_missing} selected file(s) not found on disk "
        f"(by group: {missing_by_label}). The manifest will contain rows whose "
        "nifti_path does not resolve, and every downstream notebook will skip them."
    )
    print(
        "  Check win_to_wsl() against the drive letter in the source CSV, and that "
        f"the download root exists (expected under {os.path.dirname(CSV_INPUT)})."
    )


# ---- Write manifest ---------------------------------------------------------
manifest = df_selected[[
    "Subject", "ImageID", "Group", "Visit",
    "Description", "nifti_path", "preproc_priority", "file_exists"
]].copy()
manifest.columns = [
    "subject_id", "image_id", "label", "visit",
    "preprocessing", "nifti_path", "preproc_priority", "file_exists"
]
manifest.to_csv(MANIFEST_OUT, index=False)
print(f"Manifest written: {MANIFEST_OUT}")

# ---- Write report -----------------------------------------------------------
priority_labels = {
    1: "GradWarp + B1 + N3 (best)",
    2: "GradWarp + N3",
    3: "GradWarp + B1",
    4: "GradWarp only",
    5: "Fallback / other",
}
priority_counts = manifest["preproc_priority"].value_counts().sort_index()
pct_p1_p2 = sum(priority_counts.get(p, 0) for p in (1, 2)) / len(manifest) * 100
cn_count  = int(class_counts.get("CN", 0))
ad_count  = int(class_counts.get("AD", 0))
visit_top10 = manifest["visit"].value_counts().head(10)

report = f"""# REPORT 01 — Preprocessing Variant Selection

- **Date**: {datetime.now().strftime('%Y-%m-%d %H:%M')}
- **Input**: `{CSV_INPUT}`
- **Output**: `{MANIFEST_OUT}`

## Summary

| Metric | Value |
|--------|-------|
| Total rows in source CSV | {len(df)} |
| Unique subjects selected | {len(manifest)} |
| CN subjects | {cn_count} |
| AD subjects | {ad_count} |
| CN:AD ratio | {cn_count/max(ad_count,1):.2f}:1 |
| Files verified on disk | {n_exist}/{len(manifest)} |
| Missing files | {n_missing} |

## Preprocessing priority distribution

| Priority | Description | Count | % |
|----------|-------------|-------|---|
"""
for p in sorted(priority_counts.index):
    label = priority_labels.get(p, f"Priority {p}")
    count = int(priority_counts[p])
    pct   = count / len(manifest) * 100
    report += f"| {p} | {label} | {count} | {pct:.1f}% |\n"

gate_priority = "PASS (target >= 80%)" if pct_p1_p2 >= 80 else "BELOW 80% TARGET"
report += f"\n**Priority 1+2 combined**: {pct_p1_p2:.1f}% — {gate_priority}\n\n"
report += "## Visit distribution (top 10)\n\n| Visit | Count |\n|-------|-------|\n"
for visit, count in visit_top10.items():
    report += f"| {visit} | {count} |\n"

# ---- Acceptance gates (checkpoint CP1) --------------------------------------
def _box(passed):
    return "x" if passed else " "

report += f"""
## Acceptance gates (CP1)

- [{_box(manifest['subject_id'].is_unique)}] One row per subject (no duplicates)
- [{_box(pct_p1_p2 >= 80)}] At least 80% of subjects on Priority 1 or 2 ({pct_p1_p2:.1f}%)
- [{_box(cn_count >= 100)}] CN has 100+ subjects ({cn_count})
- [{_box(ad_count >= 100)}] AD has 100+ subjects ({ad_count})
- [{_box(n_missing == 0)}] All selected NIfTI files present on disk ({n_exist}/{len(manifest)})
"""

with open(REPORT_OUT, "w") as f:
    f.write(report)
print(f"Report written: {REPORT_OUT}")

gates_passed = (
    bool(manifest["subject_id"].is_unique)
    and pct_p1_p2 >= 80
    and cn_count >= 100
    and ad_count >= 100
    and n_missing == 0
)
print(f"CP1 acceptance gates: {'all passed' if gates_passed else 'NOT all passed — see report'}")
