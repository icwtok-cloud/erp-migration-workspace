"""
Simulador de migración Odoo (in-memory, sin instancia real).

run_migration() toma entidades limpias (salida del transformer) y simula la
importación a Odoo: crea categorías → productos → partners, en orden de
dependencia. Devuelve un MigrationAudit con origen vs. destino y errores.

La interfaz del simulador (create / search / write) imita OdooClient del
migrador real para facilitar el reemplazo por la conexión XML-RPC en v2.
"""
from __future__ import annotations

from typing import Any

from modules.core.entity import MigratableEntity
from modules.validators.base import ValidationReport

from .audit import MigrationAudit
from .execution_log import ExecutionLog
from .planner import plan
from .simulator import OdooSimulator


def run_migration(
    entities: dict[str, list[MigratableEntity]],
    *,
    categories: list[dict[str, Any]] | None = None,
    ground_truth: dict[str, Any] | None = None,
    source_system: str = "contpaqi",
) -> MigrationAudit:
    """
    Simula la importación a Odoo y devuelve el audit.

    entities: salida de TransformResult.entities (partners + products limpios)
    categories: lista de categorías canónicas del GeneratedCompany
    ground_truth: dict del GeneratedCompany.ground_truth() para medir recall
    """
    import time
    t0 = time.time()

    sim = OdooSimulator()
    log = ExecutionLog()
    ordered = plan(entities, categories=categories or [])

    for step in ordered:
        _execute_step(sim, log, step, source_system=source_system)

    audit = MigrationAudit.from_log(
        log,
        origin_entities=entities,
        duration_seconds=round(time.time() - t0, 3),
        ground_truth=ground_truth,
    )
    return audit


def _execute_step(
    sim: OdooSimulator,
    log: ExecutionLog,
    step: dict[str, Any],
    *,
    source_system: str,
) -> None:
    model = step["model"]
    entity: MigratableEntity | None = step.get("entity")
    vals = step["vals"]
    ext_id = step["external_id"]
    entity_type = step.get("entity_type", model)

    # Para recall vs. ground_truth usamos la clave bare del origen (ej. "CLI001"),
    # no el external_id completo (ej. "contpaqi.res.partner.CLI001").
    log_key = entity.external_key if entity is not None else ext_id

    try:
        existing = sim.search(model, [("external_id", "=", ext_id)])
        if existing:
            sim.write(model, existing[0], vals)
            log.record_skip(entity_type, log_key, model)
        else:
            record_id = sim.create(model, vals, ext_id)
            log.record_ok(entity_type, log_key, model, record_id)
    except ValueError as exc:
        log.record_error(entity_type, log_key, model, str(exc))
