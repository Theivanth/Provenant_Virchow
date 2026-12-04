# Experiment protocol

Experiments are configuration-driven and use an explicit experiment ID, dataset
version, model revision, split manifest, seed, output locations, and upload settings.

Use `generate_experiment_id()` for a consistent ID and
`generate_reproducibility_manifest()` to link configuration, provenance, environment,
and outputs automatically.

