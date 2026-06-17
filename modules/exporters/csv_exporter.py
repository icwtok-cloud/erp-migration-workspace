"""
Exporta cada entidad a un CSV limpio (UTF-8), una entidad por archivo.

A diferencia del contpaqi_exporter, este usa las claves internas tal cual y
UTF-8: pensado para inspección y para alimentar otras herramientas, no para
simular el export sucio de CONTPAQi.
"""
from __future__ import annotations

import csv
import os
from typing import Any

from ._schema import clean_keys


def export(out_dir: str, entities: dict[str, list[dict[str, Any]]]) -> list[str]:
    target = os.path.join(out_dir, "csv")
    os.makedirs(target, exist_ok=True)
    written: list[str] = []

    for name, rows in entities.items():
        if not rows:
            continue
        fields = list(clean_keys(rows[0]).keys())
        path = os.path.join(target, f"{name}.csv")
        with open(path, "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow(clean_keys(row))
        written.append(path)
    return written
