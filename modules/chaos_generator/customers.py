"""
Genera clientes coherentes: cada uno con RFC válido, régimen y domicilio MX.

Datos limpios todavía. Los duplicados, RFC rotos, emails y teléfonos inválidos
los inyectan los módulos de chaos/ después, sobre esta base sana.
"""
from __future__ import annotations

import random
from typing import Any

from faker import Faker

from .rfc import generate_rfc

# Regímenes fiscales SAT comunes en clientes PyME.
REGIMENES = ["601", "603", "612", "621", "626"]
USOS_CFDI = ["G01", "G03", "S01", "P01"]


def _one(fake: Faker, rng: random.Random, idx: int) -> dict[str, Any]:
    # ~80% personas morales (empresas), ~20% físicas.
    moral = rng.random() < 0.8
    name = fake.company() if moral else fake.name()
    return {
        "code": f"CLI{idx:05d}",
        "razon_social": name,
        "rfc": generate_rfc(fake, moral=moral, rng=rng),
        "regimen_fiscal": rng.choice(REGIMENES),
        "uso_cfdi": rng.choice(USOS_CFDI),
        "calle": fake.street_name(),
        "no_exterior": str(rng.randint(1, 9999)),
        "no_interior": rng.choice(["", "", "A", "B", "Local 1", "Piso 2"]),
        "colonia": fake.colony() if hasattr(fake, "colony") else fake.city_suffix(),
        "cp": fake.postcode(),
        "municipio": fake.city(),
        "estado": fake.estado_name() if hasattr(fake, "estado_name") else "CDMX",
        "pais": "México",
        "telefono": fake.phone_number(),
        "email": fake.company_email() if moral else fake.email(),
        "dias_credito": str(rng.choice([0, 7, 15, 30, 45, 60])),
        "limite_credito": f"{rng.choice([0, 50000, 80000, 120000, 300000, 500000]):.2f}",
        "moneda": "MXN",
    }


def generate_customers(fake: Faker, rng: random.Random, n: int) -> list[dict[str, Any]]:
    return [_one(fake, rng, i) for i in range(1, n + 1)]
