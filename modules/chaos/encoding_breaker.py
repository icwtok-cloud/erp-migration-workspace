"""
Rompe la codificación de campos de texto (mojibake).

Simula el clásico doble-encoding: un texto UTF-8 leído como Latin-1.
"CAFÉ" → "CAFÃ‰", "NIÑO" → "NIÃ‘O". Aparece cuando alguien exportó/importó
entre sistemas con encoding mal declarado a lo largo de los años.
"""
from __future__ import annotations

import random
from typing import Any

from ._util import sample_indices, tag


def _mojibake(text: str) -> str:
    try:
        return text.encode("utf-8").decode("latin-1")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def break_encoding(
    rng: random.Random,
    records: list[dict[str, Any]],
    fields: list[str],
    pct: float,
) -> int:
    affected = 0
    for i in sample_indices(rng, len(records), pct):
        rec = records[i]
        changed = False
        for f in fields:
            val = rec.get(f)
            if val and any(ord(c) > 127 for c in val):
                rec[f] = _mojibake(val)
                changed = True
        if changed:
            tag(rec, "broken_encoding")
            affected += 1
    return affected
