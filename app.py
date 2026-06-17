"""
ERP Migration Lab — servidor Flask.

Dos caras:
  LAB:     POST /api/run    → genera empresa sintética + pipeline completo
  PRODUCT: POST /api/upload → analiza archivo real CONTPAQi

Rutas:
  GET  /                       → dashboard (static/index.html)
  GET  /api/profiles           → perfiles disponibles
  POST /api/run                → inicia run LAB (scale, profile, seed, chaos)
  GET  /api/run/<id>/stream    → SSE: eventos de progreso
  GET  /api/run/<id>/result    → JSON: resultado final
  POST /api/upload             → sube archivo real, inicia run PRODUCTO
  GET  /api/reports/<filename> → descarga un artefacto generado
"""
from __future__ import annotations

import json
import os
import sys
import traceback
from typing import Any

from flask import Flask, Response, jsonify, request, send_file, send_from_directory

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from modules import engine  # noqa: E402
from modules.exporters import contpaqi_exporter  # noqa: E402
from modules.jobs import JobManager, Job  # noqa: E402
from modules.migration_engine import run_migration  # noqa: E402
from modules.parsers import parse_directory as detect_and_parse  # noqa: E402
from modules.reports import generate_reports  # noqa: E402
from modules.transformers import transform  # noqa: E402
from modules.validators import validate  # noqa: E402

# ── App setup ────────────────────────────────────────────────────────────────

app = Flask(__name__, static_folder="static")
jobs = JobManager()

STORAGE_REPORTS = os.path.join(HERE, "storage", "reports")
STORAGE_UPLOADS = os.path.join(HERE, "storage", "uploads")
STORAGE_GENERATED = os.path.join(HERE, "storage", "generated")
os.makedirs(STORAGE_REPORTS, exist_ok=True)
os.makedirs(STORAGE_UPLOADS, exist_ok=True)
os.makedirs(STORAGE_GENERATED, exist_ok=True)


# ── Dashboard ────────────────────────────────────────────────────────────────

@app.route("/")
def dashboard():
    return send_from_directory("static", "index.html")


# ── Profiles ─────────────────────────────────────────────────────────────────

@app.route("/api/profiles")
def list_profiles():
    profiles_dir = os.path.join(HERE, "mapping_profiles")
    profiles = [
        f[:-5] for f in os.listdir(profiles_dir)
        if f.endswith(".yaml")
    ] if os.path.isdir(profiles_dir) else []
    return jsonify({"profiles": sorted(profiles), "scales": list(engine.SCALES.keys())})


# ── LAB run ──────────────────────────────────────────────────────────────────

@app.route("/api/run", methods=["POST"])
def start_run():
    body = request.get_json(silent=True) or {}
    scale = body.get("scale", "quick")
    profile = body.get("profile", engine.DEFAULT_PROFILE)
    seed = int(body.get("seed", engine.DEFAULT_SEED))
    chaos_override: dict[str, float] = body.get("chaos", {})

    if scale not in engine.SCALES:
        return jsonify({"error": f"scale inválido: {scale}"}), 400

    def run_job(job: Job) -> None:
        try:
            _run_lab_pipeline(job, scale=scale, profile=profile, seed=seed,
                              chaos_override=chaos_override)
        except Exception:
            job.fail(traceback.format_exc())

    job_id = jobs.create(run_job)
    return jsonify({"job_id": job_id})


def _run_lab_pipeline(
    job: Job, *, scale: str, profile: str, seed: int,
    chaos_override: dict[str, float],
) -> None:
    # ── 1. Generar ────────────────────────────────────────────────────────
    def on_progress(msg: str, frac: float) -> None:
        job.push({"step": "generate", "msg": msg, "pct": round(frac * 16)})

    job.push({"step": "generate", "msg": "Generando empresa + caos…", "pct": 0})
    gc = engine.generate(
        scale=scale, profile=profile, seed=seed,
        chaos={**engine.DEFAULT_CHAOS, **chaos_override},
        progress=on_progress,
    )
    chaos_summary = {k: v for k, v in gc.chaos_metrics.items()}
    job.push({
        "step": "generate", "msg": "Empresa generada", "pct": 16,
        "chaos_metrics": chaos_summary,
        "entity_counts": {k: len(v) for k, v in gc.entities.items()},
    })

    # ── 2. Exportar + parsear (simula CONTPAQi round-trip) ───────────────
    job.push({"step": "parse", "msg": "Exportando a formato CONTPAQi…", "pct": 20})
    contpaqi_exporter.export(STORAGE_GENERATED, gc.entities)
    entities, parse_errors = detect_and_parse(STORAGE_GENERATED)
    cats = [c["name"] for c in gc.categories]
    job.push({
        "step": "parse", "msg": "Archivos parseados",
        "pct": 30,
        "parsed": {k: len(v) for k, v in entities.items()},
        "parse_errors": parse_errors,
    })

    # ── 3. Analizar (validar ANTES) ───────────────────────────────────────
    job.push({"step": "analyze", "msg": "Analizando calidad de datos…", "pct": 32})
    before = validate(entities, parse_errors=parse_errors, canonical_categories=cats)
    rb = before.readiness
    job.push({
        "step": "analyze", "msg": "Análisis completo", "pct": 50,
        "score_before": rb["score"],
        "risk_before": rb["risk"],
        "findings_before": before.total_findings,
        "auto_fixable_pct": rb["auto_fixable"],
        "manual_review_pct": rb["manual_review"],
        "penalties": rb["penalties_by_category"],
    })

    # ── 4. Corregir ───────────────────────────────────────────────────────
    job.push({"step": "fix", "msg": "Aplicando correcciones automáticas…", "pct": 52})
    result = transform(entities, before, canonical_categories=cats)
    after = validate(result.entities, parse_errors=parse_errors, canonical_categories=cats)
    ra = after.readiness
    job.push({
        "step": "fix", "msg": "Corrección aplicada", "pct": 66,
        "score_after": ra["score"],
        "risk_after": ra["risk"],
        "findings_after": after.total_findings,
        "auto_fixed": result.auto_fixed,
        "deferred": len(result.deferred),
        "corrections_by_action": result.by_action(),
    })

    # ── 5. Simular migración ──────────────────────────────────────────────
    job.push({"step": "migrate", "msg": "Simulando importación a Odoo…", "pct": 68})
    audit = run_migration(
        result.entities,
        categories=gc.categories,
        ground_truth=gc.ground_truth(),
        source_system="contpaqi",
    )
    job.push({
        "step": "migrate", "msg": "Migración simulada", "pct": 82,
        "migrated": audit.migrated_counts,
        "skipped": audit.skipped_counts,
        "errors": len(audit.errors),
        "duration_s": audit.duration_seconds,
    })

    # ── 6. Generar reportes ───────────────────────────────────────────────
    job.push({"step": "report", "msg": "Generando reportes…", "pct": 84})
    company_meta = {
        "name": gc.company.get("razon_social", ""),
        "profile": gc.profile,
        "scale": gc.scale,
        "seed": gc.seed,
        "elapsed_s": gc.elapsed_seconds,
    }
    report_paths = generate_reports(
        before, result, after,
        company_meta=company_meta,
        audit=audit,
        out_dir=STORAGE_REPORTS,
    )
    job.push({"step": "report", "msg": "Reportes listos", "pct": 96,
              "report_files": {k: os.path.basename(v) for k, v in report_paths.items()}})

    # ── Resultado final ───────────────────────────────────────────────────
    final = {
        "scale": scale, "profile": profile, "seed": seed,
        "company": company_meta["name"],
        "elapsed_generate_s": gc.elapsed_seconds,
        "chaos_metrics": chaos_summary,
        "before": {
            "score": rb["score"], "risk": rb["risk"],
            "findings": before.total_findings,
            "auto_fixable_pct": rb["auto_fixable"],
        },
        "after": {
            "score": ra["score"], "risk": ra["risk"],
            "findings": after.total_findings,
        },
        "corrections": result.auto_fixed,
        "deferred": len(result.deferred),
        "deferred_by_code": {
            code: sum(1 for f in result.deferred if f.code == code)
            for code in {f.code for f in result.deferred}
        },
        "migration": {
            "migrated": audit.migrated_counts,
            "skipped": audit.skipped_counts,
            "errors": len(audit.errors),
            "recall": audit.precision_recall or {},
        },
        "reports": {k: os.path.basename(v) for k, v in report_paths.items()},
    }
    job.push({"step": "done", "msg": "Pipeline completo", "pct": 100})
    job.done(final)


# ── PRODUCT run (upload real file) ───────────────────────────────────────────

@app.route("/api/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "Se requiere un archivo"}), 400

    f = request.files["file"]
    upload_dir = os.path.join(STORAGE_UPLOADS, "latest")
    os.makedirs(upload_dir, exist_ok=True)
    save_path = os.path.join(upload_dir, f.filename or "upload.txt")
    f.save(save_path)

    profile = request.form.get("profile", engine.DEFAULT_PROFILE)
    canonical_cats_raw = request.form.get("categories", "")
    canonical_cats = [c.strip() for c in canonical_cats_raw.split(",") if c.strip()]

    def run_job(job: Job) -> None:
        try:
            _run_product_pipeline(job, upload_dir=upload_dir,
                                  profile=profile,
                                  canonical_categories=canonical_cats)
        except Exception:
            job.fail(traceback.format_exc())

    job_id = jobs.create(run_job)
    return jsonify({"job_id": job_id, "filename": os.path.basename(save_path)})


def _run_product_pipeline(
    job: Job, *, upload_dir: str, profile: str,
    canonical_categories: list[str],
) -> None:
    job.push({"step": "parse", "msg": "Parseando archivo CONTPAQi…", "pct": 10})
    entities, parse_errors = detect_and_parse(upload_dir)
    job.push({
        "step": "parse", "msg": "Archivo parseado", "pct": 30,
        "parsed": {k: len(v) for k, v in entities.items()},
        "parse_errors": parse_errors,
    })

    job.push({"step": "analyze", "msg": "Analizando calidad…", "pct": 32})
    before = validate(entities, parse_errors=parse_errors,
                      canonical_categories=canonical_categories or None)
    rb = before.readiness
    job.push({
        "step": "analyze", "msg": "Análisis completo", "pct": 55,
        "score_before": rb["score"],
        "risk_before": rb["risk"],
        "findings_before": before.total_findings,
        "auto_fixable_pct": rb["auto_fixable"],
        "manual_review_pct": rb["manual_review"],
    })

    job.push({"step": "fix", "msg": "Corrigiendo datos…", "pct": 57})
    result = transform(entities, before, canonical_categories=canonical_categories or None)
    after = validate(result.entities, parse_errors=parse_errors,
                     canonical_categories=canonical_categories or None)
    ra = after.readiness
    job.push({
        "step": "fix", "msg": "Corrección aplicada", "pct": 75,
        "score_after": ra["score"],
        "risk_after": ra["risk"],
        "findings_after": after.total_findings,
        "auto_fixed": result.auto_fixed,
        "deferred": len(result.deferred),
    })

    job.push({"step": "report", "msg": "Generando reportes…", "pct": 78})
    report_paths = generate_reports(
        before, result, after,
        company_meta={"name": "Archivo real", "profile": profile},
        out_dir=STORAGE_REPORTS,
    )

    final = {
        "source": "upload",
        "before": {"score": rb["score"], "risk": rb["risk"], "findings": before.total_findings},
        "after": {"score": ra["score"], "risk": ra["risk"], "findings": after.total_findings},
        "corrections": result.auto_fixed,
        "deferred": len(result.deferred),
        "reports": {k: os.path.basename(v) for k, v in report_paths.items()},
    }
    job.push({"step": "done", "msg": "Análisis listo", "pct": 100})
    job.done(final)


# ── SSE stream ────────────────────────────────────────────────────────────────

@app.route("/api/run/<job_id>/stream")
def stream_run(job_id: str):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "job no encontrado"}), 404

    def generate():
        for event in job.stream(timeout=30):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ── Result ───────────────────────────────────────────────────────────────────

@app.route("/api/run/<job_id>/result")
def get_result(job_id: str):
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "job no encontrado"}), 404
    if job.status == "running":
        return jsonify({"status": "running"}), 202
    if job.status == "error":
        return jsonify({"status": "error", "error": job.error}), 500
    return jsonify({"status": "done", "result": job.result})


# ── Report download ───────────────────────────────────────────────────────────

@app.route("/api/reports/<filename>")
def download_report(filename: str):
    safe = os.path.basename(filename)
    return send_from_directory(STORAGE_REPORTS, safe, as_attachment=True)


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5010))
    print(f"ERP Migration Lab → http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
