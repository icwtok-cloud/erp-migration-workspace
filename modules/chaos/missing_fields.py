"""
Vacía campos que deberían estar presentes.

Dos niveles:
- Campos opcionales en blanco (colonia, teléfono, email): ruido tolerable.
- Código en blanco en una fracción chica: error DURO, porque el código es la
  clave de origen (external_key). Garantiza que el dataset tenga registros
  imposibles de migrar, que el validador debe rechazar.
"""
from __future__ import annotations

import random
from typing import Any

from ._util import sample_indices, tag

OPTIONAL_FIELDS = ["colonia", "no_interior", "uso_cfdi"]


def blank_optional(
    rng: random.Random, records: list[dict[str, Any]], pct: float
) -> int:
    affected = 0
    for i in sample_indices(rng, len(records), pct):
        field = rng.choice(OPTIONAL_FIELDS)
        if field in records[i]:
            records[i][field] = ""
            tag(records[i], "missing_field")
            affected += 1
    return affected


def blank_code(
    rng: random.Random, records: list[dict[str, Any]], count: int
) -> int:
    """Vacía el código en `count` registros → error duro garantizado."""
    n = len(records)
    if n == 0:
        return 0
    for i in rng.sample(range(n), min(count, n)):
        records[i]["code"] = ""
        tag(records[i], "missing_code")
    return min(count, n)
