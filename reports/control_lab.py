"""Relecture locale. Chaque programme tourne séparément, sans lancer de stratégie.

Par défaut la liste des programmes est figée. Les rapports CSV vont sur la sortie
standard. Les navigateurs ont leurs propres tests, en dehors de ce processus.
"""

import argparse
import csv
import io
import json
import os
import re
import runpy
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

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
AUTRES = (
    "audit_preregistration",
    "audit_exit_evidence",
    "audit_benchmark",
    "audit_retail_cash",
    "check_common_scope",
    "check_index_probabilities",
    "audit_passive_studies",
    "audit_early_studies",
    "audit_held_prices",
    "check_execution_budgets",
    "check_rank_evidence",
    "check_ford_distribution",
    "check_value_contributions",
    "check_retail_references",
    "check_retail_sequence",
)
LOADERS = {"test_experiment.py", "test_price_audit.py", "test_universe_data.py"}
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
        "autres": AUTRES,
        "tests": tuple(
            f.name
            for f in sorted((ROOT / "tests").glob("test_*.py"))
            if not f.name.endswith("_browser.py")
        ),
    }


def lecteur_borne(reader):
    """Renforcer la lecture de lab.load_panel sans modifier son code archivé."""
    import pandas as pd

    panel = (ROOT / "data/lab_daily_adjusted.parquet").resolve()
    limit = pd.Timestamp("2024-12-31")

    def read(path, *args, **kwargs):
        if not isinstance(path, (str, os.PathLike)) or Path(path).resolve() != panel:
            return reader(path, *args, **kwargs)
        if kwargs.get("filters") is not None:
            raise ValueError("Revoir le nouveau filtre du lecteur de prix")
        df = reader(path, *args, filters=[("date", "<=", limit)], **kwargs)
        if not df.date.le(limit).all() or df.date.isna().any():
            raise ValueError("Filtre de développement inactif")
        return df

    return read


def suite_isolee(name):
    def execute():
        suite = unittest.defaultTestLoader.discover("tests", pattern=name)
        return unittest.TextTestRunner().run(suite)

    if name not in LOADERS:
        return execute()
    import pandas as pd

    with patch.object(pd, "read_parquet", lecteur_borne(pd.read_parquet)):
        return execute()


def arguments(name):
    if name in VERIFICATIONS:
        return ["--verify"]
    return ["--archives"] if name == "audit_benchmark" else []


def programme(groupe, name):
    if name not in groupes()[groupe]:
        raise ValueError(f"Programme non prévu {name}")
    sys.addaudithook(controle_ouvertures)
    if groupe == "tests":
        result = suite_isolee(name)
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
    sys.argv = [script, *arguments(name)]
    if name == "audit_passive_studies":
        with redirect_stdout(io.StringIO()) as result:
            runpy.run_path(script, run_name="__main__")
        archive = LAB / "controle_2026-12-21/placements/controles.json"
        if json.loads(result.getvalue()) != json.loads(archive.read_text()):
            raise ValueError("Relecture des placements différente de celle publiée")
        print("Relecture des placements H32–H45 identique.")
    else:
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
        if arguments(name):
            id_programme += " " + " ".join(arguments(name))
        writer.writerow([id_programme, "erreur" if failed else "ok", *counts])
        sys.stdout.flush()
        erreurs += int(failed)
    return int(erreurs > 0)


if __name__ == "__main__":
    sys.exit(main())
