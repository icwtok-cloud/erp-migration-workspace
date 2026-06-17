"""
Corrección automática de productos.

Colapsa variantes de impuesto y de categoría a su forma canónica (vía mappings)
y repara encoding. NO toca categorías perdidas (huérfanos), claves SAT faltantes
ni SKUs duplicadas: eso es decisión humana y queda diferido.
"""
from __future__ import annotations

from collections.abc import Callable

from modules.core.entity import MigratableEntity
from modules.validators.rules import (
    has_mojibake,
    is_canonical_tax,
    is_missing_category,
    un_mojibake,
)

from .base import ACT_MAPPED, ACT_REPAIRED, Correction
from .mappings import CategoryMap

TEXT_FIELDS = ("name", "linea")


def fix_products(
    entities: list[MigratableEntity],
    *,
    tax_map: Callable[[str], str | None],
    cat_map: CategoryMap,
) -> tuple[list[MigratableEntity], list[Correction]]:
    out: list[MigratableEntity] = []
    corrections: list[Correction] = []

    for ent in entities:
        data = dict(ent.data)
        key = ent.external_key
        changed = False

        # Impuesto: variante → canónico.
        tax = data.get("impuesto_raw", "")
        if not is_canonical_tax(tax):
            canonical = tax_map(tax)
            if canonical:
                data["impuesto_raw"] = canonical
                changed = True
                corrections.append(Correction(
                    "product", key, "impuesto_raw", "tax_variant",
                    ACT_MAPPED, tax, canonical,
                ))

        # Categoría: variante → canónico (los perdidos NO se tocan).
        cat = data.get("linea", "")
        if not is_missing_category(cat):
            canonical = cat_map.resolve(cat)
            if canonical and canonical != cat:
                data["linea"] = canonical
                changed = True
                corrections.append(Correction(
                    "product", key, "linea", "category_variant",
                    ACT_MAPPED, cat, canonical,
                ))

        # Encoding roto.
        for fld in TEXT_FIELDS:
            value = data.get(fld, "")
            if has_mojibake(value):
                repaired = un_mojibake(value)
                if repaired != value:
                    data[fld] = repaired
                    changed = True
                    corrections.append(Correction(
                        "product", key, fld, "broken_encoding",
                        ACT_REPAIRED, value, repaired,
                    ))

        out.append(
            MigratableEntity(
                external_key=ent.external_key,
                entity_type=ent.entity_type,
                data=data,
                source_system=ent.source_system,
            ) if changed else ent
        )

    return out, corrections
