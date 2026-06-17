"""
Auto-detección de tipo de archivo.

Decisión de UX (de la arquitectura): el cliente sube sus archivos y la
herramienta sola decide qué contiene cada uno. No le pedimos que sepa cuál es
el catálogo de clientes y cuál el de productos.

La detección mira los encabezados: cada catálogo tiene columnas firma que el
otro no tiene (RFC/RegimenFiscal para clientes; ClaveProdServ/PrecioVenta para
productos). Gana el tipo con más columnas firma presentes.
"""
from __future__ import annotations

from . import clientes, productos
from .base import ParseResult, detect_delimiter, detect_encoding

# Columnas firma por tipo. No hace falta que estén todas; contamos coincidencias.
SIGNATURES = {
    "partner": {"RFC", "RegimenFiscal", "RazonSocial", "UsoCFDI", "LimiteCredito"},
    "product": {"ClaveProdServ", "ClaveUnidad", "PrecioVenta", "Impuesto", "ExistenciaInicial"},
}

PARSERS = {
    "partner": clientes.parse,
    "product": productos.parse,
}


def detect_type(path: str) -> str | None:
    """
    Devuelve 'partner', 'product' o None si no se reconoce el archivo.

    Lee solo el encabezado: barato, no parsea el archivo entero.
    """
    encoding = detect_encoding(path)
    with open(path, encoding=encoding, newline="") as fh:
        header_line = fh.readline()
    delimiter = detect_delimiter(header_line)
    headers = {h.strip() for h in header_line.strip().split(delimiter)}

    scores = {
        kind: len(headers & sig) for kind, sig in SIGNATURES.items()
    }
    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] >= 2 else None


def parse_file(path: str) -> ParseResult | None:
    """Detecta el tipo y delega al parser correcto. None si no se reconoce."""
    kind = detect_type(path)
    if kind is None:
        return None
    return PARSERS[kind](path)
