# Virchow API foundation

The API exposes public liveness and readiness endpoints, authenticated,
versioned inference and version endpoints, and authenticated request/resource
metrics. OpenAPI documentation is available at `/docs`.

Inference is unavailable unless a `production` release manifest passes release
validation and a project-owned predictor adapter is loaded. No experimental
checkpoint is promoted or loaded automatically.

## Runtime adapter

Provide these environment variables at deployment time:

- `VIRCHOW_RELEASE_MANIFEST`: path to an approved release manifest.
- `VIRCHOW_RUNTIME_FACTORY`: import path in `python.module:factory_name` form.
- `VIRCHOW_API_TOKEN`: bearer token supplied by the deployment secret manager.

The factory receives the validated release manifest and resolved checkpoint
path. It returns either a callable accepting a list of input objects and
returning a non-empty list of prediction objects, or an object with `predict()`
and optional `resource_metrics()` methods. The resource metrics hook can report
accelerator utilization and memory from the chosen inference framework. The API
validates the release/checkpoint hashes before loading the adapter. The model
architecture is intentionally not assumed; no final Virchow architecture has
been selected.

Do not put tokens in YAML, Docker build arguments, source files, or image layers.
Request logs record path, status, duration, and request ID only; request bodies
and authorization headers are not logged.

## Local API

Install the base project dependencies, then run:

```powershell
uvicorn deployment.api.app:app --host 127.0.0.1 --port 8000
```

Without a production release, runtime adapter, and API token, `/health` remains
available while `/ready` and inference return service-unavailable responses.
This is intentional; a missing model is never represented as a successful
prediction.

## Container

Build from the Virchow project root:

```powershell
docker build -f deployment/Dockerfile -t virchow-inference .
```

The image runs as a non-root user and has an HTTP liveness health check. Mount
the validated release directory read-only and inject the token via the
deployment platform's secret mechanism. Production hosting and hardware remain
provider-neutral.
