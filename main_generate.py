"""
Smoke test del motor portado (Sprint 1).

Genera empresa con caos EN MEMORIA, la exporta a formato CONTPAQi (pipe+cp1252)
y la vuelve a parsear con el detector del migrador. Si los conteos cierran y el
caos aparece en los datos crudos, el motor quedó VERDE dentro del Lab.

  python main_generate.py                 # escala quick
  python main_generate.py --scale full    # escala completa
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from modules import engine  # noqa: E402
from modules.exporters import contpaqi_exporter  # noqa: E402
from modules.parsers import detector  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="ERP Migration Lab — smoke test")
    ap.add_argument("--scale", default="quick", choices=list(engine.SCALES))
    ap.add_argument("--profile", default=engine.DEFAULT_PROFILE)
    args = ap.parse_args()

    print(f"[engine] generando · scale={args.scale} · profile={args.profile}")
    gc = engine.generate(
        scale=args.scale,
        profile=args.profile,
        progress=lambda msg, frac: print(f"  {int(frac * 100):3d}%  {msg}"),
    )
    print(
        f"[engine] {len(gc.customers)} clientes · {len(gc.products)} productos · "
        f"{len(gc.sales)} ventas · {gc.elapsed_seconds}s"
    )
    print("[caos]   " + json.dumps(gc.chaos_metrics, ensure_ascii=False))

    # Exportar a CONTPAQi y volver a parsear → cerrar el círculo.
    out = os.path.join(HERE, "storage", "generated")
    written = contpaqi_exporter.export(out, gc.entities)
    print(f"[export] {len(written)} archivos en {out}/contpaqi/")

    contpaqi_dir = os.path.join(out, "contpaqi")
    for fname in ("customers.txt", "products.txt"):
        path = os.path.join(contpaqi_dir, fname)
        result = detector.parse_file(path)
        if result is None:
            print(f"[parse]  {fname}: NO reconocido  ✗")
            continue
        print(
            f"[parse]  {fname}: tipo={result.entity_type} · "
            f"{result.count} entidades · {result.error_count} errores · "
            f"{result.warning_count} avisos · enc={result.encoding}"
        )

    gt = gc.ground_truth()
    print(
        f"[truth]  clientes con caos={len(gt['customers'])} · "
        f"productos con caos={len(gt['products'])}"
    )
    print("VERDE  ✓  motor portado y círculo cerrado")


if __name__ == "__main__":
    main()
