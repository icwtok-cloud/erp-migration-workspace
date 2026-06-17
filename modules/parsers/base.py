"""
Lectura base de archivos de catálogo CONTPAQi.

Resuelve los dos problemas estructurales de todo export real antes de que
cualquier parser concreto vea una fila:

  1. Encoding: CONTPAQi en Windows produce cp1252, no UTF-8. Intentamos UTF-8
     estricto y, si falla, caemos a cp1252 (que decodifica casi cualquier byte).
  2. Delimitador: '|', ',', tab o ';'. Lo inferimos contando candidatos en la
     línea de encabezado y eligiendo el de mayor frecuencia.

El parser concreto recibe filas ya como dicts {columna: valor} y se ocupa solo
del mapeo semántico, no de la mecánica del archivo.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from typing import Any

from ..core.entity import MigratableEntity

# Candidatos de delimitador, en orden de preferencia ante empate.
DELIMITER_CANDIDATES = ("|", "\t", ";", ",")


@dataclass
class ParseResult:
    """
    Resultado de parsear un archivo de catálogo.

    - entities: filas que se convirtieron en MigratableEntity (tienen código).
    - issues: filas que no pudieron convertirse (p. ej. sin código) o avisos
      detectados ya en el parseo. Cada issue es {row, level, field, message}.
      El validator (Sprint 3) profundiza; el parser solo reporta lo estructural.
    """

    entity_type: str
    source_file: str
    encoding: str
    delimiter: str
    headers: list[str] = field(default_factory=list)
    entities: list[MigratableEntity] = field(default_factory=list)
    issues: list[dict[str, Any]] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.entities)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.get("level") == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.get("level") == "warning")


def detect_encoding(path: str) -> str:
    """UTF-8 si decodifica limpio; si no, cp1252 (lo típico de CONTPAQi)."""
    with open(path, "rb") as fh:
        raw = fh.read()
    try:
        raw.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        return "cp1252"


def detect_delimiter(header_line: str) -> str:
    """Delimitador más frecuente en el encabezado, entre los candidatos."""
    best = max(
        DELIMITER_CANDIDATES,
        key=lambda d: header_line.count(d),
    )
    # Si ninguno aparece, asumimos coma (CSV por defecto).
    return best if header_line.count(best) > 0 else ","


def read_rows(path: str) -> tuple[list[str], list[dict[str, str]], str, str]:
    """
    Lee el archivo y devuelve (headers, filas-como-dict, encoding, delimitador).

    Cada fila es un dict {encabezado: valor}. Valores con espacios se recortan.
    """
    encoding = detect_encoding(path)
    with open(path, encoding=encoding, newline="") as fh:
        first_line = fh.readline()
        delimiter = detect_delimiter(first_line)
        fh.seek(0)
        reader = csv.DictReader(fh, delimiter=delimiter)
        headers = [h.strip() for h in (reader.fieldnames or [])]
        rows: list[dict[str, str]] = []
        for raw_row in reader:
            rows.append(
                {
                    (k.strip() if k else k): (v.strip() if v else "")
                    for k, v in raw_row.items()
                }
            )
    return headers, rows, encoding, delimiter


def make_issue(
    row_number: int,
    level: str,
    field_name: str,
    message: str,
) -> dict[str, Any]:
    """Construye un issue uniforme. level ∈ {'error', 'warning'}."""
    return {
        "row": row_number,
        "level": level,
        "field": field_name,
        "message": message,
    }
