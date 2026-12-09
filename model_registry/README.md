# Virchow model registry

`index.yaml` lists immutable version records under `records/<model_id>/`.
`models/virchow-template.yaml` is a template, not an actual evaluated model.

The initial `virchow` record is research-only. It links one existing experiment,
but records missing checkpoint, split, dataset revision, and evaluation evidence
as gaps. It does not claim that YOLOv8n is the final Virchow architecture.

Use `register_model_version(registry_root, record)` from
`provenant_virchow.model_registry` to append a new semantic version. Existing
model/version files cannot be overwritten. Updates and lifecycle transitions
must create a new model version and preserve the older record.

Run `python scripts/validate_model_registry.py` to validate all indexed records
and their index metadata.

Candidate architecture selection is recorded separately under `candidates/`.
Use `scripts/validate_candidate_selection.py` with a candidate YAML that links
all five prescribed experiment directories. A candidate cannot be selected from
a missing checkpoint, split, dataset revision, metric, report, clean Git state,
or incomplete seed set.

Every model record captures architecture/components, dataset revisions,
experiment IDs, configuration hashes, seeds and splits, checkpoint hashes,
pretrained dependencies, code commit, environment/dependency details, metrics,
known limitations, licensing, approvals, and deployment requirements. Unknown
facts remain `null`, empty, or explicitly described; they must not be inferred.
