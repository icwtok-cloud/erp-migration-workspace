"""
Exporta todas las entidades a una sola base SQLite.

Una tabla por entidad, columnas = claves internas limpias, todo como TEXT
(refleja un export plano sin tipado, como CONTPAQi). Útil para que un migrador
o un analista corra SQL sobre los datos sucios.
"""
from __future__ import annotations

import os
import sqlite3
from typing import Any

from ._schema import clean_keys


def export(out_dir: str, entities: dict[str, list[dict[str, Any]]]) -> list[str]:
    target = os.path.join(out_dir, "sqlite")
    os.makedirs(target, exist_ok=True)
    db_path = os.path.join(target, "chaos_erp.sqlite")
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        for name, rows in entities.items():
            if not rows:
                continue
            fields = list(clean_keys(rows[0]).keys())
            cols = ", ".join(f'"{f}" TEXT' for f in fields)
            conn.execute(f'CREATE TABLE "{name}" ({cols})')
            placeholders = ", ".join("?" for _ in fields)
            conn.executemany(
                f'INSERT INTO "{name}" VALUES ({placeholders})',
                [tuple(str(clean_keys(r).get(f, "")) for f in fields) for r in rows],
            )
        conn.commit()
    finally:
        conn.close()
    return [db_path]
