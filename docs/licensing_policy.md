# Third-party licensing policy

The central registry is [licensing/registry.yaml](../licensing/registry.yaml).
Conflicts are recorded separately in [licensing/conflicts.yaml](../licensing/conflicts.yaml).
Licence evidence is stored under [licensing/evidence](../licensing/evidence/) only
where redistribution is permitted.

Code, pretrained weights, datasets, documentation, and other assets are separate
licensing objects even when distributed together.

## Review statuses

- `not_reviewed`
- `reviewed_no_issue_identified`
- `potential_conflict`
- `manual_review_required`
- `permission_required`
- `commercial_use_unclear`
- `commercial_use_restricted`
- `resolved`
- `approved_for_intended_use`

## Conflict process

1. Add the exact asset and version to the registry.
2. Record the relevant terms and uncertainty.
3. Identify affected research or commercial components.
4. Set `manual_review_required` and add a decision note.
5. Preserve official evidence or references.

A licence conflict does not block research, model promotion, or release
promotion. Findings remain visible in `licensing/conflicts.yaml` and the
manually actionable report at `licensing/manual_review.md`. Run
`python scripts/audit_license_registry.py` to refresh that report. This workflow
does not determine legal permission or imply that outstanding terms are resolved.

## Audit scope

The registry is expected to cover:

- frozen datasets;
- pretrained encoders and weights;
- model architectures and implementations;
- Python runtime and build dependencies;
- Kaggle and Hugging Face tooling;
- API and container runtime dependencies;
- external code and evaluation assets.

Code and weights are registered separately. Unknown source revisions, missing
licence documents, and unclear commercial terms remain visible and are not
silently resolved.

## Audit commands

Run `python scripts/audit_license_registry.py` to verify:

- every locked direct dependency has a registry entry;
- every asset has the required audit fields;
- every conflict has the required decision fields;
- unresolved conflicts are written to the manual review report and do not block
  model or release promotion.

The audit must be rerun after dependency, dataset, weight, or model changes.
