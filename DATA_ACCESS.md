# Data Access

## ADNI data is not included in this repository

All experiments in this project use data from the Alzheimer's Disease
Neuroimaging Initiative (ADNI). Per the ADNI Data Use Agreement, this data
cannot be redistributed — not the raw scans, not the skull-stripped volumes,
not the extracted 2D slices, not in any form.

This repository contains only the code that processes ADNI data. Running the
notebooks end-to-end requires independent access to ADNI.

## How to request access

1. Register at https://adni.loni.usc.edu/data-samples/access-data/
2. Submit a data use application describing your intended research
3. Once approved, download the required scans via the IDA (Image & Data
   Archive) interface
4. Agree to and comply with the ADNI Data Use Agreement

Access is granted for non-commercial research purposes only.

## Cohort used in this study

| Attribute | Value |
|---|---|
| Total subjects | 295 |
| Alzheimer's Disease (AD) | 118 |
| Cognitively Normal (CN) | 177 |
| Modality | T1-weighted structural MRI |
| Preprocessing variant (preferred) | MPR; GradWarp; B1 Correction; N3 |
| Visits | Baseline or earliest available |

Subject IDs and scan selection logic are documented in
`notebooks/01_preprocessing/01a_variant_selection.py`.

## What the notebooks expect

The preprocessing notebooks assume a local directory layout like:

```
<DATA_ROOT>/
├── raw_mri/
│   ├── AD/                       # Downloaded ADNI NIfTI files, AD subjects
│   ├── CN/                       # Downloaded ADNI NIfTI files, CN subjects
│   └── manifest_v2.csv           # Produced by task 01
├── v2_brains/                    # HD-BET output (task 02)
├── v2_mni/                       # MNI152-registered volumes (task 03)
└── slices_coronal_20_256/        # 2D slice exports (task 05)
```

Paths are set at the top of each notebook. The original pipeline ran
preprocessing (tasks 01–07) on a local Windows 11 + WSL2 Ubuntu machine with
data on an `E:\` drive, and ran training/evaluation (tasks 08–11) on Google
Colab Pro with data on Google Drive. You will need to edit the `DATA_ROOT` /
`DRIVE_PATH` constants near the top of each notebook to match your own setup.

## Ethical approval

This project used fully anonymised, publicly released ADNI data under the
standard ADNI Data Use Agreement. No new data was collected. University
ethical approval was granted at Northumbria University (see dissertation
Appendix A).

## External tools required

Two tools used by the preprocessing pipeline are not pip-installable:

- **HD-BET** (task 02, skull stripping):
  https://github.com/MIC-DKFZ/HD-BET — install via `pip install hd-bet`
- **ANTs** or **FSL** (task 03, MNI152 registration): native binaries;
  install from https://github.com/ANTsX/ANTs or https://fsl.fmrib.ox.ac.uk

The 1 mm MNI152 template used for registration is bundled with FSL and ANTs
and is also available from the McConnell Brain Imaging Centre
(https://nist.mni.mcgill.ca/icbm-152-nonlinear-atlases-2009/).
