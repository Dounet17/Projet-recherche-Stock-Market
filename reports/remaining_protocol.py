"""Contrôle du registre et de la définition figée au 2 décembre avant calcul ou reproduction."""

import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import registry

PROTOCOL = ROOT / "reports/lab_2026-11/PROTOCOLE_HYPOTHESES_RESTANTES.md"
SHA256 = "494ed328e9bffc77c4c3bf6996181939c00e036d0658d6376b7d9f2c616ed545"


def check_registered(*ids):
    if hashlib.sha256(PROTOCOL.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Le protocole diffère de la version figée dans c2cf23c")
    table = registry.load()
    issues = registry.check(table)
    if issues:
        raise ValueError(issues)
    rows = table.set_index("id")
    for hid in ids:
        status = rows.at[hid, "statut"]
        if status == "protocole_fige":
            registry.require(hid)
        elif status not in ("lancee", "echec", "nulle", "reussie"):
            raise ValueError(f"{hid} : protocole non ouvert ({status})")
