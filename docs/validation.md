# Validation and approval gates

Validation separates research readiness from product release readiness.

## Research and candidate validation

Research models may remain in `research` or `candidate` while experiments continue.
Licence uncertainty may be recorded without blocking unrelated work.

## Production gate

Production promotion is rejected unless the model record has:

- status `approved` or `production`;
- technical validation approved;
- licensing review approved;
- commercial-use approval approved;
- deployment approval approved.

Release manifests must include immutable checkpoint hashes, code revision,
dataset and split provenance, dependencies, licensing references, and approval
evidence.
