# Hyperparameters

Complete training and inference configuration for both stages.

## Stage 1: VAEGAN (M01)

| Parameter | Value |
|---|---|
| Architecture | `AutoencoderKL` (MONAI), channels (64, 128, 256, 512), 4 levels |
| Input | 256 × 256 × 1, min-max normalised to [0, 1] |
| Latent shape | 32 × 32 × 8 (spatial compression f = 8) |
| Latent scale factor | 0.1852 (= 1 / 5.40) |
| Observed latent range | approximately [-48.7, 34.4] |
| Loss weights | L1 = 1.0, LPIPS = 0.5, MS-SSIM = 0.1, KL = 1e-6, adversarial = 0.01 |
| Optimiser | AdamW, lr = 1e-4, weight_decay = 1e-4 |
| Phase 1 | epochs 0 to 39, reconstruction losses only |
| Phase 2 | epochs 40 onward, PatchGAN adversarial term added |
| Discriminator | PatchGAN, 3 layers, spectral norm + R1 penalty (γ = 10) |
| Epochs | 100 trained, best at 70 |
| Hardware | A100-80GB, ~40 GB VRAM, 3.8 h |

## Stage 2: conditional LDM (M02)

| Parameter | Value |
|---|---|
| Architecture | `DiffusionModelUNet` (MONAI), channels (128, 256, 256), ~39.1 M params |
| Operating space | 32 × 32 × 8 latent |
| Conditioning | Cross-attention, embedding dim 64 |
| Class tokens | CN = 0, AD = 1, unconditional = 2 |
| CFG dropout (training) | 0.15 |
| Guidance scale (inference) | w = 2.0, selected from sweep over {1, 2, 3, 4, 5, 7.5} |
| Noise schedule | `scaled_linear_beta`, β_start = 0.0015, β_end = 0.0195, T = 1000 |
| Optimiser | AdamW, lr = 2.5e-5, weight_decay = 0.01, cosine decay |
| EMA decay | 0.999 |
| Sampler | DDIM, 50 steps, **`clip_sample=False`** |
| Epochs | 121 trained, best at 95 |
| Hardware | L4 (22.5 GB), 4.7 GB VRAM used, 82 min |

## Data configuration

| Parameter | Value |
|---|---|
| Cohort | 295 ADNI subjects (118 AD / 177 CN) |
| Modality | T1-weighted structural MRI |
| Preferred variant | MPR; GradWarp; B1 Correction; N3 (97.6 % of subjects) |
| Visit | Baseline or earliest available |
| Skull stripping | HD-BET |
| Registration | Affine to MNI152 1 mm (ANTs / SimpleITK) |
| Slices per subject | 20 coronal, variable density |
| Slice density | 7 hippocampal + 4 PCC/precuneus + sparse reference |
| Slice size | 256 × 256, min-max normalised to [0, 1] |
| Split | 204 / 47 / 44 subjects (70/15/15) |
| Split method | `MultilabelStratifiedShuffleSplit` on diagnosis + site |
| Split seed | 42 |

## Evaluation configuration

| Parameter | Value |
|---|---|
| Test set | 44 subjects, 880 slices |
| Generated for evaluation | 880 slices |
| Generated for memorisation | 1000 (1880 analysed in total) |
| Feature extractors | DINOv2-ViT-B/14, InceptionV3 |
| KID subsets | 100 subsets of size 200 |
| Precision/recall k | 3 |
| FID∞ N values | 200, 350, 500, 650, 800, 880 |
| Seed | 42 |

## Version pins that matter

| Package | Pin | Reason |
|---|---|---|
| `monai` | `==1.4.0` | 1.5+ changes the CFG API |
| `numpy` | `==1.26.4` | Required for MONAI 1.4.0 compatibility |

Two MONAI 1.4.0 API details:

- The parameter is `channels=`, not `num_channels=` (renamed in 1.4.0).
- `DDIMScheduler(clip_sample=False)` is mandatory, see
  [`PIPELINE.md`](PIPELINE.md#09-stage-2-conditional-ldm).
