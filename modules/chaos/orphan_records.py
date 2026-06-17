"""
Rompe integridad referencial: huérfanos y referencias colgadas.

- Productos sin categoría (5%): la categoría quedó vacía o apunta a una que ya
  no existe.
- Ventas corruptas (2%): apuntan a un cliente o producto inexistente, como pasa
  cuando se borró el maestro pero quedó el histórico.
"""
from __future__ import annotations

import random
from typing import Any

from ._util import sample_indices, tag


def orphan_products(
    rng: random.Random, products: list[dict[str, Any]], pct: float
) -> int:
    affected = 0
    for i in sample_indices(rng, len(products), pct):
        products[i]["categoria"] = rng.choice(["", "CATEGORIA BORRADA", "0"])
        products[i]["categoria_code"] = ""
        tag(products[i], "orphan_product")
        affected += 1
    return affected


def corrupt_sales(
    rng: random.Random, sales: list[dict[str, Any]], pct: float
) -> int:
    affected = 0
    for i in sample_indices(rng, len(sales), pct):
        if rng.random() < 0.5:
            sales[i]["customer_code"] = f"CLI{rng.randint(90000, 99999)}"  # inexistente
        else:
            sales[i]["product_code"] = f"PROD{rng.randint(90000, 99999)}"  # inexistente
        tag(sales[i], "corrupt_sale")
        affected += 1
    return affected
