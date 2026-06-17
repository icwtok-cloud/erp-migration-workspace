"""
Migration Readiness Score (0-100).

Score = 100 − Σ penalizaciones. Cada penalización = peso de la categoría ×
proporción de registros afectados (afectados / total de su entidad). Determinístico
y monótono: más caos → menos score. Los pesos viven en ISSUE_SPEC (base.py).

auto_fixable / manual_review NO se inventan: salen del conteo real de findings
por clase de fix. Si el dataset tiene muchos duplicados y RFC inválidos (que
necesitan criterio humano), el % auto baja — y eso es exactamente lo que el Lab
existe para medir con honestidad.
"""
from __future__ import annotations

from typing import Any

from .base import FIX_AUTO, FIX_MANUAL, ValidationReport, spec

# Penalización por filas imposibles de migrar (sin código de origen).
UNMIGRATABLE_WEIGHT = 25.0

RISK_LOW = 85
RISK_MEDIUM = 60


def _risk(score: int) -> str:
    if score >= RISK_LOW:
        return "low"
    if score >= RISK_MEDIUM:
        return "medium"
    return "high"


def readiness(report: ValidationReport) -> dict[str, Any]:
    counts = report.entity_counts
    total_entities = sum(counts.values()) or 1

    # Penalización por categoría, usando el denominador de su propia entidad.
    grouped: dict[tuple[str, str], int] = {}
    for f in report.findings:
        grouped[(f.entity_type, f.code)] = grouped.get((f.entity_type, f.code), 0) + 1

    penalties_by_category: dict[str, float] = {}
    total_penalty = 0.0
    for (entity_type, code), n in grouped.items():
        denom = counts.get(entity_type, 0) or 1
        weight = spec(code)[2]
        points = weight * min(n / denom, 1.0)
        penalties_by_category[code] = round(
            penalties_by_category.get(code, 0.0) + points, 2
        )
        total_penalty += points

    # Filas no parseables (código de origen vacío) = imposibles de migrar.
    parse_errors = sum(report.parse_errors.values())
    if parse_errors:
        prop = parse_errors / (total_entities + parse_errors)
        pts = UNMIGRATABLE_WEIGHT * prop
        penalties_by_category["unmigratable"] = round(pts, 2)
        total_penalty += pts

    score = max(0, min(100, round(100 - total_penalty)))

    fix_split = report.by_fix_class()
    actionable = fix_split[FIX_AUTO] + fix_split[FIX_MANUAL]
    if actionable:
        auto_pct = round(fix_split[FIX_AUTO] / actionable * 100)
    else:
        auto_pct = 100

    return {
        "score": score,
        "risk": _risk(score),
        "auto_fixable": auto_pct,
        "manual_review": 100 - auto_pct,
        "total_penalty": round(total_penalty, 2),
        "penalties_by_category": dict(
            sorted(penalties_by_category.items(), key=lambda kv: -kv[1])
        ),
        "findings_by_fix_class": fix_split,
        "unmigratable_rows": parse_errors,
    }
