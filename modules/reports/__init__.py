"""
Capa de reportes: transforma los resultados del pipeline en artefactos entregables.

Cuatro formatos:
  json      → legible por máquina, consumible por APIs
  csv       → findings + correcciones como hoja de cálculo
  html      → reporte visual, compartible por email
  executive → 1 página, solo los números duros
"""
from __future__ import annotations

import datetime as dt
import os
from typing import Any

from modules.transformers.base import TransformResult
from modules.validators.base import ValidationReport

from .csv_report import write_csv
from .executive_report import write_executive_html
from .html_report import write_html
from .json_report import write_json


def generate_reports(
    before: ValidationReport,
    result: TransformResult,
    after: ValidationReport,
    *,
    company_meta: dict[str, Any] | None = None,
    audit: Any | None = None,
    out_dir: str,
) -> dict[str, str]:
    """
    Genera todos los artefactos de reporte en out_dir.

    Devuelve {tipo: ruta_absoluta}.
    """
    os.makedirs(out_dir, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    meta = company_meta or {}

    paths: dict[str, str] = {}
    paths["json"] = write_json(
        before, result, after,
        meta=meta, audit=audit,
        path=os.path.join(out_dir, f"report_{stamp}.json"),
    )
    paths["csv"] = write_csv(
        before, result, after,
        path=os.path.join(out_dir, f"findings_{stamp}.csv"),
    )
    paths["html"] = write_html(
        before, result, after,
        meta=meta, audit=audit,
        path=os.path.join(out_dir, f"report_{stamp}.html"),
    )
    paths["executive"] = write_executive_html(
        before, result, after,
        meta=meta, audit=audit,
        path=os.path.join(out_dir, f"executive_{stamp}.html"),
    )
    return paths
