"""
Modelo de corrección aplicada.

Cada Correction es una transformación auditable: qué registro, qué campo, valor
antes/después y qué acción. La auditoría (Sprint 4) las consume; el partner ve
exactamente qué tocó la máquina y qué no.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from modules.core.entity import MigratableEntity
from modules.validators.base import Finding

# Acciones de corrección.
ACT_NORMALIZED = "normalized"  # trim / minúsculas / dígitos
ACT_MAPPED = "mapped"          # variante → canónico (impuesto, categoría)
ACT_REPAIRED = "repaired"      # encoding reparado
ACT_BLANKED = "blanked"        # basura irrecuperable → vacío (Odoo lo acepta)


@dataclass(frozen=True)
class Correction:
    """Una corrección concreta, auditable."""

    entity_type: str
    external_key: str
    field: str
    code: str       # issue que resuelve (coincide con Finding.code)
    action: str
    before: str
    after: str


@dataclass
class TransformResult:
    """Salida de la corrección: datos limpios + bitácora + diferidos."""

    entities: dict[str, list[MigratableEntity]]
    corrections: list[Correction] = field(default_factory=list)
    deferred: list[Finding] = field(default_factory=list)

    @property
    def auto_fixed(self) -> int:
        return len(self.corrections)

    def by_action(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for c in self.corrections:
            out[c.action] = out.get(c.action, 0) + 1
        return out

    def by_code(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for c in self.corrections:
            out[c.code] = out.get(c.code, 0) + 1
        return out
