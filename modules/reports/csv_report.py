"""
CSV de auditoría: correcciones aplicadas + cola de revisión humana.

Dos secciones en el mismo archivo (columna 'seccion') para que Excel pueda
filtrar por tipo. UTF-8-BOM para que Excel en Windows lo abra bien.
"""
from __future__ import annotations

import csv
from typing import Any

from modules.transformers.base import TransformResult
from modules.validators.base import ValidationReport

FIELDS = [
    "seccion", "entity_type", "external_key", "code", "field",
    "severity", "fix_class", "action", "antes", "despues", "mensaje",
]


def write_csv(
    before: ValidationReport,
    result: TransformResult,
    after: ValidationReport,
    *,
    path: str,
) -> str:
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()

        # ── 1. Correcciones automáticas aplicadas ──────────────────────
        for c in result.corrections:
            writer.writerow({
                "seccion": "AUTO_FIXED",
                "entity_type": c.entity_type,
                "external_key": c.external_key,
                "code": c.code,
                "field": c.field,
                "fix_class": "auto",
                "action": c.action,
                "antes": c.before,
                "despues": c.after,
            })

        # ── 2. Diferidos a revisión humana ─────────────────────────────
        for f in result.deferred:
            writer.writerow({
                "seccion": "MANUAL_REVIEW",
                "entity_type": f.entity_type,
                "external_key": f.external_key,
                "code": f.code,
                "field": f.field,
                "severity": f.severity,
                "fix_class": f.fix_class,
                "mensaje": f.message,
            })

    return path
