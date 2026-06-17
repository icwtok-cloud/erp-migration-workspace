"""
Estándar de entidad migrable del sistema.

Decisión de día 1 (no se difiere al importer): TODA entidad que pase por el
pipeline parsers → transformers → importers lleva `external_key` y
`source_system`. De esto dependen el upsert, la idempotencia, la auditoría,
los reintentos y un futuro rollback. Definirlo después obligaría a refactorizar
parsers, transformers e importers.

`external_key` es la identidad estable del registro en el sistema de origen
(p. ej. el código de cliente "CLI00045" o la clave de producto en CONTPAQi).
Se usa como `external_id` para hacer upsert idempotente contra Odoo.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# Sistema de origen del MVP. Cuando sumemos CONTPAQi Contabilidad u otro
# origen, este valor distingue de dónde vino cada registro.
SOURCE_CONTPAQI_COMERCIAL = "contpaqi_comercial"


@dataclass(frozen=True)
class MigratableEntity:
    """
    Unidad mínima que viaja por el pipeline.

    - external_key: identidad estable en el sistema de origen (obligatoria).
    - source_system: de dónde proviene (default: CONTPAQi Comercial).
    - entity_type: modelo lógico ("partner", "product", ...).
    - data: payload ya normalizado, listo para mapear a campos de Odoo.
    """

    external_key: str
    entity_type: str
    data: dict[str, Any] = field(default_factory=dict)
    source_system: str = SOURCE_CONTPAQI_COMERCIAL

    def __post_init__(self) -> None:
        if not self.external_key or not str(self.external_key).strip():
            raise ValueError(
                f"external_key vacía para entidad '{self.entity_type}': "
                "toda entidad migrable necesita una clave de origen estable."
            )

    @property
    def external_id(self) -> str:
        """
        Clave compuesta única usada como `external_id` en Odoo.

        Combina origen + tipo + clave para que dos sistemas distintos no
        colisionen al migrar contra la misma instancia.
        """
        return f"{self.source_system}.{self.entity_type}.{self.external_key}"
