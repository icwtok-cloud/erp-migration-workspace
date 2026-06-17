"""
Validación de clientes/proveedores (entidades 'partner').

Detecta los problemas que un partner Odoo necesita resolver antes de importar:
RFC fuera de formato SAT, emails/teléfonos basura, encoding roto y duplicados
del mismo contribuyente (mismo RFC válido, cargado N veces con variantes).
"""
from __future__ import annotations

from modules.core.entity import MigratableEntity

from .base import Finding
from .rules import (
    classify_rfc,
    has_mojibake,
    is_valid_email,
    is_valid_phone,
    norm_key,
)


def validate_customers(entities: list[MigratableEntity]) -> list[Finding]:
    findings: list[Finding] = []

    for ent in entities:
        data = ent.data
        key = ent.external_key

        # RFC
        kind = classify_rfc(data.get("rfc", ""))
        if kind in ("malformed", "empty"):
            findings.append(Finding(
                "partner", key, "invalid_rfc", "rfc",
                f"RFC '{data.get('rfc') or '(vacío)'}' fuera de formato SAT.",
                {"rfc": data.get("rfc", ""), "kind": kind},
            ))
        elif kind == "placeholder":
            findings.append(Finding(
                "partner", key, "rfc_placeholder", "rfc",
                f"RFC genérico/placeholder '{data.get('rfc')}': confirmar si es "
                "consumidor final.",
                {"rfc": data.get("rfc", "")},
            ))

        # Email
        if not is_valid_email(data.get("email", "")):
            findings.append(Finding(
                "partner", key, "invalid_email", "email",
                f"Email inválido '{data.get('email') or '(vacío)'}'.",
                {"email": data.get("email", "")},
            ))

        # Teléfono
        if not is_valid_phone(data.get("telefono", "")):
            findings.append(Finding(
                "partner", key, "invalid_phone", "telefono",
                f"Teléfono inválido '{data.get('telefono') or '(vacío)'}'.",
                {"telefono": data.get("telefono", "")},
            ))

        # Encoding roto en nombre o domicilio (mismos campos que repara el fix).
        broken = next(
            (f for f in ("name", "calle", "municipio", "colonia")
             if has_mojibake(data.get(f, ""))),
            None,
        )
        if broken:
            findings.append(Finding(
                "partner", key, "broken_encoding", broken,
                f"Encoding roto en {broken}: '{data.get(broken)}'.",
                {"field": broken, "value": data.get(broken, "")},
            ))

    findings += _detect_duplicate_partners(entities)
    return findings


def _detect_duplicate_partners(entities: list[MigratableEntity]) -> list[Finding]:
    """
    Mismo RFC válido en >1 registro = mismo contribuyente cargado varias veces.

    Agrupa solo RFCs válidos (los placeholder colisionarían en falso). Marca las
    copias (todas menos la primera) como duplicado, apuntando al grupo.
    """
    groups: dict[str, list[MigratableEntity]] = {}
    for ent in entities:
        if classify_rfc(ent.data.get("rfc", "")) != "valid":
            continue
        rfc = norm_key(ent.data.get("rfc", ""))
        groups.setdefault(rfc, []).append(ent)

    findings: list[Finding] = []
    for rfc, members in groups.items():
        if len(members) < 2:
            continue
        keys = [m.external_key for m in members]
        for dup in members[1:]:
            findings.append(Finding(
                "partner", dup.external_key, "duplicate_partner", "rfc",
                f"Mismo RFC que {members[0].external_key} "
                f"('{dup.data.get('name')}'): posible duplicado, requiere merge.",
                {"rfc": rfc, "group": keys, "primary": members[0].external_key},
            ))
    return findings
