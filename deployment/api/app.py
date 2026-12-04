from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from provenant_virchow.deployment import (
    build_inference_response,
    validate_inference_request,
)


class InferenceRequest(BaseModel):
    inputs: list[dict[str, object]] = Field(min_length=1)


app = FastAPI(
    title="Virchow Inference API",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.get("/ready")
def ready() -> dict[str, str]:
    return {"status": "ready"}


@app.post("/v1/predict")
def predict(request: InferenceRequest) -> dict[str, object]:
    try:
        payload = validate_inference_request(request.model_dump())
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if not payload["inputs"]:
        raise HTTPException(status_code=422, detail="Inputs must not be empty.")
    return build_inference_response(
        model_id="virchow",
        model_version="not-selected",
        predictions=[{"status": "runtime_not_configured"}],
    )
