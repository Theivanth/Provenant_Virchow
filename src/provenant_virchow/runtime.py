from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any, Callable

from provenant_virchow.releases import validate_release_manifest


PredictFunction = Callable[[list[dict[str, Any]]], list[dict[str, Any]]]
PredictorFactory = Callable[[dict[str, Any], Path], PredictFunction]
MetricsCollector = Callable[[], dict[str, Any]]


class InferenceRuntime:
    def __init__(
        self,
        *,
        model_id: str,
        model_version: str,
        release_id: str,
        predict: PredictFunction,
        metrics_collector: MetricsCollector | None = None,
    ) -> None:
        self.model_id = model_id
        self.model_version = model_version
        self.release_id = release_id
        self._predict = predict
        self._metrics_collector = metrics_collector

    def predict(self, inputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        predictions = self._predict(inputs)
        if not isinstance(predictions, list) or not predictions:
            raise RuntimeError("Inference adapter must return a non-empty prediction list.")
        if any(not isinstance(item, dict) for item in predictions):
            raise RuntimeError("Inference adapter predictions must be JSON objects.")
        return predictions

    def resource_metrics(self) -> dict[str, Any]:
        if self._metrics_collector is None:
            return {"status": "not_configured"}
        metrics = self._metrics_collector()
        if not isinstance(metrics, dict):
            raise RuntimeError("Runtime metrics collector must return a mapping.")
        return metrics


def load_runtime(
    release_manifest_path: str | Path,
    predictor_factory: PredictorFactory,
    metrics_collector: MetricsCollector | None = None,
) -> InferenceRuntime:
    manifest_path = Path(release_manifest_path)
    manifest = validate_release_manifest(manifest_path)
    if manifest["status"] != "production":
        raise ValueError("Only a production release can be loaded for inference.")
    checkpoint = manifest["artifacts"]["checkpoint"]
    checkpoint_path = (manifest_path.parent / checkpoint["path"]).resolve()
    adapter = predictor_factory(manifest, checkpoint_path)
    if callable(adapter):
        predictor = adapter
    elif callable(getattr(adapter, "predict", None)):
        predictor = adapter.predict
        if metrics_collector is None:
            candidate_collector = getattr(adapter, "resource_metrics", None)
            if callable(candidate_collector):
                metrics_collector = candidate_collector
    else:
        raise TypeError(
            "Predictor factory must return a callable or an adapter with predict()."
        )
    return InferenceRuntime(
        model_id=manifest["model_id"],
        model_version=manifest["model_version"],
        release_id=manifest["release_id"],
        predict=predictor,
        metrics_collector=metrics_collector,
    )


def resolve_predictor_factory(factory_path: str) -> PredictorFactory:
    module_name, separator, attribute_name = factory_path.partition(":")
    if not separator or not module_name or not attribute_name:
        raise ValueError("Runtime factory must use 'python.module:factory_name' format.")
    module = importlib.import_module(module_name)
    factory = getattr(module, attribute_name, None)
    if not callable(factory):
        raise ValueError(f"Runtime factory is not callable: {factory_path}")
    return factory
