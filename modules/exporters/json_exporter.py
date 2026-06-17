"""
Exporta cada entidad a un JSON limpio (UTF-8), una entidad por archivo.
"""
from __future__ import annotations

import json
import os
from typing import Any

from ._schema import clean_keys


def export(out_dir: str, entities: dict[str, list[dict[str, Any]]]) -> list[str]:
    target = os.path.join(out_dir, "json")
    os.makedirs(target, exist_ok=True)
    written: list[str] = []

    for name, rows in entities.items():
        path = os.path.join(target, f"{name}.json")
        clean = [clean_keys(r) for r in rows]
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(clean, fh, ensure_ascii=False, indent=1)
        written.append(path)
    return written
