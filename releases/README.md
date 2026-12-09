# Versioned releases

`index.yaml` lists immutable release manifests under
`records/<release_id>/release_manifest.yaml`. A release is append-only; corrections
or approval changes require a new release identifier.

The manifest links the release to:

- a versioned model registry record;
- hashed experiment manifests and dataset manifests;
- pinned dataset revisions and split manifests;
- source commit and dependency lock;
- pretrained model revisions and licensing asset IDs;
- checkpoint/package hashes and evaluation results;
- technical, non-licensing intended-use/regulatory, and deployment approvals
  with reviewer, date, and evidence. Licensing findings remain in the manual
  review report and do not block promotion.

The template is intentionally unapproved. No release is present until the
evidence exists. `register_release()` rejects duplicate release IDs, and
`validate_release_index()` verifies each indexed manifest and its provenance.
Run `python scripts/validate_release_registry.py` to validate the release index.

Artifact and provenance paths are relative to the release directory and must
remain inside it. Assemble a self-contained evidence snapshot (including
experiment manifests, dataset/split manifests, the model registry record,
dependency lock, and checkpoint) under `records/<release_id>/` before
registering the manifest. Each file reference must include its SHA-256.

The referenced model registry record must match the release's model ID,
version, and release identifier. Create a new immutable model version for the
release; do not edit an existing record.
