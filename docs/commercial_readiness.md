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

## Recorded reviews

Every model and release record has separate approval fields for:

- technical validation;
- licensing review;
- commercial-use approval;
- deployment approval.

Review records may remain pending while issues are handled manually. Licensing
and commercial-use review status do not block model or release promotion. This
repository does not infer legal clearance, regulatory compliance, or clinical
validation.

The technical and commercial checklists are stored with each release's
validation record. Technical and deployment approvals remain required for
promotion. Within the commercial checklist, regulatory applicability and
intended-use checks remain approval criteria; licensing, dataset/weight
permissions, redistribution, attribution, and agreement checks are recorded for
manual follow-up and do not gate promotion. A reviewer must record an identity,
ISO date, and evidence reference for every approved or rejected decision.
Deployment compatibility and deployment approval are recorded separately.

The licensing report is an audit handoff for manual follow-up. The software does
not decide whether a licence or regulation permits an intended use, and
promotion does not imply that legal or commercial clearance has been obtained.
