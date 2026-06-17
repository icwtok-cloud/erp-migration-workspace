"""
Deriva los nombres de categoría: el mismo rubro escrito de N formas.

"Electrónica" termina coexistiendo como "Electronica", "ELECTRONICA" y
"Electrónica General" porque distintas personas la cargaron a lo largo de años.
El migrador debe colapsar todas a una sola categoría canónica en Odoo.
"""
from __future__ import annotations

import random
import unicodedata
from typing import Any

from ._util import sample_indices, tag


def _strip_accents(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text)
        if unicodedata.category(c) != "Mn"
    )


def _drift(rng: random.Random, name: str) -> str:
    variants = [
        _strip_accents(name),          # Electronica
        name.upper(),                  # ELECTRÓNICA
        _strip_accents(name).upper(),  # ELECTRONICA
        f"{name} General",             # Electrónica General
        name.lower(),                  # electrónica
    ]
    return rng.choice(variants)


def drift_categories(
    rng: random.Random, products: list[dict[str, Any]], pct: float
) -> int:
    affected = 0
    for i in sample_indices(rng, len(products), pct):
        cat = products[i].get("categoria")
        if cat:
            products[i]["categoria"] = _drift(rng, cat)
            tag(products[i], "category_drift")
            affected += 1
    return affected
