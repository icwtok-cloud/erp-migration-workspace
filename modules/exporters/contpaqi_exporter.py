"""
Exporta en formato CONTPAQi: pipe '|', encoding cp1252, headers en español.

Es el formato que el migrador real parsea. La salida de este exporter es un
drop-in para el parser del migrador: mismos encabezados, mismo delimitador,
mismo encoding "sucio" de Windows.
"""
from __future__ import annotations

import csv
import io
import os
from typing import Any

from ._schema import CONTPAQI_HEADERS, clean_keys

ENCODING = "cp1252"
DELIM = "|"


def export(out_dir: str, entities: dict[str, list[dict[str, Any]]]) -> list[str]:
    target = os.path.join(out_dir, "contpaqi")
    os.makedirs(target, exist_ok=True)
    written: list[str] = []

    for name, rows in entities.items():
        header_map = CONTPAQI_HEADERS.get(name)
        if not header_map:
            continue
        internal_keys = [k for k, _ in header_map]
        headers = [h for _, h in header_map]

        buf = io.StringIO()
        writer = csv.writer(buf, delimiter=DELIM, lineterminator="\r\n")
        writer.writerow(headers)
        for row in rows:
            clean = clean_keys(row)
            writer.writerow([clean.get(k, "") for k in internal_keys])

        path = os.path.join(target, f"{name}.txt")
        # cp1252 con reemplazo: si un caracter no mapea, no rompe el export.
        with open(path, "wb") as fh:
            fh.write(buf.getvalue().encode(ENCODING, errors="replace"))
        written.append(path)
    return written
