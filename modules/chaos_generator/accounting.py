"""
Contabilidad — STUB DELIBERADO (vertical Contabilidad, diferida).

Mismo razonamiento que purchases.py: el plan de cuentas, pólizas y saldos
pertenecen a la migración CONTPAQi Contabilidad → Odoo Accounting, fuera del
alcance del MVP Comercial. Aquí vivirá el generador de plan de cuentas SAT,
asientos y balances de apertura cuando esa vertical se active.
"""
from __future__ import annotations

from typing import Any


def generate_accounting(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
    """No-op hasta activar la vertical Contabilidad."""
    return {"chart_of_accounts": [], "journal_entries": [], "opening_balances": []}
