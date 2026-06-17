"""
Parser de clientes/proveedores de CONTPAQi Comercial.

Convierte cada fila del catálogo en una MigratableEntity de tipo 'partner'.
El parser NO normaliza ni valida reglas de negocio (eso es Sprint 3/4): solo
mapea columnas de CONTPAQi a claves internas estables y reporta lo estructural
(fila sin código → no puede tener external_key → error).

Las claves internas (name, rfc, regimen_fiscal, ...) son el contrato que
consumen transformers e importers. Mantenerlas estables evita refactors aguas
abajo si CONTPAQi renombra una columna de export.
"""
from __future__ import annotations

from ..core.entity import MigratableEntity
from .base import ParseResult, make_issue, read_rows

ENTITY_TYPE = "partner"

# Encabezados de CONTPAQi → clave interna estable.
COLUMN_MAP = {
    "Codigo": "external_key",
    "RazonSocial": "name",
    "RFC": "rfc",
    "RegimenFiscal": "regimen_fiscal",
    "UsoCFDI": "uso_cfdi",
    "Calle": "calle",
    "NoExterior": "no_exterior",
    "NoInterior": "no_interior",
    "Colonia": "colonia",
    "CodigoPostal": "cp",
    "Municipio": "municipio",
    "Estado": "estado",
    "Pais": "pais",
    "Telefono": "telefono",
    "Email": "email",
    "DiasCredito": "dias_credito",
    "LimiteCredito": "limite_credito",
    "Moneda": "moneda",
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

    for idx, row in enumerate(rows, start=2):  # fila 1 = encabezado
        data = {
            internal: row.get(source, "")
            for source, internal in COLUMN_MAP.items()
        }
        external_key = data.pop("external_key", "").strip()

        if not external_key:
            result.issues.append(
                make_issue(
                    idx, "error", "Codigo",
                    f"Cliente '{data.get('name') or '(sin nombre)'}' sin "
                    "código: no se puede migrar sin clave de origen.",
                )
            )
            continue

        result.entities.append(
            MigratableEntity(
                external_key=external_key,
                entity_type=ENTITY_TYPE,
                data=data,
            )
        )

    return result
