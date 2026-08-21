#!/usr/bin/env python3
"""Fail-closed guard against committing ADNI data or notebook outputs.

Runs in two modes:

    python scripts/check_no_data.py            # check staged files (pre-commit)
    python scripts/check_no_data.py --all      # check the whole working tree (CI)

Exits non-zero with an explanation if anything is caught. The extension policy is an
allowlist, not a blocklist: a file type has to be explicitly permitted, so a new data
format cannot slip through because nobody remembered to ban it.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

# Extensions permitted in this repository. Anything else is refused.
ALLOWED_SUFFIXES = {
    ".py", ".ipynb", ".md", ".txt", ".yml", ".yaml", ".cff", ".json",
    ".toml", ".cfg", ".gitignore", ".png", ".svg", "",
    # matplotlib stylesheet: plain key/value text, carries no data.
    ".mplstyle",
}

# Never permitted, regardless of anything else. Belt and braces alongside the
# allowlist so the error message can say why.
DATA_SUFFIXES = {
    ".nii", ".gz", ".dcm", ".dicom", ".npy", ".npz", ".mgz", ".mgh", ".img",
    ".hdr", ".nrrd", ".mha", ".mhd", ".csv", ".tsv", ".xlsx", ".parquet",
    ".pt", ".pth", ".ckpt", ".safetensors", ".h5", ".hdf5", ".pkl",
}

# JSON is allowed for repo metadata only; participant data must not hide in it.
ALLOWED_JSON = {".zenodo.json", "codemeta.json"}

# Directories we never walk.
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__",
             ".ipynb_checkpoints", "_to_delete"}

# Skipping a directory is a blind spot in --all mode. Report it rather than let a
# clean "OK" read as "everything on disk was inspected".
REPORT_IF_PRESENT = {"_to_delete"}


def _fail(problems: list[str]) -> int:
    print("\nADNI data guard: refusing to proceed.\n", file=sys.stderr)
    for p in problems:
        print(f"  - {p}", file=sys.stderr)
    print(
        "\nThis repository must not contain ADNI imaging data, participant-level\n"
        "derived data, model weights, or executed notebook outputs.\n"
        "See docs/ADNI_COMPLIANCE.md.\n",
        file=sys.stderr,
    )
    return 1


def staged_files() -> list[Path]:
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        capture_output=True, text=True, check=True,
    ).stdout.split("\n")
    return [Path(f) for f in out if f.strip()]


def all_files(root: Path) -> list[Path]:
    found = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        found.append(p.relative_to(root))
    return found


# Notebook metadata blocks that can carry rendered image payloads or Drive
# provenance even when every cell output is empty.
FORBIDDEN_NB_METADATA = {
    "widgets": "ipywidgets state can embed rendered output, including images",
    "colab": "Colab metadata carries notebook provenance and Drive file IDs",
    "signature": "nbformat 3 signature block",
}

# Per-cell metadata keys carrying execution state or author identity. Colab writes
# executionInfo.user.{displayName,userId} into every executed cell; clearing outputs
# does not remove it, and nbstripout does not either without --extra-keys.
FORBIDDEN_CELL_METADATA = {"executionInfo", "outputId", "widgets", "signature"}
IDENTITY_MARKERS = ("displayName", "userId")

# ADNI participant identifiers. PTID is NNN_S_NNNN; Image Data IDs are I followed by
# five to seven digits.
#
# Both patterns use digit lookarounds rather than \b, and the reason matters. \b treats
# underscore as a word character, so r"\b\d{3}_S_\d{4}\b" matched a bare NNN_S_NNNN but
# not NNN_S_NNNN_slice00, and the second is exactly the form the identifier takes inside
# a slice filename. That was the shape most likely to be committed by accident.
#
# The examples above are deliberately written as placeholders. This file is scanned by
# the guard it defines, so a realistic example here would fail the check, which is the
# correct behaviour.
#
# The digit count matters too. ADNI-1 Image Data IDs are five digits and ADNI-1 is the
# bulk of this cohort, so a six-or-seven-digit pattern misses most of them.
#
# Lookarounds preserve the documented property that placeholders stay safe: NNN_S_NNNN
# has no digits where digits are required, and I<image_id> has none at all.
SUBJECT_ID_RE = re.compile(r"(?<!\d)\d{3}_S_\d{4}(?!\d)")
IMAGE_ID_RE = re.compile(r"(?<![A-Za-z0-9])I\d{5,7}(?![0-9])")

# A file full of identifiers should not produce a wall of output, but reporting only the
# first hit hides how bad the problem is.
MAX_ID_HITS_REPORTED = 5
SCAN_TEXT_SUFFIXES = {".py", ".ipynb", ".md", ".txt", ".yml", ".yaml", ".cff",
                      ".json", ".toml", ".cfg"}


def check_notebook_outputs(path: Path, problems: list[str]) -> None:
    """A notebook must carry no rendered payload of any kind.

    Cell outputs and execution counts are the obvious ones. Three more are not,
    and each has been observed to survive a naive "clear all outputs":
      * markdown cell `attachments` (base64 images pasted into a cell),
      * notebook-level `metadata.widgets` (ipywidgets state, which serialises
        rendered output),
      * notebook-level `metadata.colab` (provenance, Drive file IDs).
    """
    try:
        nb = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"{path}: could not parse as a notebook ({exc})")
        return

    for key, why in FORBIDDEN_NB_METADATA.items():
        if nb.get("metadata", {}).get(key):
            problems.append(f"{path}: notebook metadata carries '{key}': {why}.")

    for i, cell in enumerate(nb.get("cells", [])):
        if cell.get("outputs"):
            problems.append(
                f"{path}: cell {i} has outputs. "
                "Notebook outputs rendered real ADNI slices; strip them "
                "(nbstripout, or Kernel > Restart & Clear Output)."
            )
        if cell.get("execution_count") is not None:
            problems.append(f"{path}: cell {i} has a non-null execution_count.")
        if cell.get("attachments"):
            problems.append(
                f"{path}: cell {i} has attachments. A markdown cell can embed a "
                "base64 image that survives clearing outputs."
            )
        meta = cell.get("metadata") or {}
        for key in FORBIDDEN_CELL_METADATA & set(meta):
            problems.append(
                f"{path}: cell {i} metadata carries '{key}'. Clear cell metadata: "
                "Colab executionInfo embeds the author's Google account identity."
            )
        blob = json.dumps(meta)
        for marker in IDENTITY_MARKERS:
            if marker in blob:
                problems.append(
                    f"{path}: cell {i} metadata contains '{marker}'. Author "
                    "identity must not be published."
                )


def check_identifiers(path: Path, rel: Path, problems: list[str]) -> None:
    """No ADNI participant identifier may appear in any text file.

    Placeholders are safe by construction: 'NNN_S_NNNN' and 'I<image_id>' do not
    match, so documentation can still show the shape of an identifier.
    """
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        problems.append(f"{rel}: could not be read ({exc})")
        return

    for label, rx in (("subject ID (NNN_S_NNNN)", SUBJECT_ID_RE),
                      ("Image Data ID (I#####)", IMAGE_ID_RE)):
        lines = sorted({text.count("\n", 0, m.start()) + 1 for m in rx.finditer(text)})
        for line in lines[:MAX_ID_HITS_REPORTED]:
            problems.append(
                f"{rel}:{line}: contains an ADNI {label}. Participant identifiers "
                "are participant-level derived data (DUA clause 5); replace with a "
                "placeholder such as NNN_S_NNNN."
            )
        if len(lines) > MAX_ID_HITS_REPORTED:
            problems.append(
                f"{rel}: and {len(lines) - MAX_ID_HITS_REPORTED} further line(s) carry "
                f"an ADNI {label}."
            )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true",
                    help="scan the whole working tree instead of staged files")
    ap.add_argument("files", nargs="*", type=Path,
                    help="explicit files (pre-commit passes these)")
    args = ap.parse_args()

    root = Path(__file__).resolve().parent.parent

    if args.all:
        files = all_files(root)
    elif args.files:
        files = args.files
    else:
        files = staged_files()

    problems: list[str] = []

    for f in files:
        abs_f = f if f.is_absolute() else root / f
        suffix = f.suffix.lower()
        name = f.name.lower()

        # .nii.gz and friends: check the compound suffix too.
        compound = "".join(f.suffixes[-2:]).lower()

        if suffix in DATA_SUFFIXES or compound in {".nii.gz", ".img.gz", ".mgh.gz"}:
            problems.append(f"{f}: data/weights file type ({suffix or compound}) is never permitted")
            continue

        if suffix == ".json" and name not in ALLOWED_JSON:
            problems.append(
                f"{f}: JSON is restricted to repo metadata "
                f"({', '.join(sorted(ALLOWED_JSON))}); metric and manifest JSON "
                "may carry participant-level data"
            )
            continue

        if suffix not in ALLOWED_SUFFIXES:
            problems.append(
                f"{f}: extension '{suffix}' is not on the allowlist. "
                "If it is safe, add it to ALLOWED_SUFFIXES in this script "
                "with a note explaining why."
            )
            continue

        if suffix in SCAN_TEXT_SUFFIXES and abs_f.exists():
            check_identifiers(abs_f, f, problems)

        if suffix == ".ipynb":
            # Fail closed: an unresolvable notebook path must not pass silently.
            # git --diff-filter=ACMR never yields a deleted path, so a miss here
            # means the caller passed a path relative to the wrong root.
            if abs_f.exists():
                check_notebook_outputs(abs_f, problems)
            elif f.exists():
                check_notebook_outputs(f, problems)
            else:
                problems.append(
                    f"{f}: notebook could not be found (looked in {abs_f}), "
                    "refusing to pass it unchecked."
                )

    if problems:
        return _fail(problems)

    print(f"ADNI data guard: OK ({len(files)} file(s) checked).")
    if args.all:
        for name in sorted(REPORT_IF_PRESENT):
            d = root / name
            if d.is_dir():
                n = sum(1 for p in d.rglob("*") if p.is_file())
                print(
                    f"  note: skipped '{name}/' ({n} file(s)): not scanned, and not "
                    "committable while it stays in .gitignore. Delete it before "
                    "publishing so the tree and the scan agree."
                )
    return 0


if __name__ == "__main__":
    sys.exit(main())
