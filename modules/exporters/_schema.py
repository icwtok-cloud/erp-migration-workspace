"""
Esquema compartido por los exporters.

CONTPAQI_HEADERS mapea clave interna → encabezado CONTPAQi, en orden. El
contpaqi_exporter lo usa para producir archivos idénticos a un export real
(que es lo que el migrador parsea). CSV/JSON/SQLite usan las claves internas
limpias directamente.

Toda clave que empieza con '_' (p. ej. _chaos, _dup_of) es ground truth y se
excluye de los archivos de datos; va solo a ground_truth.json.
"""
from __future__ import annotations

from typing import Any

# entidad → [(clave_interna, Encabezado CONTPAQi), ...] en orden de columna.
CONTPAQI_HEADERS: dict[str, list[tuple[str, str]]] = {
    "customers": [
        ("code", "Codigo"), ("razon_social", "RazonSocial"), ("rfc", "RFC"),
        ("regimen_fiscal", "RegimenFiscal"), ("uso_cfdi", "UsoCFDI"),
        ("calle", "Calle"), ("no_exterior", "NoExterior"),
        ("no_interior", "NoInterior"), ("colonia", "Colonia"),
        ("cp", "CodigoPostal"), ("municipio", "Municipio"),
        ("estado", "Estado"), ("pais", "Pais"), ("telefono", "Telefono"),
        ("email", "Email"), ("dias_credito", "DiasCredito"),
        ("limite_credito", "LimiteCredito"), ("moneda", "Moneda"),
    ],
    "suppliers": [
        ("code", "Codigo"), ("razon_social", "RazonSocial"), ("rfc", "RFC"),
        ("regimen_fiscal", "RegimenFiscal"), ("uso_cfdi", "UsoCFDI"),
        ("calle", "Calle"), ("no_exterior", "NoExterior"),
        ("no_interior", "NoInterior"), ("colonia", "Colonia"),
        ("cp", "CodigoPostal"), ("municipio", "Municipio"),
        ("estado", "Estado"), ("pais", "Pais"), ("telefono", "Telefono"),
        ("email", "Email"), ("dias_credito", "DiasCredito"),
        ("limite_credito", "LimiteCredito"), ("moneda", "Moneda"),
    ],
    "products": [
        ("code", "Codigo"), ("descripcion", "Descripcion"),
        ("clave_prod_serv", "ClaveProdServ"), ("clave_unidad", "ClaveUnidad"),
        ("unidad_medida", "UnidadMedida"), ("precio_venta", "PrecioVenta"),
        ("costo", "Costo"), ("impuesto", "Impuesto"), ("categoria", "Linea"),
        ("control_existencias", "ControlExistencias"),
        ("existencia_inicial", "ExistenciaInicial"),
    ],
    "sales": [
        ("folio", "Folio"), ("fecha", "Fecha"),
        ("customer_code", "CodigoCliente"), ("product_code", "CodigoProducto"),
        ("cantidad", "Cantidad"), ("precio_unitario", "PrecioUnitario"),
        ("impuesto", "Impuesto"), ("total", "Total"),
    ],
    "inventory": [
        ("id", "Id"), ("fecha", "Fecha"), ("product_code", "CodigoProducto"),
        ("tipo", "Tipo"), ("cantidad", "Cantidad"),
        ("costo_unitario", "CostoUnitario"),
    ],
}


def clean_keys(record: dict[str, Any]) -> dict[str, Any]:
    """Devuelve el registro sin claves internas (ground truth)."""
    return {k: v for k, v in record.items() if not k.startswith("_")}
