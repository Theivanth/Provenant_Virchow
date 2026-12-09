from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable


def validate_split_groups(
    manifest_path: str | Path,
    group_column: str = "group",
    split_column: str = "split",
) -> dict[str, list[str]]:
    path = Path(manifest_path)
    if not path.is_file():
        raise FileNotFoundError(f"Split manifest not found: {path}")

    groups: dict[str, set[str]] = {}
    with path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None:
            raise ValueError("Split manifest has no header.")
        if group_column not in reader.fieldnames or split_column not in reader.fieldnames:
            raise ValueError(
                f"Split manifest requires '{group_column}' and '{split_column}' columns."
            )
        for row in reader:
            group = str(row[group_column]).strip()
            split = str(row[split_column]).strip().lower()
            if not group or not split:
                raise ValueError("Split manifest contains an empty group or split.")
            if split not in {"train", "val", "test"}:
                raise ValueError(f"Unsupported split name: {split}")
            groups.setdefault(group, set()).add(split)

    overlaps = {group: sorted(splits) for group, splits in groups.items() if len(splits) > 1}
    if overlaps:
        raise ValueError(f"Group overlap detected across splits: {overlaps}")
    result = {"train": [], "val": [], "test": []}
    for group, splits in sorted(groups.items()):
        result[next(iter(splits))].append(group)
    return result

