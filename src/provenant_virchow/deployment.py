from __future__ import annotations

from typing import Any


def validate_inference_request(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Inference request must be a JSON object.")
    inputs = payload.get("inputs")
    if not isinstance(inputs, list) or not inputs:
        raise ValueError("Inference request inputs must be a non-empty list.")
    return payload


def build_inference_response(
    *,
    model_id: str,
    model_version: str,
    predictions: list[dict[str, Any]],
) -> dict[str, Any]:
    if not predictions:
        raise ValueError("Predictions must not be empty.")
    return {
        "model": model_id,
        "model_version": model_version,
        "predictions": predictions,
    }
