"""Vérification en lecture seule de H32 à H45, sans importer les moteurs.

Exécution depuis la racine avec venv/bin/python -IB reports/audit_passive_studies.py.
Le rapport JSON est envoyé à la sortie standard. Les seuls comptes examinés sont
ceux déjà archivés. Chaque comparaison s'arrête aux dates de l'étude et au plus
tard le 31 décembre 2024. Un contrôle manquant ou divergent arrête le programme.
"""

import hashlib
import json
import math
import mmap
import os
import re
import sqlite3
import sys
from contextlib import closing
from decimal import ROUND_HALF_UP, Decimal
from functools import cache
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote

for _var in (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "MKL_NUM_THREADS",
):
    os.environ[_var] = "1"

import numpy as np
import pandas as pd
import pyarrow as pa

pa.set_cpu_count(2)
pa.set_io_thread_count(2)
ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports/lab_2026-11"
DATA = ROOT / "data"
WEB = ROOT / "web"
CASH = 10_000.0
STUDIES = {
    "liquid_fusion": ("H32", "H33"),
    "global_factors": ("H34", "H35"),
    "index_rotation": ("H36", "H37"),
    "factor_etfs": ("H38",),
    "sector_transfer": ("H39",),
    "historical_members": ("H40", "H41"),
    "country_styles": ("H42",),
    "market_transfer": ("H43",),
    "stock_styles": ("H44",),
    "us_transfer": ("H45",),
}
FOLDER = {key: name for name, ids in STUDIES.items() for key in ids}
STYLES = ("ret_12_1", "ope_be", "be_me")
WEIGHTS = np.array([0.50, 0.25, 0.25])
COUNTRIES = {
    "H42": [
        "aus",
        "aut",
        "bel",
        "can",
        "che",
        "deu",
        "dnk",
        "esp",
        "fin",
        "fra",
        "gbr",
        "hkg",
        "ita",
        "jpn",
        "nld",
        "nor",
        "sgp",
        "swe",
    ],
    "H43": [
        "bra",
        "chn",
        "idn",
        "ind",
        "isr",
        "kor",
        "kwt",
        "mex",
        "mys",
        "pol",
        "qat",
        "sau",
        "tha",
        "tur",
        "twn",
        "zaf",
    ],
    "H45": ["usa"],
}
REPORT = {key: {} for key in FOLDER}


def require(ok, *message):
    if not ok:
        raise ValueError("Écart " + " ".join(map(str, message)))


def close(x, y, *label, tol=1e-7, rtol=2e-10):
    a, b = np.broadcast_arrays(np.asarray(x, dtype=float), np.asarray(y, dtype=float))
    diff = np.abs(a - b)
    bad = ~np.isfinite(diff) | (diff > tol + rtol * np.abs(b))
    if bad.any():
        i = np.flatnonzero(bad)[0]
        raise ValueError(f"{label} position {i} calcul {a.flat[i]} archive {b.flat[i]}")
    return float(diff.max(initial=0))


def output(code, filename, **kwargs):
    return pd.read_csv(LAB / FOLDER[code] / "results" / filename, **kwargs)


def metadata(path):
    return json.loads(path.read_text(encoding="utf-8"))


@cache
def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verified(path, expected):
    require(digest(path) == expected, "empreinte SHA-256", path)


def months(start, end):
    require(start <= end <= "2024-12", start, end)
    return pd.period_range(start, end, freq="M").astype(str)


def profit(values):
    """Variations logarithmiques depuis la mise initiale, axe temporel 0."""
    x = np.asarray(values, float)
    return np.diff(
        np.log(x), axis=0, prepend=np.full((1, *x.shape[1:]), math.log(CASH))
    )


def resample(gaps, block, draws, seed, factor=12):
    """Blocs circulaires, y compris le dernier bloc partiel.

    Les sommes de plages par différences de cumul évitent de matérialiser
    tous les chemins quotidiens. Les colonnes partagent les mêmes tirages.
    """
    x = np.asarray(gaps, float)
    if x.ndim == 1:
        x = x[:, None]
    n, m = x.shape
    require(n >= block > 0 and np.isfinite(x).all(), "blocs")
    count, leftover = divmod(n, block)
    pref = np.vstack((np.zeros((1, m)), np.cumsum(np.vstack((x, x[:block])), axis=0)))
    full = pref[block : n + block] - pref[:n]
    part = pref[leftover : n + leftover] - pref[:n]
    rng = np.random.default_rng(seed)
    sums = np.empty((draws, m))
    for i in range(0, draws, 2048):
        batch = sums[i : i + 2048]
        starts = rng.integers(0, n, size=(len(batch), count + int(leftover > 0)))
        batch[:] = full[starts[:, :count]].sum(axis=1)
        if leftover:
            batch += part[starts[:, -1]]
    means = sums * (factor / n)
    observed = x.mean(axis=0) * factor
    extreme = (means - observed >= observed).sum(axis=0)
    return np.column_stack(
        (
            observed,
            np.quantile(means, [0.025, 0.975], axis=0).T,
            (extreme + 1) / (draws + 1),
        )
    )


def holm(values):
    order = np.argsort(values)
    rank = np.arange(len(order), 0, -1)
    result = np.empty(len(order))
    result[order] = np.minimum(
        1, np.maximum.accumulate(np.asarray(values)[order] * rank)
    )
    return result


def self_finance(old, weights, rate):
    """Valeur après rééquilibrage payant, déterminée par point fixe.

    Equation V = somme(anciens) − f × somme(|V × poids − anciens|).
    La norme des poids valant un, le facteur de contraction est f.
    """
    wealth = old.sum(axis=-1)
    after = wealth.copy()
    for _ in range(9):
        traded = np.abs(weights * after[..., None] - old).sum(axis=-1)
        after = wealth - rate * traded
    require((after > 0).all(), "liquidités insuffisantes")
    return after


def benchmark():
    """Reconstruire les deux indices affichés, avant arrondi de la page."""
    directory = LAB / "passive_indices"
    src = DATA / "passive_indices/sp500.csv"
    verified(src, metadata(directory / "sources.json")["sha256"]["sp500.csv"])
    prices = pd.read_csv(src, index_col="month").level
    require(prices.index.equals(months("1990-12", "2024-12")), "indice mensuel")
    first = pd.read_csv(directory / "annual_1928_1950.csv", index_col="year").sp_percent
    middle = pd.read_csv(
        DATA / "us_transfer/benchmark.csv", index_col="year"
    ).sp_percent
    last = pd.read_csv(
        DATA / "historical_members/benchmark.csv", index_col="year"
    ).sp500_percent
    close(middle.loc[1971:], last.loc[:1990], "recoupement des indices annuels")
    returns = pd.concat([first, middle, last.loc[1991:]]) / 100
    require(list(returns.index) == list(range(1928, 2016)), "indice annuel")
    annual = pd.Series(
        np.r_[CASH, CASH * (1 + returns).cumprod()],
        index=[f"{year}-12" for year in range(1927, 2016)],
    )
    monthly = CASH * prices / prices.iloc[0]
    published = pd.read_csv(directory / "monthly.csv")
    close(
        monthly.iloc[1:], published.loc[published.study.eq("H42"), "SP500TR"], "S&P TR"
    )
    return {"annual": annual, "monthly": monthly}


def html_accounts():
    """Extraire uniquement les objets de série des quatorze études ciblées."""
    accounts = {}
    entries = {}
    pattern = rb'\{"id":"H(?:3[2-9]|4[0-5])","name":'
    with (
        (WEB / "toutes_hypotheses.html").open("rb") as source,
        mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as html,
    ):
        start = html.find(b'"series":[')
        stop = html.find(b'],"sp":{', start)
        require(0 < start < stop, "bloc de séries HTML")
        for code in FOLDER:
            i = html.find(('{"id":"' + code + '","title":').encode(), 0, start)
            j = html.find(b',{"id":', i + 1, start)
            require(0 < i < j < start, code, "ligne du registre HTML")
            entries[code] = json.loads(html[i:j])
        i = stop + len(b'],"sp":')
        j = html.find(b',"rotation":', i)
        require(0 < i < j, "références HTML")
        references = json.loads(html[i:j])
        for match in re.compile(pattern).finditer(html, start, stop):
            i = match.start()
            j = html.find(b',{"id":', i + 1, stop)
            row = json.loads(html[i : stop if j < 0 else j])
            require(row["end"] <= "2024-12", row["id"], "fin")
            for origin, vals in {
                row["start"]: row["values"],
                **row.get("origins", {}),
            }.items():
                key = (row["id"], row["name"], origin)
                require(key not in accounts, key)
                accounts[key] = (row, vals)
    return accounts, entries, references


class Site:
    """Associer par hypothèse, nom et date de départ, jamais par rang de compte."""

    def __init__(self):
        exports, entries, references = html_accounts()
        db = (WEB / "hypotheses.sqlite").as_uri() + "?mode=ro&immutable=1"
        with closing(sqlite3.connect(db, uri=True)) as cn:
            query = """FROM compte c JOIN serie s ON s.cle=c.serie
                       WHERE s.hypothese_id BETWEEN 'H32' AND 'H45' AND c.fin<='2024-12'"""
            rows = pd.read_sql(
                """SELECT c.*, s.nom, s.hypothese_id AS code, s.principal, s.test_reussi """
                + query,
                cn,
            )
            daily = pd.read_sql(
                "SELECT t.* FROM solde t WHERE t.mois <= '2024-12' AND t.compte_id IN (SELECT c.id "
                + query
                + ") ORDER BY t.compte_id,t.mois",
                cn,
            ).groupby("compte_id")
            years = pd.read_sql(
                "SELECT t.* FROM annee t WHERE t.an <= 2024 AND t.compte_id IN (SELECT c.id "
                + query
                + ") ORDER BY t.compte_id,t.an",
                cn,
            ).groupby("compte_id")
            identifiers = pd.read_sql(
                """SELECT id,titre,statut,rapport,resultat,cle_testee,verdict,type_resultat FROM hypothese WHERE id BETWEEN 'H32' AND 'H45'""",
                cn,
            ).set_index("id")
            reviews = pd.read_sql(
                """SELECT hypothese_id AS id,niveau,controle,limite,source,rapport
                   FROM verification WHERE hypothese_id BETWEEN 'H32' AND 'H45'
                   AND date_revue='2026-12-21' ORDER BY hypothese_id""",
                cn,
            )
        folder = LAB / "controle_2026-12-21/placements"
        cards = pd.read_csv(folder / "fiches.csv")
        require(
            list(cards) == ["id", "niveau", "controle", "limite", "source"]
            and cards.id.tolist() == sorted(FOLDER)
            and cards.niveau.eq("journal").all()
            and all((ROOT / s).is_file() for s in cards.source)
            and reviews.rapport.eq(
                str((folder / "RELECTURE.md").relative_to(ROOT))
            ).all(),
            "fiches du 21 décembre",
        )
        pd.testing.assert_frame_equal(reviews.drop(columns="rapport"), cards)

        registry = pd.read_csv(LAB / "registre_hypotheses.csv", index_col="id").loc[
            list(FOLDER)
        ]
        for code in FOLDER:
            for field, html_name in [
                ("titre", "title"),
                ("statut", "status"),
                ("rapport", "report"),
                ("resultat", "result"),
            ]:
                require(
                    identifiers.loc[code, field]
                    == registry.loc[code, field]
                    == entries[code][html_name],
                    code,
                    field,
                )
            status = (
                "historique" if code in ("H42", "H43") else registry.loc[code, "statut"]
            )
            require(
                identifiers.loc[code, "verdict"] == entries[code]["verdict"] == status,
                code,
                "verdict",
            )
            require(
                identifiers.loc[code, "type_resultat"] == "portefeuille", code, "nature"
            )
            tested = identifiers.loc[code, "cle_testee"]
            require(
                entries[code].get("testedKey") == (None if pd.isna(tested) else tested),
                code,
                "portée affichée",
            )
        self.pool = {}
        self.checked = {}
        self.report = {}
        indices = benchmark()
        month_ref = indices["monthly"]
        year_ref = indices["annual"]
        close(month_ref, references["monthly"], "S&P mensuel HTML")
        # Les études de cette famille à indice annuel s'arrêtent en 2015 ou avant.
        close(year_ref, references["annual"][: len(year_ref)], "S&P annuel HTML")
        for row in rows.itertuples():
            key = row.code, row.nom, row.debut
            obj, vals = exports.pop(key)
            self.pool[key] = row
            require(obj["end"] == row.fin and row.type == "courbe", key, "fin")
            source = obj.get("originSources", {}).get(row.debut, obj["source"])
            require(source == row.source and (ROOT / source).is_file(), key, "source")
            require(
                row.principal == int(not obj.get("extra", False)), key, "vue principale"
            )
            require(
                row.test_reussi
                == int(row.serie == identifiers.loc[row.code, "cle_testee"]),
                key,
                "sélection historique",
            )
            line = daily.get_group(row.id)
            month_list = months(str(pd.Period(row.debut, freq="M") - 1), row.fin)
            require(line.mois.tolist() == list(month_list), key, "calendrier")
            require(
                row.initial == CASH == vals[0] and row.final == vals[-1], key, "soldes"
            )
            close(line.capital, vals, key, "HTML et SQLite", tol=1e-8, rtol=0)
            require(
                row.indice == ("annual" if row.debut < "1991-01" else "monthly"),
                key,
                "type d'indice",
            )
            ref = indices[row.indice]
            close(
                row.sp500,
                CASH * ref[row.fin] / ref[month_list[0]],
                key,
                "S&P",
                tol=0.0002,
            )
            spans = years.get_group(row.id)
            expected_years = range(int(row.debut[:4]), int(row.fin[:4]) + 1)
            require(list(spans.an) == list(expected_years), key, "années")
            starts = [max(row.debut, f"{y}-01") for y in expected_years]
            ends = [min(row.fin, f"{y}-12") for y in expected_years]
            complete = [
                a.endswith("-01") and b.endswith("-12")
                for a, b in zip(starts, ends, strict=True)
            ]
            require(
                spans.debut.tolist() == starts
                and spans.fin.tolist() == ends
                and spans.complete.tolist() == complete,
                key,
                "années entières et partielles",
            )
            pos = np.flatnonzero(month_list.str.endswith("-12"))
            ix = np.r_[0, pos[pos > 0]]
            levels = np.asarray(vals)[ix]
            points = ref.loc[month_list[ix]].to_numpy()
            close(spans.capital_debut, levels[:-1], key, "ouvertures")
            close(spans.capital_fin, levels[1:], key, "clôtures")
            close(
                spans.rendement_pct, 100 * (levels[1:] / levels[:-1] - 1), key, "annuel"
            )
            close(
                spans.sp500_pct,
                100 * (points[1:] / points[:-1] - 1),
                key,
                "indice annuel",
                tol=0.00001,
            )
            check = self.report.setdefault(
                row.code,
                {
                    "comptes": 0,
                    "soldes": 0,
                    "annees": 0,
                    "ecart_max_usd": 0,
                    "arrondis_4_differents": 0,
                    "soldes_lus_dans_les_trajectoires": 0,
                    "departs_2018": 0,
                    "principales": set(),
                },
            )
            if row.principal:
                check["principales"].add(row.nom)
            check["comptes"] += 1
            check["soldes"] += len(line)
            check["annees"] += len(spans)
            self.checked[key] = np.array(vals[1:])
        require(not exports and len(rows) == len(self.pool), "exhaustivité des comptes")
        for code, stats in self.report.items():
            stats["principales"] = sorted(stats["principales"])
            REPORT[code]["site"] = stats

    def compare(self, code, name, start, values, from_file=None):
        key = code, name, start
        want = self.checked.pop(key)
        require(len(want) == len(values), key, "longueur")
        err = close(values, want, key, "recomposition et site", tol=0.000055, rtol=0.0)
        different = np.flatnonzero(np.round(np.asarray(values), 4) != want)
        self.report[code]["arrondis_4_differents"] += len(different)
        # L'arrondi à quatre décimales puis au centime peut différer d'un
        # arrondi directement au centime juste au voisinage d'un demi-centime.
        original = float(np.asarray(values)[-1])
        terminal = Decimal(str(original)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        displayed = Decimal(str(want[-1])).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        if terminal != displayed:
            require(abs(terminal - displayed) == Decimal("0.01"), key, "double arrondi")
            self.report[code].setdefault("double_arrondi_final", []).append(
                {
                    "serie": name,
                    "debut": start,
                    "recomposition": original,
                    "site": float(want[-1]),
                }
            )
        if start == "2018-01":
            require(
                len(want) == 84 and not len(different), key, "départ autonome du projet"
            )
            self.report[code]["departs_2018"] += 1
        for i in different:
            detail = {
                "serie": name,
                "debut": start,
                "mois": str(pd.Period(start, "M") + int(i)),
                "recomposition": float(np.asarray(values)[i]),
                "source_trajectoire": None
                if from_file is None
                else float(np.asarray(from_file)[i]),
                "page": float(want[i]),
            }
            self.report[code].setdefault("detail_des_arrondis", []).append(detail)
        if from_file is not None:
            rounded = np.round(np.asarray(from_file, dtype=float), 4)
            require(
                np.array_equal(rounded, want), key, "arrondi du fichier vers le site"
            )
            self.report[code]["soldes_lus_dans_les_trajectoires"] += len(want)
        self.report[code]["ecart_max_usd"] = max(
            self.report[code]["ecart_max_usd"], err
        )

    def done(self):
        require(not self.checked, "comptes non rapprochés", list(self.checked)[:4])
        require(
            sum(row["departs_2018"] for row in self.report.values()) == 154,
            "cohorte janvier 2018",
        )


def jkp_inputs(code):
    """Retrouver les groupes par couverture, puis comparer aux déclarations."""
    home = LAB / FOLDER[code]
    checksums = metadata(home / "results/sha256.json")
    for item in (home / "results").iterdir():
        if item.name != "sha256.json" and item.is_file():
            verified(item, checksums[str(item.relative_to(ROOT))])
    src = DATA / FOLDER[code] / "terciles.csv"
    verified(src, checksums[str(src.relative_to(ROOT))])
    raw = pd.read_csv(src, float_precision="round_trip")
    fields = [(name, k) for name in STYLES for k in (1, 2, 3)] + [("mkt", 0)]
    require(set(zip(raw.name, raw.pf, strict=True)) == set(fields), code, "terciles")
    require((raw.n > 0).all() and np.isfinite(raw.ret).all(), code, "valeurs")
    countries = sorted(set(raw.location))
    stamp = metadata(home / "sources.json")
    if code != "H45":
        expected = {}
        for file in stamp["files"]:
            country, name, freq, weight = re.findall(
                r"\[([^\]]+)\]", unquote(file["url"])
            )
            require(
                freq == "monthly" and weight == ("vw" if name == "mkt" else "vw_cap"),
                code,
                "noms des sources",
            )
            expected[country, name] = file["slice_rows"]
        require(
            expected == raw.groupby(["location", "name"]).size().to_dict(),
            code,
            "volumes par fichier",
        )
        ratesfile = DATA / "global_factors/us_factors.csv"
        verified(ratesfile, stamp["us_factors_sha256"])
        rf = pd.read_csv(ratesfile, index_col="month", dtype={"month": str}).RF / 100
        rf.index = rf.index.str[:4] + "-" + rf.index.str[4:]
    else:
        ratesfile = src.with_name("rates.csv")
        verified(ratesfile, checksums[str(ratesfile.relative_to(ROOT))])
        rf = pd.read_csv(ratesfile, index_col="month").RF_percent / 100
        files = metadata(LAB / "country_styles/sources.json")["files"]
        master = {row["url"]: row["full_archive_sha256"] for row in files}
        for name in (*STYLES, "mkt"):
            archive = stamp["archives"][name]
            require(
                master[archive["url"]] == archive["sha256"],
                code,
                name,
                "continuité des sources",
            )
    calendar = (
        months("1951-01", "1990-12")
        if code == "H45"
        else months("2004-01" if code == "H43" else "1991-01", "2024-12")
    )
    require(
        raw.month.isin(calendar).all()
        and rf.index.is_unique
        and rf.index.max() <= "2024-12",
        code,
        "dates",
    )
    full = raw.pivot(index=["location", "month"], columns=["name", "pf"], values="ret")
    full = full.reindex(
        index=pd.MultiIndex.from_product([countries, calendar]), columns=fields
    )
    eligible = full.notna().all(axis=1).unstack(level=0)
    primary = COUNTRIES[code]
    notes = REPORT[code]
    notes["pays_avec_series"] = len(countries)
    if code == "H42":
        require(
            set(countries) == set(primary + ["grc", "irl", "nzl", "prt", "usa"]),
            code,
            "univers",
        )
        require(
            set(eligible.columns[eligible.all()]) == set(primary + ["usa"]),
            code,
            "continuité",
        )
    if code == "H43":
        other = set(primary + ["rus"])
        require(
            len(set(stamp["series_unavailable"])) == 28 and len(countries) == 44,
            code,
            "liste",
        )
        require(
            not set(countries).intersection(
                COUNTRIES["H42"] + ["grc", "irl", "nzl", "prt", "usa"]
            ),
            code,
            "pays commun",
        )
        pre, post = eligible.iloc[:12].sum(), eligible.iloc[12:].sum()
        initial = set(eligible.columns[pre.eq(12)])
        require(
            initial == other - {"bra", "qat"}
            and set(eligible.columns[post.eq(240)]) == set(primary),
            code,
            "continuité",
        )
        expected = pd.DataFrame(
            {
                "n2004": pre,
                "n2005_2024": post,
                "primary": post.eq(240),
                "prior": pre.eq(12),
            }
        )
        compare = output(code, "coverage.csv", index_col="country")
        pd.testing.assert_frame_equal(compare, expected, check_names=False)
        require(
            eligible.loc[:"2022-07", "rus"].all()
            and not eligible.loc["2022-08":, "rus"].any(),
            code,
            "Russie",
        )
        notes["non_couverts"] = len(stamp["series_unavailable"])
        require(
            set(stamp["codes"]) == set(countries)
            and not set(countries).intersection(stamp["series_unavailable"]),
            code,
            "liste du catalogue",
        )
        notes["groupe_2004"] = sorted(initial)
        notes["couverture_2004_bresil_qatar"] = [int(pre.bra), int(pre.qat)]
        rus = raw.loc[raw.location.eq("rus")]
        require(
            rus.month.max() == "2022-07" and len(rus[rus.month.eq("2022-07")]) == 10,
            code,
            "dernières données russes",
        )
        notes["effectifs_russie_juillet_2022"] = (
            rus[rus.pf.isin([0, 3]) & rus.month.eq("2022-07")]
            .set_index("name")
            .n.to_dict()
        )
        calendar = calendar[12:]
    panel = {}
    for location in countries:
        avail = eligible.loc[calendar, location].to_numpy()
        if code == "H43" and location not in primary + ["rus"]:
            continue
        limits = np.flatnonzero(np.diff(np.r_[False, avail, False]))
        start, stop = max(
            zip(limits[::2], limits[1::2], strict=True),
            key=lambda pair: pair[1] - pair[0],
        )
        x = full.loc[location].loc[calendar[start:stop]]
        gross = x.to_numpy() + 1 + rf.loc[x.index].to_numpy()[:, None]
        require(np.isfinite(gross).all() and (gross > 0).all(), code, location)
        panel[location] = x.index, gross
    keep = raw.location.isin(primary) & raw.month.isin(calendar) & raw.pf.eq(3)
    require(
        set(raw) == {"location", "month", "name", "pf", "n", "ret"},
        code,
        "données uniquement agrégées",
    )
    require(
        len(raw.loc[raw.location.isin(primary) & raw.month.eq(calendar[-1])])
        == 10 * len(primary),
        code,
        "dernier mois complet",
    )
    notes["pays_principaux"] = primary
    notes["dernier_mois"] = calendar[-1]
    points = raw.loc[keep].groupby("name").n.idxmin()
    notes["dates_effectifs_min"] = (
        raw.loc[points].set_index("name")[["month", "location"]].to_dict("index")
    )
    notes["couverture_hors_groupe"] = {
        country: [idx[0], idx[-1], len(idx)]
        for country, (idx, _) in panel.items()
        if country not in primary
    }
    notes["effectifs_min_tercile_haut"] = raw[keep].groupby("name").n.min().to_dict()
    notes["observations"] = len(raw)
    if code != "H45":
        factors = DATA / "style_checks/factors.csv"
        verified(factors, metadata(LAB / "style_checks/sources.json")["slice_sha256"])
        published = pd.read_csv(factors, float_precision="round_trip").pivot(
            index=["location", "month"], columns="name", values="ret"
        )
        idx = pd.MultiIndex.from_product([primary, calendar])
        x = full.loc[idx].to_numpy()
        close(
            x[:, 2:9:3] - x[:, :9:3],
            published.loc[idx, list(STYLES)],
            code,
            "haut moins bas",
            tol=2e-15,
            rtol=0,
        )
        distances = np.abs(
            x[:, 2:9:3] - x[:, :9:3] - published.loc[idx, list(STYLES)].to_numpy()
        )
        records = pd.read_csv(LAB / "style_checks/matched.csv")
        reported = (
            records[records.study.eq(FOLDER[code])].set_index("name").loc[list(STYLES)]
        )
        close(reported["count"], len(idx), code, "nombre de contrôles des terciles")
        close(
            np.column_stack((distances.max(axis=0), distances.mean(axis=0))),
            reported[["max", "mean"]],
            code,
            "écarts de facteurs",
            tol=2e-15,
            rtol=0.0,
        )
        notes["facteurs_agreges_concordants"] = len(idx) * 3
    return panel


def jkp_paths(gross, scale):
    """Quatre colonnes, sélection rééquilibrée et trois comptes sans arbitrage."""
    fee = 0.001 * scale
    before = np.repeat([0.01, 0.005, 0.005], 3)
    g = gross[:, :9] * np.power(1 - scale * before, 1 / 12)
    high = g[:, 2::3]
    # Les flux d'un même mois sont linéaires en capital initial. On calcule
    # l'arbitrage du mois suivant pour 1 USD détenu au début du mois courant.
    carried = self_finance(high[:-1] * WEIGHTS, WEIGHTS, fee)
    selection = np.cumprod(np.r_[1, carried]) * (high @ WEIGHTS)
    passive = g.cumprod(axis=0)
    values = np.column_stack(
        (
            selection,
            gross[:, 9].cumprod(),
            passive @ np.repeat(WEIGHTS / 3, 3),
            passive[:, 2::3] @ WEIGHTS,
        )
    )
    values *= CASH / (1 + fee)
    values[-1] *= 1 - fee
    return values


def style_windows(code, site, panel, group):
    """Contrôler les redémarrages archivés en réutilisant les facteurs mensuels."""
    base = LAB / "style_windows"
    saved = pd.concat(
        [pd.read_csv(base / p) for p in ("project.csv", "windows.csv.gz")]
    )
    saved = saved[saved.study == code]
    places = COUNTRIES[code] + (["usa"] if code == "H42" else [])
    cal = panel[places[0]][0]
    starts = cal.get_indexer(saved.start)
    stops = cal.get_indexer(saved.end)
    require(
        (starts >= 0).all()
        and ((stops - starts + 1) == saved.years.to_numpy() * 12).all(),
        code,
        "fenêtres",
    )
    paths = {}
    for country in places:
        g = panel[country][1]
        factors = g.copy()
        factors[:, :9] *= (1 - np.repeat([0.01, 0.005, 0.005], 3)) ** (1 / 12)
        high = factors[:, 2:9:3]
        drift = self_finance(high[:-1] * WEIGHTS, WEIGHTS, 0.001)
        prefix = np.vstack((np.ones(10), factors.cumprod(axis=0)))
        reinvested = np.r_[1, drift].cumprod()
        paths[country] = (prefix, reinvested, high @ WEIGHTS)

    def range_values(place, first, last):
        prefix, reinvested, high = paths[place]
        total = prefix[last + 1] / prefix[first]
        return np.column_stack(
            (
                reinvested[last] / reinvested[first] * high[last],
                total[:, 9],
                total[:, :9] @ np.repeat(WEIGHTS / 3, 3),
                total[:, 2:9:3] @ WEIGHTS,
            )
        ) * (CASH * 0.999 / 1.001)

    for name in [*places, "group"]:
        choose = saved.country.eq(name).to_numpy()
        first, last = starts[choose], stops[choose]
        vals = (
            np.mean([range_values(p, first, last) for p in COUNTRIES[code]], axis=0)
            if name == "group"
            else range_values(name, first, last)
        )
        columns = ["selection", "market", "neutral", "hold"]
        close(vals, saved.loc[choose, columns], code, name, "fenêtres")
    REPORT[code]["fenetres"] = len(saved)
    compare_windows(code, saved, cal)
    # La page publie des redémarrages à chaque janvier et en avril 2023.
    by_origin = {}
    declared = output(code, "monthly.csv")
    for key, row in site.pool.items():
        if row.code != code:
            continue
        tag = row.serie
        location = tag.removeprefix("hold-")
        if location.startswith("international"):
            location = "group"
        elif location == "us":
            location = "usa"
        first = cal.get_loc(row.debut)
        require(row.debut.endswith("-01") or row.debut == "2023-04", "origine", key)
        if first not in by_origin:
            last = np.arange(first, len(cal))
            current = {p: range_values(p, first, last) for p in places}
            current["group"] = np.mean([current[p] for p in COUNTRIES[code]], axis=0)
            by_origin[first] = current
        vals = by_origin[first][location][:, 3 if tag.startswith("hold-") else 0].copy()
        vals[:-1] /= 0.999
        raw = None
        if first == 0:
            field = "hold" if tag.startswith("hold-") else code
            raw = declared.loc[declared.country.eq(location), field]
        site.compare(*key, vals, raw)
    close(by_origin[0]["group"][-1], group[-1], code, "groupe et site")


def signs_exact(blocks):
    """Nombre de signes au moins aussi favorables par sommes de deux moitiés."""

    def subset(block):
        values = np.zeros(1)
        for x in block:
            values = np.r_[values, values + x]
        return values

    left, right = np.array_split(blocks, 2)
    a, b = subset(left), np.sort(subset(right))
    # Inverser les signes d'un sous-ensemble augmente le total uniquement
    # si la somme de ses composantes est négative ou nulle.
    return np.searchsorted(b, -a, side="right").sum() / (len(a) * len(b))


def jkp_diagnostics(code, series, cases):
    diagnostics = LAB / "style_checks"
    signs = pd.read_csv(diagnostics / "signs.csv")
    cost = pd.read_csv(diagnostics / "costs.csv")
    for row in signs[signs.study.eq(FOLDER[code])].itertuples():
        col = ["market", "neutral", "hold"].index(row.ref) + 1
        gaps = series[:, 0] - series[:, col]
        blocks = gaps.reshape(-1, row.block_months).sum(axis=1)
        require(
            len(blocks) == row.blocks and (blocks > 0).sum() == row.positive_blocks,
            code,
            "signes",
        )
        p = signs_exact(blocks)
        close(
            [12 * gaps.mean(), p, min(1.0, 12 * p)],
            [row.annual_log_gap, row.one_sided_sign_flip_p, row.bonferroni_12_checks],
            code,
            "test de signes",
            tol=2e-13,
        )
    for row in cost[cost.study.eq(FOLDER[code])].itertuples():
        a = cases[row.active_cost][:, 0]
        refs = cases[row.reference_cost][:, 1:]
        hit = a[:, None] > refs
        close(
            [a.mean(), *refs.mean(axis=0)],
            [row.mean_final, row.mean_market, row.mean_neutral, row.mean_hold],
            code,
            "coûts",
        )
        close(
            [*hit.sum(axis=0), hit[:, :2].all(axis=1).sum()],
            [row.beats_market, row.beats_neutral, row.beats_hold, row.beats_both],
            code,
            "nombre de pays",
        )
    notes = REPORT[code]
    picks = cases[1]
    notes["devant_les_deux"] = int((picks[:, 0] > picks[:, 1:3].max(axis=1)).sum())
    notes["devant_conservation"] = int((picks[:, 0] > picks[:, 3]).sum())
    notes["devant_a_couts_doubles_contre_gratuits"] = int(
        (cases[2][:, 0] > cases[0][:, 1:3].max(axis=1)).sum()
    )


def terminal_style(gross, path):
    """Séparer le dernier arbitrage, le rendement du dernier mois et la vente.

    Le dernier arbitrage est résolu en dollars par dichotomie sur le budget de
    la veille. Les trois autres comptes portent leurs propres positions depuis
    l'entrée. On n'utilise pas le solde de sortie pour calculer son coût.
    """
    retained = gross[:, :9] * (1 - np.repeat([0.01, 0.005, 0.005], 3)) ** (1 / 12)
    high = retained[:, 2::3]
    penultimate = high[-2] * WEIGHTS
    prior = path[-2, 0] * penultimate / penultimate.sum()
    lo, hi = 0.0, float(prior.sum())
    for _ in range(60):
        x = (lo + hi) / 2
        if x + 0.001 * np.abs(x * WEIGHTS - prior).sum() <= prior.sum():
            lo = x
        else:
            hi = x
    invested = CASH / 1.001
    first = invested * np.array(
        [
            high[0] @ WEIGHTS,
            gross[0, -1],
            retained[0] @ np.repeat(WEIGHTS / 3, 3),
            high[0] @ WEIGHTS,
        ]
    )
    close(path[0], first, "premier mois des terciles")
    before_sale = np.array(
        [
            lo * (high[-1] @ WEIGHTS),
            path[-2, 1] * gross[-1, -1],
            invested * (np.prod(retained, axis=0) @ np.repeat(WEIGHTS / 3, 3)),
            invested * (np.prod(high, axis=0) @ WEIGHTS),
        ]
    )
    close(path[-1], 0.999 * before_sale, "liquidation des terciles", tol=1e-8)
    return 0.001 * before_sale


def jkp(site, code):
    panel = jkp_inputs(code)
    table = output(code, "capital.csv")
    trace = output(code, "monthly.csv")
    cols = [code, "market", "neutral", "hold"]
    primary = COUNTRIES[code]
    full = {}
    cases = {}
    notes = REPORT[code]
    year_tests = code == "H45"
    if year_tests:
        benchmark_file = DATA / "us_transfer/benchmark.csv"
        verified(
            benchmark_file,
            metadata(LAB / FOLDER[code] / "results/sha256.json")[
                "data/us_transfer/benchmark.csv"
            ],
        )
        benchmark_returns = (
            pd.read_csv(benchmark_file, index_col="year").sp_percent / 100
        )
        trace["country"] = "usa"
        table["country"] = "usa"
    keys = ["window", "scale", "country"]
    require(not table.duplicated(keys).any(), code, "doublons de comptes")
    keys_checked = 0
    for (window, scale), rows in table.groupby(["window", "scale"]):
        current = {}
        central = window == "full" and scale == 1
        for row in rows.itertuples():
            place = row.country
            if place not in panel:
                continue
            idx, gross = panel[place]
            a, b = (
                (f"{row.start}-01", f"{row.end}-12")
                if year_tests
                else (row.start, row.end)
            )
            # Les séries incomplètes H42 et la Russie H43 ont leur propre
            # période continue, retrouvée par jkp_inputs à partir des dix séries.
            last_first = {"H42": 2007, "H43": 2014, "H45": 1970}[code]
            anchors = {
                "full": (idx[0], idx[-1]),
                "first": (idx[0], f"{last_first}-12"),
                "second": (f"{last_first + 1}-01", idx[-1]),
                "recent": ("2017-01", idx[-1]),
                "since_1958": ("1958-01", idx[-1]),
            }
            require((a, b) == anchors[window], code, window, "plage", place)
            sub = idx.slice_indexer(a, b)
            require(idx[sub].equals(months(a, b)), code, a, b)
            values = jkp_paths(gross[sub], scale)
            current[place] = values
            if year_tests:
                levels = (
                    CASH * (1 + benchmark_returns.loc[row.start : row.end]).cumprod()
                )
                close(levels.iloc[-1], row.sp500, code, "S&P")
                if central:
                    yearly = output(code, "annual.csv", index_col="year")
                    close(yearly.sp500, levels, code, "S&P décembre")
                    close(yearly[cols], values[11::12], code, "décembre")
                    annual = profit(
                        np.column_stack((values[11::12], levels.to_numpy()))
                    )
        current["group"] = np.mean([current[p] for p in primary], axis=0)
        if window == "full":
            cases[scale] = np.stack([current[p][-1] for p in primary])
        if central and code == "H43":
            other = np.sum(
                [current[p] for p in primary if p not in {"bra", "qat"}], axis=0
            )
            russian = current["rus"]
            observed = len(russian)
            require(
                observed == 211 and len(other) == 240, code, "dernier mois de Russie"
            )
            for mode in ("prior_loss", "prior_cash"):
                value = np.zeros_like(other)
                value[:observed] = russian
                if mode == "prior_loss":
                    value[observed - 1] /= 0.999
                else:
                    value[observed:] = russian[-1]
                current[mode] = (value + other) / 15
                notes[mode] = current[mode][-1].tolist()
            spread = (current["prior_cash"] - current["prior_loss"]) * 15
            close(
                spread[: observed - 1], 0.0, code, "accord des comptes 2004 avant arrêt"
            )
            close(
                spread[observed - 1],
                -russian[-1] * 0.001 / 0.999,
                code,
                "seuls frais de sortie simulés en juillet",
            )
            close(
                spread[observed:],
                russian[-1],
                code,
                "gel ou perte totale à partir d'août",
            )
            notes["russie_dernier_solde"] = dict(
                zip(cols, russian[-1].tolist(), strict=True)
            )
            notes["russie_ecart_final_portefeuille_usd"] = float(spread[-1, 0] / 15)
        if year_tests:
            current.pop("group")
        require(set(current) == set(rows.country), code, "groupes", window, scale)
        for place, values in current.items():
            ref = rows[rows.country == place].iloc[0]
            close(values[-1], ref[cols], code, place, window, scale, "soldes")
            require(
                len(values) == (12 * ref.years if year_tests else ref.months),
                code,
                "mois",
                place,
            )
            keys_checked += 1
            if central:
                dates = trace[trace.country == place]
                require(
                    dates.month.tolist()
                    == list(panel[place if place in panel else primary[0]][0]),
                    code,
                    place,
                    "dates",
                )
                max_gap = close(values, dates[cols], code, place, "mois")
                notes["ecart_max_trajectoire_usd"] = max(
                    notes.get("ecart_max_trajectoire_usd", 0), max_gap
                )
                full[place] = values
    require(
        keys_checked == len(table) and sum(map(len, full.values())) == len(trace),
        code,
        "totaux",
    )
    notes["soldes"] = len(table) * len(cols)
    notes["mois_comptes"] = len(trace) * len(cols)
    charges = [terminal_style(panel[country][1], full[country]) for country in primary]
    notes["frais_sortie_terminaux"] = dict(
        zip(cols, np.mean(charges, axis=0).tolist(), strict=True)
    )
    if year_tests:
        paths = full["usa"]
        for col, label in enumerate(
            [
                "Trois critères · États-Unis avant 1991",
                "Marché américain avant 1991",
                "Panier neutre avant 1991",
                "Trois groupes conservés avant 1991",
            ]
        ):
            site.compare(code, label, "1951-01", paths[:, col], trace[cols[col]])
        gaps = annual[:, [0]] - annual[:, [1, 2, 4]]
        fields = ["market", "neutral", "sp500"]
        central_block, correction = 2, 14
    else:
        paths = full["group"]
        contrasts = np.mean([profit(full[p]) for p in primary], axis=0)
        gaps = contrasts[:, [0]] - contrasts[:, [1, 2]]
        fields = ["market", "neutral"]
        central_block, correction = 12, 11 if code == "H42" else 13
        omitted = output(code, "leave_one_out.csv", index_col="omitted")
        require(set(omitted.index) == set(primary), code, "retraits")
        for place in primary:
            close(
                np.mean([full[x][-1] for x in primary if x != place], axis=0),
                omitted.loc[place, cols],
                code,
                "retrait",
                place,
            )
        jkp_diagnostics(code, contrasts, cases)
        style_indices(code, panel, full, table)
        style_components(code, panel)
        style_windows(code, site, panel, paths)
    notes["pleine_periode"] = dict(zip(cols, paths[-1].tolist(), strict=True))
    tests = output(code, "tests.csv")
    for block, rows in tests.groupby("block"):
        boot = resample(gaps, block, 49999, int(code[1:] * 2), 1 if year_tests else 12)
        ref = rows.set_index("ref").loc[fields]
        close(
            boot,
            ref[["log_gap_annual", "low_95", "high_95", "p"]],
            code,
            block,
            "blocs",
            tol=1e-10,
        )
        if block == central_block:
            notes["p_brute"] = float(max(boot[:, -1]))
    verdict = output(code, "decision.csv").iloc[0]
    close(notes["p_brute"], verdict.p_joint, code, "p commune")
    notes["p_corrigee"] = min(1.0, notes["p_brute"] * correction)
    close(notes["p_corrigee"], verdict[f"bonferroni{correction}"], code, "Bonferroni")


INDEX_DISTRIBUTIONS = {
    "DIA": {
        "2000-12-15": 0.24599,
        "2001-01-19": 0.0,
        "2007-07-20": 0.28515,
        "2014-10-17": 0.14254,
    },
    "QQQ": {"2010-06-25": 0.0, "2020-09-21": 0.38824},
}


@cache
def passive_references():
    """Indices de contexte des analyses complémentaires, sans changer le test."""
    directory = LAB / "passive_indices"
    fingerprints = metadata(directory / "sources.json")["sha256"]
    base = benchmark()["monthly"]
    relatives = {"SP500TR": base / base.shift()}
    for name in ("developed", "ex_us", "em"):
        source = (
            DATA / "passive_indices/developed.csv"
            if name == "developed"
            else DATA / "global_factors" / f"{name}_factors.csv"
        )
        verified(source, fingerprints["developed.csv" if name == "developed" else name])
        amounts = pd.read_csv(source, index_col="month")
        amounts.index = pd.to_datetime(
            amounts.index.astype(str), format="%Y%m"
        ).strftime("%Y-%m")
        require(amounts.index.max() == "2024-12", name, "fin des séries")
        relatives[name] = 1 + (amounts["Mkt-RF"] + amounts.RF) / 100
    for name, events in INDEX_DISTRIBUTIONS.items():
        path = DATA / "index_rotation" / f"{name}.parquet"
        verified(path, fingerprints[name])
        raw = pd.read_parquet(
            path, columns=["Close", "Dividends"], filters=[("Date", "<=", LAST_DAY)]
        )
        for date, amount in events.items():
            raw.loc[date, "Dividends"] = amount
        gross = (raw.Close + raw.Dividends) / raw.Close.shift()
        relatives[name] = gross.groupby(gross.index.strftime("%Y-%m")).prod()
    annual = pd.read_csv(directory / "annual_check.csv", index_col="year")
    spot = base[base.index.str.endswith("-12")]
    close(spot.pct_change().iloc[1:], annual.return_total, "S&P", "années", tol=1e-10)
    close(spot.iloc[1:], annual.from_1991_usd, "S&P", "1991", tol=1e-6)
    close(
        spot.loc["2005-01":] * CASH / spot.loc["2004-12"],
        annual.from_2005_usd.loc[2005:],
        "S&P",
        "2005",
        tol=1e-6,
    )
    result = pd.DataFrame(relatives).loc["1991-01":"2024-12"]
    expected = pd.read_csv(directory / "monthly.csv")
    for code, group in expected.groupby("study"):
        for field in result:
            if group[field].isna().all():
                continue
            actual = result.loc[group.month, field].cumprod() * CASH
            close(actual, group[field], code, field, "indice mensuel")
    return result


def compare_windows(code, windows, cal):
    """Contrôler la totalité des comparaisons d'indices et des résumés d'horizon."""
    extras = passive_references()
    starts = cal.get_indexer(windows.start)
    stops = cal.get_indexer(windows.end)
    for name in extras.columns:
        covered = windows[name].notna().to_numpy()
        if not covered.any():
            continue
        a, b = starts[covered], stops[covered]
        returns = extras.loc[cal, name].to_numpy()
        require(
            np.isfinite(returns[a.min() : b.max() + 1]).all(),
            code,
            name,
            "indice absent",
        )
        factors = np.r_[1, returns[a.min() :].cumprod()]
        close(
            CASH * factors[b - a.min() + 1] / factors[a - a.min()],
            windows.loc[covered, name],
            code,
            name,
            "fenêtres",
        )
    saved = pd.read_csv(LAB / "style_windows/summary.csv")
    done = 0
    by_size = windows.groupby(["country", "years"])
    for row in saved.loc[saved.study.eq(code)].itertuples():
        series = by_size.get_group((row.country, row.years)).sort_values("start")
        n = len(cal) - row.years * 12 + 1
        require(
            series.start.tolist() == list(cal[:n]),
            code,
            row.country,
            row.ref,
            "mois de départ",
        )
        ref = (
            series[["market", "neutral"]].max(axis=1)
            if row.ref == "both"
            else (CASH if row.ref == "initial" else series[row.ref])
        )
        gaps = series.selection / ref - 1
        close(
            [
                n,
                (gaps > 0).sum(),
                (gaps == 0).sum(),
                gaps.median(),
                gaps.min(),
                gaps.max(),
            ],
            [row.windows, row.wins, row.ties, row.median, row.worst, row.best],
            code,
            row.ref,
            "résumés",
            tol=1e-10,
        )
        require(
            series.start.iloc[gaps.argmin()] == row.worst_start
            and series.start.iloc[gaps.argmax()] == row.best_start,
            code,
            row.ref,
            "extrêmes",
        )
        if (
            row.country == "group"
            and row.years == 10
            and row.ref in ("both", "hold", "SP500TR")
        ):
            REPORT[code].setdefault("victoires_sur_10_ans", {})[row.ref] = [
                row.wins,
                row.windows,
            ]
        done += 1
    REPORT[code]["resumes_horizons"] = done
    project = windows.loc[windows.country.eq("group") & windows.years.eq(7)]
    require(
        len(project) == 1
        and project.start.item() == "2018-01"
        and project.end.item() == "2024-12",
        code,
        "période commune",
    )
    REPORT[code]["projet"] = (
        project[["selection", "market", "neutral", "hold", "SP500TR"]].iloc[0].to_dict()
    )


def style_indices(code, panels, full, table):
    directory = LAB / "passive_indices"
    columns = [code, "market", "neutral", "hold"]
    extras = passive_references()
    saved = pd.read_csv(directory / "summary.csv")
    for row in saved[saved.study.eq(code)].itertuples():
        region = table[
            table.country.eq("group") & table.window.eq(row.window) & table.scale.eq(1)
        ]
        require(
            len(region) == 1
            and region.start.item() == row.first
            and region.end.item() == row.last,
            code,
            "fenêtre",
        )
        active = region[code].item()
        if row.rule in extras:
            factors = extras.loc[row.first : row.last, row.rule]
            require(factors.notna().all(), code, row.rule, "référence")
            amount = CASH * factors.prod()
        else:
            amount = active if row.rule == "selection" else region[row.rule].item()
        years = len(months(row.first, row.last)) / 12
        close(
            [amount, (amount / CASH) ** (1 / years) - 1, active - amount],
            [row.final, row.cagr, row.gap_usd],
            row.rule,
            "passifs indiciels",
        )
        if row.window == "full" and row.rule == "SP500TR":
            REPORT[code]["indice_affiche"] = float(amount)
    bridge = pd.read_csv(directory / "bridge.csv")
    cal = panels[COUNTRIES[code][0]][0]
    for row in bridge[bridge.study.eq(code)].itertuples():
        path = full[row.country][:, columns.index(row.rule)]
        initial = path[cal.get_loc("2017-12")]
        close(
            [initial, path[-1], path[-1] / initial],
            [row.start_2017_12, row.end_2024_12, row.multiple],
            code,
            "comptes existants",
        )
    evidence = LAB / "style_checks"
    risk = pd.read_csv(evidence / "risk.csv")
    group = full["group"]
    for row in risk[risk.study.eq(FOLDER[code])].itertuples():
        vals = np.r_[CASH, group[:, columns.index(row.rule)]]
        years = len(group) / 12
        vol = np.std(vals[1:] / vals[:-1], ddof=1) * np.sqrt(12)
        decline = vals / np.maximum.accumulate(vals) - 1
        factual = [
            years,
            vals[-1],
            (vals[-1] / CASH) ** (1 / years) - 1,
            decline.min(),
            vol,
            vals[-1] / group[-1, 1] - 1,
            1 - (vals[-1] / group[-1, 0]) ** (1 / years),
        ]
        close(
            factual,
            [
                row.years,
                row.final,
                row.cagr,
                row.max_drawdown,
                row.annual_volatility,
                row.relative_to_market,
                row.annual_cost_to_tie,
            ],
            code,
            "risque",
        )
        require(row.trough == cal[decline.argmin() - 1], code, "creux")
        if row.rule == code:
            REPORT[code]["recul_maximal"] = float(decline.min())
    local = pd.read_csv(evidence / "country.csv")
    records = table[table.scale.eq(1)].set_index(["country", "window"])
    expected = local[local.study.eq(FOLDER[code])]
    require(len(expected) == 4 * len(COUNTRIES[code]), code, "sensibilité par pays")
    for row in expected.itertuples():
        source = records.loc[row.country, row.window]
        years = source.months / 12
        final = source[columns].to_numpy(dtype=float)
        change = (final / CASH) ** (1 / years) - 1
        close(
            [
                years,
                final[0],
                change[0],
                *final[1:],
                *(change[0] - change[1:]),
                final[0] > max(final[1:3]),
            ],
            [
                row.years,
                row.final,
                row.cagr,
                row.final_market,
                row.final_neutral,
                row.final_hold,
                row.delta_cagr_market,
                row.delta_cagr_neutral,
                row.delta_cagr_hold,
                row.both,
            ],
            code,
            row.country,
            "comparatif",
        )


def attribution_terms(gross):
    """Décomposer les deux rendements en cinq effets, aux frais observés.

    La variation de la poche active est déduite des soldes recomposés. On isole
    ensuite son coût de rééquilibrage par le budget des montants échangés.
    """
    ledger = jkp_paths(gross, 1)
    count = len(ledger)
    moving, passive = ledger[:, :2].T
    active_before = np.r_[CASH, moving[:-1]]
    a = moving / active_before
    b = passive / np.r_[CASH, passive[:-1]]
    combined = np.ones(count)
    combined[0] /= 1.001
    combined[-1] *= 0.999
    top = gross[:, 2:9:3]
    centroid = gross[:, :9].reshape(count, 3, 3).mean(axis=-1)
    market = gross[:, [9]]
    before = top * WEIGHTS * (np.array([0.99, 0.995, 0.995]) ** (1 / 12))
    net = before.sum(axis=1)
    positions = moving[:-1, None] * before[:-1] / net[:-1, None]
    after = moving[1:] / net[1:]
    after[-1] /= 0.999
    turnover = np.abs(positions - after[:, None] * WEIGHTS).sum(axis=1)
    rebalance = np.r_[0, -0.001 * turnover / moving[:-1]] * net
    source = (
        np.column_stack(
            (
                WEIGHTS * (top - market),
                net - top @ WEIGHTS,
                rebalance,
                WEIGHTS * (top - centroid),
                WEIGHTS * (centroid - market),
            )
        )
        * combined[:, None]
    )
    close(source[:, :5].sum(axis=1), a - b, "écart expliqué", tol=1e-12)
    close(source[:, :3], source[:, 5:8] + source[:, 8:11], "trois styles", tol=1e-12)
    # La dérivée du logarithme en b donne la limite lorsque a et b coïncident.
    log_weight = (
        np.divide(np.log1p((a - b) / b), a - b, out=1 / b, where=a != b) * 12 / count
    )
    usd_weight = active_before * (passive[-1] / passive)
    contrasts = np.vstack((log_weight, usd_weight)) @ source
    result = np.column_stack(
        [
            contrasts,
            contrasts[:, :5].sum(axis=1),
            contrasts[:, 5:8].sum(axis=1),
            contrasts[:, 8:11].sum(axis=1),
        ]
    )
    close(
        result[:, 11],
        [12 * np.log(moving[-1] / passive[-1]) / count, moving[-1] - passive[-1]],
        "soldes et contributions",
        tol=1e-9,
    )
    return result


def style_components(code, panels):
    base = LAB / "style_attribution"
    countries = COUNTRIES[code]
    detail = pd.read_csv(
        base / "detail.csv", index_col=["study", "window", "unit", "country"]
    )
    totals = pd.read_csv(
        base / "summary.csv", index_col=["study", "window", "unit", "country"]
    )
    n_detail = n_total = 0
    for period, first in [
        ("full", None),
        ("recent", "2017-01"),
        ("project", "2018-01"),
    ]:
        parts = {}
        for place in countries + (["usa"] if code == "H42" else []):
            index, raw = panels[place]
            subset = raw if first is None else raw[index.get_loc(first) :]
            parts[place] = attribution_terms(subset)
        parts["group"] = np.mean([parts[region] for region in countries], axis=0)
        for place, values in parts.items():
            for kind, actual in zip(("annual_log", "usd"), values, strict=True):
                key = code, period, kind, place
                close(
                    actual,
                    detail.loc[key],
                    key,
                    "détail",
                    tol=1e-7 if kind == "usd" else 1e-11,
                )
                n_detail += 1
                if place in ("group", "usa"):
                    close(
                        actual,
                        totals.loc[key],
                        key,
                        "synthèse",
                        tol=1e-7 if kind == "usd" else 1e-11,
                    )
                    n_total += 1
                if (period, place, kind) == ("full", "group", "usd"):
                    REPORT[code]["ecart_marche_usd"] = dict(
                        zip(detail.columns[:5], actual[:5].tolist(), strict=True)
                    )
    require(
        len(detail.loc[code]) == n_detail and len(totals.loc[code]) == n_total,
        code,
        "nombre d'attributions",
    )
    REPORT[code]["attributions"] = n_detail


REGIONS = {"us": "États-Unis", "ex_us": "Hors États-Unis", "em": "Émergents"}
FG_NAMES = {
    "H34": "Mélange fixe",
    "H35": "Allocation adaptative",
    "winners": "Gagnants seuls",
    "value_profit": "Rentabilité et prix",
    "initial_H34": "Mélange fixe conservé",
    "initial_H35": "Allocation initiale conservée",
    "large_H34": "Grandes entreprises",
    "neutral": "Panier neutre rééquilibré",
    "market": "Marché régional",
    "passive": "Panier régional conservé",
}


def return_statistics(path, rf):
    values = np.r_[CASH, path]
    returns = values[1:] / values[:-1] - 1
    excess = returns - rf
    return [
        values[-1],
        (values[-1] / CASH) ** (12 / len(rf)) - 1,
        (values / np.maximum.accumulate(values)).min() - 1,
        np.std(returns, ddof=1) * np.sqrt(12),
        np.mean(excess) / np.std(excess, ddof=1) * np.sqrt(12),
    ]


def french_region(region):
    """Sélectionner les cases à partir des en-têtes des neuf extraits bornés."""
    sources = metadata(LAB / "global_factors/sources.json")
    frames = []
    for kind in ("momentum", "fundamentals", "factors"):
        file = f"{region}_{kind}.csv"
        path = DATA / "global_factors" / file
        verified(path, sources[file]["csv_sha256"])
        x = pd.read_csv(path, index_col="month", na_values=[-99.99, -999.0])
        x.index = pd.to_datetime(x.index.astype(str), format="%Y%m").strftime("%Y-%m")
        require(x.index.equals(months(x.index[0], "2024-12")), file, "dates")
        frames.append(x / 100)
    # La notice de French écarte novembre 1990 hors États-Unis (protocole, tableau 1).
    start = {"us": "1963-07", "ex_us": "1990-12", "em": "1991-07"}[region]
    mom, value, factors = (frame.loc[start:] for frame in frames)
    require(
        mom.shape[1] == 6 and value.shape[1] == (4 if region == "em" else 32),
        region,
        "colonnes",
    )
    require(
        not mom.isna().any().any() and not value.isna().any().any(),
        region,
        "observations",
    )
    high = mom.columns.str.contains("HiPRIOR")
    cheap = value.columns.str.contains("HiBM|BM[34]")
    profitable = value.columns.str.contains("HiOP|OP[34]")
    require(
        high.sum() == 2 and (cheap & profitable).sum() == (1 if region == "em" else 8),
        region,
        "terciles et quartiles",
    )
    g = mom.loc[:, high].mean(axis=1)
    v = value.loc[:, cheap & profitable].mean(axis=1)
    factors["WML"] = g - mom.loc[:, mom.columns.str.contains("LoPRIOR")].mean(axis=1)
    market = factors["Mkt-RF"] + factors["RF"]
    gap = np.log1p(g) - np.log1p(v)
    log_market = np.log1p(market)
    trailing = log_market.rolling(24).sum()
    risk = log_market.rolling(6).std()
    features = pd.DataFrame(
        {
            "market_24": trailing,
            "risk_6": risk,
            "panic": risk * (trailing < 0),
            "gap_12": gap.rolling(12).sum(),
            "gap_risk_6": gap.rolling(6).std(),
        }
    ).shift(3)
    count = value.shape[1]
    weight_g = np.r_[high.astype(float) / 2, np.zeros(count)]
    weight_v = np.r_[
        np.zeros(6), (cheap & profitable).astype(float) / (cheap & profitable).sum()
    ]
    weights = {
        "winners": weight_g,
        "value_profit": weight_v,
        "H34": (weight_g + weight_v) / 2,
        "neutral": np.r_[np.full(6, 1 / 12), np.full(count, 0.5 / count)],
    }
    if region != "em":
        large = np.r_[
            mom.columns.str.startswith("BIG"), value.columns.str.match("BIG|ME2")
        ]
        weights["large_H34"] = weights["H34"] * large * 2
        close(weights["large_H34"].sum(), 1, region, "grandes capitalisations")
    return features, gap, factors, 1 + np.column_stack((mom, value)), weights


def reconstruct_ridge(regions):
    features, gap, *_ = regions["us"]
    fits = output("H35", "coefficients.csv")
    models = {}
    for year in range(1991, 2025):
        cut = f"{year - 1}-10"
        fit = fits[fits.year.eq(year)].set_index("variable").loc[features.columns]
        design = features.loc[:cut].dropna()
        mean, std = design.mean(), design.std(ddof=1).replace(0, 1)
        x = ((design - mean) / std).clip(-3, 3).to_numpy()
        target = gap.loc[design.index].to_numpy()
        # Pénalité par cinq observations artificielles de réponse nulle.
        augmented = np.vstack((x, np.sqrt(120) * np.eye(5)))
        response = np.r_[target - target.mean(), np.zeros(5)]
        beta = np.linalg.lstsq(augmented, response, rcond=None)[0]
        require(
            fit.end.eq(cut).all() and fit.months.eq(len(x)).all(), year, "apprentissage"
        )
        close(
            np.column_stack((mean, std, beta)),
            fit[["mean", "scale", "beta"]],
            year,
            "ridge",
            tol=1e-12,
        )
        models[year] = (mean.to_numpy(), std.to_numpy(), beta, len(x))
    projections = output("H35", "forecasts.csv")
    results = {}
    for region, (features, *_) in regions.items():
        check = projections[projections.region.eq(region)].set_index("month")
        start = "1992-01" if region == "em" else "1991-01"
        require(check.index.equals(months(start, "2024-12")), region, "prévisions")
        predictions = []
        for m, row in check.iterrows():
            year = int(m[:4])
            mean, std, beta, count = models[year]
            require(
                row.last_fit_month == f"{year - 1}-10"
                and row.fit_months == count
                and row.last_signal_month == str(pd.Period(m, freq="M") - 3),
                region,
                m,
                "chronologie",
            )
            signal = features.loc[m].to_numpy()
            if np.isfinite(signal).all():
                value = ((signal - mean) / std).clip(-3, 3) @ beta
                require(not row.warmup, region, m)
                close(value, row.forecast, m, region, "prévision", tol=1e-11)
                predictions.append(np.clip(0.5 + 50 * value, 0.25, 0.75))
            else:
                require(row.warmup and pd.isna(row.forecast), region, m, "amorce")
                predictions.append(0.5)
        close(predictions, check.weight, region, "allocation", tol=1e-11)
        results[region] = pd.Series(predictions, index=check.index)
    REPORT["H35"]["coefficients"] = len(fits)
    REPORT["H35"]["prévisions_et_amorces"] = len(projections)
    REPORT["H35"]["sans_historique"] = (
        projections.groupby("region").warmup.sum().to_dict()
    )
    return results


def financing(gross, weights, drag, rate, hold):
    """Soldes mensuels, encours échangés, deux types de frais et rotation."""
    n = len(gross)
    net = gross * drag
    initial = CASH / (1 + rate)
    if hold:
        end = np.cumprod(net, axis=0) * weights[0] * initial
        pos = np.vstack((weights[0] * initial, end[:-1]))
        switched = turnover = 0.0
    else:
        old = weights[:-1] * net[:-1]
        following = weights[1:]
        carry = self_finance(old, following, rate)
        scale = np.cumprod(np.r_[initial, carry])
        pos = weights * scale[:, None]
        end = pos * net
        exchanges = np.abs(pos[1:] - end[:-1]).sum(axis=1)
        switched = exchanges.sum()
        turnover = (exchanges / end[:-1].sum(axis=1)).sum() * 12 / n
        close(pos[1:].sum(axis=1) + rate * exchanges, end[:-1].sum(axis=1), "budget")
    internal = (pos * (gross - net)).sum()
    path = end.sum(axis=1)
    traded = initial + switched + path[-1]
    path[-1] *= 1 - rate
    return path, [traded, traded * rate, internal, turnover]


def french_account(frame, projections, row):
    _, _, factors, gross, targets = frame
    idx = factors.index.slice_indexer(row.start, row.end)
    n = row.months
    rate = {"central": 0.001, "free": 0.0, "double": 0.002}[row.scenario]
    name = row.account
    if name == "market":
        ex = factors.iloc[idx]
        market = (1 + ex["Mkt-RF"] + ex.RF).to_numpy()[:, None]
        return financing(market, np.ones((n, 1)), 1.0, rate, True)
    base = name.removeprefix("initial_")
    if name == "passive":
        base = "neutral"
    if base == "H35":
        mix = projections.loc[row.start : row.end].to_numpy()[:, None]
        weights = mix * targets["winners"] + (1 - mix) * targets["value_profit"]
    else:
        weights = np.broadcast_to(targets[base], (n, len(targets[base])))
    retention = np.r_[
        np.full(6, 1 - rate * 10), np.full(gross.shape[1] - 6, 1 - rate * 5)
    ] ** (1 / 12)
    return financing(
        gross[idx],
        weights,
        retention,
        rate,
        name.startswith("initial_") or name == "passive",
    )


def french_risk(factors, series, row):
    cols = (
        ["Mkt-RF"]
        if row.model == "market"
        else ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "WML"]
    )
    used = factors.loc[series.index, cols].dropna()
    require(
        len(used) == row.months and used.index[0] == row.first,
        row.region,
        row.account,
        "HAC",
    )
    x = np.column_stack((np.ones(len(used)), used))
    ret = series / series.shift(fill_value=CASH) - 1
    y = (ret.loc[used.index] - factors.loc[used.index, "RF"]).to_numpy()
    pseudo = np.linalg.pinv(x)
    beta = pseudo @ y
    innovation = pseudo[0] * (y - x @ beta)
    variance = innovation @ innovation
    for lag in range(1, 7):
        variance += 2 * (1 - lag / 7) * (innovation[lag:] @ innovation[:-lag])
    se = math.sqrt(variance)
    close(
        [beta[0], *beta[1:], se, beta[0] / se],
        [row.alpha_monthly, *[row[c] for c in cols], row.se_hac, row.alpha_t],
        row.region,
        row.account,
        "risque",
        tol=1e-8,
    )


def compare_tests(code, paths, block, seed):
    tests = output(code, "tests.csv")
    if code == "H38":
        tests["candidate"] = "H38"
    results = {}
    for size, rows in tests.groupby("block"):
        require(
            rows.draws.eq(49999).all() and rows.seed.eq(seed).all(), code, "tirages"
        )
        gaps = []
        for row in rows.itertuples():
            pair = paths[row.region][[row.candidate, row.benchmark]]
            differential = profit(pair)
            gaps.append(differential[:, 0] - differential[:, 1])
        boot = resample(np.column_stack(gaps), size, 49999, seed)
        close(
            boot,
            rows[["log_gap_annual", "low_95", "high_95", "p"]],
            code,
            size,
            "rééchantillonnage",
            tol=1e-10,
        )
        if size == block:
            for candidate in rows.candidate.unique():
                p = float(boot[rows.candidate == candidate, -1].max())
                results[candidate] = p
                REPORT[candidate]["p_brute"] = p
    if code == "H34":
        summary = output(code, "results.csv", index_col="candidate").loc[list(results)]
        close(list(results.values()), summary.p_joint, "H34-35", "p")
        close(holm(list(results.values())), summary.p_holm_pair, "H34-35", "Holm")
    else:
        close(results[code], output(code, "results.csv").p_joint, code, "p")


def global_factors(site):
    inputs = {region: french_region(region) for region in REGIONS}
    allocations = reconstruct_ridge(inputs)
    balances = output("H34", "performance.csv")
    result = output("H34", "monthly.csv")
    central = {}
    money = {}
    for region, frame in inputs.items():
        monthly = (
            result[result.region.eq(region)]
            .drop(columns="region")
            .set_index("month")
            .dropna(axis=1, how="all")
        )
        central[region] = pd.DataFrame(index=monthly.index)
        first = "1992-01" if region == "em" else "1991-01"
        dated = {
            "full": (first, "2024-12"),
            "early": (first, "2016-12"),
            "recent": ("2017-01", "2024-12"),
            "project": ("2018-01", "2024-12"),
        }
        for row in balances[balances.region.eq(region)].itertuples():
            require(
                (row.start, row.end) == dated[row.window], region, row.window, "bornes"
            )
            values, paid = french_account(frame, allocations[region], row)
            rf = frame[2].RF.loc[row.start : row.end].to_numpy()
            stats = return_statistics(values, rf)
            require(len(values) == row.months == len(rf), region, "dates")
            close(
                stats,
                [row.final, row.cagr, row.max_drawdown, row.volatility, row.sharpe],
                region,
                row.account,
                row.window,
                row.scenario,
                "statistiques",
                tol=1e-9,
            )
            close(
                paid,
                [
                    row.orders_usd,
                    row.order_cost_usd,
                    row.internal_cost_usd,
                    row.rotation_both_sides_annual,
                ],
                region,
                row.account,
                row.window,
                row.scenario,
                "frais",
                tol=1e-8,
            )
            key = row.region, row.window, row.scenario, row.account
            money[key] = values[-1]
            if row.scenario == "central" and row.window == "full":
                central[region][row.account] = values
                close(values, monthly[row.account], key, "trajectoire")
                if row.account in ("H34", "H35"):
                    REPORT[row.account].setdefault("frais", {})[region] = {
                        "arbitrages_et_bornes": float(paid[1]),
                        "provision_interne": float(paid[2]),
                    }
            if (
                row.scenario == "central"
                and row.window != "early"
                and (
                    row.window == "full"
                    or row.account
                    in ("H34", "H35", "winners", "value_profit", "large_H34", "neutral")
                )
            ):
                code = "H35" if "H35" in row.account else "H34"
                key = (code, FG_NAMES[row.account] + " · " + REGIONS[region], row.start)
                if row.window == "project":
                    # Les 17 départs de 2018 sont de vrais départs autonomes.
                    # Vérification stricte des 84 mois sans ajuster au solde final.
                    shown = site.checked[key]
                    require(
                        row.start == "2018-01"
                        and len(shown) == 84
                        and np.array_equal(np.round(values, 4), shown),
                        key,
                        "arrondi du départ 2018",
                    )
                    REPORT[code].setdefault("janvier_2018", {})[key[1]] = float(
                        values[0]
                    )
                archive = monthly.loc[row.start :, row.account]
                if row.window != "full":
                    archive = archive * (row.final / archive.iat[-1])
                site.compare(*key, values, archive)
        require(
            set(central[region].columns) == set(monthly.columns), region, "colonnes"
        )
    for row in output("H34", "comparisons.csv").itertuples():
        a = money[row.region, row.window, row.scenario, row.candidate]
        b = money[row.region, row.window, row.scenario, row.benchmark]
        log_gap = math.log(a / b) * 12 / len(months(row.start, row.end))
        close(
            [a - b, log_gap, 1 - math.exp(-log_gap)],
            [row.difference_usd, row.log_gap_annual, row.extra_drag_to_tie],
            row.region,
            row.window,
            row.candidate,
            "écarts",
        )
    for row in output("H34", "free_benchmarks.csv").itertuples():
        a = money[row.region, row.window, "central", row.candidate]
        b = money[row.region, row.window, "free", row.benchmark]
        close(
            a - b,
            row.gap_vs_free_usd,
            row.region,
            row.window,
            row.candidate,
            "passif gratuit",
        )
    for _, row in output("H34", "risk.csv").iterrows():
        french_risk(inputs[row.region][2], central[row.region][row.account], row)
    rolling = output("H34", "rolling_5y.csv")
    for row in rolling.itertuples():
        first = str(pd.Period(row.end_month, freq="M") - 59)
        stub = pd.Series(
            {"scenario": "central", "months": 60, "start": first, "end": row.end_month}
        )
        for name in ("H34", "H35", "passive", "market"):
            stub["account"] = name
            values, _ = french_account(
                inputs[row.region], allocations[row.region], stub
            )
            close(
                values[-1],
                getattr(row, name),
                row.region,
                row.end_month,
                name,
                "cinq ans",
            )
    for code in ("H34", "H35"):
        REPORT[code]["fenetres_60_mois"] = len(rolling)
        REPORT[code]["comptes_de_la_paire"] = len(balances)
        REPORT[code]["soldes"] = {
            region: matrix[[code, "market", "passive"]].iloc[-1].to_dict()
            for region, matrix in central.items()
        }
    require(
        sum(len(REPORT[code]["janvier_2018"]) for code in ("H34", "H35")) == 17,
        "17 séries 2018",
    )
    compare_tests("H34", central, 12, 3435)


def intraday_funds():
    """Recalculer les 2 550 prix moyens et volumes à partir des minutes H38."""
    folder = DATA / "factor_etfs"
    for name, fingerprint in metadata(LAB / folder.name / "sources.json")[
        "sha256"
    ].items():
        verified(folder / f"{name}.csv", fingerprint)
    date_limit = pd.Timestamp("2024-12-31T23:59:59Z")
    data = pd.read_parquet(
        folder / "minutes_150.parquet", filters=[("ts_utc", "<=", date_limit)]
    )
    local = data.ts_utc.dt.tz_convert("America/New_York")
    offsets = local.dt.hour * 60 + local.dt.minute - 600
    require(
        len(data) == 91696 and offsets.between(0, 149).all(),
        "H38",
        "barres de 10 h à 12 h 30",
    )
    require(
        (data.volume > 0).all() and not data.duplicated(["symbol", "ts_utc"]).any(),
        "H38",
        "volumes",
    )
    trades = pd.read_csv(folder / "windows.csv").set_index(["date", "phase", "symbol"])
    bucket = data.assign(
        date=local.dt.strftime("%Y-%m-%d"), value=data.volume * data.vwap
    )
    parts = []
    for phase, block in [
        ("all", bucket),
        ("sell", bucket[offsets < 75]),
        ("buy", bucket[offsets >= 75]),
    ]:
        grouped = (
            block.groupby(["date", "symbol"])[["volume", "value"]].sum().reset_index()
        )
        grouped["phase"] = phase
        grouped["price"] = grouped.value / grouped.volume
        parts.append(grouped)
    quotes = (
        pd.concat(parts).set_index(["date", "phase", "symbol"]).reindex(trades.index)
    )
    quotes.volume = quotes.volume.fillna(0)
    require(
        len(trades) == 2550
        and quotes.index.is_unique
        and quotes.price.isna().sum() == 9,
        "H38",
        "créneaux",
    )
    close(quotes.price.fillna(0), trades.price.fillna(0), "H38", "VWAP", tol=1e-8)
    close(quotes.volume, trades.volume, "H38", "volume quotidien")
    prices = pd.read_csv(folder / "closes.csv", index_col="date")
    require(
        len(prices) == 1761
        and prices.index.is_monotonic_increasing
        and prices.index.equals(
            french_days("2018-01-02", "2024-12-31").index.strftime("%Y-%m-%d")
        ),
        "H38",
        "séances",
    )
    session_days = prices.index.to_series().groupby(prices.index.str[:7]).first()
    require(
        set(quotes.index.get_level_values("date")) == {*session_days, prices.index[-1]},
        "H38",
        "créneaux mensuels",
    )
    events = pd.read_csv(folder / "distributions.csv")
    require(
        len(events) == 216
        and events.ex_date.isin(prices.index).all()
        and (events.ex_date <= events.payable_date).all(),
        "H38",
        "détachements",
    )
    require(
        not events.duplicated(["symbol", "ex_date"]).any(),
        "H38",
        "distributions doubles",
    )
    rates = pd.read_csv(folder / "rates.csv", index_col="month").RF
    require(
        list(rates.index) == [int(m.replace("-", "")) for m in session_days.index],
        "H38",
        "RF",
    )
    return (
        prices,
        quotes.to_dict("index"),
        events,
        set(session_days),
        rates.to_numpy() / 100,
    )


def fund_ledger(info, row, journal):
    """Titres, dividendes exigibles et règlements de l'un des 40 comptes publiés."""
    prices, quotes, events, orders, rf = info
    active = row.account == "H38"
    etfs = {"us": ["MTUM", "QUAL", "VLUE"], "ex_us": ["IMTM", "IQLT", "IVLU"]}
    names = etfs[row.region] if active or row.account == "hold" else [row.account]
    weights = WEIGHTS if len(names) == 3 else np.ones(1)
    rate = {"double": 0.002, "free": 0.0}.get(row.scenario, 0.001)
    participation = 0.01 if row.scenario == "less_volume" else 0.10
    whole = row.scenario == "whole"
    days = prices.index
    marks = prices[names].to_numpy()
    shares = np.zeros(len(names))
    cash = weights * CASH
    receivable = dividends = fees = traded = largest = sold_last = 0.0
    pending = np.zeros((len(days) + 1, len(names)))
    dividends_today = np.zeros_like(marks)
    for event in events[events.symbol.isin(names)].itertuples():
        index = days.get_loc(event.ex_date)
        col = names.index(event.symbol)
        dividends_today[index, col] = event.rate
    paid = {
        (e.ex_date, e.symbol): days.searchsorted(e.payable_date, side="right")
        for e in events.itertuples()
    }
    full = []
    filled = absent = below = limited = 0

    def execute(j, side, requested):
        nonlocal fees, traded, largest, sold_last, filled, absent, below, limited
        if requested < 1e-9:
            return
        phase = "all" if first or final else side
        key = date, phase, names[j]
        px, available = quotes[key]["price"], quotes[key]["volume"]
        buy = side == "buy"
        if available == 0:
            absent += 1
            q = dollars = cost = frac = 0.0
        else:
            wanted = requested / ((1 + rate) * px) if buy else requested
            q = min(wanted, available * participation)
            limited += int(q < wanted - 1e-10)
            if whole:
                q = math.floor(q)
            below += int(q == 0)
            filled += int(q > 0)
            frac = q / available
            largest = max(largest, frac)
            if final:
                sold_last = max(sold_last, frac)
            dollars = q * px
            cost = dollars * rate
            shares[j] += q if buy else -q
            cash[j] += (-dollars if buy else dollars) - cost
            fees += cost
            traded += dollars
        if row.scenario == "central":
            found = journal.pop(key)
            require(
                found.status == ("filled" if q > 0 else "unavailable")
                and found.side == side,
                key,
                "statut",
            )
            close(
                [q, available, frac, dollars, cost, requested],
                [
                    found.filled_shares,
                    found.volume,
                    found.participation,
                    found.notional,
                    found.fee,
                    found.requested_usd if buy else found.requested_shares,
                ],
                key,
                "exécution",
                tol=1e-7,
            )
            if q > 0:
                close(px, found.price, key, "prix")

    for i, date in enumerate(days):
        cash += pending[i]
        receivable -= pending[i].sum()
        for j in np.flatnonzero(dividends_today[i]):
            amount = shares[j] * dividends_today[i, j]
            pending[paid[date, names[j]], j] += amount
            receivable += amount
            dividends += amount
        first, final = i == 0, i == len(days) - 1
        if final:
            for j, q in enumerate(shares.copy()):
                execute(j, "sell", q)
        elif date in orders:
            if active and not first:
                last = marks[i - 1]
                holdings = shares * last
                gap = weights * (holdings.sum() + cash.sum()) - holdings
                for j in np.flatnonzero(gap < 0):
                    execute(j, "sell", min(shares[j], -gap[j] / last[j]))
                missing = np.maximum(0, gap)
                budgets = (
                    missing * (cash.sum() / missing.sum())
                    if missing.sum() > 0
                    else np.zeros_like(missing)
                )
            else:
                budgets = cash.copy()
            for j, n in enumerate(budgets):
                execute(j, "buy", n)
        require(
            cash.sum() >= -1e-7 and shares.min() >= -1e-7,
            date,
            "trésorerie ou détention",
        )
        full.append(cash.sum() + receivable + marks[i] @ shares)
    require(not journal, row.region, row.account, "journal incomplet")
    path = pd.Series(full, index=days)
    monthly = path.groupby(days.str[:7]).last()
    stats = return_statistics(monthly.to_numpy(), rf)
    stats[2] = (path / path.cummax()).min() - 1
    close(
        stats,
        [row.final, row.cagr, row.max_drawdown, row.volatility, row.sharpe],
        row.account,
        row.scenario,
        "statistiques",
        tol=1e-8,
    )
    close(
        [
            cash.sum(),
            receivable,
            marks[-1] @ shares,
            dividends,
            fees,
            traded,
            largest,
            sold_last,
        ],
        [
            row.cash,
            row.receivable,
            row.unliquidated,
            row.dividends,
            row.fees,
            row.traded,
            row.max_participation,
            row.liquidation_participation,
        ],
        row.account,
        row.scenario,
        "soldes",
        tol=1e-7,
    )
    close(
        [filled, absent, limited, below],
        [
            row.orders_filled,
            row.missing_market,
            row.limited_volume,
            row.below_one_share,
        ],
        row.account,
        row.scenario,
        "ordres",
    )
    return monthly


def etfs(site):
    info = intraday_funds()
    orders = output("H38", "orders.csv")
    stats = output("H38", "performance.csv")
    annual = output("H38", "annual.csv")
    monthly = output("H38", "monthly.csv")
    frames = {region: pd.DataFrame() for region in ("us", "ex_us")}
    require(
        not orders.duplicated(["region", "account", "date", "symbol", "side"]).any(),
        "H38",
        "journal",
    )
    count = 0
    for row in stats.itertuples():
        compare = {}
        if row.scenario == "central":
            subset = orders[
                orders.region.eq(row.region) & orders.account.eq(row.account)
            ]
            compare = {(r.date, r.phase, r.symbol): r for r in subset.itertuples()}
            count += len(compare)
        path = fund_ledger(info, row, compare)
        if row.scenario == "central":
            frames[row.region][row.account] = path
            label = {
                "H38": "Trois ETF rééquilibrés",
                "hold": "Trois ETF conservés",
            }.get(row.account, row.account)
            site.compare(
                "H38",
                label + " · " + REGIONS[row.region],
                "2018-01",
                path,
                monthly.loc[monthly.region.eq(row.region), row.account],
            )
            close(
                path,
                monthly.loc[monthly.region.eq(row.region), row.account],
                "H38",
                "trajectoire",
            )
            closes = path.iloc[11::12]
            close(
                closes / closes.shift(fill_value=CASH) - 1,
                annual.loc[annual.region.eq(row.region), row.account],
                "H38",
                "années",
            )
    require(count == len(orders) == 736 and len(stats) == 40, "H38", "exhaustivité")
    compare_tests("H38", frames, 6, 3839)
    REPORT["H38"].update(
        comptes=len(stats),
        distributions=len(info[2]),
        solde_invendu_maximum=float(stats.unliquidated.abs().max()),
        creance_spy=float(
            stats.loc[
                stats.scenario.eq("central") & stats.account.eq("SPY"), "receivable"
            ].item()
        ),
        frais=stats[stats.scenario.eq("central") & stats.account.eq("H38")]
        .set_index("region")
        .fees.to_dict(),
        lignes_ordres=count,
        ordres_sans_cours=int(orders.status.eq("unavailable").sum()),
        soldes={key: f.iloc[-1].to_dict() for key, f in frames.items()},
    )


INDEX_NAMES = {
    "H36": "Filtre défensif · Nasdaq",
    "H36_DIA": "Filtre défensif · Dow Jones",
    "H36_SPY": "Filtre défensif · SPY",
    "H37": "Rotation Nasdaq et Dow Jones",
    "trend": "Tendance seule · Nasdaq",
    "winner": "Rotation sans filtre",
    "DIA": "DIA conservé",
    "QQQ": "QQQ conservé",
    "SPY": "SPY conservé",
    "half": "Moitié QQQ, moitié DIA",
}
SECTOR_NAMES = {
    "H39": "Filtre sectoriel historique",
    "trend": "Tendance sectorielle seule",
    "filtered_market": "Filtre sur le marché américain",
    "BusEq": "Équipements d’entreprise conservés",
    "Market": "Marché américain",
}


def french_days(start, end):
    return pd.read_parquet(
        DATA / "french/factors_data.parquet",
        filters=[
            ("date", ">=", pd.Timestamp(start)),
            ("date", "<=", pd.Timestamp(end)),
        ],
    )


def rotation_inputs(code, yahoo=False):
    """Séparer les jours de signal et de réalisation avec deux séries de prix."""
    if code == "H39":
        factors = french_days("1926-07-01", "1998-12-31")
        raw = pd.read_parquet(
            DATA / "french/ind12_value.parquet",
            columns=["BusEq", "NoDur", "Utils", "Hlth"],
            filters=[("date", "<=", pd.Timestamp("1998-12-31"))],
        )
        require(
            raw.index.equals(factors.index) and raw.notna().all().all(),
            code,
            "calendrier",
        )
        raw["Market"] = factors["Mkt-RF"] + factors.RF
        gross = raw + 1
        signal = gross.cumprod()
        defensive = ["NoDur", "Utils", "Hlth"]
        candidates = {"H39": "BusEq", "filtered_market": "Market"}
    else:
        factors = french_days("1999-03-10", "2024-12-31")
        funds = ["QQQ", "DIA", "SPY"]
        defensive = ["XLP", "XLV", "XLU"]
        signal = pd.DataFrame(index=factors.index)
        gross = pd.DataFrame(index=factors.index)
        candidates = {"H36": "QQQ", "H36_DIA": "DIA", "H36_SPY": "SPY"}
        if not yahoo:
            tape = pd.read_parquet(
                DATA / "night/auction_prices.parquet",
                columns=[
                    "date",
                    "symbol",
                    "security_id",
                    "open_price",
                    "open_time",
                    "open_size",
                ],
                filters=[
                    ("date", ">=", pd.Timestamp("2016-01-01")),
                    ("date", "<=", pd.Timestamp("2024-12-31")),
                    ("symbol", "in", funds),
                ],
            )
            dated = (
                pd.to_datetime(tape.open_time, format="ISO8601", utc=True)
                .dt.tz_convert("America/New_York")
                .dt.date
            )
            require(
                (tape.date.dt.date == dated).all()
                and (tape.security_id == tape.symbol + "#0").all(),
                "H36",
                "identité",
            )
            require(
                (tape.open_price > 0).all()
                and (tape.open_size > 0).all()
                and len(tape) == 6792,
                "H36",
                "ouvertures",
            )
            auctions = tape.pivot(index="date", columns="symbol", values="open_price")
            require(
                auctions.index.equals(factors.loc["2016":].index)
                and auctions.notna().all().all(),
                "H36",
                "enchères",
            )
        changes = INDEX_DISTRIBUTIONS
        for ticker in funds + defensive:
            raw = pd.read_parquet(
                DATA / "index_rotation" / f"{ticker}.parquet",
                filters=[("Date", "<=", pd.Timestamp("2024-12-31"))],
            )
            expected = factors.loc["2016":].index if ticker == "SPY" else factors.index
            require(
                raw.index.equals(expected) and (raw[["Open", "Close"]] > 0).all().all(),
                code,
                ticker,
                "dates",
            )
            dividends = raw["Dividends"].copy()
            opening = raw.Open.copy()
            if not yahoo:
                for date, money in changes.get(ticker, {}).items():
                    dividends.loc[date] = money
                if ticker in funds:
                    opening.loc[auctions.index] = auctions[ticker]
            signal[ticker] = (
                ((raw.Close + dividends) / raw.Close.shift()).fillna(1).cumprod()
            )
            if ticker in funds:
                gross[ticker] = (opening + dividends) / opening.shift()

    # Fin de mois t disponible seulement pour le premier jour du mois t+1.
    dates = factors.index
    levels = signal.groupby(dates.to_period("M")).last()
    falling = levels < levels.rolling(10).mean()
    ranks = levels / levels.shift(6)
    outgoing = pd.DataFrame(index=levels.index)
    for rule, asset in candidates.items():
        avoid = falling[asset] & ranks[defensive].gt(ranks[asset], axis=0).sum(
            axis=1
        ).ge(2)
        outgoing[rule] = np.where(avoid, "cash", asset)
        outgoing.loc[
            levels[asset].rolling(10).count().lt(10) | levels[asset].isna(), rule
        ] = None
    target = "BusEq" if code == "H39" else "QQQ"
    outgoing["trend"] = np.where(falling[target], "cash", target)
    if code != "H39":
        outgoing["winner"] = np.where(ranks.QQQ > ranks.DIA, "QQQ", "DIA")
        outgoing["H37"] = np.where(falling.QQQ & falling.DIA, "cash", outgoing.winner)
    for asset in gross.columns:
        if asset in ("BusEq", "Market", "QQQ", "DIA", "SPY"):
            outgoing[asset] = asset
    outgoing.index = outgoing.index + 1
    signals = outgoing.reindex(dates.to_period("M")).set_axis(dates)
    return signals, gross, factors.RF


def rotation_balance(signals, gross, rf, rule, start, stop, case, fee):
    """Compte exclusif, règlement à la clôture ou ouverture prévue."""
    if rule == "half":
        both = [
            rotation_balance(signals, gross, rf, k, start, stop, case, fee)
            for k in ("QQQ", "DIA")
        ]
        return tuple(
            (a + b) / 2 if i != 2 else a
            for i, (a, b) in enumerate(zip(*both, strict=True))
        )
    i, j = gross.index.slice_locs(start, stop)
    lag = int(case == "lag")
    held = signals[rule].to_numpy()[i - lag : j - 1 - lag]
    require(pd.notna(held).all(), rule, start, stop, "amorce")
    days = gross.index[i:j]
    accumulation = np.ones(j - i)
    if case == "interest":
        accumulation[1:] += rf.to_numpy()[i + 1 : j]
    for name in set(held) - {"cash"}:
        mask = held == name
        accumulation[1:][mask] = gross[name].to_numpy()[i + 1 : j][mask]
    require(np.isfinite(accumulation).all(), rule, start, "variation")
    before = np.concatenate((["cash"], held))
    after = np.concatenate((held, ["cash"]))
    changed = before != after
    charge = np.where(changed & (before != "cash"), 1 - fee, 1.0)
    charge /= np.where(changed & (after != "cash"), 1 + fee, 1.0)
    balances = CASH * np.cumprod(accumulation * charge)
    cost = balances * (1 / charge - 1)
    return (
        pd.Series(balances, index=days),
        cost,
        after,
        (held != "cash").mean(),
        changed[1:-1].sum(),
    )


def rotation_stats(path, benchmark, rf, code):
    elapsed = (path.index[-1] - path.index[0]).days / 365.25
    n = 252 if code != "H39" else (len(path) - 1) / elapsed
    r = np.r_[0, rf.loc[path.index[1:]].to_numpy()]

    def net(x):
        return x.to_numpy() / np.r_[CASH, x.to_numpy()[:-1]] - 1

    returns = net(path)
    y = returns - r
    intercept, beta = np.linalg.lstsq(
        np.column_stack((np.ones(len(r)), net(benchmark) - r)), y, rcond=None
    )[0]
    wealth = np.r_[CASH, path]
    return [
        wealth[-1],
        (wealth[-1] / CASH) ** (1 / elapsed) - 1,
        returns.std(ddof=1) * np.sqrt(n),
        y.mean() / y.std(ddof=1) * np.sqrt(n),
        (wealth / np.maximum.accumulate(wealth)).min() - 1,
        beta,
        intercept * n,
    ]


def rotation(site, code):
    sector = code == "H39"
    inputs = rotation_inputs(code)
    names = SECTOR_NAMES if sector else INDEX_NAMES
    data = output(code, "metrics.csv")
    if not sector:
        auxiliary = rotation_inputs(code, yahoo=True)
    periods = (
        {"full": (1928, 1998), "early": (1928, 1962), "late": (1963, 1998)}
        if sector
        else {
            "full": (2000, 2024),
            "early": (2000, 2015),
            "recent": (2016, 2024),
            "lab": (2018, 2024),
        }
    )
    for (period, case), rows in data.groupby(["period", "case"]):
        signals, gross, rf = auxiliary if case == "yahoo" else inputs
        begin, end = periods[period]
        sessions = gross.loc[str(begin) : str(end)].index
        require(
            rows.start.eq(sessions[int(case == "lag")].strftime("%Y-%m-%d")).all()
            and rows.end.eq(sessions[-1].strftime("%Y-%m-%d")).all(),
            code,
            period,
            case,
            "première et dernière séances",
        )
        rate = {"double": 0.001, "stress": 0.0025, "historic": 0.01}.get(case, 0.0005)
        cycle = {}
        for row in rows.itertuples():
            balance, cost, holding, exposure, switches = rotation_balance(
                signals, gross, rf, row.rule, row.start, row.end, case, rate
            )
            cycle[row.rule] = balance
            close(
                [cost.sum(), exposure, switches],
                [row.fees, row.exposure, row.switches],
                row.rule,
                case,
                period,
                "frais/exposition",
            )
            if (
                not sector
                and case == "base"
                and period == "full"
                and row.rule in ("H36", "H37")
            ):
                journal = output(code, f"{row.rule}_orders.csv")
                trades = cost > 1e-8
                require(
                    journal.execution.tolist()
                    == balance.index[trades].strftime("%Y-%m-%d").tolist()
                    and journal.holding.tolist() == list(holding[trades]),
                    row.rule,
                    "ordres",
                )
                close(journal.net_value, balance[trades], row.rule, "soldes aux ordres")
                close(journal.fees, cost[trades], row.rule, "frais aux ordres")
                REPORT[row.rule]["mouvements"] = len(journal)
        for row in rows.itertuples():
            stats = rotation_stats(cycle[row.rule], cycle[row.vs], rf, code)
            close(
                stats,
                [
                    row.final,
                    row.cagr,
                    row.volatility,
                    row.sharpe,
                    row.max_drawdown,
                    row.beta,
                    row.alpha,
                ],
                row.rule,
                case,
                period,
                "soldes et statistiques",
                tol=1e-8,
            )
        if case != "base" or (sector and period != "full"):
            continue
        whole = pd.DataFrame(cycle)
        monthly = whole.groupby(whole.index.strftime("%Y-%m")).last()
        observed = output(
            code, "monthly.csv" if sector else f"months_{period}.csv", index_col="month"
        )
        require(monthly.index.equals(observed.index), code, "mois")
        close(profit(monthly), observed[monthly.columns], code, "variations", tol=1e-10)
        if period == "full":
            full = monthly
            REPORT[code]["seances"] = len(whole)
            if not sector:
                prices = output(code, "daily.csv", index_col="date")
                close(whole, prices[whole.columns], "H36", "niveaux quotidiens")
                annual = whole.groupby(whole.index.year).last()
                check = output(code, "annual.csv", index_col="year")
                close(
                    annual / annual.shift(fill_value=CASH) - 1,
                    check[annual.columns],
                    "H36",
                    "années",
                )
                REPORT["H37"]["seances"] = len(whole)
                REPORT["H36"]["fin_2002"] = annual.loc[
                    2002, ["H36", "QQQ", "H37", "half"]
                ].to_dict()
        if period != "early":
            for col in monthly:
                key = "H37" if col in ("H37", "winner", "half") else code
                site.compare(
                    key,
                    names[col],
                    monthly.index[0],
                    monthly[col],
                    CASH * np.exp(observed[col].cumsum()),
                )
    tests = output(code, "paired.csv")
    if sector:
        tests["rule"], tests["benchmark"], tests["block"] = "H39", "BusEq", 12
    else:
        rolling = output(code, "five_years.csv", index_col="start")
        for start, row in rolling.iterrows():
            end = str(pd.Period(start, "M") + 59)
            for name, amount in row.dropna().items():
                trajectory = rotation_balance(
                    *inputs, name, start, end, "base", 0.0005
                )[0]
                close(trajectory.iloc[-1], amount, start, name, "60 mois")
        REPORT["H36"]["succes_5_ans"] = int((rolling.H36 > rolling.QQQ).sum())
        REPORT["H37"]["succes_5_ans"] = int(
            (rolling.H37 > rolling[["half", "DIA", "QQQ"]].max(axis=1)).sum()
        )
    for block, rows in tests.groupby("block"):
        gaps = np.column_stack(
            [
                profit(full[r.rule]) - profit(full[r.benchmark])
                for r in rows.itertuples()
            ]
        )
        boot = resample(gaps, block, 19999, 39 if sector else 3637)
        close(
            boot,
            rows[["excess_log", "low", "high", "p"]],
            code,
            block,
            "blocs",
            tol=1e-10,
        )
        if block == 12:
            for rule in ("H39",) if sector else ("H36", "H37"):
                refs = {
                    "H36": ["QQQ"],
                    "H37": ["QQQ", "DIA", "half"],
                    "H39": ["BusEq"],
                }[rule]
                mask = rows.rule.eq(rule) & rows.benchmark.isin(refs)
                REPORT[rule]["p_brute"] = float(boot[mask, -1].max())
                REPORT[rule]["soldes"] = full.loc[:, [rule, *refs]].iloc[-1].to_dict()
                REPORT[rule]["comptes_de_la_famille"] = len(data)
    if not sector:
        verdict = output(code, "decisions.csv", index_col="rule").loc[["H36", "H37"]]
        values = [REPORT[k]["p_brute"] for k in verdict.index]
        close(values, verdict.joint, "H36 et H37 p")
        close(holm(values), verdict.holm2, "H36 et H37 Holm")


MEMBER_LABELS = {
    "H40": "Membres du S&P · sélection stricte",
    "H41": "Membres du S&P · conservation élargie",
    "monthly": "Membres du S&P · poids égaux mensuels",
    "initial": "Membres initiaux conservés",
    "market": "Marché américain",
}
MEMBER_STRESS = {
    "central": (1, 0.1),
    "double": (2, 0.1),
    "free": (0, 0.1),
    "optimistic": (1, 0.0),
    "loss": (1, 1.0),
}


def membership_inputs():
    root = DATA / "historical_members"
    known = metadata(LAB / "historical_members/results/inputs.json")
    for filename, sha in known["saved"].items():
        verified(root / filename, sha)
    rf = french_days("1970-01-01", "2015-12-31")
    dates = rf.index
    intervals = pd.read_parquet(root / "membership.parquet")
    universe = pd.Index(intervals.ticker.unique())
    require(
        len(universe) == 1532 and len(intervals) == 1575 and len(dates) == 11607,
        "historiques",
    )
    membership = np.zeros((len(dates), len(universe)), bool)
    for r in intervals.itertuples():
        membership[:, universe.get_loc(r.ticker)] |= (dates >= r.start) & (
            dates < r.end
        )
    raw = pd.read_parquet(
        root / "prices.parquet",
        columns=["ticker", "date", "volume", "adj_close", "source"],
        filters=[
            ("date", ">=", dates[0]),
            ("date", "<=", dates[-1]),
            ("source", "!=", "carried-patch"),
        ],
    )
    cols = universe.get_indexer(raw.ticker)
    rows = dates.get_indexer(raw.date)
    allowed = (cols >= 0) & (rows >= 0)
    require(
        not raw.duplicated(["ticker", "date"]).any() and raw.adj_close.gt(0).all(),
        "cours antérieurs",
    )
    levels = np.full(membership.shape, np.nan)
    volume = np.zeros(membership.shape, dtype=bool)
    levels[rows[allowed], cols[allowed]] = raw.adj_close.to_numpy()[allowed]
    volume[rows[allowed], cols[allowed]] = raw.volume.gt(0).to_numpy()[allowed]
    fresh = np.isfinite(levels)
    del raw, rows, cols
    # Une marque antérieure est admise pour valoriser les suspensions, jamais
    # pour classer les titres ni pour autoriser un nouvel ordre.
    levels = pd.DataFrame(levels).ffill().to_numpy()
    month_ends = np.flatnonzero(~dates.to_period("M").duplicated(keep="last"))[11:]
    require(
        len(month_ends) == 541 and dates[month_ends[0]] == pd.Timestamp("1970-12-31"),
        "clôtures",
    )
    panels = {}
    counts = output("H40", "counts.csv").set_index("execution")
    for end in month_ends[:-1]:
        roll = slice(end - 252, end)
        securities = np.flatnonzero((fresh[roll] & membership[roll]).all(axis=0))
        p = levels[roll][:, securities].T
        ratio = p[:, 1:] / p[:, :-1]
        logs = np.log(ratio[:, -125:]).round(12)
        sd = logs.std(axis=1, ddof=1)
        valid = (sd > 0) & ((ratio > 0.5) & (ratio < 2)).all(axis=1)
        values = logs[valid]
        score = values.mean(axis=1) / sd[valid]
        order = np.argsort(-score)
        if np.unique(score).size < len(order):
            duplicate = pd.DataFrame(values).duplicated(keep=False).to_numpy()
            order = sorted(
                order[~duplicate[order]],
                key=lambda k: (score[k], *values[k, ::-1]),
                reverse=True,
            )
        ranked = securities[valid][order]
        record = counts.loc[str(dates[end].date())]
        require(
            record.signal == str(dates[end - 1].date())
            and record.eligible == len(ranked)
            and record.selected == math.ceil(len(ranked) / 5),
            dates[end],
            "effectifs",
        )
        panels[end] = ranked, record.overlap
    require(len(panels) == len(counts) == 540, "dates reconstituées")
    return rf, universe, membership, levels, fresh, volume, month_ends, panels


def rebalance_members(wealth, cash, required, tradeable, fees):
    """Résoudre le montant unitaire avec ou sans contrainte de titres bloqués.

    Pour une région de signes constante, frais = taux × (constante + pente × unité).
    La taille commune est le minimum des deux solutions de budget.
    """
    initial = wealth.sum(axis=1) + cash
    locked = wealth[:, ~tradeable].sum(axis=1)
    target = required[:, tradeable]
    prev = wealth[:, tradeable]
    count = required.sum(axis=1)
    can_buy = target.sum(axis=1)
    require((can_buy > 0).all(), "aucun achat possible")
    unit = np.minimum(initial / count, (initial - locked) / can_buy)
    for _ in range(8):
        sign = np.where(target & (unit[:, None] >= prev), 1.0, -1.0)
        constant = -np.einsum("ij,ij->i", sign, prev)
        slope = (sign * target).sum(axis=1)
        residual = initial - fees * constant
        goal = np.minimum(
            residual / (count + fees * slope),
            (residual - locked) / (can_buy + fees * slope),
        )
        if np.array_equal(unit, goal):
            break
        unit = goal
    cost_basis = target * unit[:, None]
    traded = np.abs(cost_basis - prev).sum(axis=1)
    booked = initial - fees * traded
    close(
        booked, np.maximum(unit * count, locked + unit * can_buy), "allocation bloquée"
    )
    wealth[:, tradeable] = cost_basis
    cash_new = booked - wealth.sum(axis=1)
    require((cash_new >= -1e-6).all(), "trésorerie")
    return cash_new.clip(min=0), traded


def member_values(inputs, begin, end, period):
    """Entre deux fixings, calculer chaque compte par rapports à son prix d'entrée.

    Traiter la première perte d'appartenance de chaque titre comme un événement,
    avant un éventuel nouvel achat au dernier jour du mois.
    """
    rf, universe, members, levels, fresh, volume, endpoints, plans = inputs
    scopes = [
        (rule, case) for rule in list(MEMBER_LABELS)[:4] for case in MEMBER_STRESS
    ]
    panel = np.arange(len(scopes))
    scaling, discount = np.array([MEMBER_STRESS[c] for k, c in scopes]).T
    active = np.array([k != "initial" for k, c in scopes])
    years = rf.index.year
    schedule = np.where(years <= 2000, 0.005, 0.001)[:, None] * scaling
    positions = np.zeros((len(scopes), len(universe)))
    cash = np.full(len(scopes), CASH)
    nav, liquid, flows, fees = np.zeros((4, len(rf), len(scopes)))
    removed, stale, cuts = np.zeros((3, len(scopes)))
    previous = set()
    log = []
    summary = {
        k: {
            "cibles": 0,
            "absentes": 0,
            "sans_cours": 0,
            "ordres_sans_volume": 0,
            "retraits_sans_cours": 0,
        }
        for k in ("H40", "H41")
    }
    for a, b in zip(endpoints[begin:end], endpoints[begin + 1 : end + 1], strict=True):
        ranked, overlap = plans[a]
        count = math.ceil(len(ranked) / 5)
        first = ranked[:count]
        keep = [k for k in ranked[: math.ceil(2 * len(ranked) / 5)] if k in previous][
            :count
        ]
        retained = set(keep)
        second = keep + [k for k in ranked if k not in retained][: count - len(keep)]
        previous = set(second)
        if period == "full":
            require(len(previous.intersection(first)) == overlap, a, "recouvrement")
        targets = np.zeros_like(positions, dtype=bool)
        selection = {"H40": first, "H41": second, "monthly": ranked, "initial": ranked}
        for j, (rule, _) in enumerate(scopes):
            targets[j, selection[rule]] = True
        buyable = fresh[a] & members[a]
        trade = panel if a == endpoints[begin] else panel[active]
        old = positions[trade]
        before = old.copy()
        available, traded = rebalance_members(
            old, cash[trade], targets[trade], buyable, schedule[a, trade]
        )
        positions[trade] = old
        cash[trade] = available
        if period == "full":
            for key, entry in summary.items():
                j = scopes.index((key, "central"))
                planned = targets[j]
                entry["cibles"] += int(planned.sum())
                entry["absentes"] += int((planned & ~members[a]).sum())
                entry["sans_cours"] += int((planned & members[a] & ~fresh[a]).sum())
                entry["ordres_sans_volume"] += int(
                    ((np.abs(positions[j] - before[j]) > 1e-9) & ~volume[a]).sum()
                )
        flows[a, trade] += traded
        fees[a, trade] += traded * schedule[a, trade]
        nav[a] = positions.sum(axis=1) + cash
        liquid[a] = cash
        # Matrice des rapports de prix entre le fixing et chaque séance suivante.
        names = np.flatnonzero((positions > 0).any(axis=0))
        rng = slice(a + 1, b + 1)
        values = levels[rng][:, names] / levels[a, names]
        leave = ~members[rng][:, names]
        if b == endpoints[end]:
            leave[-1] = True
        leave = np.maximum.accumulate(leave, axis=0)
        first_out = leave & ~np.vstack((np.zeros(len(names), bool), leave[:-1]))
        localday, column = np.nonzero(first_out)
        if len(localday):
            when = localday + a + 1
            company = names[column]
            amounts = values[localday, column, None] * positions[:, company].T
            unknown = ~fresh[when, company]
            forced = unknown | ~members[when, company]
            losses = (amounts * discount) * unknown[:, None]
            removed += ((amounts > 0) & forced[:, None]).sum(axis=0)
            stale += ((amounts > 0) & unknown[:, None]).sum(axis=0)
            cuts += losses.sum(axis=0)
            np.add.at(flows, when, amounts - losses)
            np.add.at(fees, when, (amounts - losses) * schedule[when])
            if period == "full":
                for t in np.flatnonzero(forced):
                    for j in np.flatnonzero(amounts[t] > 0):
                        rule, case = scopes[j]
                        if case == "central":
                            log.append(
                                (
                                    rule,
                                    str(rf.index[when[t]].date()),
                                    universe[company[t]],
                                    bool(unknown[t]),
                                    amounts[t, j],
                                    losses[t, j],
                                )
                            )
        # Après chaque retrait, le solde de vente reste en espèces.
        values[leave] = 0
        liquid[rng] = cash + np.cumsum(flows[rng] - fees[rng], axis=0)
        nav[rng] = values @ positions[:, names].T + liquid[rng]
        cash = liquid[b].copy()
        positions[:, names] *= values[-1]
    require(not positions.any(), "liquidation")
    span = slice(endpoints[begin], endpoints[end] + 1)
    if period == "full":
        archived = output("H40", "exits.csv")
        keys = ["rule", "date", "ticker", "stale"]
        observed = (
            pd.DataFrame(log, columns=archived.columns).set_index(keys).sort_index()
        )
        expected = archived.set_index(keys).sort_index()
        require(observed.index.equals(expected.index), "retraits")
        close(observed, expected, "montants des retraits", tol=1e-6)
        for key, values in summary.items():
            values["retraits_sans_cours"] = int(stale[scopes.index((key, "central"))])
            REPORT[key]["composition"] = values
    return (
        scopes,
        span,
        nav[span],
        fees[span],
        flows[span],
        liquid[span],
        np.column_stack((removed, stale, cuts)),
    )


def historical_members(site):
    inputs = membership_inputs()
    rates, _, _, _, _, _, ends, _ = inputs
    stats = output("H40", "metrics.csv").set_index(["period", "case", "rule"])
    sp = (
        pd.read_csv(
            DATA / "historical_members/benchmark.csv", index_col="year"
        ).sp500_percent
        / 100
    )
    for period, first, last in [
        ("full", 0, 540),
        ("early", 0, 264),
        ("late", 264, 540),
    ]:
        scopes, span, values, fees, turn, cash, exits = member_values(
            inputs, first, last, period
        )
        factors = rates.iloc[span].copy()
        factors.iloc[0] = 0.0
        years = (last - first) // 12
        sessions = (len(factors) - 1) / years
        benchmark = (1 + factors["Mkt-RF"] + factors.RF).cumprod() * CASH
        targets = sp.loc[factors.index[0].year + 1 : factors.index[-1].year]
        ref = stats.loc[period, "passive", "sp500"]
        close(ref.final, CASH * (1 + targets).prod(), period, "indice")
        results = {"market": benchmark.to_numpy()}
        for i, (name, case) in enumerate(scopes + [("market", "passive")]):
            path = values[:, i] if name != "market" else results["market"]
            prev = np.r_[CASH, path[:-1]]
            daily = path / prev - 1
            excess = daily - factors.RF.to_numpy()
            const, beta = np.linalg.lstsq(
                np.column_stack((np.ones(len(daily)), factors["Mkt-RF"])),
                excess,
                rcond=None,
            )[0]
            actual = [
                path[-1],
                (path[-1] / CASH) ** (1 / years) - 1,
                (path / np.maximum.accumulate(np.r_[CASH, path])[1:]).min() - 1,
                excess.mean() / excess.std(ddof=1) * np.sqrt(sessions),
                const * sessions,
                beta,
                daily.std(ddof=1) * np.sqrt(sessions),
            ]
            ref = stats.loc[period, case, name]
            close(
                actual,
                ref.iloc[:7],
                period,
                name,
                case,
                "données quotidiennes",
                tol=1e-5,
            )
            if name != "market":
                observed = [
                    fees[:, i].sum(),
                    (cash[:-1, i] / path[:-1]).mean(),
                    (turn[:, i] / prev).sum() / years,
                    *exits[i],
                ]
                close(
                    observed, ref.iloc[7:], period, name, case, "opérations", tol=1e-6
                )
            if case == "central":
                results[name] = path
                if period == "full" and name in ("H40", "H41"):
                    REPORT[name]["retraits"] = {
                        "nombre": int(exits[i, 0]),
                        "sans_cours": int(exits[i, 1]),
                        "decote_usd": float(exits[i, 2]),
                        "frais": float(fees[:, i].sum()),
                        "frais_vente_finale": float(fees[-1, i]),
                    }
            if name in ("H40", "H41"):
                REPORT[name].setdefault(period, {})[case] = float(path[-1])
        if period == "full":
            archived = output("H40", "monthly.csv", index_col="month")
            monthly = pd.DataFrame(results, index=factors.index).iloc[ends - ends[0]]
            require(
                monthly.index.strftime("%Y-%m").tolist() == list(archived.index),
                "H40",
                "mois",
            )
            close(monthly[archived.columns], archived, "H40-H41", "mensuels", tol=1e-5)
            for name in monthly:
                key = "H41" if name == "H41" else "H40"
                # Le niveau de décembre 1970 dans l'archive inclut l'achat.
                # La page part de 10 000 avant achat puis reprend janvier 1971.
                site.compare(
                    key,
                    MEMBER_LABELS[name],
                    "1971-01",
                    monthly[name].iloc[1:],
                    archived[name].iloc[1:],
                )
            year_book = monthly.iloc[12::12]
            annual = year_book / year_book.shift(fill_value=CASH) - 1
            annual.index = annual.index.year
            annual["sp500"] = targets
            expected = output("H40", "annual.csv", index_col="year")
            close(annual[expected.columns], expected, "H40-H41", "années", tol=1e-10)
    pairs = output("H40", "paired.csv")
    logs = np.log1p(annual)
    gaps = np.column_stack([logs[r.rule] - logs[r.ref] for r in pairs.itertuples()])
    boot = resample(gaps, 3, 49999, 4041, 1)
    close(boot, pairs[["log_gap", "low", "high", "p"]], "H40-H41", "tests", tol=1e-10)
    declared = output("H40", "decisions.csv")
    joint = [boot[pairs.rule.eq(x), -1].max() for x in declared.rule]
    close(joint, declared.p_joint, "H40-H41", "p")
    close(holm(joint), declared.holm2, "H40-H41", "Holm")
    for key, p, adjusted in zip(declared.rule, joint, holm(joint), strict=True):
        REPORT[key].update(
            p_brute=float(p),
            p_corrigee=float(adjusted),
            soldes=monthly.iloc[-1].to_dict(),
            seances=len(rates),
        )


# H32, H33 et H44 partagent le même marché. Les deux jeux d'ajustements du
# fournisseur restent séparés. En particulier, aucune correction constatée lors
# du contrôle de H32 n'est réinjectée dans les deux comptes d'origine.
LAST_DAY = pd.Timestamp("2024-12-31")
NEW_YORK = "America/New_York"
FIXED_ETFS = ["SPY#0", "QQQ#0"]
EXCLUDED = FIXED_ETFS + ["IEF#0"]
DEVS = {
    "calendar.parquet",
    "universe_clean/prices_dev.parquet",
    "universe_clean/securities_dev.parquet",
    "night/auction_prices.parquet",
    "universe/cash_dividends_dev.parquet",
    "universe/corporate_actions_dev.parquet",
    "sec/dev_instances.parquet",
    "sec/dev_filings.parquet",
    "literature_portfolios/explicit_symbols.parquet",
    "french/factors_data.parquet",
}
RIGHTS = {
    ("2018-06-15", "SPY#0"): (1.24557, {}),
    ("2020-04-03", "RTX#0"): (0.0, {"CARR#0": 1, "OTIS#0": 0.5}),
    ("2020-11-17", "PFE#0"): (0.0, {"VTRS#0": 0.1240788849}),
    ("2021-11-04", "IBM#0"): (0.0, {"KD#0": 0.2}),
}


def stock_sources():
    batches = sorted(
        (DATA / "night/auctions_raw").glob("batch_[0-9][0-9][0-9][0-9].parquet")
    )
    require(len(batches) == 190, "nombre de lots d'enchères")
    expected = DEVS | {str(file.relative_to(DATA)) for file in batches}
    for code in ("H32", "H44"):
        directory = LAB / FOLDER[code] / "results"
        manifest = metadata(directory / "manifest.json")
        # Seul l'extrait daté déposé avec H44 est réutilisé. Ne pas ouvrir
        # Company Facts, dont l'archive globale dépasse le périmètre de l'audit.
        skip = {"sec/raw/companyfacts.zip"} if code == "H44" else set()
        require(set(manifest["inputs"]) == expected | skip, code, "sources")
        for filename in expected:
            verified(DATA / filename, manifest["inputs"][filename])
        for filename, sha in manifest["outputs"].items():
            require(
                Path(filename).name == filename
                and filename.endswith((".csv", ".csv.gz")),
                code,
                "sortie",
            )
            verified(directory / filename, sha)
        relative = directory.parent.relative_to(ROOT) / "PROTOCOLE.md"
        verified(ROOT / relative, manifest["code"][str(relative)])
    return batches


def quarterly_chronology(instances, offered):
    """Recouper les dates incohérentes, sans utiliser les bénéfices trimestriels.

    Ce fichier n'était pas une entrée des études. Les 10-Q peuvent néanmoins
    servir de preuve de symbole. Le contrôle porte donc aussi sur leurs préfixes
    avant tout classement de prix ou de liquidité.
    """
    quarterly = pd.read_parquet(
        DATA / "universe_clean/fundamentals_quarterly_dev.parquet",
        columns=["cik", "filed", "period_end"],
        filters=[("filed", "<=", LAST_DAY), ("period_end", "<=", LAST_DAY)],
    )
    wrong = quarterly[quarterly.filed < quarterly.period_end]
    recent = wrong[wrong.filed >= "2016-01-01"]
    require(
        (len(wrong), wrong.cik.nunique(), len(recent), recent.cik.nunique())
        == (34, 22, 18, 11),
        "périodes trimestrielles après dépôt",
    )
    periods = pd.to_datetime(instances.period, format="%Y%m%d", errors="coerce")
    suspect = instances[instances.filed.lt(periods) & periods.le(LAST_DAY)]
    require(
        len(suspect) == 5
        and suspect.form.eq("10-Q").all()
        and set(suspect.symbol_key).isdisjoint(offered.symbol_key),
        "préfixes SEC ambigus ou dates inversées",
    )
    affected = set(suspect.cik) | set(recent.cik)
    for code in ("H32", "H44"):
        scores = output(code, "scores.csv.gz", usecols=["cik", "symbol", "decision"])
        require(affected.isdisjoint(scores.cik), code, "date suspecte dans les scores")
        overlap = scores[scores.cik.isin(wrong.cik)]
        if code == "H32":
            require(overlap.empty, code, "chevauchement des sociétés")
        else:
            require(
                overlap.cik.eq(886163).all()
                and overlap.symbol.eq("LGND").all()
                and sorted(overlap.decision) == ["2018-10-31", "2021-02-26"],
                code,
                "ancien signalement LGND",
            )
    REPORT["H44"]["dates_trimestrielles_H32_H33_H44"] = {
        "lignes_du_fichier_hors_selection": len(quarterly),
        "depots_avant_fin_de_periode": len(wrong),
        "cik_avec_anomalie": int(wrong.cik.nunique()),
        "anomalies_depuis_2016": len(recent),
        "cik_depuis_2016": sorted(set(recent.cik)),
        "cik_10_Q_periode_inversee": sorted(set(suspect.cik)),
        "prefixes_observes_aux_decisions": sorted(
            set(suspect.symbol_key) & set(offered.symbol_key)
        ),
        "cik_en_commun_depuis_2016_dans_les_scores": [],
        "LGND_ancien_trimestre": wrong[wrong.cik.eq(886163)]
        .period_end.dt.strftime("%Y-%m-%d")
        .tolist(),
    }


def current_symbols(dates, decision_days):
    instance = pd.read_parquet(
        DATA / "sec/dev_instances.parquet",
        columns=["adsh", "cik", "name", "prefix", "sic", "form", "filed", "period"],
        filters=[("filed", "<=", LAST_DAY), ("form", "in", ["10-Q", "10-K"])],
    ).sort_values(["filed", "adsh"])
    named = pd.read_parquet(
        DATA / "literature_portfolios/explicit_symbols.parquet",
        columns=["cik", "filed", "symbol_key"],
        filters=[("filed", "<=", LAST_DAY)],
    ).sort_values("filed")
    instance["symbol_key"] = (
        instance.prefix.fillna("").str.upper().str.replace("[^A-Z0-9]", "", regex=True)
    )
    exclusions = r"\b(?:etfs?|exchange[- ]traded funds?|special purpose acquisition|blank check|acquisition corp(?:oration)?)\b"
    instance["allowed"] = ~(
        instance.sic.isin(["6722", "6726", "6770"])
        | instance.name.str.contains(exclusions, case=False, na=False)
    )
    tape = pd.read_parquet(
        DATA / "night/auction_prices.parquet",
        columns=["security_id", "symbol", "date", "close_price"],
        filters=[
            ("date", "<=", LAST_DAY),
            ("matched", "=", True),
            ("n_matched", "=", 1),
        ],
    )
    tape = tape[["security_id", "symbol", "date", "close_price"]]
    require(
        not tape.duplicated(["security_id", "date"]).any(), "correspondances de clôture"
    )
    credible = tape.loc[
        (tape.close_price > 0) & ~tape.security_id.isin(EXCLUDED),
        ["date", "security_id", "symbol"],
    ]
    available = credible[credible.date.isin(dates[decision_days])].copy()
    available["symbol_key"] = available.symbol.str.upper().str.replace(
        "[^A-Z0-9]", "", regex=True
    )
    quarterly_chronology(instance, available)
    unique = available.drop_duplicates(["date", "symbol_key"], keep=False)

    def proof(frame, cut):
        begin, end = frame.filed.searchsorted([cut - pd.Timedelta(days=550), cut])
        frozen = frame.iloc[begin:end]
        assert_time = frozen.filed.lt(cut) & frozen.filed.ge(
            cut - pd.Timedelta(days=550)
        )
        require(assert_time.all(), cut, "fenêtre SEC")
        by_key = frozen.groupby("symbol_key", sort=False).cik.agg(["min", "max"])
        compatible = by_key.loc[by_key["min"].eq(by_key["max"]), "min"]
        if "allowed" in frame:
            valid = (
                frozen.drop_duplicates("symbol_key", keep="last")
                .set_index("symbol_key")
                .allowed
            )
            compatible = compatible[valid.loc[compatible.index]]
        return compatible

    evidence = {}
    for cut, subset in unique.groupby("date"):
        current = subset.set_index("security_id").drop(columns="date").copy()
        current["cik"] = current.symbol_key.map(proof(instance, cut))
        same = current.cik.eq(current.symbol_key.map(proof(named, cut)))
        evidence[dates.get_loc(cut)] = current[same].astype({"cik": int})
    require(set(evidence) == set(decision_days), "preuves mensuelles")
    # Filtre de chargement après résolution des ambiguïtés de toutes les actions
    # à chaque date. L'union des identifiants ne détermine aucune admissibilité.
    children = {ticker for _, rights in RIGHTS.values() for ticker in rights}
    names = pd.Index(
        sorted(
            set().union(
                *(set(df.index) for df in evidence.values()), children, FIXED_ETFS
            )
        )
    )
    usable = credible.drop_duplicates(["symbol", "date"], keep=False)
    prior = usable[usable.security_id.isin(names) & usable.date.lt(dates[-1])].copy()
    origin = dates.get_indexer(prior.date)
    require((origin >= 0).all(), "séances de clôture")
    prior["date"] = dates[origin + 1]
    index = pd.concat(
        [
            prior,
            *[
                pd.DataFrame({"date": dates, "symbol": fund[:3], "security_id": fund})
                for fund in FIXED_ETFS
            ],
        ],
        ignore_index=True,
    )
    now = tape.loc[
        tape.security_id.isin(names), ["security_id", "date", "symbol"]
    ].rename(columns={"symbol": "current"})
    index = index.merge(now, on=["security_id", "date"], how="left", validate="1:1")
    return names, evidence, index, instance


def corporate_days():
    divs = pd.read_parquet(
        DATA / "universe/cash_dividends_dev.parquet",
        columns=["symbol", "ex_date", "rate"],
        filters=[("ex_date", "<=", LAST_DAY)],
    )
    divs = divs.drop_duplicates().drop_duplicates(["symbol", "ex_date"], keep=False)
    cols = [
        "kind",
        "symbol",
        "ex_date",
        "effective_date",
        "source_symbol",
        "old_symbol",
        "new_symbol",
        "acquirer_symbol",
        "acquiree_symbol",
        "old_rate",
        "new_rate",
        "process_date",
    ]
    events = pd.read_parquet(
        DATA / "universe/corporate_actions_dev.parquet", columns=cols
    )
    splits = events[
        events.kind.isin(["forward_splits", "reverse_splits"])
        & events.ex_date.le("2024-12-31")
        & events.process_date.le("2024-12-31")
    ].copy()
    splits = splits[["symbol", "ex_date", "process_date", "old_rate", "new_rate"]]
    splits["ex_date"] = pd.to_datetime(splits.ex_date)
    splits["process_date"] = pd.to_datetime(splits.process_date)
    qty = []
    for kind, fields, stamp in [
        ("forward_splits", ["symbol"], "ex_date"),
        ("reverse_splits", ["symbol"], "ex_date"),
        ("stock_dividends", ["symbol"], "ex_date"),
        ("spin_offs", ["source_symbol"], "ex_date"),
        ("unit_splits", ["old_symbol", "new_symbol"], "effective_date"),
        ("stock_mergers", ["acquirer_symbol", "acquiree_symbol"], "effective_date"),
        ("stock_and_cash_mergers", ["acquiree_symbol"], "effective_date"),
        ("cash_mergers", ["acquiree_symbol"], "effective_date"),
    ]:
        subset = events[events.kind.eq(kind) & events[stamp].le("2024-12-31")]
        for field in fields:
            item = (
                subset[[field, stamp]].dropna().set_axis(["symbol", "ex_date"], axis=1)
            )
            qty.append(item)
    quantity = pd.concat(qty, ignore_index=True).drop_duplicates()
    quantity["ex_date"] = pd.to_datetime(quantity.ex_date)
    all_days = quantity.assign(quantity=True).merge(
        divs, on=["symbol", "ex_date"], how="outer", validate="1:1"
    )
    return all_days.rename(columns={"ex_date": "date"}), splits


def stock_market():
    files = stock_sources()
    rates = french_days("2016-01-01", "2024-12-31").RF
    dates = rates.index
    main = pd.read_parquet(
        DATA / "calendar.parquet", columns=["date"], filters=[("date", "<=", LAST_DAY)]
    )
    require(
        main.date.tolist() == list(dates[dates.year >= 2018])
        and len(main) == 1761
        and len(dates) == 2264,
        "calendrier US",
    )
    endings = np.flatnonzero(~dates.to_period("M").duplicated(keep="last"))
    decisions = endings[-85:-1]
    require(
        dates[decisions[0]] == pd.Timestamp("2017-12-29")
        and dates[decisions[-1]] == pd.Timestamp("2024-11-29"),
        "dates extrêmes",
    )
    names, evidence, keys, instance = current_symbols(dates, decisions)
    shape = len(dates), len(names)
    bars = pd.read_parquet(
        DATA / "universe_clean/prices_dev.parquet",
        columns=[
            "security_id",
            "ts_utc",
            "adj_close",
            "open",
            "volume",
            "close",
            "suspect_print",
        ],
        filters=[
            ("traded", "=", True),
            ("ts_utc", "<=", LAST_DAY.tz_localize(NEW_YORK)),
            ("security_id", "in", list(names)),
        ],
    )
    when = pd.DatetimeIndex(bars.ts_utc).tz_convert(NEW_YORK).tz_localize(None)
    require(
        (when == when.normalize()).all()
        and (bars[["volume", "close", "adj_close"]] > 0).all().all(),
        "marché US",
    )
    bars["date"] = when

    def indices(frame):
        i, j = dates.get_indexer(frame.date), names.get_indexer(frame.security_id)
        require(
            not frame.duplicated(["date", "security_id"]).any()
            and min(i.min(), j.min()) >= 0,
            "adresses du marché",
        )
        return i, j

    def wide(indices, values, fill=np.nan):
        a = np.full(shape, fill)
        a[indices] = values
        return a

    z = indices(bars)
    raw = wide(z, bars.close)
    bar = wide(z, bars.open.where(bars.open > 0))
    dollar = wide(z, bars.close * bars.volume)
    ratio = wide(z, bars.adj_close / bars.close)
    alerts = wide(z, bars.suspect_print, False)
    require(
        np.isfinite(raw[:, names.get_loc("SPY#0")]).all(), "amorce des observations SPY"
    )
    del bars, z, when
    openings = []
    tickers = set(keys.symbol)
    for path in files:
        obs = pd.read_parquet(
            path,
            columns=["symbol", "date", "open_price", "open_time"],
            filters=[
                ("date", "<=", LAST_DAY),
                ("open_size", ">", 0),
                ("open_price", ">", 0),
            ],
        )
        obs = obs.loc[obs.symbol.isin(tickers)]
        local = (
            pd.to_datetime(obs.open_time, format="ISO8601", utc=True)
            .dt.tz_convert(NEW_YORK)
            .dt.tz_localize(None)
        )
        require((local.dt.normalize() == obs.date).all(), path, "date locale d'enchère")
        openings.append(obs.drop(columns="open_time"))
    prints = pd.concat(openings, ignore_index=True)
    taken = keys.merge(prints, on=["symbol", "date"], how="inner", validate="m:1")
    z = indices(taken)
    fix = wide(z, taken.open_price)
    changed = wide(z, taken.current.notna() & taken.symbol.ne(taken.current), False)
    auction = np.isfinite(fix) & np.isfinite(raw)
    opening = np.where(auction, fix, bar)
    gap = (fix / bar - 1) * 10000
    del openings, prints, taken, z, fix
    all_days, splits = corporate_days()
    rights = keys.merge(all_days, on=["symbol", "date"], how="inner", validate="m:1")
    day, col = indices(rights)
    back = pd.DataFrame(ratio).ffill().shift().to_numpy()
    jump = ratio / back
    old_price = pd.DataFrame(raw).ffill().shift().to_numpy()[day, col]
    div = rights.rate.to_numpy()
    has_qty = wide((day, col), rights.quantity.eq(True), False)
    ok = (
        (div > 0)
        & (div < old_price)
        & ~has_qty[day, col]
        & (np.abs(jump[day, col] * (1 - div / old_price) - 1) <= 0.005)
    )

    def adjusted(prints):
        eligible = ok & np.isfinite(prints[day, col])
        i, j = day[eligible], col[eligible]
        multiplier = np.ones(shape)
        multiplier[i, j] = (1 + div[eligible] / prints[i, j]) / jump[i, j]
        return ratio * np.cumprod(multiplier, axis=0), wide((i, j), True, False)

    scale, dividend = adjusted(opening)
    scale_bar, _ = adjusted(bar)
    unresolved = (np.abs(jump - 1) > 0.02) & ~(has_qty | dividend)
    return SimpleNamespace(
        days=dates,
        names=names,
        ends=endings,
        dates=decisions,
        evidence=evidence,
        instances=instance,
        rf=rates,
        splits=splits,
        raw=raw,
        volume=dollar,
        alerts=alerts,
        opening=opening,
        auction=auction,
        bar=bar,
        gap=gap,
        changed=changed,
        scale=scale,
        scale_bar=scale_bar,
        dividend=dividend,
        unresolved=unresolved,
        closing=raw * scale,
    )


def rights_44(tape):
    corrections = output("H44", "corrections.csv").set_index(["date", "security_id"])
    require(set(corrections.index) == set(RIGHTS), "H44", "droits")
    # H32 est intégralement contrôlée avant ce changement en mémoire du facteur.
    for (date, sid), (cash, children) in RIGHTS.items():
        i, j = tape.days.get_loc(date), tape.names.get_loc(sid)
        rights = cash + sum(
            qty * tape.bar[i, tape.names.get_loc(name)]
            for name, qty in children.items()
        )
        row = corrections.loc[(date, sid)]
        close([rights, cash > 0], [row.distributed_usd, row.cash], sid, "montant")
        for name, price, scale in [
            ("open", tape.opening, tape.scale),
            ("bar", tape.bar, tape.scale_bar),
        ]:
            old = scale[i, j] / scale[i - 1, j]
            new = 1 + rights / price[i, j]
            close(
                [old, new, price[i, j]],
                [row[name + suffix] for suffix in ["_before", "_after", "_raw"]],
                sid,
                "facteurs",
            )
            scale[i:, j] *= new / old
        tape.dividend[i, j] = cash > 0
    tape.closing = tape.raw * tape.scale


def liquid_names(tape, d, one_class):
    group = tape.evidence[d]
    if one_class:
        group = group.drop_duplicates("cik", keep=False)
    cols = tape.names.get_indexer(group.index)
    stocks = group.assign(
        price=tape.raw[d, cols],
        liquidity=np.median(tape.volume[d - 19 : d + 1, cols], axis=0),
    )
    require((cols >= 0).all(), d, "titres")
    return len(group), stocks[(stocks.price >= 5) & (stocks.liquidity >= 1e8)].copy()


def stock_history(tape, start, end, stocks):
    columns = tape.names.get_indexer(stocks.index)
    path = tape.closing[start : end + 1, columns]
    gross = path[1:] / path[:-1]
    good = (
        np.isfinite(path).all(axis=0)
        & (path.min(axis=0) > 0)
        & (gross.min(axis=0) > 0.5)
        & (gross.max(axis=0) < 2)
    )
    return stocks[good].copy()


def ranked_take(table, n, fields):
    order = fields + ["liquidity", "symbol", "cik"]
    chosen = table.sort_values(
        order, ascending=[False] * (len(fields) + 1) + [True, True]
    ).head(n)
    return table.index.isin(chosen.index)


def check_observations(actual, archive, day):
    expected = archive.set_index("security_id")
    require(
        actual.index.is_unique
        and expected.index.is_unique
        and set(actual.index) == set(expected.index),
        day,
        "émetteurs manquants",
        list(set(expected.index) - set(actual.index))[:5],
        "en excès",
        list(set(actual.index) - set(expected.index))[:5],
    )
    actual = actual.loc[expected.index]
    require(set(actual) == set(expected), day, "champs", set(actual) ^ set(expected))
    for label in actual:
        left, right = actual[label], expected[label]
        if pd.api.types.is_numeric_dtype(left):
            require(
                np.array_equal(left.isna(), right.isna()),
                day,
                label,
                "données absentes",
            )
            close(left.fillna(0), right.fillna(0), day, label, tol=3e-11, rtol=2e-14)
        else:
            require((left.fillna("") == right.fillna("")).all(), day, label)


def equity_events(tape):
    raw = pd.read_parquet(
        DATA / "sec/dev_filings.parquet",
        columns=["cik", "accession", "filing_date", "items"],
        filters=[
            ("form", "=", "8-K"),
            ("filing_date", ">=", "2016-01-01"),
            ("filing_date", "<=", "2024-12-31"),
        ],
    )
    item = raw["items"].str.contains(r"\b2\.02\b", na=False)
    subset = raw.loc[item].sort_values(["filing_date", "accession"])
    centers = tape.days.searchsorted(pd.to_datetime(subset.filing_date))
    mapping = {}
    for cik, center, accession in zip(
        subset.cik, centers, subset.accession, strict=True
    ):
        mapping.setdefault(cik, []).append((center, accession))
    return mapping


def response(log_gaps, entries, d):
    # Les variations retenues se terminent aux dates de d-124 à d. Un dépôt
    # dont les trois jours ne tiennent pas dans cette période est écarté.
    observations = set()
    codes = []
    for day, acc in entries:
        if d - 123 <= day <= d - 1:
            observations.update((day - d + 123, day - d + 124, day - d + 125))
            codes.append(acc)
    if not codes:
        return np.nan, 0, ""
    return (
        round(float(log_gaps[sorted(observations)].sum()), 12),
        len(observations),
        "|".join(codes),
    )


def scores_32(tape):
    raw = output("H32", "scores.csv.gz", parse_dates=["decision"])
    require(len(raw) == 4200 and len(raw.decision.unique()) == 84, "H32", "effectifs")
    events = equity_events(tape)
    seen = raw.groupby("decision")
    requested = {}
    for d in tape.dates:
        date = tape.days[d]
        _, stocks = liquid_names(tape, d, False)
        stocks = stock_history(tape, d - 251, d, stocks)
        first = tape.names.get_indexer(stocks.index)
        prices = tape.closing[d - 125 : d + 1, first]
        logs = np.log(prices[1:] / prices[:-1]).round(12)
        sd = logs.std(axis=0, ddof=1)
        stocks["trend"] = logs.mean(axis=0) / sd
        stocks = stocks[sd > 1e-12].sort_values(
            ["liquidity", "symbol", "cik"], ascending=[False, True, True]
        )
        group = stocks.drop_duplicates("cik").iloc[:50].copy()
        ix = tape.names.get_indexer(group.index)
        log_returns = logs[:, pd.Index(first).get_indexer(ix)]
        spy = tape.closing[d - 125 : d + 1, tape.names.get_loc("SPY#0")]
        spy_change = np.log(spy[1:] / spy[:-1]).round(12)
        group["regularity"] = np.sign(log_returns).sum(axis=0)
        group["near_high"] = (
            tape.closing[d, ix] / tape.closing[d - 251 : d + 1, ix].max(axis=0)
        ).round(12)
        data = [
            response(col - spy_change, events.get(cik, []), d)
            for col, cik in zip(log_returns.T, group.cik, strict=True)
        ]
        group[["reaction", "event_days", "accessions"]] = data
        group["reaction"] = group.reaction.astype(float)
        group["event_days"] = group.event_days.astype(int)
        ranks = group[["trend", "regularity", "near_high", "reaction"]].rank(
            method="average"
        )
        group["H32"] = (ranks.trend * 2 + ranks.regularity + ranks.near_high) / 4
        number = ranks.reaction.count()
        scale = (ranks.reaction - 1) * 49 / max(number - 1, 1) + 1
        known = scale.fillna(25.5) if number > 1 else pd.Series(25.5, index=scale.index)
        group["H33"] = (ranks.trend + known) / 2
        group["decision"] = date
        group["alert_days"] = tape.alerts[d - 251 : d + 1, ix].sum(axis=0)
        group["other_symbol"] = group.symbol.ne(group.index.str.split("#").str[0])
        orders = {"monthly_50": pd.Series(1 / 50, index=group.index)}
        for rule in ["H32", "H33", "trend"]:
            fields = ["trend"] if rule == "trend" else [rule, "trend"]
            pick = ranked_take(group, 10, fields)
            group["pick_" + rule] = pick
            orders[rule] = pd.Series(0.1, index=group.index[pick])
        check_observations(group, seen.get_group(date), date)
        requested[d + 1] = orders
    for key in ["H32", "H33"]:
        REPORT[key].update(
            observations=len(raw),
            titres=int(raw.security_id.nunique()),
            changements_de_nom=int(raw.other_symbol.sum()),
            choix_communs_avec_T=int((raw["pick_" + key] & raw.pick_trend).sum()),
            places=int(raw["pick_" + key].sum()),
        )
    REPORT["H33"]["fenetres_renseignees"] = int(raw.reaction.notna().sum())
    return requested


def ten_k(tape, ciks):
    """Retrouver les 10-K même si les variables sont manquantes.

    Une identité manquante ou un document incomplet ne doit jamais provoquer
    un retour au dernier dépôt satisfaisant le filtre de qualité.
    """
    dates = ["filed", "period", "fiscal_end", "shares_date"]
    annual = output("H44", "filings.csv.gz", parse_dates=dates)
    filed = pd.read_parquet(
        DATA / "sec/dev_filings.parquet",
        columns=["cik", "accession", "filing_date"],
        filters=[
            ("form", "=", "10-K"),
            ("filing_date", ">=", "2015-01-01"),
            ("filing_date", "<=", "2024-12-31"),
            ("cik", "in", sorted(ciks)),
        ],
    )
    identity = ["cik", "accession", "filed"]
    filed["filed"] = pd.to_datetime(filed.filing_date)
    merged = filed[identity].merge(
        annual, on=identity, how="outer", validate="1:1", indicator=True
    )
    require(
        merged._merge.eq("both").all() and len(merged) == 9361, "H44", "déclarations"
    )
    instances = tape.instances[tape.instances.form.eq("10-K")].rename(
        columns={"adsh": "accession"}
    )
    dated = merged.merge(
        instances[identity + ["period"]],
        on=identity,
        how="left",
        validate="1:1",
        suffixes=("", "_reported"),
    )
    known = pd.to_datetime(dated.period_reported, format="%Y%m%d", errors="coerce")
    require(
        (known.eq(dated.period) | (known.isna() & dated.period.isna())).all(),
        "H44",
        "dates de fin",
    )
    for column in ("period", "fiscal_end", "shares_date"):
        require(
            not annual.filed.lt(annual[column]).any(), "H44", column, "dates inversées"
        )
    issuers = REPORT["H44"]["dates_trimestrielles_H32_H33_H44"]["cik_depuis_2016"]
    require(set(issuers).isdisjoint(annual.cik), "H44", "archives trimestrielles")
    REPORT["H44"]["dates_trimestrielles_H32_H33_H44"]["dates_inversees_10_K"] = 0
    valid = annual.loc[annual.status.eq("ok")]
    require(
        valid.equity.gt(0).all()
        and np.isfinite(valid.operating).all()
        and valid.shares_fy.gt(0).all()
        and (valid.shares / valid.shares_fy).between(0.5, 2, inclusive="neither").all()
        and (valid.fiscal_end - valid.period).abs().dt.days.le(16).all()
        and (
            (valid.fiscal_end <= valid.shares_date) & (valid.shares_date <= valid.filed)
        ).all(),
        "H44",
        "données du dépôt",
    )
    REPORT["H44"].update(rapports=len(annual), rapports_complets=len(valid))
    return annual.sort_values(["filed", "accession"])


def split_check(tape, d, group):
    date = tape.days[d]
    events = tape.splits
    allowed = events[
        events.process_date.le(date)
        & events.ex_date.le(date)
        & events.symbol.isin(group.symbol)
    ]
    allowed = allowed.drop_duplicates(["symbol", "ex_date", "old_rate", "new_rate"])
    splits = {key: vals for key, vals in allowed.groupby("symbol")}
    out = []
    for r in group.itertuples():
        i = tape.days.searchsorted(r.shares_date, side="right") - 1
        j = tape.names.get_loc(r.Index)
        require(i >= 0 and i <= d, "H44", "dates des actions")
        unit = tape.scale[i : d + 1, j]
        if not (np.isfinite(unit) & (unit > 0)).all():
            out.append(np.nan)
            continue
        jumps = unit[1:] / unit[:-1]
        multipliers = np.ones(len(jumps))
        valid = True
        if r.symbol in splits:
            events = splits[r.symbol]
            for action in events.loc[events.ex_date.gt(r.shares_date)].itertuples():
                if action.ex_date not in tape.days or not (
                    action.old_rate > 0 and action.new_rate > 0
                ):
                    valid = False
                    break
                loc = tape.days.get_loc(action.ex_date) - i - 1
                if multipliers[loc] != 1:
                    valid = False
                multipliers[loc] = action.new_rate / action.old_rate
        permitted = (tape.dividend[i + 1 : d + 1, j] & (multipliers == 1)) | (
            np.abs(jumps / multipliers - 1) <= 0.02
        )
        out.append(multipliers.prod() if valid and permitted.all() else np.nan)
    return out


def scores_44(tape):
    dates = [
        "decision",
        "filed",
        "fiscal_end",
        "period",
        "shares_date",
        "momentum_from",
        "momentum_to",
    ]
    raw = output("H44", "scores.csv.gz", parse_dates=dates)
    counts = output("H44", "counts.csv", index_col="decision")
    require(
        len(raw) == 15799 and len(counts) == 84 and raw.decision.nunique() == 84,
        "H44",
        "effectifs",
    )
    panels = {d: liquid_names(tape, d, True) for d in tape.dates}
    ciks = set().union(*(set(x.cik) for _, x in panels.values()))
    annual = ten_k(tape, ciks)
    requested = {}
    seen = raw.groupby("decision")
    for d, (total, stocks) in panels.items():
        date = tape.days[d]
        available = annual[annual.filed.lt(date)]
        latest = available.groupby("cik").filed.max()
        reports = available[
            available.filed.eq(available.cik.map(latest))
        ].drop_duplicates("cik", keep=False)
        usable = reports[
            reports.status.eq("ok") & (date - reports.fiscal_end).dt.days.le(550)
        ]
        tradable = stocks.join(
            usable.set_index("cik"), on="cik", how="inner", validate="1:1"
        )
        k = tape.ends.searchsorted(d)
        left, right = tape.ends[k - 12], tape.ends[k - 1]
        valid = stock_history(tape, left, d, tradable)
        valid["split_multiplier"] = split_check(tape, d, valid)
        group = valid.dropna(subset="split_multiplier").copy()
        ix = tape.names.get_indexer(group.index)
        group["momentum_from"] = tape.days[left]
        group["momentum_to"] = tape.days[right]
        group["momentum"] = (
            tape.closing[right, ix] / tape.closing[left, ix] - 1
        ).round(12)
        group["capitalization"] = group.price * group.shares * group.split_multiplier
        group["book_market"] = group.equity / group.capitalization
        group["profitability"] = group.operating / group.equity
        n = math.ceil(len(group) / 3)
        labels = ["momentum", "profitability", "book_market"]
        picks = []
        for field in labels:
            mask = ranked_take(group, n, [field])
            group["pick_" + field] = mask
            picks.append(mask)
        group["weight"] = WEIGHTS @ np.asarray(picks) / n
        group["decision"] = date
        group["other_symbol"] = group.symbol.ne(group.index.str.split("#").str[0])
        group["alert_days"] = tape.alerts[left : d + 1, ix].sum(axis=0)
        check_observations(group, seen.get_group(date), date)
        close(
            [
                total,
                len(stocks),
                len(tradable),
                len(valid),
                len(group),
                n,
                (group.weight > 0).sum(),
            ],
            counts.loc[str(date.date())],
            "H44",
            "filtres",
            date,
        )
        requested[d + 1] = {
            "H44": group.weight[group.weight.gt(0)],
            "winners_held": pd.Series(1 / n, index=group.index[group.pick_momentum]),
            "monthly": pd.Series(1 / len(group), index=group.index),
        }
    REPORT["H44"].update(
        observations=len(raw),
        depots_utilises=int(raw.accession.nunique()),
        titres=int(raw.security_id.nunique()),
        changements_de_nom=int(raw.other_symbol.sum()),
        cibles=int(raw.weight.gt(0).sum()),
        effectif_min=int(counts.eligible.min()),
        effectif_max=int(counts.eligible.max()),
        ages=[
            int((raw.decision - raw.filed).dt.days.min()),
            int((raw.decision - raw.filed).dt.days.max()),
        ],
    )
    return requested


EQUITY_LABEL = {
    "H32": "Régularité et sommet annuel",
    "H33": "Tendance et réactions aux dépôts SEC",
    "initial_50": "50 actions initiales conservées",
    "monthly_50": "50 actions liquides renouvelées",
    "trend": "Tendance seule · actions liquides",
    "SPY": "SPY conservé",
    "QQQ": "QQQ conservé",
    "H44": "Trois critères · comptes SEC",
    "winners_held": "Gagnants SEC initiaux conservés",
    "mix_held": "Sélection SEC initiale conservée",
    "initial": "Univers SEC initial conservé",
    "monthly": "Univers SEC renouvelé",
}
EQUITY_CASES = {
    "central": "",
    "double_cost": "frais doubles",
    "bar_open": "ouverture alternative",
    "deferred_exit": "règlements différés",
    "no_alert": "sans alerte",
    "whole_targets": "parts entières",
    "optimistic_exit": "sorties optimistes",
    "pessimistic_exit": "sorties pessimistes",
    "free": "sans frais",
}
EQUITY_DAYS = {"primary": "2018-01-02", "recent": "2023-01-03"}


def stock_orders(code, tape, weights, period):
    start = tape.days.get_loc(EQUITY_DAYS[period])
    orders = {
        name: {start: pd.Series(1.0, index=[name + "#0"])} for name in ("SPY", "QQQ")
    }
    active = (
        ["monthly_50", "H32", "H33", "trend"] if code == "H32" else ["monthly", "H44"]
    )
    for rule in active:
        orders[rule] = {d: w[rule] for d, w in weights.items() if d >= start}
        require(
            min(orders[rule]) == start
            and len(orders[rule]) == (84 if period == "primary" else 24),
            rule,
            "ouverture",
        )
    if code == "H32":
        orders["initial_50"] = {start: weights[start]["monthly_50"]}
    else:
        for name, base in [
            ("initial", "monthly"),
            ("winners_held", "winners_held"),
            ("mix_held", "H44"),
        ]:
            orders[name] = {start: weights[start][base]}
    return orders


def price_sheets(tape):
    # L'information sur les disparitions entre seulement ici, après les tris.
    names = tape.names
    exits = pd.read_parquet(
        DATA / "universe_clean/securities_dev.parquet",
        columns=[
            "security_id",
            "alive_at_end",
            "exit_return_base",
            "exit_return_optimistic",
            "exit_return_pessimistic",
        ],
        filters=[
            ("security_id", "in", list(names)),
            ("last_trade", "<=", LAST_DAY.tz_localize(NEW_YORK)),
        ],
    )
    exits = exits.set_index("security_id").loc[names]
    active = ~exits.alive_at_end
    fee = {}
    for d in [*tape.dates + 1, len(tape.days) - 1]:
        dollars = np.median(tape.volume[d - 20 : d], axis=0)
        bps = np.array([100, 40, 15, 5])[
            np.searchsorted(
                [1e6, 1e7, 1e8], np.nan_to_num(dollars, nan=0), side="right"
            )
        ]
        bps[names.isin(FIXED_ETFS)] = 5
        fee[d] = bps / 10000
    sheets = {}
    for case in ["central", "no_alert", "bar_open"]:
        scale = tape.scale_bar if case == "bar_open" else tape.scale
        raw = tape.bar if case == "bar_open" else tape.opening
        usable = ~tape.alerts if case == "no_alert" else np.ones(raw.shape, bool)
        levels = np.where(usable, scale * raw, np.nan)
        marked = pd.DataFrame(levels).ffill().to_numpy()
        close_mark = np.where(usable, tape.raw * scale, np.nan)
        last = np.max(
            np.where(np.isfinite(close_mark), np.arange(len(levels))[:, None], -1),
            axis=0,
        )
        final = np.arange(len(names))
        terminal = close_mark[last, final] / marked[last, final]
        settlements = {}
        for variant in ["base", "optimistic", "pessimistic"]:
            factor = exits["exit_return_" + variant].where(active).to_numpy()
            settlements[variant] = (
                np.where(np.isfinite(factor), last, len(levels)),
                terminal * (1 + factor),
            )
        sheets[case] = SimpleNamespace(
            marked=marked,
            eligible=np.isfinite(levels),
            rates=fee,
            settlements=settlements,
        )
    return sheets


def stock_fill(available, old, goals, prices, rate, can_trade, whole):
    """Résoudre par régions linéaires le prix net de chaque dollar ciblé.

    Tous les ordres bloqués de cette étude portaient sur une ligne à acheter,
    sans titre déjà détenu. Cette propriété est contrôlée, jamais présumée.
    """
    require(not old[~can_trade].any(), "blocage d'une ligne déjà détenue")
    budget = old.sum() + available
    intended = np.where(can_trade, goals, 0.0)
    net = budget
    for _ in range(8):
        signs = np.sign(intended * net - old)
        signed = rate * signs
        new = (budget + signed @ old) / (1 + signed @ intended)
        if net == new:
            break
        net = new
    target = intended * net
    close(budget - net, rate @ np.abs(target - old), "équation des frais", tol=1e-8)
    if whole:
        target[can_trade] = prices[can_trade] * np.floor(
            target[can_trade] / prices[can_trade]
        )
    traded = np.abs(target - old)
    costs = traded * rate
    left = budget - target.sum() - costs.sum()
    require(left >= -1e-7, "financement des achats")
    return (
        target,
        max(left, 0.0),
        costs,
        traded,
        traded.sum() / budget,
        int(((goals > 0) & ~can_trade).sum()),
    )


def stock_balance(tape, prices, orders, case, spy=None):
    """Suivre le stock d'actions entre dates d'ordres, par rapport à chaque entrée.

    Les rapports de prix sont calculés de la date de rééquilibrage à chaque
    évaluation. Les rendements du journal quotidien n'entrent jamais au calcul.
    """
    end = len(tape.days) - 1
    begin = min(orders)
    dates = [*sorted(orders), end]
    index = tape.names.get_indexer(
        sorted(set().union(*(set(w.index) for w in orders.values())))
    )
    names = tape.names[index]
    variant = {"optimistic_exit": "optimistic", "pessimistic_exit": "pessimistic"}.get(
        case, "base"
    )
    exit_day, liquidation = (v[index] for v in prices.settlements[variant])
    scale = {"free": 0.0, "double_cost": 2.0}.get(case, 1.0)
    whole = case == "whole_targets"
    defer = case == "deferred_exit"
    balances = np.full((end - begin, 8), 0.0)
    equity, fees, turn, exposure, blocked, delisted, terminal, receivable = balances.T
    old, cash, locked = np.zeros(len(index)), CASH, 0.0
    records = []
    check_attr = case == "central"
    if check_attr:
        owned = np.zeros((end - begin, len(index)))
        gain = np.zeros_like(owned)
        noninvested = np.zeros(end - begin)
        retired = np.zeros_like(owned, dtype=bool)
    for pos, d in enumerate(dates):
        terminal_day = d == end
        raw = tape.opening[d, index]
        eligible = prices.eligible[d, index]
        rate = scale * prices.rates[d][index]
        goals = np.zeros(len(index))
        if not terminal_day:
            requested = orders[d]
            goals[names.get_indexer(requested.index)] = requested.to_numpy()
            close(goals.sum(), 1.0, d, "cible intégrale", tol=1e-12)
        filled, cash, charges, traded, volume, failures = stock_fill(
            cash, old, goals, raw, rate, eligible, whole
        )
        t = min(d, end - 1) - begin
        fees[t] += charges.sum()
        turn[t] += volume
        blocked[t] += failures
        if whole or check_attr:
            for j in np.flatnonzero((old > 0) | (goals > 0)):
                col = index[j]
                records.append(
                    (
                        tape.days[d],
                        names[j],
                        goals[j],
                        raw[j],
                        old[j],
                        filled[j],
                        traded[j],
                        charges[j],
                        tape.auction[d, col],
                        tape.gap[d, col],
                        tape.changed[d, col],
                        eligible[j],
                    )
                )
        if terminal_day:
            terminal[-1] = filled.sum()
            final_fees = charges.sum()
            equity[-1] = cash + filled.sum() + locked
            break
        next_day = dates[pos + 1]
        span = slice(d - begin, next_day - begin)
        current = np.arange(d, next_day + 1)
        cols = np.flatnonzero(filled > 0)
        unit = prices.marked[d : next_day + 1, index[cols]]
        values = (unit / unit[0]) * filled[cols]
        require(np.isfinite(values).all(), "valorisation de titres détenus")
        # Une disparition réglée à la dernière clôture produit une créance ou
        # du numéraire sur l'intervalle de cette ouverture à la suivante.
        values[current[:, None] > exit_day[cols]] = 0.0
        row, col = np.nonzero(current[:-1, None] == exit_day[cols])
        proceeds = np.zeros_like(values[:-1])
        proceeds[row, col] = values[row, col] * liquidation[cols[col]]
        amounts = proceeds.sum(axis=1)
        accrued = np.r_[0, amounts.cumsum()]
        gross = cash + locked + accrued + values.sum(axis=1)
        equity[span] = gross[1:]
        exposure[span] = values[:-1].sum(axis=1) / gross[:-1]
        delisted[span] = np.bincount(row, minlength=len(current) - 1)
        if check_attr:
            noninvested[span] = cash + accrued[:-1]
            owned[span, cols] = values[:-1]
            gain[span, cols] = np.diff(values, axis=0) + proceeds
            retired[d - begin + row, cols[col]] = True
        if defer:
            receivable[span] = locked + accrued[1:]
            locked += accrued[-1]
        else:
            cash += accrued[-1]
        old = np.zeros_like(old)
        old[cols] = values[-1]
    result = pd.DataFrame(
        balances,
        index=tape.days[begin + 1 :],
        columns=[
            "equity",
            "fees",
            "turnover",
            "exposure",
            "blocked",
            "delisted",
            "terminal_mark",
            "receivable",
        ],
    )
    result["ret"] = equity / np.r_[CASH, equity[:-1]] - 1
    if not check_attr:
        return result, records, None, []
    if spy is None:
        spy = equity
    spy_returns = spy / np.r_[CASH, spy[:-1]] - 1
    carry = spy[-1] / spy
    invested = owned > 0
    before, after = slice(begin, end), slice(begin + 1, end + 1)
    held = invested & ~retired
    alerts = tape.alerts[before, index] | (tape.alerts[after, index] & ~retired)
    inspections = np.column_stack(
        [
            invested.sum(axis=0),
            (invested & alerts).sum(axis=0),
            (held & tape.dividend[after, index]).sum(axis=0),
            (held & tape.unresolved[after, index]).sum(axis=0),
            (held & tape.changed[after, index]).sum(axis=0),
        ]
    )
    relative = gain.T @ carry - owned.T @ (spy_returns * carry)
    notional = -noninvested @ (spy_returns * carry)
    starts = fees.copy()
    starts[-1] -= final_fees
    friction = -starts @ (carry * (1 + spy_returns)) - final_fees
    attr = pd.DataFrame(
        np.column_stack([gain.sum(axis=0), relative, inspections]), index=names
    )
    attr = attr.loc[invested.any(axis=0)].copy()
    attr.loc["_cash"] = [0.0, notional, 0, 0, 0, 0, 0]
    attr.loc["_fees"] = [-fees.sum(), friction, 0, 0, 0, 0, 0]
    close(
        attr.iloc[:, :2].sum(),
        [equity[-1] - CASH, equity[-1] - spy[-1]],
        "contributions",
    )
    values = np.divide(gain, owned, where=held, out=np.zeros_like(gain)) + 1
    u, v = np.nonzero((values < 1 / 3) | (values > 3))
    prior = np.r_[CASH, equity[:-1]]
    jumps = [
        (tape.days[begin + i], names[j], values[i, j], owned[i, j] / prior[i])
        for i, j in zip(u, v, strict=True)
    ]
    return result, records, attr, jumps


def stock_risk(path, market, rf):
    delta = path.ret.to_numpy()
    excess = delta - rf
    design = np.column_stack((np.ones(len(rf)), market - rf))
    projector = np.linalg.pinv(design)
    a, b = projector @ excess
    residual = excess - a - b * (market - rf)
    # Pondération marginale de l'ordonnée à l'origine. La covariance de
    # Bartlett à 21 retards est calculée comme somme de carrés de blocs glissants.
    products = projector[0] * residual
    rolling = np.convolve(products, np.ones(22), mode="full")
    se = np.sqrt((rolling @ rolling) / 22)
    return [
        delta.std(ddof=1) * np.sqrt(252),
        excess.mean() / excess.std(ddof=1) * np.sqrt(252),
        b,
        252 * a,
        252 * (a - 1.96 * se),
        252 * (a + 1.96 * se),
    ]


def trade_checks(records, rows, key):
    fields = rows.columns[:12]
    ticks = ["execution", "security_id"]
    actual = pd.DataFrame(records, columns=fields).set_index(ticks).sort_index()
    expected = rows[fields].set_index(ticks).sort_index()
    require(
        actual.index.equals(expected.index) and actual.index.is_unique, key, "ordres"
    )
    require(actual.isna().equals(expected.isna()), key, "ordres non exécutés")
    for col in actual:
        close(
            actual[col].fillna(0),
            expected[col].fillna(0),
            key,
            col,
            "détail des ordres",
            tol=1e-6,
        )
    return actual


def stock_records(code, tape, weights):
    sheets = price_sheets(tape)
    daily = output(code, "daily.csv.gz", parse_dates=["entry", "realization"])
    orders = output(code, "executions.csv.gz", parse_dates=["execution"])
    attribution = output(code, "attribution.csv")
    exceptional = output(code, "exceptions.csv", parse_dates=["entry"])
    accounts = output(code, "accounts.csv").set_index(["period", "spec", "portfolio"])
    annual = output(code, "annual.csv").set_index(["period", "portfolio", "year"])
    key_fields = ["period", "spec", "portfolio"]
    daily_archive = daily.groupby(key_fields)
    operations = orders.groupby(key_fields)
    details = attribution.groupby(["period", "portfolio"])
    all_months, ledger, incidents = {}, {}, []
    cases = list(EQUITY_CASES)[:-1] if code == "H32" else list(EQUITY_CASES)
    matched = annual_matches = attr_matches = order_matches = 0
    worst = 0.0
    for period in EQUITY_DAYS:
        plans = stock_orders(code, tape, weights, period)
        for case in cases:
            prices = sheets.get(case, sheets["central"])
            spy = None
            for name, plan in plans.items():
                key = (period, case, name)
                path, records, attr, jumps = stock_balance(
                    tape, prices, plan, case, spy=spy
                )
                if name == "SPY":
                    spy = path.equity.to_numpy()
                row = daily_archive.get_group(key)
                require(
                    row.realization.tolist() == list(path.index)
                    and row.entry.tolist() == [tape.days[min(plan)], *path.index[:-1]],
                    key,
                    "dates",
                )
                rf = tape.rf.loc[path.index].to_numpy()
                close(rf, row.rf, key, "taux quotidien", tol=1e-12)
                worst = max(
                    worst,
                    close(
                        path, row[path.columns], key, "trajectoire", tol=1e-6, rtol=0.0
                    ),
                )
                matched += len(path)
                final = path.equity.iat[-1]
                years = (path.index[-1] - tape.days[min(plan)]).days / 365.25
                values = np.r_[CASH, path.equity]
                market = spy / np.r_[CASH, spy[:-1]] - 1
                calculated = [
                    len(path),
                    final,
                    (final / CASH) ** (1 / years) - 1,
                    (values / np.maximum.accumulate(values)).min() - 1,
                    path.fees.sum(),
                    path.turnover.sum() / years,
                    path.exposure.mean(),
                    path.blocked.sum(),
                    path.delisted.sum(),
                    path.terminal_mark.sum(),
                    path.receivable.iat[-1],
                    *stock_risk(path, market, rf),
                ]
                close(calculated, accounts.loc[key], key, "indicateurs", tol=1e-6)
                last = ~path.index.to_period("M").duplicated(keep="last")
                all_months[key] = path.equity.to_numpy()[last]
                if case == "central":
                    ledger[(period, name)] = all_months[key]
                    previous = CASH
                    for y, subset in path.groupby(path.index.year):
                        balance = subset.equity.iat[-1]
                        close(
                            [balance, subset.fees.sum(), balance / previous - 1],
                            annual.loc[(period, name, y)],
                            key,
                            y,
                            "années",
                            tol=1e-6,
                        )
                        previous = balance
                        annual_matches += 1
                    expected = (
                        details.get_group((period, name))
                        .set_index("security_id")
                        .sort_index()
                    )
                    require(
                        expected.index.equals(attr.sort_index().index),
                        key,
                        "titres détenus",
                    )
                    close(
                        attr.sort_index(),
                        expected.iloc[:, :7],
                        key,
                        "contributions",
                        tol=1e-6,
                    )
                    attr_matches += len(attr)
                    incidents.extend((period, name, *x) for x in jumps)
                    if period == "primary" and name in ("H32", "H33", "trend"):
                        relative = attr.iloc[:, 1]
                        top = relative[~relative.index.str.startswith("_")].nlargest(3)
                        owner = "H32" if name == "trend" else name
                        REPORT[owner].setdefault("concentration_vs_SPY", {})[name] = {
                            "trois_premieres_contributions_usd": top.to_dict(),
                            "part_dans_avance_nette": float(top.sum() / relative.sum()),
                        }
                if case in ["central", "whole_targets"]:
                    actual = trade_checks(records, operations.get_group(key), key)
                    order_matches += len(actual)
                    if period == "primary" and name.startswith("H"):
                        filled = actual.amount_usd.gt(0)
                        fallback = ~actual.auction & filled
                        missed = ~actual.executable
                        zero = (
                            actual.target_weight.gt(0)
                            & actual.filled_usd.eq(0)
                            & ~missed
                        )
                        REPORT[name][case] = {
                            "solde": float(final),
                            "frais": float(path.fees.sum()),
                            "exposition": float(path.exposure.mean()),
                            "rotation": float(path.turnover.sum() / years),
                            "montant_aux_barres": float(
                                actual.loc[fallback, "amount_usd"].sum()
                            ),
                            "lignes": len(actual),
                            "barres": int(fallback.sum()),
                            "ordres_impossibles": int(missed.sum()),
                            "cibles_arrondies_a_zero": int(zero.sum()),
                            "disparitions": int(path.delisted.sum()),
                            "changements_de_symbole": int(actual.symbol_changed.sum()),
                        }
    require(
        len(accounts) == len(all_months) and accounts.index.is_unique, code, "comptes"
    )
    require(
        (matched, order_matches, annual_matches, attr_matches)
        == (len(daily), len(orders), len(annual), len(attribution)),
        code,
        "journaux complets",
    )
    exception_keys = list(exceptional.columns[:4])
    observed = (
        pd.DataFrame(incidents, columns=exceptional.columns)
        .set_index(exception_keys)
        .sort_index()
    )
    ref = exceptional.set_index(exception_keys).sort_index()
    require(observed.index.equals(ref.index), code, "sauts de cours")
    close(observed, ref, code, "sauts de cours")
    for rule in STUDIES[FOLDER[code]]:
        REPORT[rule]["archives_communes"] = {
            "operations": order_matches,
            "jours": matched,
            "annees": annual_matches,
            "contributions": attr_matches,
            "comptes": len(accounts),
            "ecart_quotidien_max": float(worst),
            "solde_invendu_maximum": float(accounts.terminal_mark.abs().max()),
        }
        REPORT[rule]["reglement_differe_au_terme"] = float(
            accounts.loc[("primary", "deferred_exit", rule), "receivable_end"]
        )
        for period in EQUITY_DAYS:
            REPORT[rule][period] = {
                name: float(path[-1])
                for (part, name), path in ledger.items()
                if part == period
            }
    return all_months


def equity_site(code, site, paths):
    daily = output(
        code,
        "daily.csv.gz",
        usecols=["period", "spec", "portfolio", "realization", "equity"],
    )
    declared = daily.groupby(
        ["period", "spec", "portfolio", daily.realization.str[:7]]
    ).equity.last()
    for (period, case, name), levels in paths.items():
        key = name if name.startswith("H") else code
        label = EQUITY_LABEL[name]
        if case != "central":
            label += " · " + EQUITY_CASES[case]
        start = EQUITY_DAYS[period][:7]
        if (key, label, start) in site.pool:
            site.compare(key, label, start, levels, declared.loc[period, case, name])
        else:
            require(case != "central", key, "courbe centrale manquante")
            for part in EQUITY_DAYS:
                close(
                    paths[part, "central", name],
                    paths[part, case, name],
                    key,
                    case,
                    "doublon masqué",
                    tol=1e-6,
                )


def equity_tests(code, paths):
    family = list(STUDIES[FOLDER[code]])
    tests = output(code, "comparisons.csv")
    if code == "H44":
        tests["hypothesis"] = "H44"
    first = "initial_50" if code == "H32" else "initial"
    primary = ["SPY", first]
    returns = {
        name: profit(path)
        for (period, case, name), path in paths.items()
        if period == "primary" and case == "central"
    }
    require(
        len(tests) == (30 if code == "H32" else 18) and tests.n_months.eq(84).all(),
        code,
        "épreuves",
    )
    common = {}
    for block, group in tests.groupby("block_months"):
        require(block in (3, 6, 12), block)
        gaps = np.column_stack(
            [returns[r.hypothesis] - returns[r.control] for r in group.itertuples()]
        )
        estimate = resample(gaps, block, 19999, 3233, 10000)
        close(
            estimate,
            group[["monthly_log_bps", "low95_bps", "high95_bps", "p_one_sided"]],
            code,
            "probabilités",
            tol=1e-6,
        )
        if block == 3:
            for rule in family:
                rows = (group.hypothesis == rule) & group.control.isin(primary)
                require(int(rows.sum()) == 2, rule, "témoins")
                common[rule] = float(estimate[rows, -1].max())
    adjusted = (
        holm(list(common.values())) if code == "H32" else [min(1.0, 13 * common["H44"])]
    )
    if code == "H32":
        verdict = output(code, "verdicts.csv", index_col="hypothesis")
        adjusted_label = "p_holm_2"
        lottery = output(code, "random.csv")
        require(
            len(lottery) == 200 and not lottery.duplicated(["period", "draw"]).any(),
            "tirages archivés",
        )
        # Aucune génération ni recomposition de tirages de titres.
        REPORT["H32"]["quantiles_des_tirages_archives"] = np.quantile(
            lottery[lottery.period.eq("primary")].final_usd, [0.05, 0.5, 0.95]
        ).tolist()
    else:
        verdict = output(code, "verdict.csv", index_col="rule")
        adjusted_label = "bonferroni_13"
    for rule, corr in zip(family, adjusted, strict=True):
        row = verdict.loc[rule]
        close(
            [common[rule], corr], [row.p_joint, row[adjusted_label]], rule, "p commune"
        )
        checks = [
            ("primary", "central"),
            ("recent", "central"),
            *[
                ("primary", case)
                for case in [
                    "double_cost",
                    "pessimistic_exit",
                    "deferred_exit",
                    "no_alert",
                ]
            ],
        ]
        passed = [
            all(
                paths[period, case, rule][-1] > paths[period, case, other][-1]
                for other in primary
            )
            for period, case in checks
        ]
        require(
            passed[0] == row.beats_both and all(passed) == row.economic_gate,
            rule,
            "filtre économique",
        )
        REPORT[rule].update(
            p_brute=common[rule],
            p_corrigee=float(corr),
            conditions_economiques=list(map(bool, passed)),
        )


def stocks(site):
    tape = stock_market()
    for code in ("H32", "H44"):
        if code == "H44":
            rights_44(tape)
            weights = scores_44(tape)
        else:
            weights = scores_32(tape)
        paths = stock_records(code, tape, weights)
        equity_site(code, site, paths)
        equity_tests(code, paths)


# Épreuves et statuts déjà publiés. Cette partie utilise les mesures et les p
# confrontées précédemment à leur recomposition indépendante.


def fingerprints():
    records = [
        ("H32", "manifest.json", "code"),
        ("H44", "manifest.json", "code"),
        ("H34", "launch.json", "sha256"),
        ("H38", "launch.json", "sha256"),
        ("H36", "manifest.json", None),
        ("H39", "inputs.json", None),
        ("H40", "inputs.json", "frozen"),
        *((code, "sha256.json", None) for code in ("H42", "H43", "H45")),
    ]
    allowed = {
        "night/auction_prices.parquet",
        "french/factors_data.parquet",
        "french/ind12_value.parquet",
        "country_styles/terciles.csv",
        "market_transfer/terciles.csv",
        "global_factors/us_factors.csv",
        "us_transfer/benchmark.csv",
        "us_transfer/rates.csv",
        "us_transfer/terciles.csv",
        *(
            f"index_rotation/{name}.parquet"
            for name in ["DIA", "QQQ", "SPY", "XLP", "XLU", "XLV"]
        ),
    }
    for code, filename, field in records:
        home = LAB / FOLDER[code]
        contents = metadata(home / "results" / filename)
        files = contents[field] if field else contents
        for name, value in files.items():
            path = ROOT / name
            require(
                ".." not in path.parts
                and (
                    (
                        path.suffix == ".py"
                        and path.parent
                        in (ROOT / "src", ROOT / "reports", ROOT / "tests")
                    )
                    or path.parent in (home, home / "results")
                    or name in {"data/" + x for x in allowed}
                ),
                code,
                "source inattendue",
                name,
            )
            verified(path, value)


def archived_comparisons():
    inputs = []
    for code, file, central in [
        ("H32", "comparisons.csv", 3),
        ("H34", "tests.csv", 12),
        ("H36", "paired.csv", 12),
        ("H38", "tests.csv", 6),
        ("H39", "paired.csv", 12),
        ("H40", "paired.csv", 36),
        ("H42", "tests.csv", 12),
        ("H43", "tests.csv", 12),
        ("H44", "comparisons.csv", 3),
        ("H45", "tests.csv", 24),
    ]:
        frame = output(code, file).rename(
            columns={
                "hypothesis": "rule",
                "candidate": "rule",
                "benchmark": "ref",
                "control": "ref",
                "p_one_sided": "p",
                "block": "block_months",
            }
        )
        if code == "H39":
            frame["ref"] = "BusEq"
        if code == "H45":
            frame["block_months"] *= 12
        if "region" not in frame:
            frame["region"] = {"H42": "18_countries", "H43": "16_countries"}.get(
                code, "us"
            )
        if "rule" not in frame:
            frame["rule"] = code
        if "block_months" not in frame:
            frame["block_months"] = central
        frame["main_block"] = frame.block_months.eq(central)
        inputs.append(
            frame[["rule", "region", "ref", "block_months", "main_block", "p"]]
        )
    return pd.concat(inputs, ignore_index=True)


def simultaneous():
    original = archived_comparisons()
    keys = ["rule", "region", "ref", "block_months", "main_block"]
    for size, suffix, n_primary, n_all in [
        (10, "", 39, 105),
        (13, "_treize", 49, 135),
        (14, "_quatorze", 52, 144),
    ]:
        codes = sorted(FOLDER)[:size]
        filename = {10: "dix", 13: "treize", 14: "quatorze"}[size]
        rows = pd.read_csv(LAB / ("sensibilite_" + filename + ".csv"), index_col="id")
        require(
            set(rows.index) == set(codes) and len(rows) == len(codes),
            filename,
            "études",
        )
        common = np.array([REPORT[code]["p_brute"] for code in rows.index])
        close(common, rows.p_joint, filename, "p brutes")
        close(holm(common), rows[f"holm{size}"], filename, "p corrigées")
        if size != 10:
            close(
                np.minimum(1, common * size),
                rows[f"bonferroni{size}"],
                filename,
                "Bonferroni",
            )
        source = (
            original.loc[original.rule.str[:3].isin(codes)].set_index(keys).sort_index()
        )
        subset = (
            pd.read_csv(LAB / ("sensibilite_comparaisons" + suffix + ".csv"))
            .set_index(keys)
            .sort_index()
        )
        require(
            source.index.equals(subset.index)
            and source.index.is_unique
            and len(source) == n_all,
            filename,
            "épreuves",
        )
        main = source.index.get_level_values("main_block")
        require(
            sum(main) == n_primary
            and subset.loc[~main, f"holm{n_primary}"].isna().all(),
            filename,
            "épreuves centrales",
        )
        close(source.p, subset.p, filename, "probabilités élémentaires", tol=1e-12)
        close(
            holm(source.loc[main, "p"]),
            subset.loc[main, f"holm{n_primary}"],
            filename,
            "Holm par comparaison",
        )
        close(holm(source.p), subset[f"holm{n_all}"], filename, "Holm par sensibilité")
        if size == 14:
            for rule, row in rows.iterrows():
                REPORT[rule]["sensibilite_holm_14"] = float(row.holm14)


def archived_gates():
    # Valeur centrale, maintien des conditions économiques. Chaque formule
    # reprend les témoins propres à son protocole, sans reclassement du registre.
    checks = {}
    for code in ("H32", "H33", "H44"):
        ok = REPORT[code]["conditions_economiques"]
        checks[code] = ok[0], all(ok)
    regional = output("H34", "performance.csv")
    regional = regional[
        regional.window.eq("full") & regional.region.isin(["us", "ex_us"])
    ].pivot(index=["scenario", "region"], columns="account", values="final")
    frozen = output("H34", "results.csv", index_col="candidate")
    for code, other in [
        ("H34", ["market", "passive"]),
        ("H35", ["market", "passive", "H34"]),
    ]:
        gaps = regional[code] - regional[other].max(axis=1)
        primary = regional[code] - regional[["passive", "market"]].max(axis=1)
        passed = gaps.loc["central"].min() > 0 and gaps.loc["double"].min() > 0
        checks[code] = primary.loc["central"].min() > 0, passed
        row = frozen.loc[code]
        close(
            [gaps.loc["central"].min(), gaps.loc["double"].min()],
            [row.min_gap_central, row.min_gap_double],
            code,
            "écart minimal",
            tol=1e-6,
        )
        require(
            row.meets_economics == passed and row.behind_passive != checks[code][0],
            code,
            "conditions",
        )
    for code, refs in [
        ("H36", ["QQQ"]),
        ("H37", ["QQQ", "DIA", "half"]),
        ("H39", ["BusEq"]),
    ]:
        panel = output(code, "metrics.csv").pivot(
            index=["period", "case"], columns="rule", values="final"
        )
        ok = panel[code] > panel[refs].max(axis=1)
        whole = [("full", "base"), ("early", "base")]
        whole += (
            [("late", "base"), ("full", "stress")]
            if code == "H39"
            else [("recent", "base"), ("full", "double"), ("full", "lag")]
        )
        checks[code] = ok.loc[whole[0]], bool(ok.loc[whole].all())
    funds = output("H38", "performance.csv")
    min_gap = []
    for fee in ("central", "double"):
        regions = funds[funds.scenario.eq(fee)].pivot(
            index="region", columns="account", values="final"
        )
        min_gap.append(
            float((regions.H38 - regions.drop(columns="H38").max(axis=1)).min())
        )
    liquidated = (
        funds[funds.scenario.isin(["central", "double"])].unliquidated.eq(0).all()
    )
    checks["H38"] = min_gap[0] > 0, min(min_gap) > 0 and liquidated
    etf = output("H38", "results.csv").iloc[0]
    close(min_gap, [etf.min_gap_central, etf.min_gap_double], "H38", "écart minimal")
    require(liquidated == etf.liquidation_complete, "H38", "liquidation")
    close(
        min(1.0, REPORT["H38"]["p_brute"] * 2),
        etf.p_bonferroni_two,
        "H38",
        "Bonferroni",
    )
    members = output("H40", "metrics.csv").set_index(["period", "case", "rule"]).final
    for code in ["H40", "H41"]:

        def better(period, case, rule=code):
            target = members.loc[period, case, rule]
            return all(
                target > members.loc[period, "passive", r] for r in ("sp500", "market")
            )

        baseline = better("full", "central")
        other = all(
            better(period, case)
            for period, case in [
                ("early", "central"),
                ("late", "central"),
                ("full", "double"),
            ]
        )
        compared = (
            members.loc["full", "central", code]
            > members.loc["full", "central", "monthly"]
        )
        checks[code] = baseline, baseline and other and compared
    for code in ("H36", "H37", "H40", "H41"):
        pair = output(code, "decisions.csv", index_col="rule").loc[code]
        require(
            checks[code] == (pair.economic, pair.robust), code, "critères économiques"
        )
    for code in ("H42", "H43", "H45"):
        rows = output(code, "capital.csv")
        vote = output(code, "decision.csv").iloc[0]
        if code == "H45":
            refs = ["market", "neutral", "sp500"]
            superior = rows[code] > rows[refs].max(axis=1)
            central = superior[rows.window.eq("full") & rows.scale.eq(1)]
            require(len(central) == 1 and len(rows) == 5, code, "plages")
            checks[code] = central.iloc[0], superior.all()
        else:
            group = rows.set_index(["country", "window", "scale"])
            selected = [
                ("group", "full", 1),
                ("group", "full", 2),
                ("group", "first", 1),
                ("group", "second", 1),
            ]
            if code == "H43":
                selected += [("prior_loss", "full", 1), ("prior_cash", "full", 1)]
            comparisons = group.loc[selected]
            ok = comparisons[code] > comparisons[["market", "neutral"]].max(axis=1)
            hits = REPORT[code]["devant_les_deux"]
            require(vote.wins == hits, code, "nombre de pays")
            checks[code] = (
                ok.iloc[0],
                ok.all() and hits >= (12 if code == "H42" else 11),
            )
        require(
            checks[code] == (vote.economic, vote.robust), code, "critères économiques"
        )
    campaign = pd.read_csv(LAB / "comparaison_passive.csv", index_col="id")
    require(
        set(campaign.index) == set(sorted(FOLDER)[:6]) and len(campaign) == 6,
        "campagne",
    )
    values = np.asarray([REPORT[rule]["p_brute"] for rule in campaign.index])
    corrected = holm(values)
    close(values, campaign.p_joint, "Holm 6", "p brutes")
    close(corrected, campaign.holm6, "Holm 6", "p corrigées")
    for rule, p in zip(campaign.index, corrected, strict=True):
        row = campaign.loc[rule]
        require(
            checks[rule] == (row.economic, row.robust), rule, "critères de la campagne"
        )
        REPORT[rule]["p_du_protocole"] = float(p)
    register = pd.read_csv(LAB / "registre_hypotheses.csv", index_col="id").loc[
        sorted(FOLDER)
    ]
    for code, (central, robust) in checks.items():
        note = REPORT[code]
        if code in ("H38", "H39"):
            note["p_du_protocole"] = min(1.0, 2 * note["p_brute"])
        if code not in campaign.index and "p_du_protocole" not in note:
            note["p_du_protocole"] = note["p_corrigee"]
        observed = (
            "echec"
            if not central
            else ("reussie" if robust and note["p_du_protocole"] < 0.05 else "nulle")
        )
        require(observed == register.loc[code, "statut"], code, "statut du registre")
        if code in campaign.index:
            require(
                observed == campaign.loc[code, "status"], code, "statut de la campagne"
            )
        note.update(
            critere_central=bool(central),
            robustesse_economique=bool(robust),
            statut_retrouve=observed,
        )


def main_roles(site):
    required = {k: [EQUITY_LABEL[k]] for k in ("H32", "H33", "H44")}
    for code, label in [
        ("H34", FG_NAMES["H34"]),
        ("H35", FG_NAMES["H35"]),
        ("H38", "Trois ETF rééquilibrés"),
    ]:
        required[code] = [label + " · " + REGIONS[k] for k in ("ex_us", "us")]
    for rule, labels in [
        ("H36", INDEX_NAMES),
        ("H37", INDEX_NAMES),
        ("H39", SECTOR_NAMES),
        ("H40", MEMBER_LABELS),
        ("H41", MEMBER_LABELS),
    ]:
        required[rule] = [labels[rule]]
    required.update(
        H42=["Trois critères · 18 pays"],
        H43=["Trois critères · 16 pays"],
        H45=["Trois critères · États-Unis avant 1991"],
    )
    for code, expected in required.items():
        require(
            site.report[code]["principales"] == sorted(expected),
            code,
            "sélection des courbes principales",
        )
    for (code, name, _), row in site.pool.items():
        require(
            bool(row.test_reussi)
            == (code in ("H42", "H43") and name in required[code]),
            code,
            name,
            "rôle historique",
        )


def main():
    if len(sys.argv) != 1:
        raise SystemExit("Vérificateur d'archives uniquement. Aucun argument admis.")
    site = Site()
    main_roles(site)
    fingerprints()
    stocks(site)
    global_factors(site)
    rotation(site, "H36")
    etfs(site)
    rotation(site, "H39")
    historical_members(site)
    for code in ("H42", "H43", "H45"):
        jkp(site, code)
    site.done()
    simultaneous()
    archived_gates()
    print(
        json.dumps(
            REPORT, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False
        )
    )


if __name__ == "__main__":
    main()
