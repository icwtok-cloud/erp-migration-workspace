"""
Movimientos de inventario coherentes.

Cada movimiento apunta a un producto existente con control de existencias.
Fechas dentro de la ventana de vida de la empresa. Los servicios (sin stock)
se excluyen: no tendría sentido un movimiento de inventario sobre un flete.
"""
from __future__ import annotations

import datetime as dt
import random
from typing import Any

TIPOS = ["entrada", "salida", "ajuste"]


def generate_inventory(
    rng: random.Random,
    products: list[dict[str, Any]],
    founded: dt.date,
    n: int,
) -> list[dict[str, Any]]:
    stockable = [p for p in products if p["control_existencias"] == "Si"]
    if not stockable:
        return []
    span_days = max((dt.date.today() - founded).days, 1)

    movs: list[dict[str, Any]] = []
    for idx in range(1, n + 1):
        prod = rng.choice(stockable)
        fecha = founded + dt.timedelta(days=rng.randint(0, span_days))
        tipo = rng.choices(TIPOS, weights=[40, 50, 10])[0]
        cantidad = rng.randint(1, 200)
        movs.append({
            "id": f"MOV{idx:07d}",
            "fecha": fecha.isoformat(),
            "product_code": prod["code"],
            "tipo": tipo,
            "cantidad": str(cantidad if tipo != "salida" else -cantidad),
            "costo_unitario": prod["costo"],
        })
    return movs
