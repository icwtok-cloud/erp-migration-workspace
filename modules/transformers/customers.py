"""
Corrección automática de clientes/proveedores.

Arregla solo lo determinístico: normaliza emails y teléfonos (o los vacía si son
basura irrecuperable —Odoo acepta el campo vacío—) y repara encoding en nombre y
domicilio. NO toca RFC, duplicados ni nada que necesite criterio humano.
"""
from __future__ import annotations

from modules.core.entity import MigratableEntity
from modules.validators.rules import (
    has_mojibake,
    is_valid_email,
    is_valid_phone,
    normalize_email,
    normalize_phone,
    un_mojibake,
)

from .base import (
    ACT_BLANKED,
    ACT_NORMALIZED,
    ACT_REPAIRED,
    Correction,
)

# Campos de texto donde el encoding pudo romperse.
TEXT_FIELDS = ("name", "calle", "municipio", "colonia")


def fix_customers(
    entities: list[MigratableEntity],
) -> tuple[list[MigratableEntity], list[Correction]]:
    out: list[MigratableEntity] = []
    corrections: list[Correction] = []

    for ent in entities:
        data = dict(ent.data)
        key = ent.external_key
        changed = False

        # Email: normalizar; si sigue inválido, vaciar.
        email = data.get("email", "")
        if not is_valid_email(email):
            norm = normalize_email(email)
            if is_valid_email(norm):
                data["email"] = norm
                changed = True
                corrections.append(Correction(
                    "partner", key, "email", "invalid_email",
                    ACT_NORMALIZED, email, norm,
                ))
            elif email != "":
                data["email"] = ""
                changed = True
                corrections.append(Correction(
                    "partner", key, "email", "invalid_email",
                    ACT_BLANKED, email, "",
                ))

        # Teléfono: dejar dígitos; si sigue inválido, vaciar.
        phone = data.get("telefono", "")
        if not is_valid_phone(phone):
            digits = normalize_phone(phone)
            if is_valid_phone(digits):
                data["telefono"] = digits
                changed = True
                corrections.append(Correction(
                    "partner", key, "telefono", "invalid_phone",
                    ACT_NORMALIZED, phone, digits,
                ))
            elif phone != "":
                data["telefono"] = ""
                changed = True
                corrections.append(Correction(
                    "partner", key, "telefono", "invalid_phone",
                    ACT_BLANKED, phone, "",
                ))

        # Encoding roto en texto.
        for fld in TEXT_FIELDS:
            value = data.get(fld, "")
            if has_mojibake(value):
                repaired = un_mojibake(value)
                if repaired != value:
                    data[fld] = repaired
                    changed = True
                    corrections.append(Correction(
                        "partner", key, fld, "broken_encoding",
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
