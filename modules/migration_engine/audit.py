"""
MigrationAudit: comparación origen vs. destino simulado.

Si hay ground_truth (cara LAB), calcula precisión/recall por tipo de caos.
Si no (cara PRODUCTO con archivo real), solo reporta counts y errores.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from modules.core.entity import MigratableEntity

from .execution_log import ExecutionLog, LogEntry


@dataclass
class MigrationAudit:
    origin_counts: dict[str, int]
    migrated_counts: dict[str, int]
    skipped_counts: dict[str, int]
    errors: list[LogEntry]
    duration_seconds: float
    precision_recall: dict[str, Any] | None = None

    @classmethod
    def from_log(
        cls,
        log: ExecutionLog,
        *,
        origin_entities: dict[str, list[MigratableEntity]],
        duration_seconds: float,
        ground_truth: dict[str, Any] | None = None,
    ) -> "MigrationAudit":
        origin_counts = {
            entity_type: len(ents)
            for entity_type, ents in origin_entities.items()
        }

        audit = cls(
            origin_counts=origin_counts,
            migrated_counts=log.ok_by_model(),
            skipped_counts=log.skip_by_entity(),
            errors=log.errors(),
            duration_seconds=duration_seconds,
            precision_recall=_compute_recall(log, ground_truth) if ground_truth else None,
        )
        return audit


def _compute_recall(
    log: ExecutionLog,
    ground_truth: dict[str, Any],
) -> dict[str, Any]:
    """
    Mide cuántos registros con caos llegaron al destino simulado.

    Para cada tipo de caos (invalid_rfc, duplicate_customers, …):
      recall = registros_con_ese_caos_que_llegaron / total_con_ese_caos

    Un registro "llegó" si tiene status ok o skip (ambos implican que el
    simulador lo procesó). Error = no migrado.
    """
    # Conjuntos de keys que llegaron vs. que erraron.
    migrated_keys: set[str] = set()
    errored_keys: set[str] = set()
    for entry in log.entries:
        if entry.status in ("ok", "skip"):
            migrated_keys.add(entry.external_key)
        else:
            errored_keys.add(entry.external_key)

    # Por tipo de caos: cuántos había y cuántos llegaron.
    recall_by_chaos: dict[str, dict[str, int]] = {}

    for entity_type in ("customers", "products"):
        for rec in ground_truth.get(entity_type, []):
            ext_key = str(rec.get("id", ""))
            for chaos_type in rec.get("chaos", []):
                bucket = recall_by_chaos.setdefault(chaos_type, {"total": 0, "migrated": 0})
                bucket["total"] += 1
                if ext_key in migrated_keys:
                    bucket["migrated"] += 1

    recall: dict[str, Any] = {}
    for chaos_type, counts in recall_by_chaos.items():
        total = counts["total"]
        mig = counts["migrated"]
        recall[chaos_type] = {
            "total": total,
            "migrated": mig,
            "recall_pct": round(mig / total * 100) if total else 0,
        }

    return recall
