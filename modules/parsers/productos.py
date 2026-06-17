"""
Parser de productos/servicios de CONTPAQi Comercial.

Convierte cada fila del catálogo en una MigratableEntity de tipo 'product'.
Igual que el parser de clientes: mapea columnas a claves internas estables y
solo reporta lo estructural. La normalización del impuesto (IVA16 / IVA 16% /
16 / Exento...) es trabajo de transformers + mapping_profiles, NO de acá: el
parser preserva el valor crudo en data['impuesto_raw'] para no perder información.
"""
from __future__ import annotations

from ..core.entity import MigratableEntity
from .base import ParseResult, make_issue, read_rows

ENTITY_TYPE = "product"

COLUMN_MAP = {
    "Codigo": "external_key",
    "Descripcion": "name",
    "ClaveProdServ": "clave_prod_serv",
    "ClaveUnidad": "clave_unidad",
    "UnidadMedida": "unidad_medida",
    "PrecioVenta": "precio_venta",
    "Costo": "costo",
    "Impuesto": "impuesto_raw",
    "Linea": "linea",
    "ControlExistencias": "control_existencias",
    "ExistenciaInicial": "existencia_inicial",
}


def parse(path: str) -> ParseResult:
    headers, rows, encoding, delimiter = read_rows(path)
    result = ParseResult(
        entity_type=ENTITY_TYPE,
        source_file=path,
        encoding=encoding,
        delimiter=delimiter,
        headers=headers,
    )

    for idx, row in enumerate(rows, start=2):
        data = {
            internal: row.get(source, "")
            for source, internal in COLUMN_MAP.items()
        }
        external_key = data.pop("external_key", "").strip()

        if not external_key:
            result.issues.append(
                make_issue(
                    idx, "error", "Codigo",
                    f"Producto '{data.get('name') or '(sin nombre)'}' sin "
                    "código: no se puede migrar sin clave de origen.",
                )
            )
            continue

        # Aviso estructural barato: clave SAT vacía. El detalle fino lo
        # profundiza el validator; acá solo lo marcamos.
        if not data.get("clave_prod_serv"):
            result.issues.append(
                make_issue(
                    idx, "warning", "ClaveProdServ",
                    f"Producto '{external_key}' sin clave SAT de "
                    "producto/servicio.",
                )
            )

        result.entities.append(
            MigratableEntity(
                external_key=external_key,
                entity_type=ENTITY_TYPE,
                data=data,
            )
        )

    return result
