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

## Required approval record

Every non-pending decision records reviewer identity, ISO date, at least one
evidence reference, and notes. Approval values are explicit; missing data is not
treated as approval. Model records and release records are append-only.

Technical validation is approved only when all checks are marked true:

- reproducibility;
- performance;
- generalisation and robustness;
- data/split integrity;
- inference performance;
- deployment compatibility;
- security and operational readiness;
- documented limitations.

Commercial validation is separately approved only when all checks are marked
true:

- third-party licence review;
- dataset commercial-use permissions;
- pretrained-weight permissions;
- redistribution and hosting rights;
- attribution obligations;
- required agreements;
- regulatory applicability review;
- intended-use review.

The checklist is an evidence-recording gate, not legal or regulatory advice.
Research may continue while a check is pending or rejected; commercial release
cannot proceed.

Deployment approval is a separate decision and cannot be approved while the
deployment is marked incompatible.
