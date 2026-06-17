"""
Planner: determina el orden de migración y construye los steps.

Orden de dependencias:
  1. product.category  (no depende de nada)
  2. res.partner       (no depende de categorías ni productos)
  3. product.template  (depende de product.category)

Cada step es un dict listo para OdooSimulator.create():
  { model, external_id, entity_type, vals, entity }
"""
from __future__ import annotations

from typing import Any

from modules.core.entity import MigratableEntity

# Claves internas (salida del parser) → campos Odoo.
PARTNER_MAP = {
    "name": "name",           # ← RazonSocial ya mapeado por el parser
    "rfc": "vat",
    "email": "email",
    "telefono": "phone",
    "calle": "street",
    "colonia": "street2",
    "municipio": "city",
    "cp": "zip",
    "estado": "state_name",
}

PRODUCT_MAP = {
    "name": "name",           # ← Descripcion ya mapeado por el parser
    "precio_venta": "list_price",
    "unidad_medida": "uom_name",
    "impuesto_raw": "tax_name",
}


def plan(
    entities: dict[str, list[MigratableEntity]],
    *,
    categories: list[dict[str, Any]],
    source_system: str = "contpaqi",
) -> list[dict[str, Any]]:
    """Devuelve lista ordenada de steps listos para ejecutar."""
    steps: list[dict[str, Any]] = []

    # 1. Categorías de producto (desde la lista canónica, no desde entities).
    for cat in categories:
        name = (cat.get("name") or "").strip()
        if not name:
            continue
        ext_id = f"{source_system}.product.category.{_slug(name)}"
        steps.append({
            "model": "product.category",
            "entity_type": "category",
            "external_id": ext_id,
            "vals": {"name": name},
            "entity": None,
        })

    # 2. Partners (clientes / proveedores).
    for ent in entities.get("partner", []):
        d = ent.data
        name = (d.get("name") or "").strip()
        if not name:
            continue
        vals: dict[str, Any] = {}
        for src, dst in PARTNER_MAP.items():
            v = (d.get(src) or "").strip()
            if v:
                vals[dst] = v
        vals["customer_rank"] = 1

        ext_id = f"{source_system}.res.partner.{ent.external_key}"
        steps.append({
            "model": "res.partner",
            "entity_type": "partner",
            "external_id": ext_id,
            "vals": vals,
            "entity": ent,
        })

    # 3. Productos (dependen de categoría ya creada).
    for ent in entities.get("product", []):
        d = ent.data
        name = (d.get("name") or d.get("descripcion") or "").strip()
        if not name:
            continue

        cat_name = (d.get("linea") or "").strip()
        cat_ext_id = f"{source_system}.product.category.{_slug(cat_name)}" if cat_name else None

        vals = {"name": name}
        code = (d.get("clave") or "").strip()
        if code:
            vals["default_code"] = code
        try:
            vals["list_price"] = float(d.get("precio_venta") or 0)
        except (ValueError, TypeError):
            pass
        if cat_ext_id:
            vals["categ_id"] = cat_ext_id  # se resuelve a record_id en el executor

        ext_id = f"{source_system}.product.template.{ent.external_key}"
        steps.append({
            "model": "product.template",
            "entity_type": "product",
            "external_id": ext_id,
            "vals": vals,
            "entity": ent,
        })

    return steps


def _slug(text: str) -> str:
    """Slug simple para usar en external_id."""
    import re
    return re.sub(r"[^a-z0-9_]", "_", text.lower().strip())[:64]
