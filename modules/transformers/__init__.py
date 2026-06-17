"""
Capa de corrección: aplica los arreglos determinísticos, difiere lo humano.

transform() toma las entidades parseadas y devuelve entidades NUEVAS corregidas
(MigratableEntity es inmutable: nunca muta, copia), la lista de correcciones
aplicadas y los findings que requieren criterio humano (duplicados, RFC, categoría
perdida) intactos para la cola de revisión.

Detectar (validators) y corregir (transformers) comparten las MISMAS reglas puras
de rules.py: lo que el validador marca como auto-corregible es exactamente lo que
acá se arregla, sin discrepancia posible.
"""
from __future__ import annotations

from modules.core.entity import MigratableEntity
from modules.validators.base import FIX_MANUAL, Finding, ValidationReport

from .base import TransformResult
from .customers import fix_customers
from .mappings import CategoryMap, build_tax_map
from .products import fix_products


def transform(
    entities_by_type: dict[str, list[MigratableEntity]],
    report: ValidationReport,
    *,
    canonical_categories: list[str] | None = None,
) -> TransformResult:
    """Aplica auto-fixes y separa lo que queda para revisión humana."""
    tax_map = build_tax_map()
    cat_map = CategoryMap(canonical_categories or [])

    partners, partner_corr = fix_customers(entities_by_type.get("partner", []))
    products, product_corr = fix_products(
        entities_by_type.get("product", []), tax_map=tax_map, cat_map=cat_map
    )

    deferred: list[Finding] = [f for f in report.findings if f.fix_class == FIX_MANUAL]

    return TransformResult(
        entities={"partner": partners, "product": products},
        corrections=partner_corr + product_corr,
        deferred=deferred,
    )
