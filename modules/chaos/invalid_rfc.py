"""
Corrompe RFCs. Captura humana descuidada a lo largo de años.

Variantes reales: placeholder genérico, basura corta, literal "VACIO",
o directamente vacío.
"""
from __future__ import annotations

import random
from typing import Any

from ._util import sample_indices, tag

BAD_RFCS = ["XXXX010101AAA", "ABC123", "VACIO", "", "XAXX010101000", "0", "SIN RFC"]


def corrupt_rfc(
    rng: random.Random, customers: list[dict[str, Any]], pct: float
) -> int:
    affected = 0
    for i in sample_indices(rng, len(customers), pct):
        customers[i]["rfc"] = rng.choice(BAD_RFCS)
        tag(customers[i], "invalid_rfc")
        affected += 1
    return affected
