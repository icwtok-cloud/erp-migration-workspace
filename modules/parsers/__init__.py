"""Parse helpers: detecta y parsea archivos CONTPAQi de un directorio."""
from __future__ import annotations

import os

from modules.core.entity import MigratableEntity

from . import detector


def parse_directory(
    base_dir: str,
    filenames: tuple[str, ...] = ("customers.txt", "products.txt"),
) -> tuple[dict[str, list[MigratableEntity]], dict[str, int]]:
    """
    Parsea archivos CONTPAQi.

    Busca primero en base_dir/contpaqi/ (salida del exporter); si no existe esa
    subcarpeta, escanea todos los .txt en base_dir directamente (uploads reales).
    Devuelve (entities_by_type, parse_errors_by_type).
    """
    entities: dict[str, list[MigratableEntity]] = {"partner": [], "product": []}
    parse_errors: dict[str, int] = {"partner": 0, "product": 0}

    # Preferir subdirectorio contpaqi/ (salida del exporter).
    contpaqi_dir = os.path.join(base_dir, "contpaqi")
    if os.path.isdir(contpaqi_dir):
        candidates = [os.path.join(contpaqi_dir, f) for f in filenames]
    else:
        # Uploads: cualquier .txt en el directorio raíz.
        candidates = [
            os.path.join(base_dir, f)
            for f in os.listdir(base_dir)
            if f.endswith(".txt")
        ]

    for path in candidates:
        if not os.path.exists(path):
            continue
        result = detector.parse_file(path)
        if result is None:
            continue
        entities[result.entity_type] += result.entities
        parse_errors[result.entity_type] += result.error_count

    return entities, parse_errors
