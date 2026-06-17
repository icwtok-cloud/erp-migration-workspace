"""
Genera productos coherentes a partir de las plantillas del perfil.

Cada producto referencia una categoría existente y un impuesto canónico
(IVA16 por defecto; exento si su categoría está en exempt_categories). Esa
coherencia referencial es la que el caos romperá después de forma medible.
"""
from __future__ import annotations

import random
from typing import Any

# Claves SAT ClaveProdServ por rubro (muestras reales del catálogo SAT).
SAT_KEYS = [
    "50202301", "50202201", "50161900", "50161800", "50221300",
    "50202100", "53131600", "14111700", "78101800", "50201700",
    "50131600", "24111800", "50181900", "81111800", "50151500",
]
# ClaveUnidad SAT → unidad de medida legible.
UNITS = [
    ("H87", "Pieza"), ("KGM", "Kilogramo"), ("LTR", "Litro"),
    ("XBX", "Caja"), ("E48", "Servicio"), ("MTR", "Metro"),
]


def _price(rng: random.Random) -> tuple[float, float]:
    cost = round(rng.uniform(5, 1800), 2)
    margin = rng.uniform(1.25, 1.9)
    return round(cost * margin, 2), cost


def generate_products(
    rng: random.Random,
    profile: dict[str, Any],
    categories: list[dict[str, Any]],
    n: int,
) -> list[dict[str, Any]]:
    templates: dict[str, list[str]] = profile.get("product_templates", {})
    presentations: list[str] = profile.get("presentations", ["Unidad"])
    exempt = set(profile.get("exempt_categories", []))
    default_tax = profile.get("default_tax", "IVA16")
    cat_by_name = {c["name"]: c for c in categories}
    cat_names = [c["name"] for c in categories]

    products: list[dict[str, Any]] = []
    for idx in range(1, n + 1):
        cat_name = rng.choice(cat_names)
        cat = cat_by_name[cat_name]
        base_list = templates.get(cat_name) or [cat_name]
        base = rng.choice(base_list)
        pres = rng.choice(presentations)
        clave_unidad, unidad = rng.choice(UNITS)
        precio, costo = _price(rng)
        is_service = unidad == "Servicio"
        tax = "EXENTO" if cat_name in exempt else default_tax

        products.append({
            "code": f"PROD{idx:05d}",
            "descripcion": f"{base} {pres}".strip(),
            "clave_prod_serv": rng.choice(SAT_KEYS),
            "clave_unidad": clave_unidad,
            "unidad_medida": unidad,
            "precio_venta": f"{precio:.2f}",
            "costo": f"{costo:.2f}",
            "impuesto": tax,
            "categoria": cat["name"],
            "categoria_code": cat["code"],
            "control_existencias": "No" if is_service else "Si",
            "existencia_inicial": "0" if is_service else str(rng.randint(0, 5000)),
        })
    return products
