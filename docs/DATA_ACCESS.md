# Data Access

## ADNI data is not included in this repository

All experiments use data from the Alzheimer's Disease Neuroimaging Initiative (ADNI).
Under the ADNI Data Use Agreement this data cannot be redistributed: not the raw
scans, not the skull-stripped volumes, not the registered volumes, not the extracted
2-D slices, not the manifests, not in any form.

This repository contains only the code that processes ADNI data. Running the notebooks
end to end requires independent ADNI access. See
[`ADNI_COMPLIANCE.md`](ADNI_COMPLIANCE.md) for the full account of what is withheld.

## How to request access

1. Register at <https://adni.loni.usc.edu/data-samples/access-data/>
2. Submit a data use application describing your intended research
3. Once approved, download scans via the IDA (Image & Data Archive) interface
4. Agree to and comply with the ADNI Data Use Agreement

Access is granted for non-commercial research purposes only. Approval takes time, so
allow for it in the project schedule.

## Cohort used in this study

| Attribute | Value |
|---|---|
| Total subjects | 295 |
| Alzheimer's Disease (AD) | 118 |
| Cognitively Normal (CN) | 177 |
| Modality | T1-weighted structural MRI |
| Preferred preprocessing variant | MPR; GradWarp; B1 Correction; N3 |
| Visits | Baseline or earliest available |

Subject IDs are not listed here: a subject-ID-to-diagnosis table is participant-level
ADNI derived data. The scan selection logic that reproduces this cohort from an ADNI
download is in `notebooks/01_preprocessing/01a_variant_selection.py`.

## Reproducing the split

The 204 / 47 / 44 train/val/test split is not shipped as a file. Notebook 06
regenerates it deterministically: `MultilabelStratifiedShuffleSplit` stratified on
diagnosis and acquisition site, `seed = 42`. Given the same cohort, the partition is
identical.

## Expected directory layout

The preprocessing notebooks assume:

```
<DATA_ROOT>/
├── raw_mri/
│   ├── AD/                       # Downloaded ADNI NIfTI files, AD subjects
│   ├── CN/                       # Downloaded ADNI NIfTI files, CN subjects
│   └── manifest_v2.csv           # Produced by notebook 01
├── v2_brains/                    # HD-BET output (notebook 02)
├── v2_mni/                       # MNI152-registered volumes (notebook 03)
└── slices_coronal_20_256/        # 2D slice exports (notebook 05)
```

Paths are set as constants at the top of each notebook. The original pipeline ran
preprocessing on Windows 11 + WSL2 Ubuntu with data on an external drive, and
training/evaluation on Google Colab Pro with data on Google Drive. Edit the
`DATA_ROOT` / `DRIVE_PATH` constants to match your setup.

`<DATA_ROOT>` must live **outside** this repository. `.gitignore` and
`scripts/check_no_data.py` will block data files from being committed, but the
simplest protection is not putting them in the working tree.

## Ethical approval

This project used fully anonymised, publicly released ADNI data under the standard
ADNI Data Use Agreement. No new data was collected. Ethical approval was granted at
Northumbria University.

## External tools

Two dependencies are not pip-installable from `requirements.txt`:

- HD-BET, skull stripping (notebook 02). <https://github.com/MIC-DKFZ/HD-BET>,
  installed with `pip install hd-bet`.
- ANTs or FSL, MNI152 registration (notebook 03). Native binaries, installed from
  <https://github.com/ANTsX/ANTs> or <https://fsl.fmrib.ox.ac.uk>.

The 1 mm MNI152 template is bundled with both FSL and ANTs, and is also available from
the McConnell Brain Imaging Centre:
<https://nist.mni.mcgill.ca/icbm-152-nonlinear-atlases-2009/>

## Model weights

Trained weights are not distributed. Weights trained on ADNI are a derived artefact of
participant data; under DUA clause 5 that is a question for the ADNI study PI rather
than a unilateral decision. Everything needed to retrain from scratch is in this
repository.
