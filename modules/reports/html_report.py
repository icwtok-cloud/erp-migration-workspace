"""
Reporte HTML detallado: todos los findings + correcciones en un formato visual.

Compartible por email o descargable. Mismo estilo oscuro que el executive, pero
con tabla completa de findings para que el partner pueda revisarlos en detalle.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from modules.transformers.base import TransformResult
from modules.validators.base import ValidationReport

SEV_COLOR = {
    "error": "#ef4444",
    "warning": "#f59e0b",
    "info": "#60a5fa",
}
SEV_BG = {
    "error": "#450a0a",
    "warning": "#431407",
    "info": "#0c1a2e",
}


def _risk_color(risk: str) -> str:
    return {"low": "#22c55e", "medium": "#f59e0b", "high": "#ef4444"}.get(risk, "#94a3b8")


def write_html(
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
    company_name = meta.get("company", {}).get("razon_social", "") or meta.get("name", "Empresa")
    generated_at = dt.datetime.now().strftime("%d %b %Y · %H:%M")

    # Build findings table rows (show after-fix findings: still-open issues)
    finding_rows = ""
    for f in after.findings[:500]:  # cap at 500 rows to keep file small
        sev = f.severity
        color = SEV_COLOR.get(sev, "#94a3b8")
        bg = SEV_BG.get(sev, "#0f172a")
        finding_rows += (
            f'<tr style="background:{bg}">'
            f'<td class="mono">{f.entity_type}</td>'
            f'<td class="mono">{f.external_key}</td>'
            f'<td><span class="badge" style="background:{color}22;color:{color}">{f.code}</span></td>'
            f'<td class="mono small">{f.field}</td>'
            f'<td><span class="sev" style="color:{color}">{sev}</span></td>'
            f'<td class="msg">{f.message[:90]}</td>'
            f'</tr>'
        )

    truncated_note = (
        f'<p class="note">Mostrando 500 de {after.total_findings:,} findings. '
        f'Descargá el CSV para la lista completa.</p>'
        if after.total_findings > 500 else ""
    )

    # Corrections summary
    corr_rows = "".join(
        f'<tr><td class="mono">{action}</td>'
        f'<td class="num-cell">{n:,}</td></tr>'
        for action, n in sorted(result.by_action().items(), key=lambda kv: -kv[1])
    )

    # Deferred by code
    deferred_by_code: dict[str, int] = {}
    for f in result.deferred:
        deferred_by_code[f.code] = deferred_by_code.get(f.code, 0) + 1
    deferred_rows = "".join(
        f'<tr><td class="mono">{code}</td>'
        f'<td class="num-cell">{n:,}</td></tr>'
        for code, n in sorted(deferred_by_code.items(), key=lambda kv: -kv[1])
    )

    audit_section = ""
    if audit is not None:
        mig_rows = "".join(
            f'<tr><td class="mono">{model}</td><td class="num-cell">{n:,}</td></tr>'
            for model, n in sorted(audit.migrated_counts.items())
        )
        audit_section = f"""
        <div class="card">
          <h2>Migración simulada</h2>
          <p class="sub">Simulación Odoo-mock en memoria — sin tocar instancia real</p>
          <table class="mini-table"><tbody>{mig_rows}</tbody></table>
          <p style="margin-top:12px;font-size:12px;color:#64748b">
            {len(audit.errors)} errores · {audit.duration_seconds:.2f}s
          </p>
        </div>"""

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Migration Report — {company_name}</title>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{background:#0a0a0f;color:#e2e8f0;font-family:'Inter',system-ui,sans-serif;padding:32px}}
  h1{{font-size:20px;font-weight:700;color:#f1f5f9}}
  h2{{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:#475569;
      font-weight:600;margin-bottom:16px}}
  .header{{display:flex;justify-content:space-between;align-items:flex-start;
           margin-bottom:40px;padding-bottom:20px;border-bottom:1px solid #1e293b}}
  .brand{{font-size:11px;letter-spacing:.15em;text-transform:uppercase;color:#64748b;margin-bottom:6px}}
  .date{{font-size:12px;color:#475569}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;margin-bottom:32px}}
  .card{{background:#0f172a;border:1px solid #1e293b;border-radius:10px;padding:24px;margin-bottom:24px}}
  .score{{font-size:52px;font-weight:800;font-variant-numeric:tabular-nums;line-height:1}}
  .risk-badge{{display:inline-block;margin-top:8px;padding:3px 10px;border-radius:4px;
               font-size:11px;font-weight:700;letter-spacing:.1em}}
  .stat{{font-size:28px;font-weight:700;font-variant-numeric:tabular-nums}}
  .stat-label{{font-size:11px;color:#64748b;margin-top:4px}}
  .badge{{padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600;
          font-family:'JetBrains Mono',monospace}}
  .sev{{font-size:11px;font-weight:600;text-transform:uppercase}}
  table.findings{{width:100%;border-collapse:collapse;font-size:12px}}
  table.findings th{{text-align:left;padding:8px 10px;color:#475569;font-size:10px;
                     text-transform:uppercase;letter-spacing:.08em;border-bottom:1px solid #1e293b}}
  table.findings td{{padding:8px 10px;border-bottom:1px solid #0f1729;vertical-align:top}}
  .mini-table{{width:100%;border-collapse:collapse;font-size:12px}}
  .mini-table tr{{border-bottom:1px solid #1e293b}}
  .mini-table td{{padding:8px 0}}
  .mono{{font-family:'JetBrains Mono','Fira Code',monospace;font-size:11px;color:#94a3b8}}
  .small{{font-size:10px}}
  .msg{{color:#cbd5e1;font-size:12px}}
  .num-cell{{text-align:right;font-weight:600;font-variant-numeric:tabular-nums}}
  .note{{font-size:11px;color:#475569;margin-top:8px}}
  .sub{{font-size:12px;color:#64748b;margin-bottom:16px;margin-top:-8px}}
  .two{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
  footer{{margin-top:40px;padding-top:20px;border-top:1px solid #1e293b;
          font-size:11px;color:#334155;text-align:center}}
</style>
</head>
<body>
<div class="header">
  <div>
    <div class="brand">ERP Migration Lab · Reporte Detallado</div>
    <h1>{company_name}</h1>
  </div>
  <div class="date">{generated_at}</div>
</div>

<!-- Scores -->
<div class="two" style="margin-bottom:32px">
  <div class="card">
    <h2>Antes del auto-fix</h2>
    <div class="score" style="color:{_risk_color(rb['risk'])}">{rb['score']}</div>
    <span class="risk-badge" style="background:{_risk_color(rb['risk'])}22;color:{_risk_color(rb['risk'])}">
      RIESGO {rb['risk'].upper()}
    </span>
    <p class="stat-label" style="margin-top:16px">{before.total_findings:,} problemas · {before.entity_counts.get('partner',0):,} socios · {before.entity_counts.get('product',0):,} productos</p>
  </div>
  <div class="card">
    <h2>Después del auto-fix</h2>
    <div class="score" style="color:{_risk_color(ra['risk'])}">{ra['score']}</div>
    <span class="risk-badge" style="background:{_risk_color(ra['risk'])}22;color:{_risk_color(ra['risk'])}">
      RIESGO {ra['risk'].upper()}
    </span>
    <p class="stat-label" style="margin-top:16px">{after.total_findings:,} problemas restantes · {result.auto_fixed:,} corregidos automáticamente</p>
  </div>
</div>

<!-- Corrections & Deferred -->
<div class="two" style="margin-bottom:32px">
  <div class="card">
    <h2>Correcciones automáticas</h2>
    <p class="sub">{result.auto_fixed:,} transformaciones aplicadas · {ra['auto_fixable']}% auto-corregible</p>
    <table class="mini-table"><tbody>{corr_rows}</tbody></table>
  </div>
  <div class="card">
    <h2>Diferidos a revisión humana</h2>
    <p class="sub">{len(result.deferred):,} casos · {ra['manual_review']}% requiere criterio humano</p>
    <table class="mini-table"><tbody>{deferred_rows}</tbody></table>
  </div>
</div>

{audit_section}

<!-- Findings table -->
<div class="card">
  <h2>Findings restantes (después de auto-fix)</h2>
  {truncated_note}
  <table class="findings">
    <thead>
      <tr>
        <th>Entidad</th><th>Clave</th><th>Código</th>
        <th>Campo</th><th>Severidad</th><th>Mensaje</th>
      </tr>
    </thead>
    <tbody>{finding_rows}</tbody>
  </table>
</div>

<footer>ERP Migration Lab v1 · pipeline CONTPAQi → Odoo</footer>
</body>
</html>"""

    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)

    return path
