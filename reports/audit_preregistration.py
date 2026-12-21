"""Contrôler l'ordre des publications disponibles dans le dépôt au terme de H55.

Seuls le registre, des manifestes et des fichiers de code ou de protocole sont
lus dans l'historique. Les résultats sont repérés par leur présence dans un
arbre Git, sans ouverture des fichiers d'observations ni accès au réseau.
"""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import subprocess
from collections import Counter
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = Path("reports/lab_2026-11")
OUT = ROOT / LAB / "controle_2026-12-21/chronologie"
REGISTRY = str(LAB / "registre_hypotheses.csv")
TIP = "250866f97a446a52909d8df8d4c768829febb1d6"
FROZEN = "protocole_fige"
COLS = (
    "hypothese",
    "conception",
    "validation",
    "variantes_max",
    "protocole",
    "inspiree_de_resultats_vus",
)
EARLY = {
    1: "reports/backtest_musk_2026-10-25/daily_returns.csv",
    2: "reports/foundation_benchmark_2026-10-25/daily_returns.csv",
    3: "price/results.csv",
    4: "experiments/test_a_momentum.csv",
    5: "experiments/test_b_low_pe.csv",
    6: "per_stock/step3_sma200_by_stock_summary.csv",
    7: "per_stock/step4_bollinger_by_stock_summary.csv",
    8: "experiments/step5_ml_rank.csv",
    9: "events/earnings_study_results.csv",
    10: "minute_study/summary.json",
    11: "analyst_study/summary.json",
    12: "pe_eps_study/summary.json",
    13: "pe_eps_study/summary.json",
    14: "remaining/H14/development.json",
    15: "index_shocks/design/variants.csv",
    16: "index_shocks/design/variants.csv",
    20: "remaining/H20/development.json",
    26: "earnings_documents/predictions.csv.gz",
    **{n: f"remaining/H{n}/summary.json" for n in (17, 18, 19, 24, 25)},
    **dict.fromkeys((21, 22, 23), "night/summary.json"),
    **dict.fromkeys((27, 28, 29), "literature_portfolios/daily.csv.gz"),
}
REPORTS = {
    "liquid_fusion": ("daily.csv.gz", "manifest.json"),
    "global_factors": ("monthly.csv", "launch.json"),
    "index_rotation": ("months_full.csv", "manifest.json"),
    "factor_etfs": ("monthly.csv", "launch.json"),
    "sector_transfer": ("monthly.csv", "inputs.json"),
    "historical_members": ("monthly.csv", "inputs.json"),
    "country_styles": ("monthly.csv", "sha256.json"),
    "market_transfer": ("monthly.csv", "sha256.json"),
    "stock_styles": ("daily.csv.gz", "manifest.json"),
    "us_transfer": ("monthly.csv", "sha256.json"),
    "rotation_univers": ("monthly.csv", "manifest.json"),
    "rotation_publique": ("monthly.csv.gz", "manifest.json"),
    "retail": ("monthly.csv", "manifest.json"),
    "early_rotation": ("monthly.csv.gz", "manifest.json"),
    "long_rotation": ("monthly.csv.gz", "manifest.json"),
}


def git(*args):
    return subprocess.run(
        ["git", "--no-replace-objects", "--literal-pathspecs", *args],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        check=True,
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"},
    ).stdout


def ancestry(entries):
    """L'ordre d'affichage, les dates locales et les dates auteur ne prouvent pas la filiation."""
    ancestors = {}
    for entry in entries:
        revision, *parents = entry.split()
        allowed = set(parents)
        for parent in parents:
            allowed.update(ancestors[parent])
        ancestors[revision] = allowed
    return ancestors


def oldest(graph, options):
    revisions = list(options)
    if not revisions:
        return None
    hit = revisions[0]
    if not all(c == hit or hit in graph[c] for c in revisions):
        raise ValueError(f"Introductions sur branches parallèles {hit}")
    return hit


def stage(graph, report, protocol, frozen):
    if protocol is None or protocol not in graph[report]:
        return "meme_revision" if protocol == report else "sans_anteriorite"
    return "registre_et_protocole" if frozen in graph[report] else "protocole_seul"


@cache
def registry(blob):
    raw = git("cat-file", "blob", blob).decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(raw)))
    unique = {r["id"]: r for r in rows}
    if len(unique) != len(rows):
        raise ValueError(f"Doublon dans le registre {blob}")
    return unique


def paths(records):
    outcomes = {}
    manifests = {}
    for code, record in records.items():
        n = int(code[1:])
        if n in EARLY:
            path = EARLY[n]
            outcomes[code] = path if path.startswith("reports/") else str(LAB / path)
        else:
            group = Path(record["protocole"]).parent.name
            results, manifest = REPORTS[group]
            outcomes[code] = str(LAB / group / "results" / results)
            manifests[group] = str(LAB / group / "results" / manifest)
    return outcomes, manifests


def extract_hashes(data):
    for key, value in data.items():
        if isinstance(value, dict):
            yield from extract_hashes(value)
        elif (
            key.endswith((".py", ".md"))
            and isinstance(value, str)
            and re.fullmatch("[a-f0-9]{64}", value)
        ):
            path = Path(key)
            if path.parts[0] not in {"reports", "src", "tests"} or ".." in path.parts:
                raise ValueError(f"Chemin inattendu {key}")
            yield key, value


def tree(revision, names):
    raw = git("ls-tree", "-rz", "--full-tree", revision, "--", *sorted(names))
    info = {}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        key, name = entry.decode().split("\t", 1)
        mode, kind, blob = key.split(" ")
        if name not in names or kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError(f"Fichier hors liste {name}")
        info[name] = blob
    return info


@cache
def digest(blob):
    return hashlib.sha256(git("cat-file", "blob", blob)).hexdigest()


def short(oid):
    return oid[:12] if oid else ""


def as_csv(items):
    buf = io.StringIO()
    out = csv.DictWriter(buf, fieldnames=items[0].keys(), lineterminator="\n")
    out.writeheader()
    out.writerows(items)
    return buf.getvalue()


def audit():
    graph = ancestry(
        git("rev-list", "--topo-order", "--reverse", "--parents", TIP)
        .decode()
        .splitlines()
    )
    final = registry(tree(TIP, {REGISTRY})[REGISTRY])
    if len(final) != 53 or list(graph)[-1] != TIP:
        raise ValueError("Origine du contrôle incohérente")
    outcomes, manifests = paths(final)
    hashes = {}
    for group, file in manifests.items():
        manifest = json.loads(git("show", TIP + ":" + file))
        hashes[group] = dict(extract_hashes(manifest))
        if not hashes[group]:
            raise ValueError(f"Empreintes absentes {group}")
    names = {
        REGISTRY,
        *outcomes.values(),
        *(r["protocole"] for r in final.values()),
        *manifests.values(),
        *(key for sub in hashes.values() for key in sub),
    }
    state = {rev: tree(rev, names) for rev in graph}
    registers = {
        rev: registry(files[REGISTRY])
        for rev, files in state.items()
        if REGISTRY in files
    }
    records = []
    checks = []
    for code, row in sorted(final.items()):
        prot = row["protocole"]
        target = outcomes[code]
        group = Path(prot).parent.name
        first = oldest(graph, (c for c, r in registers.items() if code in r))
        first_protocol = oldest(graph, (c for c, g in state.items() if prot in g))
        first_archive = oldest(graph, (c for c, g in state.items() if target in g))
        if not first_archive or not first or not first_protocol:
            raise ValueError(f"Dates introuvables {code} {target}")
        first_frozen = oldest(
            graph,
            (
                c
                for c, r in registers.items()
                if r.get(code, {}).get("statut") == FROZEN
                and r[code]["protocole"] == prot
                and prot in state[c]
            ),
        )
        first_verdict = oldest(
            graph,
            (
                c
                for c, r in registers.items()
                if code in r
                and r[code]["statut"] not in ("proposee", FROZEN)
                and r[code]["resultat"].strip()
            ),
        )
        first_result = oldest(
            graph, (c for c in graph if c in {first_archive, first_verdict})
        )
        prior = graph[first_result]
        # Le dernier protocole publié strictement avant la première des deux pièces.
        pre = [c for c in graph if c in prior and prot in state[c]]
        chosen = pre[-1] if pre else None
        if chosen and any(c != chosen and c not in graph[chosen] for c in pre):
            raise ValueError(f"Prédécesseurs parallèles à arbitrer {code}")
        prior_blob = state[chosen][prot] if chosen else None
        same_before = oldest(
            graph,
            (c for c, g in state.items() if prior_blob and g.get(prot) == prior_blob),
        )
        edited = state[TIP][prot] != state[first_result].get(prot)
        changed = []
        if first_frozen:
            previous = registers[first_frozen][code]
            changed = [k for k in COLS if previous[k] != row[k]]
        evidence = stage(graph, first_result, first_protocol, first_frozen)
        records.append(
            {
                "id": code,
                "niveau": evidence,
                "inscription": short(first),
                "statut_initial": registers[first][code]["statut"],
                "premier_protocole": short(first_protocol),
                "gel_registre": short(first_frozen),
                "protocole_avant": short(same_before),
                "premier_resultat": short(first_result),
                "premiere_archive": short(first_archive),
                "premier_resultat_registre": short(first_verdict),
                "version_au_resultat": (
                    "identique"
                    if prior_blob and prior_blob == state[first_result].get(prot)
                    else "modifiee"
                    if prior_blob
                    else "sans_precedent"
                ),
                "document_modifie_ensuite": int(edited),
                "champs_modifies_depuis_gel": " ".join(changed),
                "inspiration_declaree": row["inspiree_de_resultats_vus"],
                "protocole": prot,
                "archive": target,
            }
        )
        if group not in hashes or any(x["groupe"] == group for x in checks):
            continue
        file = manifests[group]
        if state[first_archive].get(file) != state[TIP][file]:
            raise ValueError(f"Manifeste modifié ou différé {file}")
        # Toutes les empreintes doivent coexister dans une même révision antérieure.
        wanted = hashes[group]
        matched = [
            c
            for c in pre
            if all(k in state[c] and digest(state[c][k]) == wanted[k] for k in wanted)
        ]
        moment = oldest(graph, matched)
        for k, expected in sorted(wanted.items()):
            checks.append(
                {
                    "groupe": group,
                    "fichier": k,
                    "sha256_annonce": expected,
                    "revision_commune": short(moment),
                    "premier_resultat": short(first_result),
                    "premiere_archive": short(first_archive),
                    "meme_a_publication": int(
                        k in state[first_archive]
                        and digest(state[first_archive][k]) == expected
                    ),
                    "meme_fin_H55": int(
                        k in state[TIP] and digest(state[TIP][k]) == expected
                    ),
                    "manifeste": file,
                }
            )
    print("Ordre des pièces", Counter(r["niveau"] for r in records))
    print("Fichiers des manifestes", len(checks), "pour", len(hashes), "groupes")
    print(
        "Empreintes présentes avant publication",
        sum(bool(r["revision_commune"]) for r in checks),
    )
    print(
        "Écarts à publication",
        [r["fichier"] for r in checks if not r["meme_a_publication"]],
    )
    print(
        "Écarts au terme de H55",
        [r["fichier"] for r in checks if not r["meme_fin_H55"]],
    )
    if not all(r["revision_commune"] for r in checks):
        print(
            "Groupes à examiner",
            sorted({r["groupe"] for r in checks if not r["revision_commune"]}),
        )
    return {"registre.csv": as_csv(records), "empreintes.csv": as_csv(checks)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--publier",
        action="store_true",
        help="Déposer les deux constats une seule fois.",
    )
    options = parser.parse_args()
    result = audit()
    if options.publier:
        OUT.mkdir(exist_ok=True)
        for name, value in result.items():
            with (OUT / name).open("x") as stream:
                stream.write(value)
    for name, value in result.items():
        if (OUT / name).read_text() != value:
            raise ValueError(f"Écart avec la relecture datée {name}")


if __name__ == "__main__":
    main()
