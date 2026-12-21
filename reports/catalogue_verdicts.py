"""Études dont le critère annoncé a été rempli, compte et période exacts.

Une conclusion est attachée explicitement au test documenté. Le capital final
ou la mention de réussite au registre ne prouvent aucune indépendance.
"""

SUCCESSES = {
    # Portefeuilles internationaux face à leurs témoins locaux.
    "H42": ("historique", "international", "1991-01", "2024-12"),
    "H43": ("historique", "international-16", "2005-01", "2024-12"),
    # H53 face aux deux indices de marché retenus pour 1972 à 1996.
    "H53": ("historique", "h53-early-base", "1972-01", "1996-12"),
}


def check_verdicts(registry, series):
    approved = {r["id"] for r in registry if r["status"] == "reussie"}
    if approved != set(SUCCESSES):
        raise ValueError("Ensemble des réussites divergent du registre documenté")
    for item in registry:
        h = item["id"]
        if h not in approved:
            if "testedKey" in item or item["verdict"] != item["status"]:
                raise ValueError(f"Verdict divergent {h}")
            continue
        level, key, start, end = SUCCESSES[h]
        if level not in ("historique", "confirmee") or (
            item["verdict"],
            item.get("testedKey"),
        ) != (level, key):
            raise ValueError(f"Portée de validation divergente {h}")
        targets = [s for s in series if s["key"] == key]
        if len(targets) != 1:
            raise ValueError(f"Compte du test introuvable ou répété {h}")
        target = targets[0]
        if target.get("extra") or (target["id"], target["start"], target["end"]) != (
            h,
            start,
            end,
        ):
            raise ValueError(f"Compte ou période du test divergent {h}")
