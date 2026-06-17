"""
Categorías canónicas tomadas del perfil activo.

Cada categoría arranca limpia (un nombre, una forma). El caos de category_drift
genera después las variantes sucias por las que un producto del mismo rubro
queda asignado a "Electronica", "Electrónica" y "ELECTRONICA" a la vez.
"""
from __future__ import annotations

from typing import Any


def generate_categories(profile: dict[str, Any]) -> list[dict[str, Any]]:
    cats = profile.get("categories", [])
    return [
        {"code": f"CAT{idx:03d}", "name": name}
        for idx, name in enumerate(cats, start=1)
    ]
