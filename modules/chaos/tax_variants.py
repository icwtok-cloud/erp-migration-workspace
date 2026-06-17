"""
Ensucia la referencia de impuesto en los productos.

El catálogo canónico tiene IVA16 / IVA0 / EXENTO. En los años, el mismo 16%
quedó escrito como "IVA 16%", "IVA16MX", "IVA GENERAL", "16", "16.00", "iva 16".
Este es EL caso que justifica transformers + mapping_profiles en el migrador:
todas esas formas deben colapsar al mismo account.tax de Odoo.
"""
from __future__ import annotations

import random
from typing import Any

from ._util import sample_indices, tag

VARIANTS = {
    "IVA16": ["IVA 16%", "IVA16MX", "IVA GENERAL", "16", "16.00", "iva 16", "I.V.A. 16"],
    "IVA0": ["IVA 0%", "0%", "TASA 0", "0.00"],
    "EXENTO": ["Exento", "EXENTO", "EX", "exento", "N/A"],
}


def vary_taxes(
    rng: random.Random, products: list[dict[str, Any]], pct: float
) -> int:
    affected = 0
    for i in sample_indices(rng, len(products), pct):
        canonical = products[i].get("impuesto")
        options = VARIANTS.get(canonical)
        if options:
            products[i]["impuesto"] = rng.choice(options)
            tag(products[i], "tax_variant")
            affected += 1
    return affected
