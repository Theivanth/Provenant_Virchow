from __future__ import annotations

import os
from typing import Literal

DeviceName = Literal["cuda", "xpu", "cpu"]


def select_device(preference: str = "auto") -> str:
    preference = preference.lower()
    if preference in {"cuda", "xpu", "cpu"}:
        if preference == "cuda":
            try:
                import torch

                if not torch.cuda.is_available():
                    raise RuntimeError("CUDA was requested but no CUDA device is available.")
            except ImportError as error:
                raise RuntimeError("PyTorch is required for CUDA/XPU device selection.") from error
        if preference == "xpu":
            try:
                import torch

                if not hasattr(torch, "xpu") or not torch.xpu.is_available():
                    raise RuntimeError("Intel XPU was requested but no XPU device is available.")
            except ImportError as error:
                raise RuntimeError("PyTorch is required for CUDA/XPU device selection.") from error
        return preference

    try:
        import torch

        if torch.cuda.is_available():
            return "cuda"
        if hasattr(torch, "xpu") and torch.xpu.is_available():
            return "xpu"
    except (ImportError, AttributeError):
        pass
    return "cpu"
