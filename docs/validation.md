# Validation and approval gates

Validation separates research readiness from product release readiness.

## Research and candidate validation

Research models may remain in `research` or `candidate` while experiments continue.
Licence uncertainty may be recorded without blocking unrelated work.

## Production gate

Production promotion is rejected unless the model record has:

- status `approved` or `production`;
- technical validation approved;
- deployment approval approved.

Licensing findings and commercial-use review records remain part of the audit
trail, but pending or unresolved licensing items do not block model or release
promotion. This is not a legal clearance or a statement that commercial use is
permitted. Technical validation and deployment approval remain required.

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
- generalisation and robustness, supported by independent-domain evaluation
  and predeclared stress tests with explicit acceptance limits where applicable;
- data/split integrity, including split non-overlap and image-content duplicate
  checks; use patient/group identifiers where available and document when they
  are not;
- inference performance;
- deployment compatibility;
- security and operational readiness;
- documented limitations.

Inference-performance acceptance must name the target hardware, input size,
batch/concurrency settings, and a measurable end-to-end p95 latency or minimum
throughput limit. Component timings from model evaluation do not substitute for
an end-to-end serving measurement.

Commercial validation records all of these checks:

- third-party licence review;
- dataset commercial-use permissions;
- pretrained-weight permissions;
- redistribution and hosting rights;
- attribution obligations;
- required agreements;
- regulatory applicability review;
- intended-use review.

Within commercial validation, regulatory applicability and intended-use checks
remain approval criteria. Licensing, dataset/weight permissions, redistribution,
attribution, and agreement checks remain visible for manual follow-up but do not
block release promotion. This checklist is not legal or regulatory advice; use
the licensing audit report to handle licence findings manually.

Deployment approval is a separate decision and cannot be approved while the
deployment is marked incompatible.
