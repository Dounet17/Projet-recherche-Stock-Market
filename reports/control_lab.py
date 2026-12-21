"""Relecture locale. Chaque programme tourne séparément, sans lancer de stratégie.

Par défaut la liste des programmes est figée. Les rapports CSV vont sur la sortie
standard. Les navigateurs ont leurs propres tests, en dehors de ce processus.
"""

import argparse
import csv
import os
import re
import runpy
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
VERIFICATIONS = (
    "run_rotation_control",
    "run_public_rotation",
    "run_retail",
    "run_early_rotation",
    "run_long_rotation",
)
RELECTURES = (
    "inspect_retail_delay",
    "verify_retail_actions",
    "reconcile_public_rotation",
    "verify_published_picks",
    "reconcile_retail",
    "verify_early_picks",
    "reconcile_early",
    "reconcile_long",
    "verify_retail_prefix",
    "check_retail_quotes",
    "attribute_retail",
    "check_rotation_draws",
    "check_public_accounts",
    "audit_common_window",
    "check_common_window",
    "check_block_probabilities",
    "count_early_blocks",
)
RESERVE = re.compile(
    r"(_holdout|/holdout|/remaining/live/|/night_validation/|/prospective/|/validation(?:/|_|[.]))"
)


def controle_ouvertures(event, args):
    """Garde-fou Python contre les accès accidentels. Ce n'est pas un bac à sable."""
    if event == "socket.connect":
        raise PermissionError("Contrôle local uniquement")
    if event != "open" or isinstance(args[0], int):
        return
    path = os.path.abspath(os.fsdecode(args[0]))
    if not path.startswith(str(ROOT) + "/"):
        return
    if args[2] & (os.O_CREAT | os.O_WRONLY | os.O_RDWR | os.O_TRUNC | os.O_APPEND):
        raise PermissionError("Écriture dans le dépôt interdite " + path)
    if path == str(ROOT / ".env") or path.startswith(str(ROOT / "vault") + "/"):
        raise PermissionError("Données privées indisponibles")
    # H15 nomme « validation » sa contre-épreuve historique de 2022–24.
    if path.startswith(str(LAB / "index_shocks/validation") + "/"):
        return
    if path.startswith((str(ROOT / "data") + "/", str(LAB) + "/")) and RESERVE.search(
        path
    ):
        raise PermissionError("Période réservée verrouillée " + path)


def groupes():
    return {
        "rotations": (*VERIFICATIONS, *RELECTURES),
        "tests": tuple(
            f.name
            for f in sorted((ROOT / "tests").glob("test_*.py"))
            if not f.name.endswith("_browser.py")
        ),
    }


def programme(groupe, name):
    if name not in groupes()[groupe]:
        raise ValueError(f"Programme non prévu {name}")
    sys.addaudithook(controle_ouvertures)
    if groupe == "tests":
        suite = unittest.defaultTestLoader.discover("tests", pattern=name)
        result = unittest.TextTestRunner().run(suite)
        print(
            "BILAN",
            result.testsRun,
            len(result.failures),
            len(result.errors),
            len(result.skipped),
            len(result.expectedFailures),
            len(result.unexpectedSuccesses),
        )
        return 0 if result.testsRun and result.wasSuccessful() else 1
    if name == "reconcile_public_rotation":
        # Cet ancien contrôle écrirait les deux tables si elles manquaient.
        for table in ("reconciliation.csv", "contribution.csv"):
            if not (LAB / "rotation_publique" / table).is_file():
                raise FileNotFoundError(table)
    script = str(ROOT / "reports" / (name + ".py"))
    sys.argv = [script] + (["--verify"] if name in VERIFICATIONS else [])
    runpy.run_path(script, run_name="__main__")
    return 0


def main():
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groupe", choices=groupes())
    parser.add_argument("--isole", help=argparse.SUPPRESS)
    parser.add_argument(
        "--details", action="store_true", help="Afficher aussi les contrôles réussis."
    )
    options = parser.parse_args()
    if options.isole:
        return programme(options.groupe, options.isole)
    env = dict(
        os.environ,
        PYTHON_DOTENV_DISABLED="1",
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        NUMEXPR_NUM_THREADS="1",
    )
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "programme",
            "statut",
            "tests",
            "echecs",
            "erreurs",
            "ignores",
            "attendus",
            "inattendus",
        ]
    )
    erreurs = 0
    for name in groupes()[options.groupe]:
        status = subprocess.run(
            [sys.executable, "-IBu", __file__, options.groupe, "--isole", name],
            env=env,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        bilan = re.search(r"^BILAN (\d+(?: \d+){5})$", status.stdout, re.MULTILINE)
        counts = bilan[1].split() if bilan else [""] * 6
        failed = status.returncode != 0 or (options.groupe == "tests" and not bilan)
        if failed or options.details:
            print(name, status.stdout, file=sys.stderr)
        id_programme = (
            "tests/" + name if options.groupe == "tests" else "reports/" + name + ".py"
        )
        if name in VERIFICATIONS:
            id_programme += " --verify"
        writer.writerow([id_programme, "erreur" if failed else "ok", *counts])
        sys.stdout.flush()
        erreurs += int(failed)
    return int(erreurs > 0)


if __name__ == "__main__":
    sys.exit(main())
