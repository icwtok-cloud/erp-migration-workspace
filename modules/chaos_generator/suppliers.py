"""
Genera proveedores coherentes. Misma forma que clientes pero con prefijo PROV
y mayoría personas morales (los proveedores rara vez son personas físicas).
"""
from __future__ import annotations

import random
from typing import Any

from faker import Faker

from .customers import REGIMENES, USOS_CFDI
from .rfc import generate_rfc


def _one(fake: Faker, rng: random.Random, idx: int) -> dict[str, Any]:
    moral = rng.random() < 0.92
    name = fake.company() if moral else fake.name()
    return {
        "code": f"PROV{idx:05d}",
        "razon_social": name,
        "rfc": generate_rfc(fake, moral=moral, rng=rng),
        "regimen_fiscal": rng.choice(REGIMENES),
        "uso_cfdi": rng.choice(USOS_CFDI),
        "calle": fake.street_name(),
        "no_exterior": str(rng.randint(1, 9999)),
        "no_interior": rng.choice(["", "", "Bodega", "Nave 3"]),
        "colonia": fake.city_suffix(),
        "cp": fake.postcode(),
        "municipio": fake.city(),
        "estado": fake.estado_name() if hasattr(fake, "estado_name") else "CDMX",
        "pais": "México",
        "telefono": fake.phone_number(),
        "email": fake.company_email(),
        "dias_credito": str(rng.choice([0, 15, 30, 45, 90])),
        "limite_credito": "0.00",
        "moneda": "MXN",
    }


def generate_suppliers(fake: Faker, rng: random.Random, n: int) -> list[dict[str, Any]]:
    return [_one(fake, rng, i) for i in range(1, n + 1)]
