"""
Reporte ejecutivo: 1 página HTML con los números que importan.

Diseño editorial oscuro — no un template genérico. Entregable directo al partner.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from modules.transformers.base import TransformResult
from modules.validators.base import ValidationReport


def _risk_color(risk: str) -> str:
    return {"low": "#22c55e", "medium": "#f59e0b", "high": "#ef4444"}.get(risk, "#94a3b8")


def _risk_label(risk: str) -> str:
    return {"low": "BAJO", "medium": "MEDIO", "high": "ALTO"}.get(risk, risk.upper())


def write_executive_html(
    before: ValidationReport,
    result: TransformResult,
    after: ValidationReport,
    *,
    meta: dict[str, Any],
    audit: Any | None,
    path: str,
) -> str:
    rb = before.readiness
    ra = after.readiness

    score_b = rb["score"]
    score_a = ra["score"]
    risk_b = rb["risk"]
    risk_a = ra["risk"]
    delta = score_a - score_b

    total_partners = before.entity_counts.get("partner", 0)
    total_products = before.entity_counts.get("product", 0)
    auto_fixed = result.auto_fixed
    deferred_n = len(result.deferred)
    findings_b = before.total_findings
    findings_a = after.total_findings

    deferred_by_code: dict[str, int] = {}
    for f in result.deferred:
        deferred_by_code[f.code] = deferred_by_code.get(f.code, 0) + 1
    top_issues = sorted(deferred_by_code.items(), key=lambda kv: -kv[1])[:5]

    company_name = meta.get("company", {}).get("razon_social", "") or meta.get("name", "Empresa")
    generated_at = dt.datetime.now().strftime("%d %b %Y · %H:%M")

    migration_block = ""
    if audit is not None:
        mig_total = sum(audit.migrated_counts.values())
        skip_total = sum(audit.skipped_counts.values())
        err_total = len(audit.errors)
        migration_block = f"""
        <div class="section">
          <h2>Simulación de migración</h2>
          <div class="metrics-row">
            <div class="metric">
              <span class="num green">{mig_total:,}</span>
              <span class="label">registros migrados</span>
            </div>
            <div class="metric">
              <span class="num amber">{skip_total:,}</span>
              <span class="label">omitidos</span>
            </div>
            <div class="metric">
              <span class="num red">{err_total:,}</span>
              <span class="label">errores</span>
            </div>
          </div>
        </div>"""

    issues_rows = "".join(
        f'<tr><td class="code">{code}</td><td class="n">{n:,}</td></tr>'
        for code, n in top_issues
    )

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Migration Readiness — {company_name}</title>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{background:#0a0a0f;color:#e2e8f0;font-family:'Inter',system-ui,sans-serif;
       min-height:100vh;padding:40px 32px}}
  .page{{max-width:860px;margin:0 auto}}
  header{{display:flex;justify-content:space-between;align-items:flex-start;
          margin-bottom:48px;padding-bottom:24px;border-bottom:1px solid #1e293b}}
  .brand{{font-size:11px;letter-spacing:.15em;text-transform:uppercase;color:#64748b;
          font-weight:600}}
  .company{{font-size:22px;font-weight:700;color:#f1f5f9;margin-top:6px}}
  .date{{font-size:12px;color:#475569;text-align:right}}
  .hero{{display:grid;grid-template-columns:1fr 1fr;gap:2px;margin-bottom:40px;
         background:#1e293b;border-radius:12px;overflow:hidden}}
  .score-block{{padding:32px;background:#0f172a}}
  .score-label{{font-size:11px;letter-spacing:.12em;text-transform:uppercase;
                color:#64748b;margin-bottom:12px}}
  .score-num{{font-size:64px;font-weight:800;font-variant-numeric:tabular-nums;
              line-height:1}}
  .score-risk{{display:inline-block;margin-top:8px;padding:3px 10px;border-radius:4px;
               font-size:11px;font-weight:700;letter-spacing:.1em}}
  .delta{{padding:32px;background:#0d1526;display:flex;flex-direction:column;
          justify-content:center}}
  .delta-num{{font-size:48px;font-weight:800;color:#22c55e}}
  .delta-label{{font-size:13px;color:#64748b;margin-top:4px}}
  .section{{margin-bottom:36px}}
  .section h2{{font-size:12px;letter-spacing:.12em;text-transform:uppercase;
               color:#475569;margin-bottom:20px;font-weight:600}}
  .metrics-row{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:16px}}
  .metric{{background:#0f172a;border:1px solid #1e293b;border-radius:8px;padding:20px 16px}}
  .num{{display:block;font-size:32px;font-weight:700;font-variant-numeric:tabular-nums;line-height:1}}
  .num.green{{color:#22c55e}}.num.amber{{color:#f59e0b}}.num.red{{color:#ef4444}}
  .num.blue{{color:#60a5fa}}.num.slate{{color:#94a3b8}}
  .label{{display:block;font-size:11px;color:#64748b;margin-top:6px;line-height:1.4}}
  .issues-table{{width:100%;border-collapse:collapse}}
  .issues-table tr{{border-bottom:1px solid #1e293b}}
  .issues-table td{{padding:10px 0;font-size:13px}}
  .issues-table .code{{color:#94a3b8;font-family:'JetBrains Mono',monospace;font-size:12px}}
  .issues-table .n{{text-align:right;font-weight:600;font-variant-numeric:tabular-nums}}
  .progress-bar{{background:#1e293b;border-radius:6px;height:6px;overflow:hidden;margin-top:8px}}
  .progress-fill{{height:100%;border-radius:6px;transition:width .3s ease}}
  .two-col{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}
  footer{{margin-top:48px;padding-top:24px;border-top:1px solid #1e293b;
          font-size:11px;color:#334155;text-align:center}}
  @media(max-width:600px){{.hero,.two-col{{grid-template-columns:1fr}}}}
</style>
</head>
<body>
<div class="page">
  <header>
    <div>
      <div class="brand">ERP Migration Lab · Reporte Ejecutivo</div>
      <div class="company">{company_name}</div>
    </div>
    <div class="date">{generated_at}</div>
  </header>

  <div class="hero">
    <div class="score-block">
      <div class="score-label">Readiness Score — Antes</div>
      <div class="score-num" style="color:{_risk_color(risk_b)}">{score_b}</div>
      <span class="score-risk" style="background:{_risk_color(risk_b)}22;color:{_risk_color(risk_b)}">
        RIESGO {_risk_label(risk_b)}
      </span>
    </div>
    <div class="score-block">
      <div class="score-label">Readiness Score — Después de Auto-fix</div>
      <div class="score-num" style="color:{_risk_color(risk_a)}">{score_a}</div>
      <span class="score-risk" style="background:{_risk_color(risk_a)}22;color:{_risk_color(risk_a)}">
        RIESGO {_risk_label(risk_a)}
      </span>
    </div>
  </div>

  <div class="section">
    <h2>Volumen analizado</h2>
    <div class="metrics-row">
      <div class="metric">
        <span class="num slate">{total_partners:,}</span>
        <span class="label">clientes / proveedores</span>
      </div>
      <div class="metric">
        <span class="num slate">{total_products:,}</span>
        <span class="label">productos</span>
      </div>
      <div class="metric">
        <span class="num amber">{findings_b:,}</span>
        <span class="label">problemas detectados</span>
      </div>
      <div class="metric">
        <span class="num blue">{findings_a:,}</span>
        <span class="label">problemas restantes</span>
      </div>
    </div>
  </div>

  <div class="section">
    <h2>Corrección automática</h2>
    <div class="two-col">
      <div class="metric">
        <span class="num green">{auto_fixed:,}</span>
        <span class="label">correcciones aplicadas automáticamente</span>
        <div class="progress-bar" style="margin-top:12px">
          <div class="progress-fill" style="width:{ra['auto_fixable']}%;background:#22c55e"></div>
        </div>
        <span class="label" style="margin-top:4px">{ra['auto_fixable']}% auto-corregible</span>
      </div>
      <div class="metric">
        <span class="num amber">{deferred_n:,}</span>
        <span class="label">casos diferidos a revisión humana</span>
        <div class="progress-bar" style="margin-top:12px">
          <div class="progress-fill" style="width:{ra['manual_review']}%;background:#f59e0b"></div>
        </div>
        <span class="label" style="margin-top:4px">{ra['manual_review']}% requiere criterio humano</span>
      </div>
    </div>
  </div>

  {'<div class="section"><h2>Principales problemas pendientes (revisión humana)</h2>' +
   '<table class="issues-table"><tbody>' + issues_rows + '</tbody></table></div>'
   if top_issues else ''}

  {migration_block}

  <footer>
    Generado por ERP Migration Lab v1 · pipeline CONTPAQi → Odoo
  </footer>
</div>
</body>
</html>"""

    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)

    return path
