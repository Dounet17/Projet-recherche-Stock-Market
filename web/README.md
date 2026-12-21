# Interface web

Première version de l'interface : une page sans étape de compilation, qui présente les résultats déjà calculés.

```bash
venv/bin/python reports/build_web_data.py   # environ 1 minute, écrit web/site_data.js
```

Le script ne lance aucun test de stratégie et s'arrête si une courbe ne retombe pas sur le capital du journal. Rien n'y est lu après le 31/12/2024, sauf les chiffres de la validation 2025-2026 déjà publiés, recopiés à la main.

`index.html` suit le format des artefacts : il ne contient ni `<!doctype>`, ni `<html>`, ni `<body>`, ajoutés à la publication. Le choix du cadre pour le site définitif reste à faire.

Orbes de chargement : `thinking-orbs` 0.3.2 (licence MIT), moteur chargé depuis unpkg. La page reste complète si le chargement échoue.

## Comparaison au placement passif du 21 décembre 2026

Ouvrir [comparaison_passive.html](comparaison_passive.html) dans un navigateur. Les courbes, les dates de départ et les textes sont intégrés dans le fichier, utilisable hors ligne. Les groupes de 18 et 16 pays permettent d’isoler chaque pays et de changer la référence. Pour les 34 pays et le témoin américain, choisir un, cinq ou dix ans puis déplacer le curseur du mois de départ. Chaque point repart de 10 000 USD, frais compris. La perte depuis le sommet utilise les points visibles, mensuels ou annuels. Les rapports quotidiens peuvent mesurer des pertes plus profondes.

Depuis la racine, `venv/bin/python -I reports/build_passive_dashboard.py` vérifie les soldes publiés et replace les données dans la page. Aucun calcul de stratégie supplémentaire. Le gabarit et les interactions résident dans le fichier HTML. Le [rapport principal](../reports/lab_2026-11/COMPARAISON_PASSIVE.md) renvoie aux sources et aux restrictions de chaque étude.

Les comptes dérivés de [Global Factor Data de Jensen, Kelly et Pedersen](https://jkpfactors.com/data) sont destinés à la recherche non commerciale, licence [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
