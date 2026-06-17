"""
Utilidades comunes de inyección de caos.

`tag` marca un registro como afectado por un tipo de caos. Ese marcador interno
(_chaos) es el ground truth para medir luego la precisión del migrador, y los
exporters lo descartan al escribir los archivos (un export real no viene
etiquetado).
"""
from __future__ import annotations

import random
from typing import Any


def tag(record: dict[str, Any], kind: str) -> None:
    record.setdefault("_chaos", [])
    if kind not in record["_chaos"]:
        record["_chaos"].append(kind)


def sample_indices(rng: random.Random, n: int, pct: float) -> list[int]:
    """Índices únicos a afectar para un porcentaje dado de una población n."""
    k = int(round(n * pct))
    if k <= 0:
        return []
    return rng.sample(range(n), min(k, n))
