"""
Smoke test de la corrección (Sprint 3).

Cierra el loop vendible de FASE 2: diagnosticar → auto-corregir → volver a medir
→ exportar datos limpios. Muestra el ANTES/DESPUÉS del readiness score, cuántas
correcciones se aplicaron solas y cuánto queda para revisión humana.

  python main_fix.py            # quick
  python main_fix.py --scale full
"""
from __future__ import annotations

import argparse
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from modules import engine  # noqa: E402
from modules.core.entity import MigratableEntity  # noqa: E402
from modules.exporters import contpaqi_exporter  # noqa: E402
from modules.transformers import transform  # noqa: E402
from modules.validators import validate  # noqa: E402

from main_validate import parse_dataset  # noqa: E402


def export_clean(entity_type: str, entities: list[MigratableEntity], path: str) -> None:
    """Vuelca entidades corregidas a CSV limpio (UTF-8) listo para importar."""
    if not entities:
        return
    fields = ["external_key"] + sorted(entities[0].data.keys())
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(fields)
        for ent in entities:
            writer.writerow([ent.external_key] + [ent.data.get(k, "") for k in fields[1:]])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", default="quick", choices=list(engine.SCALES))
    ap.add_argument("--profile", default=engine.DEFAULT_PROFILE)
    args = ap.parse_args()

    print(f"[engine] generando · scale={args.scale}")
    gc = engine.generate(scale=args.scale, profile=args.profile)
    out = os.path.join(HERE, "storage", "generated")
    contpaqi_exporter.export(out, gc.entities)
    entities, parse_errors = parse_dataset(out)
    cats = [c["name"] for c in gc.categories]

    # ── ANTES ─────────────────────────────────────────────────────────
    before = validate(entities, parse_errors=parse_errors, canonical_categories=cats)
    rb = before.readiness

    # ── CORREGIR ──────────────────────────────────────────────────────
    result = transform(entities, before, canonical_categories=cats)

    # ── DESPUÉS ───────────────────────────────────────────────────────
    after = validate(result.entities, parse_errors=parse_errors, canonical_categories=cats)
    ra = after.readiness

    print(f"\n  READINESS   antes {rb['score']}/100 ({rb['risk']})"
          f"  →  después {ra['score']}/100 ({ra['risk']})")
    print(f"  findings    antes {before.total_findings}  →  después {after.total_findings}")
    print(f"\n  auto-correcciones aplicadas: {result.auto_fixed}")
    for action, n in sorted(result.by_action().items(), key=lambda kv: -kv[1]):
        print(f"    {action:<14} {n}")
    print("  por tipo de problema corregido:")
    for code, n in sorted(result.by_code().items(), key=lambda kv: -kv[1]):
        print(f"    {code:<18} {n}")

    print(f"\n  diferido a revisión humana: {len(result.deferred)} casos")
    deferred_codes: dict[str, int] = {}
    for f in result.deferred:
        deferred_codes[f.code] = deferred_codes.get(f.code, 0) + 1
    for code, n in sorted(deferred_codes.items(), key=lambda kv: -kv[1]):
        print(f"    {code:<18} {n}")

    # ── EXPORTAR LIMPIO ───────────────────────────────────────────────
    reports = os.path.join(HERE, "storage", "reports")
    os.makedirs(reports, exist_ok=True)
    export_clean("partner", result.entities["partner"], os.path.join(reports, "customers_clean.csv"))
    export_clean("product", result.entities["product"], os.path.join(reports, "products_clean.csv"))
    print(f"\n  datos limpios → {reports}/customers_clean.csv · products_clean.csv")

    assert ra["score"] >= rb["score"], "el score debería subir tras corregir"
    print("\nVERDE  ✓  diagnóstico → corrección → datos limpios")


if __name__ == "__main__":
    main()
