"""
Inyecta duplicados — el caos #1 de toda migración real.

Clientes: el mismo negocio re-registrado con variantes del nombre
("COMERCIAL ACME SA DE CV" / "Comercial Acme S.A. de C.V." / "Comercial Acme").
Productos: la misma SKU con separadores distintos ("TV50" / "TV-50" / "TV 50").

Los duplicados se AGREGAN (un CONTPAQi real tiene más filas que clientes
distintos). Cada copia queda marcada como duplicado y apunta al original.
"""
from __future__ import annotations

import random
from typing import Any

from ._util import sample_indices, tag


def _name_variant(rng: random.Random, name: str) -> str:
    funcs = [
        lambda s: s.upper(),
        lambda s: s.replace("S.A. de C.V.", "SA de CV").replace("S. de R.L.", "S de RL"),
        lambda s: s.replace("SA de CV", "S.A. de C.V."),
        lambda s: s.split(",")[0].split(" SA")[0].strip(),  # recorta sufijo
        lambda s: s.replace(".", "").replace(",", ""),
        lambda s: s.title(),
    ]
    return rng.choice(funcs)(name) or name


def _code_variant(rng: random.Random, code: str) -> str:
    digits = "".join(c for c in code if c.isdigit())
    prefix = "".join(c for c in code if c.isalpha())
    sep = rng.choice(["-", " ", ""])
    return f"{prefix}{sep}{digits}"


def inject_customer_duplicates(
    rng: random.Random, customers: list[dict[str, Any]], pct: float
) -> int:
    base_n = len(customers)
    dupes: list[dict[str, Any]] = []
    for i in sample_indices(rng, base_n, pct):
        original = customers[i]
        copy = dict(original)
        copy.pop("_chaos", None)
        copy["code"] = original["code"] + rng.choice(["B", "-2", "DUP"])
        copy["razon_social"] = _name_variant(rng, original["razon_social"])
        tag(copy, "duplicate_customer")
        copy["_dup_of"] = original["code"]
        dupes.append(copy)
    customers.extend(dupes)
    return len(dupes)


def inject_product_duplicates(
    rng: random.Random, products: list[dict[str, Any]], pct: float
) -> int:
    base_n = len(products)
    dupes: list[dict[str, Any]] = []
    for i in sample_indices(rng, base_n, pct):
        original = products[i]
        copy = dict(original)
        copy.pop("_chaos", None)
        copy["code"] = _code_variant(rng, original["code"]) + rng.choice(["B", "2", ""])
        # Variante de descripción con separador distinto.
        copy["descripcion"] = original["descripcion"].replace(" ", rng.choice([" ", "-", ""]), 1)
        tag(copy, "duplicate_product")
        copy["_dup_of"] = original["code"]
        dupes.append(copy)
    products.extend(dupes)
    return len(dupes)
