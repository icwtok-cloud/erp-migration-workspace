"""
Validación de productos/servicios (entidades 'product').

Detecta lo que ensucia un catálogo tras años de captura: impuestos escritos de
N formas, categorías derivadas o perdidas, clave SAT faltante, encoding roto y
SKUs duplicados. Distingue categoría DERIVADA (auto-mapeable) de categoría
PERDIDA (huérfano, necesita criterio humano).
"""
from __future__ import annotations

from modules.core.entity import MigratableEntity

from .base import Finding
from .rules import has_mojibake, is_canonical_tax, is_missing_category, norm_key


def validate_products(
    entities: list[MigratableEntity],
    *,
    canonical_categories: list[str] | None = None,
) -> list[Finding]:
    # Comparamos contra el RAW canónico: "ELECTRONICA" normaliza igual que
    # "Electrónica" pero Odoo las importaría como DOS categorías distintas, así
    # que cualquier desviación del string canónico es una variante a mapear.
    canonical_raw = set(canonical_categories or [])
    findings: list[Finding] = []

    for ent in entities:
        data = ent.data
        key = ent.external_key

        # Impuesto no canónico → variante a mapear.
        tax = data.get("impuesto_raw", "")
        if not is_canonical_tax(tax):
            findings.append(Finding(
                "product", key, "tax_variant", "impuesto_raw",
                f"Impuesto '{tax or '(vacío)'}' no canónico "
                "(esperado IVA16 / IVA0 / EXENTO).",
                {"raw": tax},
            ))

        # Categoría: perdida vs derivada.
        cat = data.get("linea", "")
        if is_missing_category(cat):
            findings.append(Finding(
                "product", key, "missing_category", "linea",
                f"Producto sin categoría válida ('{cat}').",
                {"linea": cat},
            ))
        elif canonical_raw and cat not in canonical_raw:
            findings.append(Finding(
                "product", key, "category_variant", "linea",
                f"Categoría '{cat}' difiere del canónico: importaría duplicada.",
                {"linea": cat},
            ))

        # Clave SAT producto/servicio faltante.
        if not (data.get("clave_prod_serv") or "").strip():
            findings.append(Finding(
                "product", key, "missing_sat_key", "clave_prod_serv",
                "Falta ClaveProdServ (SAT).",
                {},
            ))

        # Encoding roto en nombre o categoría.
        if has_mojibake(data.get("name", "")) or has_mojibake(cat):
            findings.append(Finding(
                "product", key, "broken_encoding", "name",
                f"Encoding roto: '{data.get('name')}'.",
                {"name": data.get("name", ""), "linea": cat},
            ))

    findings += _detect_duplicate_products(entities)
    return findings


def _detect_duplicate_products(entities: list[MigratableEntity]) -> list[Finding]:
    """
    Misma referencia recargada = mismo nombre normalizado Y mismo precio.

    El nombre solo no alcanza: un catálogo tiene muchos SKUs distintos con el
    mismo nombre de display ("Aceite 1L"), cada uno con su precio. El duplicado
    real comparte además el precio exacto (continuo → colisión ~nula entre
    productos genuinamente distintos), lo que lo aísla con precisión.
    """
    groups: dict[tuple[str, str], list[MigratableEntity]] = {}
    for ent in entities:
        name = norm_key(ent.data.get("name", ""))
        if not name:
            continue
        price = (ent.data.get("precio_venta") or "").strip()
        groups.setdefault((name, price), []).append(ent)

    findings: list[Finding] = []
    for members in groups.values():
        if len(members) < 2:
            continue
        keys = [m.external_key for m in members]
        for dup in members[1:]:
            findings.append(Finding(
                "product", dup.external_key, "duplicate_product", "name",
                f"Mismo nombre y precio que {members[0].external_key} "
                f"('{dup.data.get('name')}'): posible SKU duplicada.",
                {"group": keys, "primary": members[0].external_key},
            ))
    return findings
