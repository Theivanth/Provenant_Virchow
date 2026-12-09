# Hugging Face workflow

Datasets and model checkpoints belong in dataset/model repositories. Experiment
outputs will be uploaded explicitly with upload verification and provenance metadata.

Use `scripts/upload_artifacts.py` with `HF_TOKEN` in the environment. Each record
contains the repository ID, repository type, revision, artifact path, timestamp,
experiment ID, and SHA-256 checksum.
