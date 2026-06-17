# ERP Migration Lab v1 — Spec congelada

> Escrito 2026-06-15. Fuente de verdad para construir el Lab. Si el contexto se
> compactó, **leer este archivo primero** y ejecutar el BUILD ORDER de abajo.

## Objetivo

Plataforma de pruebas **end-to-end** para validar un futuro producto de migración
CONTPAQi → Odoo. NO optimizar para producción; optimizar para **validación de
producto**. Debe responder objetivamente:

> ¿La arquitectura puede transformar una empresa con datos degradados durante
> años en una estructura migrable a Odoo? ¿Con qué % de corrección automática,
> qué % de intervención humana, qué calidad y rendimiento?

Pipeline completo en una sola app con dashboard de 6 pasos:
generar → caos → analizar → corregir → simular migración → auditar.

## Arquitectura

```
erp_migration_lab/
├── app.py                      # Flask, sirve dashboard + endpoints + SSE
├── app.db                      # SQLite: jobs, runs, resultados
├── modules/
│   ├── chaos_generator/        # company customers suppliers products
│   │                           # categories inventory sales purchases taxes
│   ├── chaos/                  # duplicate_injector invalid_rfc encoding_breaker
│   │                           # orphan_records category_drift tax_variants
│   │                           # phone_corruption email_corruption
│   ├── parsers/                # customers products inventory detector
│   ├── validators/             # customers products inventory taxes readiness_score
│   ├── transformers/           # customers products inventory taxes mappings
│   ├── migration_engine/       # planner simulator execution_log audit
│   ├── reports/                # json_report csv_report html_report executive_report
│   └── jobs/                   # manager progress
├── mapping_profiles/           # default_mx retail_mx distributor_mx
│   │                           # pharmacy_mx industrial_mx (.yaml)
├── storage/                    # generated/ uploads/ reports/ logs/
└── static/index.html          # dashboard pantalla única, 6 pasos
```

## Empresa base (coherente ANTES de caos)

Mexicana, 10 años operación · 3.000 clientes · 500 proveedores · 12.000 productos
· 80.000 movimientos inventario · 150.000 ventas · 25 categorías · 4 impuestos.
Integridad referencial garantizada antes de inyectar caos.

## Caos (porcentajes)

duplicados clientes 15% · duplicados productos 12% · RFC inválidos 8% ·
emails inválidos 10% · teléfonos inválidos 10% · encoding roto 3% ·
productos sin categoría 5% · ventas huérfanas 2% · impuestos inconsistentes 20% ·
categorías inconsistentes 15%.

## Assessment Engine — Migration Readiness Score (0-100)

Score = 100 − penalizaciones por: duplicados, RFC inválidos, emails inválidos,
categorías inválidas, impuestos inconsistentes, referencias rotas.
Cada penalización ponderada por severidad × proporción afectada.

Salida:
```json
{"score": 82, "risk": "medium", "auto_fixable": 91, "manual_review": 9}
```
risk: score≥85 low · 60-84 medium · <60 high.

## Auto-correcciones

AUTO-FIX (corrige solo): emails inválidos, teléfonos inválidos, espacios,
mayúsc/minúsc, encoding roto (un-mojibake), variantes de impuesto → canónico,
variantes de categoría → canónico.

MARCAR PARA REVISIÓN (no toca, reporta): duplicados ambiguos, relaciones
conflictivas, productos dudosos.

## Migration Simulator (SIN Odoo real)

Capa simulada en memoria que imita Odoo. Entidades destino:
`res.partner`, `product.template`, `product.category`, `stock.location`,
`stock.quant`, `sale.order`. Métodos simulados: `create()`, `write()`, `search()`.
Idempotencia por external_id (igual estándar que contpaqi_migrator).

## Auditoría

Comparar origen vs destino simulado. Validar: registros migrados, descartados,
correcciones aplicadas, errores. Si hay ground_truth, medir precisión/recall.

## Dashboard (pantalla única, 6 pasos)

1 Generar empresa · 2 Aplicar caos · 3 Analizar · 4 Corregir ·
5 Simular migración · 6 Auditar. Progreso por SSE (jobs en thread, NO Redis).

## Métricas a mostrar

Clientes origen/destino · Productos origen/destino · Errores detectados ·
Errores corregidos · % corrección automática · Tiempo simulación · Readiness Score.

---

## REUSE MAP — qué portar (no construir de cero)

Desde **`/Users/hv/contpaqi_migrator/`** (Sprint 1-2 ya verdes, probados vs Odoo real):
- `modules/core/entity.py` → estándar external_key + source_system. PORTAR tal cual.
- `modules/parsers/` base.py, clientes.py, productos.py, detector.py → PORTAR; agregar inventory.py.
- `modules/odoo/client.py` → NO se usa en el simulador (Lab no toca Odoo real), pero el
  simulador imita su interfaz (create/write/search). Conservar como referencia para v2 real.

Desde **`/Users/hv/chaos_erp_generator/`** (standalone, NO tocar; portar copia al Lab):
- `generator/*` → `modules/chaos_generator/` (renombrar carpeta). Ya hace company, customers,
  suppliers, products, categories, inventory, sales, taxes, rfc, (purchases/accounting stub).
  AJUSTE: subir categorías a 25 (perfil), 4 impuestos.
- `chaos/*` → `modules/chaos/`. Ya tiene los 8 inyectores. AJUSTE: separar phone_corruption.py
  y email_corruption.py (hoy es phone_email_corruption.py); subir impuestos inconsistentes a 20%,
  categorías a 15% (hoy 30%/20%).
- `exporters/*` → opcional; el Lab corre en memoria, pero contpaqi_exporter sirve para uploads.
- `profiles/*.yaml` → `mapping_profiles/*.yaml`. Falta default_mx.yaml.
- ground_truth → ya lo emite; el audit del Lab lo consume para precisión/recall.

NET-NEW en el Lab (no existe aún):
- `modules/validators/` (readiness_score + por entidad)
- `modules/transformers/` (auto-fix + mappings canónicos)
- `modules/migration_engine/` (planner, simulator Odoo-mock, execution_log, audit)
- `modules/reports/` (json/csv/html/executive)
- `modules/jobs/` (manager + progress, thread + SSE)
- `app.py` + `static/index.html` (dashboard 6 pasos)

## BUILD ORDER (sprints)

1. **Scaffold + port**: estructura, venv (faker+pyyaml+flask), portar chaos_generator +
   chaos + parsers + entity + profiles. Verificar genera empresa con caos (reusar lo probado).
2. **validators/**: por entidad + readiness_score. Medible contra ground_truth.
3. **transformers/**: auto-fix (email/phone/espacios/case/encoding) + mappings (tax/categoría
   canónicos). mappings.py declarativo desde mapping_profiles.
4. **migration_engine/**: simulator (Odoo-mock in-memory, create/write/search idempotente) +
   planner (orden de migración) + execution_log + audit (origen vs destino).
5. **reports/**: json + csv + html + executive (1 página, números duros).
6. **jobs/ + app.py + dashboard**: SSE, 6 pasos, métricas en vivo.

Cada sprint cierra VERDE con prueba a escala (full o --quick) antes del siguiente.
Stack: Flask + threads (NO Redis/Celery) + SQLite (app.db) + SSE + storage local.
```
