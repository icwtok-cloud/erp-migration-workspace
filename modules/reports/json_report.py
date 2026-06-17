"""Reporte JSON completo: snapshot legible por máquina de todo el pipeline."""
from __future__ import annotations

import datetime as dt
import json
from typing import Any

from modules.transformers.base import TransformResult
from modules.validators.base import ValidationReport


def _snapshot(report: ValidationReport) -> dict[str, Any]:
    r = report.readiness
    return {
        "score": r["score"],
        "risk": r["risk"],
        "auto_fixable_pct": r["auto_fixable"],
        "manual_review_pct": r["manual_review"],
        "total_penalty": r["total_penalty"],
        "penalties_by_category": r["penalties_by_category"],
        "entity_counts": report.entity_counts,
        "parse_errors": report.parse_errors,
        "total_findings": report.total_findings,
        "findings_by_code": report.by_code(),
        "findings_by_fix_class": report.by_fix_class(),
    }


def write_json(
    before: ValidationReport,
    result: TransformResult,
    after: ValidationReport,
    *,
    meta: dict[str, Any],
    audit: Any | None,
    path: str,
) -> str:
    deferred_by_code: dict[str, int] = {}
    for f in result.deferred:
        deferred_by_code[f.code] = deferred_by_code.get(f.code, 0) + 1

    payload: dict[str, Any] = {
        "meta": {
            **meta,
            "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        },
        "before": _snapshot(before),
        "after": _snapshot(after),
        "delta": {
            "score_gain": after.readiness["score"] - before.readiness["score"],
            "findings_removed": before.total_findings - after.total_findings,
        },
        "corrections": {
            "total": result.auto_fixed,
            "by_action": result.by_action(),
            "by_code": result.by_code(),
        },
        "deferred": {
            "total": len(result.deferred),
            "by_code": dict(sorted(deferred_by_code.items(), key=lambda kv: -kv[1])),
        },
    }

    if audit is not None:
        payload["migration"] = {
            "origin_counts": audit.origin_counts,
            "migrated_counts": audit.migrated_counts,
            "skipped_counts": audit.skipped_counts,
            "error_count": len(audit.errors),
            "duration_seconds": audit.duration_seconds,
            **({"precision_recall": audit.precision_recall} if audit.precision_recall else {}),
        }

    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    return path
