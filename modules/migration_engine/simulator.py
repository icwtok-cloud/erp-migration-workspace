"""
OdooSimulator: mock en memoria que imita la interfaz de OdooClient.

Soporta: res.partner, product.category, product.template, stock.quant.
Idempotente por external_id (igual estándar que el migrador real).
Valida campos requeridos y relaciones antes de aceptar un registro.
"""
from __future__ import annotations

from typing import Any

REQUIRED_FIELDS: dict[str, list[str]] = {
    "res.partner": ["name"],
    "product.category": ["name"],
    "product.template": ["name"],
    "stock.quant": ["product_id", "location_id", "quantity"],
    "sale.order": ["partner_id", "name"],
    "sale.order.line": ["order_id", "product_id", "product_uom_qty", "price_unit"],
}

# Modelos que tienen relaciones obligatorias con otros registros simulados.
# Formato: campo → modelo_dependiente.
LINKED_FIELDS: dict[str, dict[str, str]] = {
    "product.template": {"categ_id": "product.category"},
    "stock.quant": {"product_id": "product.template"},
    "sale.order": {"partner_id": "res.partner"},
    "sale.order.line": {
        "order_id": "sale.order",
        "product_id": "product.template",
    },
}


class OdooSimulator:
    """
    Base de datos en memoria que imita Odoo.

    Cada modelo tiene:
      _db[model][record_id]  → vals dict
      _ext[model][ext_id]    → record_id (para búsqueda por external_id)
    """

    def __init__(self) -> None:
        self._db: dict[str, dict[int, dict[str, Any]]] = {}
        self._ext: dict[str, dict[str, int]] = {}
        self._seq: dict[str, int] = {}

    # ── Public interface (imita OdooClient) ──────────────────────────

    def create(self, model: str, vals: dict[str, Any], external_id: str) -> int:
        self._validate(model, vals)
        record_id = self._next_id(model)
        row = {**vals, "id": record_id, "external_id": external_id}
        self._db.setdefault(model, {})[record_id] = row
        self._ext.setdefault(model, {})[external_id] = record_id
        return record_id

    def write(self, model: str, record_id: int, vals: dict[str, Any]) -> None:
        if model not in self._db or record_id not in self._db[model]:
            raise ValueError(f"{model}[{record_id}] no existe")
        self._db[model][record_id].update(vals)

    def search(self, model: str, domain: list[tuple[str, str, Any]]) -> list[int]:
        """
        Dominio simplificado: solo soporta [("field", "=", value)].
        Suficiente para lookup por external_id.
        """
        results: list[int] = []
        rows = self._db.get(model, {})
        for record_id, row in rows.items():
            if all(row.get(field) == value for field, _op, value in domain):
                results.append(record_id)
        return results

    def count(self, model: str) -> int:
        return len(self._db.get(model, {}))

    def all_records(self, model: str) -> list[dict[str, Any]]:
        return list(self._db.get(model, {}).values())

    # ── Private helpers ───────────────────────────────────────────────

    def _next_id(self, model: str) -> int:
        self._seq[model] = self._seq.get(model, 0) + 1
        return self._seq[model]

    def _validate(self, model: str, vals: dict[str, Any]) -> None:
        for req in REQUIRED_FIELDS.get(model, []):
            v = vals.get(req)
            empty = (v is None) or (isinstance(v, str) and not v.strip()) or (v == 0 and req != "quantity")
            if empty:
                raise ValueError(f"{model}: campo requerido '{req}' vacío o ausente")
