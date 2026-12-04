# Deployment foundation

This area contains provider-neutral packaging and API foundations for serving
approved Virchow releases. Deployment remains blocked unless the release passes
its technical, licensing, commercial, and deployment approval gates.

The API authenticates with a bearer token injected through `VIRCHOW_API_TOKEN`.
It validates production release provenance and checkpoint hashes before a
project-owned runtime adapter is loaded. Health checks, readiness checks,
version identification, structured request logging, and authenticated
performance/resource metrics are included. See [the API guide](api/README.md)
and [the deployment architecture](../docs/deployment_architecture.md).
