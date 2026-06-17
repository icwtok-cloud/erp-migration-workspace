"""
Motor del Lab — orquestador callable, sin CLI ni prints.

Una sola función genera la empresa coherente, inyecta el caos parametrizado y
devuelve TODO en memoria: entidades, métricas de caos y ground_truth. De acá
cuelgan las DOS caras del producto y el dashboard:

  - cara LAB:      generate() sintético → medir contra ground_truth.
  - cara PRODUCTO: el archivo real subido se parsea y entra al MISMO pipeline
                   (parsers → validators → transformers → reporte). El motor de
                   generación solo alimenta la cara LAB; el núcleo es compartido.

Nadie llama a un script con prints: el dashboard necesita progreso por callback
y datos en memoria, no stdout.
"""
from __future__ import annotations

import datetime as dt
import os
import random
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import yaml
from faker import Faker

from modules.chaos import (
    category_drift,
    duplicate_injector,
    encoding_breaker,
    invalid_rfc,
    missing_fields,
    orphan_records,
    phone_email_corruption,
    tax_variants,
)
from modules.chaos_generator import (
    categories as gen_categories,
    company as gen_company,
    customers as gen_customers,
    inventory as gen_inventory,
    products as gen_products,
    sales as gen_sales,
    suppliers as gen_suppliers,
    taxes as gen_taxes,
)

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILES_DIR = os.path.join(HERE, "..", "mapping_profiles")

# Escalas nombradas — el dashboard elige una, nadie teclea números sueltos.
SCALES: dict[str, dict[str, int]] = {
    "quick": {
        "employees": 15, "years_operating": 10, "customers": 200,
        "suppliers": 40, "products": 800, "inventory_movements": 1500,
        "sales": 3000,
    },
    "full": {
        "employees": 15, "years_operating": 10, "customers": 3000,
        "suppliers": 500, "products": 12000, "inventory_movements": 80000,
        "sales": 150000,
    },
}

# Caos por defecto del Lab (SPEC v1). Cada cara puede override por kwarg.
DEFAULT_CHAOS: dict[str, float] = {
    "duplicate_customers_pct": 0.15,
    "duplicate_products_pct": 0.12,
    "invalid_rfc_pct": 0.08,
    "invalid_emails_pct": 0.10,
    "invalid_phones_pct": 0.10,
    "broken_encoding_pct": 0.03,
    "orphan_products_pct": 0.05,
    "corrupt_sales_pct": 0.02,
    "tax_variants_pct": 0.20,
    "category_drift_pct": 0.15,
    "missing_fields_pct": 0.05,
    "missing_code_count": 5,
}

DEFAULT_SEED = 1337
DEFAULT_PROFILE = "distributor_mx"

# Callback de progreso: (mensaje, fracción 0..1). El dashboard lo emite por SSE.
ProgressFn = Callable[[str, float], None]


@dataclass
class GeneratedCompany:
    """Empresa generada con caos, lista para analizar. Todo en memoria."""

    profile: str
    seed: int
    scale: str
    company: dict[str, Any]
    taxes: list[dict[str, Any]]
    categories: list[dict[str, Any]]
    customers: list[dict[str, Any]]
    suppliers: list[dict[str, Any]]
    products: list[dict[str, Any]]
    inventory: list[dict[str, Any]]
    sales: list[dict[str, Any]]
    chaos_metrics: dict[str, int]
    elapsed_seconds: float

    @property
    def entities(self) -> dict[str, list[dict[str, Any]]]:
        """Vista uniforme para exporters y auditoría."""
        return {
            "customers": self.customers,
            "suppliers": self.suppliers,
            "products": self.products,
            "inventory": self.inventory,
            "sales": self.sales,
        }

    def ground_truth(self) -> dict[str, Any]:
        """Registros con caos conocido, para medir precisión/recall del análisis."""

        def extract(rows: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
            return [
                {
                    "id": r.get(key, ""),
                    "chaos": r["_chaos"],
                    **({"dup_of": r["_dup_of"]} if "_dup_of" in r else {}),
                }
                for r in rows
                if r.get("_chaos")
            ]

        return {
            "customers": extract(self.customers, "code"),
            "products": extract(self.products, "code"),
            "sales": extract(self.sales, "folio"),
        }


def load_profile(name: str) -> dict[str, Any]:
    """Carga un perfil de mapping_profiles/ (define el ADN del catálogo)."""
    path = os.path.join(PROFILES_DIR, f"{name}.yaml")
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def generate(
    *,
    scale: str = "quick",
    profile: str = DEFAULT_PROFILE,
    seed: int = DEFAULT_SEED,
    chaos: dict[str, float] | None = None,
    progress: ProgressFn | None = None,
) -> GeneratedCompany:
    """
    Genera una empresa coherente y le inyecta el caos parametrizado.

    Reproducible por `seed`: misma corrida = mismos datos = mismo caos, para
    comparar versiones del análisis sobre entrada idéntica.
    """
    chaos_cfg = {**DEFAULT_CHAOS, **(chaos or {})}
    sizes = SCALES[scale]
    rng = random.Random(seed)
    fake = Faker("es_MX")
    Faker.seed(seed)
    t0 = time.time()

    def step(msg: str, frac: float) -> None:
        if progress:
            progress(msg, frac)

    # ── 1. Datos coherentes (integridad referencial garantizada) ──────
    step("Generando empresa coherente", 0.05)
    company = gen_company.generate_company(
        fake, sizes["years_operating"], sizes["employees"]
    )
    founded = dt.date.fromisoformat(company["founded"])
    taxes = gen_taxes.generate_taxes()
    prof = load_profile(profile)
    categories = gen_categories.generate_categories(prof)
    customers = gen_customers.generate_customers(fake, rng, sizes["customers"])
    suppliers = gen_suppliers.generate_suppliers(fake, rng, sizes["suppliers"])
    products = gen_products.generate_products(
        rng, prof, categories, sizes["products"]
    )
    step("Generando inventario y ventas", 0.40)
    inventory = gen_inventory.generate_inventory(
        rng, products, founded, sizes["inventory_movements"]
    )
    sales = gen_sales.generate_sales(
        rng, customers, products, founded, sizes["sales"]
    )

    # ── 2. Inyección de caos (el orden importa) ───────────────────────
    step("Inyectando caos", 0.70)
    m: dict[str, int] = {}
    m["duplicate_customers"] = duplicate_injector.inject_customer_duplicates(
        rng, customers, chaos_cfg["duplicate_customers_pct"]
    )
    m["duplicate_products"] = duplicate_injector.inject_product_duplicates(
        rng, products, chaos_cfg["duplicate_products_pct"]
    )
    m["invalid_rfc"] = invalid_rfc.corrupt_rfc(
        rng, customers, chaos_cfg["invalid_rfc_pct"]
    )
    m["invalid_emails"] = phone_email_corruption.corrupt_emails(
        rng, customers, chaos_cfg["invalid_emails_pct"]
    )
    m["invalid_phones"] = phone_email_corruption.corrupt_phones(
        rng, customers, chaos_cfg["invalid_phones_pct"]
    )
    m["broken_encoding"] = encoding_breaker.break_encoding(
        rng, customers, ["razon_social", "calle", "municipio"],
        chaos_cfg["broken_encoding_pct"],
    ) + encoding_breaker.break_encoding(
        rng, products, ["descripcion", "categoria"],
        chaos_cfg["broken_encoding_pct"],
    )
    m["orphan_products"] = orphan_records.orphan_products(
        rng, products, chaos_cfg["orphan_products_pct"]
    )
    m["corrupt_sales"] = orphan_records.corrupt_sales(
        rng, sales, chaos_cfg["corrupt_sales_pct"]
    )
    m["category_drift"] = category_drift.drift_categories(
        rng, products, chaos_cfg["category_drift_pct"]
    )
    m["tax_variants"] = tax_variants.vary_taxes(
        rng, products, chaos_cfg["tax_variants_pct"]
    )
    m["missing_fields"] = missing_fields.blank_optional(
        rng, customers, chaos_cfg["missing_fields_pct"]
    )
    m["missing_code_customers"] = missing_fields.blank_code(
        rng, customers, int(chaos_cfg["missing_code_count"])
    )
    m["missing_code_products"] = missing_fields.blank_code(
        rng, products, int(chaos_cfg["missing_code_count"])
    )

    step("Empresa lista", 1.0)
    return GeneratedCompany(
        profile=profile,
        seed=seed,
        scale=scale,
        company=company,
        taxes=taxes,
        categories=categories,
        customers=customers,
        suppliers=suppliers,
        products=products,
        inventory=inventory,
        sales=sales,
        chaos_metrics=m,
        elapsed_seconds=round(time.time() - t0, 2),
    )
