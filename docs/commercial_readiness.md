# Commercial readiness

Commercial readiness is separate from technical readiness.

## Technical validation

Assess reproducibility, performance, generalisation, robustness, split integrity,
inference performance, deployment compatibility, operational security, and known
failure modes.

## Commercial validation

Assess third-party licensing, dataset permissions, pretrained weight terms,
redistribution and hosting rights, attribution obligations, agreements,
regulatory applicability, and intended use.

## Approval fields

Every model and release record has separate approval fields for:

- technical validation;
- licensing review;
- commercial-use approval;
- deployment approval.

Each approval must identify reviewer, date, evidence, and notes. Missing evidence
leaves the release gated. This repository does not infer legal clearance,
regulatory compliance, or clinical validation.

The machine-enforced technical and commercial checklists are stored with each
release's validation record. Every applicable check must be explicitly true
before its review can be approved. A reviewer must record an identity, ISO date,
and evidence reference for every approved or rejected decision. Deployment
compatibility and deployment approval are recorded separately.

Approving the commercial checklist is a manual project-owner decision backed by
evidence; the software does not decide whether a licence or regulation permits
an intended use.
