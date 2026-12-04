from __future__ import annotations

import json
import logging
import os
import secrets
import threading
import time
import uuid
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from provenant_virchow.runtime import (
    InferenceRuntime,
    load_runtime,
    resolve_predictor_factory,
)


logger = logging.getLogger("virchow.api")
bearer_scheme = HTTPBearer(auto_error=False)


class InferenceRequest(BaseModel):
    inputs: list[dict[str, Any]] = Field(min_length=1)


class InferenceResponse(BaseModel):
    model_id: str
    model_version: str
    release_id: str
    predictions: list[dict[str, Any]]


class RequestMetrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._total = 0
        self._errors = 0
        self._duration_ms = 0.0

    def record(self, status_code: int, duration_ms: float) -> None:
        with self._lock:
            self._total += 1
            self._errors += int(status_code >= 400)
            self._duration_ms += duration_ms

    def snapshot(self) -> dict[str, int | float]:
        with self._lock:
            return {
                "requests_total": self._total,
                "requests_error": self._errors,
                "request_duration_ms_total": round(self._duration_ms, 3),
                "request_duration_ms_average": (
                    round(self._duration_ms / self._total, 3)
                    if self._total
                    else 0.0
                ),
            }


def _configured_runtime() -> InferenceRuntime | None:
    release_path = os.environ.get("VIRCHOW_RELEASE_MANIFEST")
    factory_path = os.environ.get("VIRCHOW_RUNTIME_FACTORY")
    if not release_path and not factory_path:
        return None
    if not release_path or not factory_path:
        raise RuntimeError(
            "Set both VIRCHOW_RELEASE_MANIFEST and VIRCHOW_RUNTIME_FACTORY "
            "to load an approved production runtime."
        )
    return load_runtime(
        release_path,
        resolve_predictor_factory(factory_path),
    )


def create_app(
    runtime: InferenceRuntime | None = None,
    api_token: str | None = None,
) -> FastAPI:
    if runtime is None:
        runtime = _configured_runtime()
    metrics = RequestMetrics()
    app = FastAPI(title="Virchow Inference API", version="1.0.0")
    app.state.runtime = runtime
    app.state.api_token = api_token
    app.state.request_metrics = metrics

    def configured_token() -> str | None:
        return app.state.api_token or os.environ.get("VIRCHOW_API_TOKEN")

    def require_auth(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    ) -> None:
        expected = configured_token()
        if not expected:
            raise HTTPException(
                status_code=503,
                detail="API authentication is not configured.",
            )
        if credentials is None or not secrets.compare_digest(
            credentials.credentials,
            expected,
        ):
            raise HTTPException(
                status_code=401,
                detail="Valid bearer authentication is required.",
                headers={"WWW-Authenticate": "Bearer"},
            )

    @app.middleware("http")
    async def record_request(request: Request, call_next: Any) -> Any:
        request_id = uuid.uuid4().hex
        started = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Cache-Control"] = "no-store"
            return response
        finally:
            duration_ms = (time.perf_counter() - started) * 1000
            metrics.record(status_code, duration_ms)
            logger.info(
                json.dumps(
                    {
                        "request_id": request_id,
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": status_code,
                        "duration_ms": round(duration_ms, 3),
                    }
                )
            )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "healthy"}

    @app.get("/ready")
    def ready() -> dict[str, str]:
        if app.state.runtime is None:
            raise HTTPException(
                status_code=503,
                detail="No approved production model runtime is loaded.",
            )
        if not configured_token():
            raise HTTPException(
                status_code=503,
                detail="API authentication is not configured.",
            )
        return {"status": "ready"}

    @app.get("/v1/version", dependencies=[Depends(require_auth)])
    def version() -> dict[str, str]:
        loaded_runtime = app.state.runtime
        if loaded_runtime is None:
            raise HTTPException(status_code=503, detail="No model runtime is loaded.")
        return {
            "model_id": loaded_runtime.model_id,
            "model_version": loaded_runtime.model_version,
            "release_id": loaded_runtime.release_id,
        }

    @app.post(
        "/v1/predict",
        response_model=InferenceResponse,
        dependencies=[Depends(require_auth)],
    )
    def predict(request: InferenceRequest) -> InferenceResponse:
        loaded_runtime = app.state.runtime
        if loaded_runtime is None:
            raise HTTPException(status_code=503, detail="No model runtime is loaded.")
        predictions = loaded_runtime.predict(request.inputs)
        return InferenceResponse(
            model_id=loaded_runtime.model_id,
            model_version=loaded_runtime.model_version,
            release_id=loaded_runtime.release_id,
            predictions=predictions,
        )

    @app.get("/metrics", dependencies=[Depends(require_auth)])
    def get_metrics() -> dict[str, Any]:
        loaded_runtime = app.state.runtime
        return {
            **metrics.snapshot(),
            "process_id": os.getpid(),
            "cpu_count": os.cpu_count(),
            "runtime_resources": (
                loaded_runtime.resource_metrics()
                if loaded_runtime is not None
                else {"status": "not_configured"}
            ),
        }

    return app


app = create_app()
