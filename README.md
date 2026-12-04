# Provenant Virchow

Provenant Virchow is a reproducible, modular computational-pathology research
platform for four frozen dataset tasks:

- TXL-PBC blood-cell object detection
- Gram-stain microorganism detection
- CAMELYON17 tumor-versus-normal patch classification
- Raabin-WBC five-class white-blood-cell classification

## Stage 1 repository audit

The existing `PathSaas` directory contains working local and Kaggle pipeline code:

- TXL-PBC local training and Kaggle submission
- Gram-stain Kaggle training
- CAMELYON17 Kaggle patch classification
- Raabin-WBC Kaggle classification
- Unit tests for dataset handling and Kaggle submission

These files remain unchanged in `PathSaas` during Stage 1. The new `Virchow`
directory is the incremental migration target.

## Migration map

Existing PathSaas components will be integrated without deleting their working
implementations:

| Existing location | Future integration area |
|---|---|
| `PathSaas/train.py`, `data.py`, `model.py` | `pipelines/txl_pbc/` and shared infrastructure |
| `PathSaas/kaggle/run_*.py` | `kaggle/runners/` and dataset pipelines |
| `PathSaas/submit_kaggle.py` | `src/provenant_virchow/orchestration/kaggle.py` |
| `PathSaas/tests/` | Existing tests; shared tests will remain under `Virchow/tests/` |
| `PathSaas/artifacts/` | Local working artifacts, not Git-tracked source |

Stage 5 adds thin pipeline adapters under `pipelines/`. They retain the existing
dataset runners unchanged and expose their locations through one registry.

Local environment:

```powershell
cd C:\Users\Theivanth\AI_ML_Environmental\Virchow
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

## Reproducibility policy

All experiments will use the prescribed seed protocol: `42, 123, 2026, 7, 21`.
Seeds must be explicit; no new seed will be generated silently.

## Product direction

Virchow is the final model and product identity. The platform remains a research
system until a final model is selected, validated, licensed, approved, packaged,
and released. See [the product vision](docs/product_vision.md), [model lifecycle](docs/model_lifecycle.md),
and [commercial readiness](docs/commercial_readiness.md).

