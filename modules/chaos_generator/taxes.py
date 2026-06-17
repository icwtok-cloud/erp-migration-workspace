"""
Catálogo canónico de impuestos.

Son las formas "correctas". El caos de tax_variants después ensucia la
referencia en los productos (IVA16 → IVA 16% / IVA16MX / IVA GENERAL), pero
este catálogo queda como la verdad contra la cual un transformer debe mapear.
"""
from __future__ import annotations

from typing import Any

CANONICAL_TAXES: list[dict[str, Any]] = [
    {"code": "IVA16", "name": "IVA 16%", "rate": 16.0, "kind": "iva"},
    {"code": "IVA0", "name": "IVA 0%", "rate": 0.0, "kind": "iva"},
    {"code": "EXENTO", "name": "Exento", "rate": 0.0, "kind": "exento"},
]


def generate_taxes() -> list[dict[str, Any]]:
    return [dict(t) for t in CANONICAL_TAXES]
