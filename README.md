---

## Pipeline Overview

The pipeline has two stages, trained sequentially:

**Stage 1 — VAEGAN autoencoder** compresses 256 × 256 grayscale slices to a
32 × 32 × 8 latent representation (spatial compression factor f = 8). Trained
with an L1 + LPIPS + MS-SSIM + KL + PatchGAN loss.

**Stage 2 — Conditional Latent Diffusion Model** generates new latents
conditioned on diagnostic class (CN = 0, AD = 1, unconditional = 2) using
cross-attention and classifier-free guidance (w = 2.0). Sampled with DDIM
in 50 steps.

```
   Coronal MRI slice (256×256×1)
           │
           ▼   ┌──────────────────────┐
           │   │  VAEGAN Encoder      │   Stage 1
           │   │  (f=8, 8 channels)   │
           │   └──────────────────────┘
           ▼
     Latent (32×32×8)
           │                              ┌─ class label (CN / AD)
           ▼   ┌──────────────────────┐   │
           │   │  Conditional LDM     │◄──┤   Stage 2
           │   │  (39.1M params,      │   │   CFG w = 2.0
           │   │   DDIM 50 steps)     │   │   50 DDIM steps
           │   └──────────────────────┘
           ▼
     Generated latent (32×32×8)
           │
           ▼   ┌──────────────────────┐
           │   │  VAEGAN Decoder      │
           │   └──────────────────────┘
           ▼
   Synthetic MRI slice (256×256×1)
```

---

## Repository Structure

```
brain-mri-ad-synthesis/
├── README.md
├── LICENSE
├── DATA_ACCESS.md              ADNI access instructions and cohort details
├── requirements.txt
├── .gitignore
└── notebooks/
    ├── 01_preprocessing/       Tasks 01–07 (local / WSL2)
    │   ├── 01a_variant_selection.py         Select 1 scan per subject by preprocessing priority
    │   ├── 01b_consolidate.py               Build unified manifest of 295 subjects
    │   ├── 02_brain_extraction.ipynb        HD-BET skull stripping
    │   ├── 03_mni152_registration.ipynb     Affine registration to MNI152 1 mm
    │   ├── 04_quality_control.ipynb         Post-registration QC filtering
    │   ├── 05_slice_extraction.ipynb        Variable-density coronal slice extraction (20/subj)
    │   ├── 06_subject_level_split.ipynb     MultilabelStratifiedShuffleSplit (70/15/15)
    │   └── 07_data_qa_visual_checks.ipynb   Pre-training visual checks
    │
    ├── 02_vaegan/              Stage 1 training (Google Colab, A100)
    │   └── 08_vaegan_training.ipynb         M01 VAEGAN — 2-phase schedule, best epoch 70
    │
    ├── 03_ldm/                 Stage 2 training (Google Colab, L4)
    │   └── 09_ldm_training.ipynb            M02 conditional LDM — best epoch 95
    │
    └── 04_evaluation/          Evaluation + ablations (Google Colab, L4)
        ├── 10_evaluation_synthesis.ipynb    KID, FID, P&R, TSTR, memorisation
        ├── 11a_memorization_control.ipynb   Set-size confound analysis + FID∞
        └── 11b_augmentation_ablation.ipynb  Augmentation retraining comparison
```

Notebooks are numbered in execution order. Tasks 01–07 ran locally on Windows
11 + WSL2 Ubuntu (NVIDIA RTX 3060). Tasks 08–11 ran on Google Colab Pro.


---

## Reproducing the Results

This repo does not ship data or model weights. Reproducing the full pipeline
requires (a) ADNI data access (see `DATA_ACCESS.md`), (b) a local workstation
with a CUDA GPU for preprocessing, and (c) a Colab Pro subscription (or
equivalent cloud GPU) for training.

### 1. Environment

```bash
git clone https://github.com/<you>/brain-mri-ad-synthesis.git
cd brain-mri-ad-synthesis
pip install -r requirements.txt
pip install hd-bet   # skull stripping (task 02)
```

Install ANTs or FSL separately for MNI152 registration (task 03).

### 2. Preprocessing (tasks 01–07, local)

Run the notebooks in order. Edit `DATA_ROOT` at the top of each notebook to
point to your ADNI download. Expected hardware: 12 GB GPU, 16 GB RAM. Total
wall time for 295 subjects: approximately 5–6 hours, most of which is HD-BET
and registration.

### 3. Training (tasks 08–09, Colab)

Upload the processed slices and the split manifest to Google Drive. Open each
notebook in Colab, mount Drive, and edit the path constants.

| Stage | GPU | VRAM used | Wall time |
|---|---|---|---|
| M01 VAEGAN | A100-80GB | ~40 GB | 3.8 h (100 epochs, best at 70) |
| M02 LDM | L4 (22.5 GB) | 4.7 GB | 82 min (121 epochs, best at 95) |

Two MONAI 1.4.0 quirks to know about:

- Parameter is `channels=`, not `num_channels=` (changed in 1.4.0).
- `DDIMScheduler(clip_sample=False)` is **mandatory** for correct sampling.
  The default `clip_sample=True` clips latents to [-1, 1] at each step, which
  destroys the learned distribution when the VAE latent range is wider
  (in this pipeline, approximately [-48.7, 34.4]). This silently produces
  noise and is not visible from training metrics alone.

### 4. Evaluation (tasks 10–11)

Task 10 produces KID, FID, precision/recall, TSTR, and per-image
memorisation metrics. Task 11a re-runs memorisation with the equal-reference
set correction and adds FID∞ extrapolation. Task 11b is an augmentation
ablation that confirms additional data augmentation does not improve quality
at this dataset scale.


---

## Key Hyperparameters

### VAEGAN (M01)

| Parameter | Value |
|---|---|
| Architecture | AutoencoderKL, channels (64, 128, 256, 512), 4 levels |
| Latent shape | 32 × 32 × 8 |
| Latent scale factor | 0.1852 (= 1 / 5.40) |
| Loss weights | L1 = 1.0, LPIPS = 0.5, MS-SSIM = 0.1, KL = 1e-6, Adv = 0.01 |
| Optimiser | AdamW, lr = 1e-4, weight_decay = 1e-4 |
| Schedule | Phase 1: recon losses only (epochs 0–39) • Phase 2: add PatchGAN (40+) |
| Discriminator | PatchGAN, 3 layers, spectral norm + R1 (γ = 10) |

### Conditional LDM (M02)

| Parameter | Value |
|---|---|
| Architecture | DiffusionModelUNet, channels (128, 256, 256), ~39.1M params |
| Conditioning | Cross-attention, embed dim = 64; CN = 0, AD = 1, uncond = 2 |
| CFG dropout | 0.15 (training) |
| Guidance scale | w = 2.0 (chosen from sweep over {1, 2, 3, 4, 5, 7.5}) |
| Noise schedule | `scaled_linear_beta`, β_start = 0.0015, β_end = 0.0195, T = 1000 |
| Optimiser | AdamW, lr = 2.5e-5, weight_decay = 0.01, cosine decay |
| EMA | 0.999 |
| Inference | DDIM, 50 steps, `clip_sample=False` |

---

## Data Details

- **Cohort**: 295 ADNI subjects (118 AD / 177 CN), T1-weighted structural MRI
- **Preprocessing variant**: MPR + GradWarp + B1 Correction + N3 (97.6% of subjects)
- **Registration**: Affine to MNI152 1 mm (ANTs/SimpleITK)
- **Slices**: 20 coronal slices per subject, variable-density
  (7 dense hippocampal + 4 PCC/precuneus + sparse reference coverage)
- **Slice format**: 256 × 256, min-max normalised to [0, 1]
- **Split**: 204 train / 47 val / 44 test (subject-level,
  MultilabelStratifiedShuffleSplit by diagnosis + site, seed 42)

---

## Limitations

- **Small cohort (N = 295)**. KID of 0.030 is acceptable for medical image
  synthesis but not close to the sub-0.01 range that is achievable on
  UK Biobank-scale datasets.
- **2D slice-wise generation**. No guarantee of inter-slice consistency within
  a reconstructed volume. 3D extension is future work.
- **No radiologist reader study**. All evaluation is quantitative.
- **Affine (not non-linear) registration**. Fine inter-subject anatomical
  variation is retained by design (the generator should learn it), but this
  also means the model averages over some residual variation.
- **Single dataset**. Cross-dataset generalisation (e.g. OASIS, AIBL) is not
  evaluated.


---

## Citation

If you use this code or the methodology, please cite the dissertation or the
associated paper (whichever is appropriate):

```bibtex
@mastersthesis{fallah2026brainmri,
  author = {Fallah, Soheil},
  title  = {Conditional Synthesis of Brain MRI for Alzheimer's Disease
            Research Using Latent Diffusion Models: A Preprocessing-Focused
            Pipeline for Small Cohorts},
  school = {Northumbria University},
  year   = {2026},
  type   = {MSc dissertation},
  note   = {Supervisor: Dr Nitsa Herzog}
}
```

---

## Acknowledgements

This work was completed as an MSc dissertation at Northumbria University,
Department of Computer and Information Sciences, supervised by
Dr Nitsa Herzog. Data were provided by the Alzheimer's Disease Neuroimaging
Initiative (ADNI). Implementation and debugging were assisted by Anthropic's
Claude AI; all design decisions, experiment planning, and analysis are the
author's own.

---

## Contact

Issues and questions: open an issue on this repository.

Author email: see dissertation for current contact.
