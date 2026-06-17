"""
Ventas históricas coherentes.

Cada línea de venta apunta a un cliente existente, un producto existente y el
impuesto que ese producto declara. Esta es la integridad referencial que el
caos de corrupt_sales romperá en un 2% (referencias a IDs inexistentes).
"""
from __future__ import annotations

import datetime as dt
import random
from typing import Any


def generate_sales(
    rng: random.Random,
    customers: list[dict[str, Any]],
    products: list[dict[str, Any]],
    founded: dt.date,
    n: int,
) -> list[dict[str, Any]]:
    if not customers or not products:
        return []
    span_days = max((dt.date.today() - founded).days, 1)

    sales: list[dict[str, Any]] = []
    for idx in range(1, n + 1):
        cli = rng.choice(customers)
        prod = rng.choice(products)
        fecha = founded + dt.timedelta(days=rng.randint(0, span_days))
        cantidad = rng.randint(1, 50)
        precio = float(prod["precio_venta"])
        total = round(precio * cantidad, 2)
        sales.append({
            "folio": f"VTA{idx:07d}",
            "fecha": fecha.isoformat(),
            "customer_code": cli["code"],
            "product_code": prod["code"],
            "cantidad": str(cantidad),
            "precio_unitario": f"{precio:.2f}",
            "impuesto": prod["impuesto"],
            "total": f"{total:.2f}",
        })
    return sales
