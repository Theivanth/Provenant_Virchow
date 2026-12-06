# Experiment protocol

Experiments are configuration-driven and use an explicit experiment ID, dataset
version, model revision, split manifest, seed, output locations, and upload settings.

Use `generate_experiment_id()` for a consistent ID and
`generate_reproducibility_manifest()` to link configuration, provenance, environment,
and outputs automatically.

Before candidate selection, every experiment directory must include:

- its exact configuration and SHA-256;
- a pinned dataset revision and manifest;
- a split manifest with SHA-256;
- a checkpoint and SHA-256;
- a clean Git code revision;
- environment/dependency provenance;
- evaluation metrics and reports.

Candidate selection must cover all five prescribed seeds and must not infer an
architecture from a single seed or missing evidence. Use
`python scripts/validate_candidate_selection.py <candidate.yaml>` to validate
the five-seed evidence before registering the candidate.

