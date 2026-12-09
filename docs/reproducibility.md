# Reproducibility

The fixed seed protocol is 42, 123, 2026, 7, and 21. Split manifests must be persisted
and test data must not participate in model selection.

Shared Stage 2 utilities are under `src/provenant_virchow/`:

- Seed control: `training/seeds.py`
- YAML loading and validation: `config/loader.py`, `config/validation.py`
- Split integrity: `data/splitting.py`
- Dataset inventories: `data/manifests.py`
- SHA-256 hashing: `reproducibility/hashing.py`
- Environment and Git provenance: `reproducibility/environment.py`, `reproducibility/manifest.py`

Generated experiment manifests use schema version 2 and include hashes for the
experiment configuration, dataset configuration, and dependency lock when
provided, alongside split/checkpoint references, Git revision, and environment.
Release manifests reference these files by relative path and verify their
SHA-256 hashes. Release records are immutable and can be validated through
`python scripts/validate_release_registry.py`.

Run focused tests with:

```powershell
$env:PYTHONPATH='src'
python -m unittest discover -s tests -v
```

