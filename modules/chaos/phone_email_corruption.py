"""
Corrompe teléfonos y emails con los placeholders que la gente teclea de verdad.

Teléfono: "0000000000", "9999999999", "NO TIENE", vacío.
Email: "cliente@", "test.com", "N/A", "sin correo", vacío.
"""
from __future__ import annotations

import random
from typing import Any

from ._util import sample_indices, tag

BAD_PHONES = ["0000000000", "9999999999", "NO TIENE", "", "1111111111", "S/N"]
BAD_EMAILS = ["cliente@", "test.com", "N/A", "sin correo", "", "correo@correo", "x@x"]


def corrupt_phones(
    rng: random.Random, records: list[dict[str, Any]], pct: float
) -> int:
    affected = 0
    for i in sample_indices(rng, len(records), pct):
        records[i]["telefono"] = rng.choice(BAD_PHONES)
        tag(records[i], "invalid_phone")
        affected += 1
    return affected


def corrupt_emails(
    rng: random.Random, records: list[dict[str, Any]], pct: float
) -> int:
    affected = 0
    for i in sample_indices(rng, len(records), pct):
        records[i]["email"] = rng.choice(BAD_EMAILS)
        tag(records[i], "invalid_email")
        affected += 1
    return affected
