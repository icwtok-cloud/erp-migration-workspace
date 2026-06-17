"""
Genera la empresa raíz: una PyME mexicana con N años de operación.

Es el ancla temporal: las fechas de clientes, ventas e inventario caen dentro
de su ventana de vida (fundación → hoy), para que los datos sean coherentes.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from faker import Faker

from .rfc import generate_rfc


def generate_company(fake: Faker, years_operating: int, employees: int) -> dict[str, Any]:
    today = dt.date.today()
    founded = today.replace(year=today.year - years_operating)
    razon = fake.company() + " " + fake.company_suffix()
    return {
        "razon_social": razon,
        "rfc": generate_rfc(fake, moral=True),
        "regimen_fiscal": "601",  # General de Ley Personas Morales
        "founded": founded.isoformat(),
        "employees": employees,
        "estado": fake.estado_name() if hasattr(fake, "estado_name") else "CDMX",
        "moneda": "MXN",
    }
