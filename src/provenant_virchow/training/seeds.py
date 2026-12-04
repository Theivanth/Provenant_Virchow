from __future__ import annotations

import os
import random
from typing import Final

PRESCRIBED_SEEDS: Final[tuple[int, ...]] = (42, 123, 2026, 7, 21)


def validate_seed(seed: int) -> int:
    if seed not in PRESCRIBED_SEEDS:
        raise ValueError(
            f"Seed {seed} is not in the fixed protocol: {PRESCRIBED_SEEDS}"
        )
    return seed


def set_reproducible_seed(seed: int) -> int:
    seed = validate_seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)

    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:
        pass

    try:
        import torch

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
        if hasattr(torch, "xpu") and torch.xpu.is_available():
            torch.xpu.manual_seed_all(seed)
        if hasattr(torch, "use_deterministic_algorithms"):
            torch.use_deterministic_algorithms(True)
        if hasattr(torch.backends, "cudnn"):
            torch.backends.cudnn.benchmark = False
            torch.backends.cudnn.deterministic = True
    except ImportError:
        pass

    return seed

