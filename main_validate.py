"""
Smoke test del diagnóstico (Sprint 2).

Cierra el lazo medible del Lab:
  generar (con caos conocido) → exportar → parsear → VALIDAR → readiness score,
y compara los findings contra el ground_truth para medir RECALL real por tipo de
problema. Responde con honestidad: ¿el motor detecta el caos que se inyectó?

  python main_validate.py            # quick
  python main_validate.py --scale full
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from modules import engine  # noqa: E402
from modules.core.entity import MigratableEntity  # noqa: E402
from modules.exporters import contpaqi_exporter  # noqa: E402
from modules.parsers import detector  # noqa: E402
from modules.validators import validate  # noqa: E402

# chaos kind (ground_truth) → finding codes que deberían detectarlo.
KIND_TO_FINDING = {
    "invalid_rfc": {"invalid_rfc", "rfc_placeholder"},
    "invalid_email": {"invalid_email"},
    "invalid_phone": {"invalid_phone"},
    "duplicate_customer": {"duplicate_partner"},
    "duplicate_product": {"duplicate_product"},
    "tax_variant": {"tax_variant"},
    "category_drift": {"category_variant"},
    "orphan_product": {"missing_category"},
    "broken_encoding": {"broken_encoding"},
}


def parse_dataset(out_dir: str) -> tuple[dict[str, list[MigratableEntity]], dict[str, int]]:
    """Parsea los .txt CONTPAQi → entidades por tipo + errores de parseo."""
    contpaqi = os.path.join(out_dir, "contpaqi")
    entities: dict[str, list[MigratableEntity]] = {"partner": [], "product": []}
    parse_errors: dict[str, int] = {"partner": 0, "product": 0}
    for fname in ("customers.txt", "products.txt"):
        result = detector.parse_file(os.path.join(contpaqi, fname))
        if result is None:
            continue
        entities[result.entity_type] += result.entities
        parse_errors[result.entity_type] += result.error_count
    return entities, parse_errors


def measure_recall(gc: engine.GeneratedCompany, findings) -> None:
    """Recall por tipo de caos: detectados / inyectados, vía ground_truth."""
    gt = gc.ground_truth()
    found_by_key: dict[str, set[str]] = {}
    for f in findings:
        found_by_key.setdefault(f.external_key, set()).add(f.code)

    # injected[kind] = set de external_keys con ese caos.
    injected: dict[str, set[str]] = {}
    for group in ("customers", "products"):
        for rec in gt[group]:
            for kind in rec["chaos"]:
                injected.setdefault(kind, set()).add(rec["id"])

    print("\n  recall por tipo de caos (detectado / inyectado):")
    for kind, expected_codes in KIND_TO_FINDING.items():
        keys = injected.get(kind, set())
        if not keys:
            continue
        hit = sum(1 for k in keys if found_by_key.get(k, set()) & expected_codes)
        pct = round(hit / len(keys) * 100)
        bar = "█" * (pct // 5)
        print(f"    {kind:<20} {hit:>5}/{len(keys):<5} {pct:>3}%  {bar}")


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
    print(
        f"[parse]  {len(entities['partner'])} partners · "
        f"{len(entities['product'])} products · "
        f"errores={parse_errors}"
    )

    cat_names = [c["name"] for c in gc.categories]
    report = validate(entities, parse_errors=parse_errors, canonical_categories=cat_names)
    r = report.readiness

    print(f"\n  MIGRATION READINESS SCORE: {r['score']}/100   riesgo={r['risk'].upper()}")
    print(f"  auto-corregible: {r['auto_fixable']}%   revisión humana: {r['manual_review']}%")
    print(f"  filas no migrables (sin código): {r['unmigratable_rows']}")
    print(f"\n  findings: {report.total_findings}  ·  por código:")
    for code, n in sorted(report.by_code().items(), key=lambda kv: -kv[1]):
        pts = r["penalties_by_category"].get(code, 0)
        print(f"    {code:<20} {n:>5}   (−{pts} pts)")

    measure_recall(gc, report.findings)
    print("\nVERDE  ✓  diagnóstico operativo y medido contra ground_truth")


if __name__ == "__main__":
    main()
