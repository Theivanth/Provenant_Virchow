from __future__ import annotations

from pathlib import Path
from typing import Any


class ExampleRuntimeAdapter:
    def __init__(self, manifest: dict[str, Any], checkpoint: Path) -> None:
        if not checkpoint.is_file():
            raise FileNotFoundError(f"Adapter checkpoint not found: {checkpoint}")
        self.checkpoint = checkpoint
        self.release_id = str(manifest["release_id"])

    def predict(self, inputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        raise RuntimeError(
            "Example adapter has no selected model architecture and "
            "cannot perform real inference."
        )

    def resource_metrics(self) -> dict[str, Any]:
        return {
            "status": "not_configured",
            "checkpoint": str(self.checkpoint),
        }


def create_adapter(
    manifest: dict[str, Any],
    checkpoint: Path,
) -> ExampleRuntimeAdapter:
    return ExampleRuntimeAdapter(manifest, checkpoint)
