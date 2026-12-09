# Deployment architecture

The intended server-hosted separation is:

```text
Virchow model
  -> inference runtime
  -> API and service layer
  -> authentication and authorization
  -> future SaaS application
```

## Deployment foundations

- versioned model loading;
- input validation and typed output schemas;
- API documentation;
- authentication and authorization design;
- request and response logging;
- error handling;
- liveness and readiness checks;
- model version identification;
- monitoring and performance measurements;
- GPU and resource utilisation;
- container configuration;
- usage metering and service-level metrics.

The current API implements bearer-token authentication, model/release version
responses, request counters and latency summaries, structured request logs,
liveness/readiness checks, and a runtime-adapter hook for accelerator metrics.
The adapter supplies framework-specific GPU utilization and memory measurements;
the service does not assume a GPU library or device configuration.

The API does not log request bodies or authorization tokens. Production hosting
must use TLS termination and inject `VIRCHOW_API_TOKEN` through a secret manager.
Authentication is a single shared bearer token at this stage; tenant identities,
roles, and per-customer metering belong to a future SaaS layer.

No cloud provider or production GPU specification is assumed. No SaaS billing,
subscriptions, user dashboard, or customer workflow is included.
