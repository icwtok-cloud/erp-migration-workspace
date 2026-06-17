"""
Generación de RFC mexicano con estructura real.

Persona moral:  3 letras + AAMMDD + 3 homoclave   (12 caracteres)
Persona física: 4 letras + AAMMDD + 3 homoclave   (13 caracteres)

La homoclave real se calcula con un algoritmo del SAT; para datos ficticios
basta con 3 alfanuméricos aleatorios: estructuralmente válido, suficiente para
que un validador de formato lo acepte (y para que el caso inválido se note).
"""
from __future__ import annotations

import random
import string

from faker import Faker

_CONS = "BCDFGHJKLMNPQRSTVWXYZ"


def _homoclave(rng: random.Random) -> str:
    pool = string.ascii_uppercase + string.digits
    return "".join(rng.choice(pool) for _ in range(3))


def _date_part(fake: Faker) -> str:
    d = fake.date_between(start_date="-40y", end_date="-1y")
    return d.strftime("%y%m%d")


def generate_rfc(fake: Faker, moral: bool = True, rng: random.Random | None = None) -> str:
    rng = rng or random
    n_letters = 3 if moral else 4
    letters = "".join(rng.choice(_CONS) for _ in range(n_letters))
    return f"{letters}{_date_part(fake)}{_homoclave(rng)}"
