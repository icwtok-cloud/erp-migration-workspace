"""
Mapeos canónicos: la inteligencia de "todas estas formas son la misma cosa".

Impuestos: IVA 16% / IVA16MX / 16 / I.V.A. 16 → IVA16. Categorías: Electronica /
ELECTRÓNICA / Electrónica General → Electrónica. Es lo que un transformer necesita
para colapsar años de captura inconsistente a un único valor que Odoo entiende.

Hoy declarativo en código; el destino es leerlo de mapping_profiles/*.yaml para
que cada cliente tenga su perfil sin tocar el motor.
"""
from __future__ import annotations

from collections.abc import Callable

from modules.validators.rules import norm_key

# Sinónimos canónicos de impuesto (canónico → formas sucias vistas).
TAX_SYNONYMS: dict[str, list[str]] = {
    "IVA16": ["IVA 16%", "IVA16MX", "IVA GENERAL", "16", "16.00", "IVA 16", "I.V.A. 16"],
    "IVA0": ["IVA 0%", "0%", "TASA 0", "0.00"],
    "EXENTO": ["EXENTO", "EX", "N/A", "EXENTA"],
}


def build_tax_map() -> Callable[[str], str | None]:
    """Devuelve raw → canónico ('IVA16'|'IVA0'|'EXENTO') o None si no mapea."""
    table: dict[str, str] = {}
    for canonical, variants in TAX_SYNONYMS.items():
        table[norm_key(canonical)] = canonical
        for v in variants:
            table[norm_key(v)] = canonical

    def resolve(raw: str) -> str | None:
        key = norm_key(raw)
        if key in table:
            return table[key]
        # Heurística de respaldo para formas no listadas.
        if "16" in key:
            return "IVA16"
        if key in ("0", "000", "TASA0", "IVA0"):
            return "IVA0"
        if key.startswith("EXENT") or key in ("EX", "NA"):
            return "EXENTO"
        return None

    return resolve


class CategoryMap:
    """
    Resuelve una categoría sucia a su forma canónica.

    Estrategia: match por clave normalizada (acentos/mayúsculas), y si no, por
    prefijo (para 'Electrónica General' → 'Electrónica'). Sin canónicas conocidas
    no inventa: devuelve None y la categoría queda para revisión.
    """

    def __init__(self, canonical_names: list[str]) -> None:
        self._canonical = canonical_names
        self._by_norm = {norm_key(c): c for c in canonical_names}

    def resolve(self, raw: str) -> str | None:
        key = norm_key(raw)
        if not key:
            return None
        if key in self._by_norm:
            return self._by_norm[key]
        for norm, canonical in self._by_norm.items():
            if key.startswith(norm):  # "ELECTRONICAGENERAL" → "ELECTRONICA"
                return canonical
        return None
