"""
Capa de validación: detecta lo que está mal sin tocar nada.

`validate()` corre todas las reglas sobre las entidades ya parseadas y devuelve
un ValidationReport con findings tipados. El readiness_score y los transformers
(Sprint 3) consumen ese report; ningún validador modifica datos.
"""
from __future__ import annotations

from modules.core.entity import MigratableEntity

from .base import Finding, ValidationReport
from .customers import validate_customers
from .products import validate_products
from .readiness_score import readiness


def validate(
    entities_by_type: dict[str, list[MigratableEntity]],
    *,
    parse_errors: dict[str, int] | None = None,
    canonical_categories: list[str] | None = None,
) -> ValidationReport:
    """Corre todas las reglas y arma el report consolidado."""
    findings: list[Finding] = []
    partners = entities_by_type.get("partner", [])
    products = entities_by_type.get("product", [])

    findings += validate_customers(partners)
    findings += validate_products(products, canonical_categories=canonical_categories)

    report = ValidationReport(
        entity_counts={
            "partner": len(partners),
            "product": len(products),
        },
        parse_errors=parse_errors or {},
        findings=findings,
    )
    report.readiness = readiness(report)
    return report
