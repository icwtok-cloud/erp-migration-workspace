"""
Modelo de hallazgos y reporte de validación.

ISSUE_SPEC es la tabla maestra: cada tipo de problema declara una vez su
severidad, si es auto-corregible o necesita un humano, y cuánto pesa en el
readiness score. Validadores, score y reportes leen de acá → consistencia.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# Clases de corrección.
FIX_AUTO = "auto"      # transformación determinística (Sprint 3 la aplica sola)
FIX_MANUAL = "manual"  # requiere criterio humano (merge, RFC fiscal, categoría)

# Severidades.
SEV_ERROR = "error"      # bloquea o degrada la migración
SEV_WARNING = "warning"  # migra, pero sucio
SEV_INFO = "info"        # cosmético

# Tabla maestra: code → (severidad, clase de fix, peso en el score).
# El peso es el MÁXIMO de puntos que esa categoría resta al 100% de prevalencia;
# la penalización real = peso × (afectados / total de su entidad).
#
# Calibración: los problemas ESTRUCTURALES y FISCALES (duplicados, RFC, categoría
# perdida) pesan más que los COSMÉTICOS (email, teléfono, encoding), porque cada
# duplicado es una decisión de merge y cada RFC roto es riesgo fiscal —
# independientemente de qué % del archivo representen.
ISSUE_SPEC: dict[str, tuple[str, str, float]] = {
    # Clientes / proveedores
    "invalid_rfc":       (SEV_ERROR,   FIX_MANUAL, 30.0),
    "rfc_placeholder":   (SEV_WARNING, FIX_MANUAL, 8.0),
    "duplicate_partner": (SEV_ERROR,   FIX_MANUAL, 45.0),
    "invalid_email":     (SEV_WARNING, FIX_AUTO,   6.0),
    "invalid_phone":     (SEV_WARNING, FIX_AUTO,   4.0),
    "missing_field":     (SEV_INFO,    FIX_AUTO,   1.0),
    # Productos
    "tax_variant":       (SEV_WARNING, FIX_AUTO,   18.0),
    "category_variant":  (SEV_WARNING, FIX_AUTO,   16.0),
    "missing_category":  (SEV_ERROR,   FIX_MANUAL, 22.0),
    "missing_sat_key":   (SEV_WARNING, FIX_MANUAL, 6.0),
    "duplicate_product": (SEV_ERROR,   FIX_MANUAL, 40.0),
    # Transversal
    "broken_encoding":   (SEV_WARNING, FIX_AUTO,   5.0),
}


def spec(code: str) -> tuple[str, str, float]:
    """Devuelve (severidad, fix_class, peso) para un code; default conservador."""
    return ISSUE_SPEC.get(code, (SEV_WARNING, FIX_MANUAL, 5.0))


@dataclass(frozen=True)
class Finding:
    """Un problema detectado en un registro concreto (inmutable)."""

    entity_type: str        # "partner" | "product"
    external_key: str       # registro afectado ("" si es agregado)
    code: str               # clave en ISSUE_SPEC
    field: str              # campo afectado
    message: str            # explicación legible
    detail: dict[str, Any] = field(default_factory=dict)

    @property
    def severity(self) -> str:
        return spec(self.code)[0]

    @property
    def fix_class(self) -> str:
        return spec(self.code)[1]


@dataclass
class ValidationReport:
    """Resultado consolidado de validar un dataset."""

    entity_counts: dict[str, int]
    parse_errors: dict[str, int]
    findings: list[Finding] = field(default_factory=list)
    readiness: dict[str, Any] = field(default_factory=dict)

    def by_code(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for f in self.findings:
            out[f.code] = out.get(f.code, 0) + 1
        return out

    def by_fix_class(self) -> dict[str, int]:
        out = {FIX_AUTO: 0, FIX_MANUAL: 0}
        for f in self.findings:
            out[f.fix_class] = out.get(f.fix_class, 0) + 1
        return out

    @property
    def total_findings(self) -> int:
        return len(self.findings)
