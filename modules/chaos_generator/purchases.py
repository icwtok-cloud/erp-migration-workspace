"""
Compras — STUB DELIBERADO (vertical Contabilidad, diferida).

El migrador v1 ataca CONTPAQi Comercial → Odoo Ventas + Inventario. Las compras
y la contabilidad alimentan la vertical de Contabilidad (Accounting), que
decidimos posponer hasta validar mercado con Comercial. Generar pólizas y
órdenes de compra ahora sería data que el migrador todavía no puede consumir.

Cuando se active esa vertical, este módulo genera órdenes de compra coherentes
contra suppliers + products, espejando la estructura de sales.py.
"""
from __future__ import annotations

import random
from typing import Any


def generate_purchases(*_args: Any, **_kwargs: Any) -> list[dict[str, Any]]:
    """No-op hasta activar la vertical Contabilidad. Devuelve lista vacía."""
    return []
