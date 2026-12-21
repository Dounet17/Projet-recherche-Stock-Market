"""Lecture des résultats publiés par Hypothese.tester, sans charger de moteur."""

import csv
import hashlib
import json
import re
from math import isfinite
from pathlib import Path

from overview_public import ROOT, accounts


def archive(record, *, root=ROOT):
    """Limiter la lecture aux sorties attestées de cette étude et aux libellés."""
    code = record["id"]
    root = root.resolve()
    rel = Path(record["protocole"])
    protocol = root / rel
    directory = protocol.parent / "results"
    if rel.is_absolute() or ".." in rel.parts or directory.resolve() != directory:
        raise ValueError(f"{code} archive hors du projet")

    def local(path):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"{code} fichier local manquant {path.name}")
        return path

    def digest(path):
        with local(path).open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    manifest = json.loads(local(directory / "manifest.json").read_text())
    declared = manifest["declaration"]
    if (
        manifest["version"] != 1
        or manifest["id"] != code
        or declared.keys() != record.keys()
        or declared.get("statut") != "protocole_fige"
        or manifest["status"] != record["statut"]
        or type(manifest["variantes"]) is not int
        or not 1 <= manifest["variantes"] <= int(record["variantes_max"])
        or any(
            record[k] != v
            for k, v in declared.items()
            if k not in {"statut", "rapport", "resultat"}
        )
    ):
        raise ValueError(f"{code} déclaration incompatible avec l’archive")
    if digest(protocol) != manifest["code"].get(rel.as_posix()):
        raise ValueError(f"{code} protocole modifié")
    labels = protocol.parent / "catalogue.json"
    options = (
        json.loads(local(labels).read_text())
        if labels.exists() or labels.is_symlink()
        else {}
    )
    if (
        not isinstance(options, dict)
        or set(options) - {"periode", "note", "scenarios", "notes"}
        or not all(isinstance(options.get(k, ""), str) for k in ("periode", "note"))
        or not all(
            isinstance(options.get(k, {}), dict)
            and all(
                isinstance(v, str) and v.strip() for v in options.get(k, {}).values()
            )
            for k in ("scenarios", "notes")
        )
    ):
        raise ValueError(f"{code} libellés de catalogue invalides")

    def verified(name):
        path = directory / name
        if name not in manifest["outputs"]:
            raise ValueError(f"{code} sortie manquante {name}")
        if digest(path) != manifest["outputs"][name]:
            raise ValueError(f"{code} sortie modifiée {name}")
        return path

    kind = manifest["type_resultat"]
    if kind == "portefeuille":

        def labels_for_case(code, case, period):
            if not re.fullmatch(r"[a-z0-9_]+", case):
                raise ValueError(f"Nom de scénario invalide {case}")
            base = record["titre"] if case == "base" else record["titre"] + " · " + case
            return options.get("scenarios", {}).get(case, base), options.get(
                "notes", {}
            ).get(case, options.get("note", ""))

        files = {"monthly.csv.gz", "monthly.csv"}.intersection(manifest["outputs"])
        if len(files) != 1:
            raise ValueError(f"{code} une seule série mensuelle attendue")
        rows = accounts(
            verified(files.pop()),
            verified("accounts.csv"),
            options.get("periode", "full"),
            "",
            code,
            describe=labels_for_case,
            root=root,
        )
        if sum(not r["extra"] for r in rows) != 1:
            raise ValueError(f"{code} une seule règle de base attendue")
        cases = {r["key"].removeprefix(code.lower() + "-") for r in rows}
        if any(set(options.get(k, {})) - cases for k in ("scenarios", "notes")):
            raise ValueError(f"{code} scénario de catalogue inconnu")
        return {"rows": rows}
    if kind not in {"evenement", "prevision", "operation"}:
        raise ValueError(f"{code} format à documenter {kind}")
    path = verified("mesures.csv")
    with path.open() as stream:
        measures = list(csv.DictReader(stream))
    if not measures or not all(
        isfinite(float(m["valeur"]))
        and m["indicateur"]
        and m["unite"]
        and m["periode"]
        and 0 <= int(m["decimales"]) <= 10
        for m in measures
    ):
        raise ValueError(f"{code} mesures invalides")
    return {
        "rows": [],
        "kind": kind,
        "info": options.get("note") or record["resultat"] or "Mesures disponibles.",
        "measures": measures,
        "measureSource": path.relative_to(root).as_posix(),
    }
