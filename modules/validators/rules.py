"""
Reglas puras: predicados y normalizadores, sin estado ni side effects.

Esta es la frontera entre detectar (validators) y corregir (transformers): la
MISMA función decide si un email es válido y produce su versión normalizada, así
el validador y el transformer nunca discrepan. Todo es determinístico.
"""
from __future__ import annotations

import re
import unicodedata

# ── RFC mexicano ──────────────────────────────────────────────────────
# Moral: 3 letras + AAMMDD + 3 homoclave (12). Física: 4 + AAMMDD + 3 (13).
RFC_RE = re.compile(r"^[A-ZÑ&]{3,4}[0-9]{6}[A-Z0-9]{3}$")

# RFCs genéricos / placeholder: estructura válida pero significan "sin RFC real".
# XAXX010101000 = público en general; el resto son basura típica de captura.
RFC_PLACEHOLDERS = {
    "XAXX010101000", "XEXX010101000", "XXXX010101AAA",
    "XXX010101XXX", "AAA010101AAA",
}


def classify_rfc(rfc: str) -> str:
    """'valid' | 'placeholder' | 'empty' | 'malformed'."""
    value = (rfc or "").strip().upper()
    if not value:
        return "empty"
    if value in RFC_PLACEHOLDERS:
        return "placeholder"
    if RFC_RE.match(value):
        return "valid"
    return "malformed"


# ── Email ─────────────────────────────────────────────────────────────
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


def normalize_email(email: str) -> str:
    """Recorta y baja a minúsculas. No inventa dominios."""
    return (email or "").strip().lower()


def is_valid_email(email: str) -> bool:
    return bool(EMAIL_RE.match(normalize_email(email)))


# ── Teléfono ──────────────────────────────────────────────────────────
PHONE_PLACEHOLDERS = {"NO TIENE", "S/N", "N/A", "SIN", ""}


def normalize_phone(phone: str) -> str:
    """Deja solo dígitos."""
    return re.sub(r"\D", "", phone or "")


def is_valid_phone(phone: str) -> bool:
    """
    Inválido = placeholder, vacío, un solo dígito repetido o demasiado corto.

    NO exigimos exactamente 10 dígitos: un teléfono con lada/+52/extensión es
    formato (lo normaliza un transformer), no un dato inválido. Solo marcamos la
    basura real (0000000000, "NO TIENE", "S/N", vacío), que es lo migrable-roto.
    """
    raw = (phone or "").strip().upper()
    if raw in PHONE_PLACEHOLDERS:
        return False
    digits = normalize_phone(phone)
    if len(digits) < 8:  # demasiado corto para ser un teléfono real
        return False
    if len(set(digits)) == 1:  # 0000000000, 1111111111, 9999999999
        return False
    return True


# ── Encoding roto (mojibake) ──────────────────────────────────────────
# Secuencias que delatan UTF-8 leído como latin-1 (CAFÉ → CAFÃ‰).
MOJIBAKE_MARKERS = ("Ã", "Â", "â€", "Ã©", "Ã±", "Ã³", "Ã¡", "Ãº", "Ã\x8d")


def has_mojibake(text: str) -> bool:
    return any(marker in (text or "") for marker in MOJIBAKE_MARKERS)


def un_mojibake(text: str) -> str:
    """
    Revierte el mojibake utf-8↔(latin-1|cp1252). Si no se puede recuperar limpio,
    deja el texto igual (el export cp1252 con 'replace' daña bytes de forma
    irreversible; ese residuo queda marcado, no se finge corregido).
    """
    if not text:
        return text
    for codec in ("latin-1", "cp1252"):
        try:
            repaired = text.encode(codec).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if repaired != text and not has_mojibake(repaired):
            return repaired
    return text


# ── Normalización de clave (dups y categorías) ────────────────────────
def strip_accents(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text or "")
        if unicodedata.category(c) != "Mn"
    )


def norm_key(text: str) -> str:
    """Clave de comparación: sin acentos, mayúsculas, solo alfanumérico."""
    base = strip_accents(text or "").upper()
    return re.sub(r"[^A-Z0-9]", "", base)


def is_missing_category(raw: str) -> bool:
    """
    Categoría perdida (huérfano): vacía, marcador '0', o 'borrada', con o sin
    sufijo de drift (' General'). Distinta de una variante mapeable a canónico.
    """
    n = norm_key(raw)
    if not n:
        return True
    if "BORRADA" in n:
        return True
    if n in ("0", "0GENERAL"):
        return True
    return False


# ── Impuestos ─────────────────────────────────────────────────────────
CANONICAL_TAXES = {"IVA16", "IVA0", "EXENTO"}


def is_canonical_tax(value: str) -> bool:
    return (value or "").strip() in CANONICAL_TAXES
