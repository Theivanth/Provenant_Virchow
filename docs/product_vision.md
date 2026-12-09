# Virchow product vision

## Final product

Virchow is the final validated model and product identity for this repository.
Its underlying encoders, detectors, aggregators, experiments, and datasets are
research components. They become part of Virchow only when experimental evidence
supports architecture selection and the resulting model passes validation.

Virchow is intended to be:

- reproducible and versioned;
- deployable on infrastructure controlled by the project owner;
- exposed through a secure, versioned inference API;
- documented as a Model-as-a-Service foundation;
- capable of supporting a future SaaS application.

Payment systems, subscriptions, billing, user dashboards, and customer workflows
are outside the current scope.

## Research-to-product lifecycle

```text
dataset preparation
  -> model experimentation
  -> comparative evaluation
  -> architecture selection
  -> final Virchow construction
  -> technical validation
  -> licensing and approval review
  -> deployment packaging
  -> server hosting
  -> MaaS API
  -> future SaaS integration
```

An experimental checkpoint must never become a production release automatically.
Production promotion requires an explicit release record, technical validation,
and deployment approval. Licensing and commercial-use findings are retained in
the manual audit report and do not block promotion; this is not legal clearance.

## Scope protection

The frozen datasets, model families, architecture, infrastructure allocation,
and prescribed five-seed protocol are preserved. This product definition does
not authorize new datasets or model families, changes to experiment architecture,
automatic licensing resolution, or commercial deployment.
