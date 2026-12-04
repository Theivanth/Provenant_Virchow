# Virchow API foundation

The initial FastAPI application exposes health, readiness, OpenAPI documentation,
and a versioned prediction route. It does not load a checkpoint or execute
inference until an approved model release supplies a runtime configuration.

Run locally after installing requirements:

```powershell
uvicorn deployment.api.app:app --host 127.0.0.1 --port 8000
```
