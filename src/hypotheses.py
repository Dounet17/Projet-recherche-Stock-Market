"""Contrat d'une étude enregistrée. La consultation n'appelle jamais le moteur."""

import hashlib
import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, TypeVar

import numpy as np
import pandas as pd

import registry

ROOT = Path(__file__).resolve().parents[1]
T = TypeVar("T")


class Moteur(Protocol[T]):
    """Le contenu des choix et le test économique appartiennent à chaque famille."""

    type_resultat: str
    variantes: int
    protocole: Path

    def resoudre(self) -> T:
        """Préparer les choix ou les prévisions avec l'information permise."""
        ...

    def tester(self, choix: T, dossier: Path) -> str:
        """Écrire le résultat natif et renvoyer le statut scientifique."""
        ...

    def verifier(self, dossier: Path) -> dict:
        """Relire les résultats archivés en contrôlant leur cohérence."""
        ...


def empreinte(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def fichiers(dossier):
    return {
        f.relative_to(dossier).as_posix(): empreinte(f)
        for f in sorted(dossier.rglob("*"))
        if f.is_file() and f != dossier / "manifest.json"
    }


@dataclass(frozen=True)
class Hypothese:
    """Fiche du registre. Seule la méthode tester() a le droit de lancer le calcul."""

    id: str
    titre: str
    famille: str
    question: str
    statut: str
    protocole: Path
    resultat: str
    rapport: Path | None
    registre: Path
    racine: Path

    @classmethod
    def charger(cls, identifiant, *, registre=registry.PATH, racine=ROOT):
        table = registry.load(registre)
        problems = registry.check(table)
        if problems:
            raise ValueError(problems)
        rows = table.loc[table.id.eq(identifiant)]
        if len(rows) != 1:
            raise KeyError(identifiant)
        r = rows.iloc[0]
        if not r.protocole:
            raise ValueError("Aucun protocole déclaré")
        return cls(
            r.id,
            r.titre,
            r.famille,
            r.hypothese,
            r.statut,
            racine / r.protocole,
            r.resultat,
            racine / r.rapport if r.rapport else None,
            registre,
            racine,
        )

    @property
    def archive(self):
        return self.protocole.parent / "results"

    def tester(self, moteur: Moteur[T], *, sources, code):
        """Vérifier la déclaration, résoudre une fois, écrire puis publier les pièces ensemble."""
        declaration = registry.require(self.id, path=self.registre)
        if (
            self.racine / declaration["protocole"] != self.protocole
            or moteur.protocole != self.protocole
            or not self.protocole.is_file()
            or moteur.variantes < 1
            or moteur.variantes > int(declaration["variantes_max"])
        ):
            raise ValueError("Protocole ou nombre de variantes invalide")
        interrupted = self.protocole.parent / "interrompu"
        if self.archive.exists() or interrupted.exists():
            raise FileExistsError("Essai déjà archivé ou interrompu")
        # Une seule réservation par dossier, même si deux processus partent ensemble.
        marker = self.protocole.parent / ".execution"
        with marker.open("x") as f:
            f.write(f"{self.id} pid={os.getpid()}\n")
        try:
            if self.archive.exists() or interrupted.exists():
                raise FileExistsError("Résultats déjà archivés")

            def fingerprints(paths):
                return {os.path.relpath(f, self.racine): empreinte(f) for f in paths}

            manifest = {
                "version": 1,
                "id": self.id,
                "type_resultat": moteur.type_resultat,
                "declaration": declaration,
                "variantes": moteur.variantes,
                "inputs": fingerprints(sources),
                "code": fingerprints(
                    (
                        *code,
                        self.protocole,
                        Path(__file__).resolve(),
                        Path(registry.__file__).resolve(),
                    )
                ),
                "numpy": np.__version__,
                "pandas": pd.__version__,
            }
            with tempfile.TemporaryDirectory(dir=self.protocole.parent) as tmp:
                folder = Path(tmp) / "results"
                folder.mkdir()
                try:
                    choix = moteur.resoudre()
                    status = moteur.tester(choix, folder)
                    proof = fichiers(folder)
                    if status not in (*registry.DONE, "lancee") or not proof:
                        raise ValueError("Verdict ou archive vide")
                except BaseException as exc:
                    manifest.update(
                        interruption=type(exc).__name__, outputs=fichiers(folder)
                    )
                    (folder / "manifest.json").write_text(
                        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
                    )
                    folder.rename(interrupted)
                    raise
                manifest.update(status=status, outputs=proof)
                (folder / "manifest.json").write_text(
                    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
                )
                # Une erreur au contrôle ultérieur conserve les résultats pour diagnostic.
                folder.rename(self.archive)
        finally:
            marker.unlink()
        return self.verifier(moteur)

    def verifier(self, moteur: Moteur[T], *, sources=False):
        """Vérifier une archive sans recalculer la stratégie ni toucher aux données sources par défaut."""
        manifest = json.loads((self.archive / "manifest.json").read_text())
        if (
            manifest["version"] != 1
            or manifest["id"] != self.id
            or moteur.protocole != self.protocole
            or manifest["type_resultat"] != moteur.type_resultat
            or manifest["declaration"]["id"] != self.id
            or manifest["outputs"] != fichiers(self.archive)
        ):
            raise ValueError("Identité, type ou fichiers de résultat modifiés")
        if sources:
            for name, digest in {**manifest["inputs"], **manifest["code"]}.items():
                if empreinte(self.racine / name) != digest:
                    raise ValueError(f"Source différente {name}")
        detail = moteur.verifier(self.archive)
        if detail.get("code") != self.id or detail.get("status") != manifest["status"]:
            raise ValueError("Verdict différent du manifeste")
        if self.statut in registry.DONE and self.statut != manifest["status"]:
            raise ValueError("Verdict différent du registre")
        return detail
