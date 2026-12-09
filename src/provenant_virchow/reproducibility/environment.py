from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any


def collect_environment() -> dict[str, Any]:
    environment: dict[str, Any] = {
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "working_directory": str(Path.cwd()),
    }
    try:
        import torch

        environment["torch"] = torch.__version__
        environment["cuda"] = {
            "available": torch.cuda.is_available(),
            "version": torch.version.cuda,
            "device_count": torch.cuda.device_count(),
            "devices": [
                torch.cuda.get_device_name(index)
                for index in range(torch.cuda.device_count())
            ],
        }
        if hasattr(torch, "xpu"):
            environment["xpu"] = {
                "available": torch.xpu.is_available(),
                "device_count": torch.xpu.device_count(),
            }
    except ImportError:
        environment["torch"] = None

    try:
        import psutil

        environment["cpu_count"] = psutil.cpu_count(logical=True)
        environment["memory_bytes"] = psutil.virtual_memory().total
    except ImportError:
        environment["cpu_count"] = os.cpu_count()

    return environment

