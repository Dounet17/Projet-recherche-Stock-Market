# H51 · Dividendes et divisions d’actions de 2018 à 2024

Contrôle indépendant avant simulation, le 21 décembre 2026. Le [script](../../verify_retail_actions.py) lit les opérations sur titres, les dates de dépôt et les rangs de SPY. Dans le fichier de Yahoo, il lit exclusivement la colonne `Dividends` et son index. Il n’utilise aucun cours ni résultat de compte.

## Les 28 distributions de SPY

Le [CSV archivé](spy_distributions.csv) reprend les 28 lignes du [classeur historique de State Street](https://www.ssga.com/library-content/products/fund-data/etfs/us/spdr-etf-historical-distributions.xlsx), accessible depuis la [page des distributions aux États-Unis](https://www.ssga.com/us/en/individual/resources/documents/etf-dividend-distributions). Il retient le symbole SPY, le CUSIP 78462F103 et les détachements du 1er janvier 2018 au 31 décembre 2024 inclus. Le montant `rate` est en USD par part, à six décimales. Dans le classeur, les colonnes de plus-values sont vides ou nulles. Les numéros de ligne 9223 à 9250 de la feuille `dividend` se rapportent à l’édition consultée. Ils peuvent changer lors des mises à jour.

| Année du détachement | Nombre | Total nominal en USD par part |
|---|---:|---:|
| 2018 | 4 | 5,100383 |
| 2019 | 4 | 5,618370 |
| 2020 | 4 | 5,691025 |
| 2021 | 4 | 5,718211 |
| 2022 | 4 | 6,320678 |
| 2023 | 4 | 6,633813 |
| 2024 | 4 | 7,065040 |
| **Ensemble** | **28** | **42,147520** |

Les montants ci-dessus servent de sommes de contrôle. Ils ne tiennent compte ni de la durée de détention ni d’un réinvestissement. Le fichier rétrospectif de l’émetteur ne permet pas de vérifier la première heure de publication des chiffres.

- Le cache Alpaca donne **26 détachements** aux mêmes dates et les mêmes montants au millionième. Le 19 juin 2020, il contient 1,3662419, arrondi à 1,366242 dans le classeur. Les 19 couples de dates d’inscription et de paiement renseignés concordent. Les sept autres sont absents du cache.
- Les deux détachements absents d’Alpaca sont ceux du **15 juin 2018**, à 1,245568 USD payable le 31 juillet 2018, et du **20 décembre 2024**, à 1,965548 USD payable le 31 janvier 2025. Le second constitue une créance en fin de période pour un porteur ayant droit à la distribution. Sa date de paiement figure dans la ligne de décembre 2024.
- Les **28 dates** de Yahoo coïncident et **27 montants** correspondent à l’arrondi au millième. Le 17 décembre 2021, Yahoo donne 1,633 USD contre 1,636431 USD chez State Street et Alpaca. L’écart de 0,003431 USD par part dépasse l’effet de l’arrondi.

## Périmètre des actions

Les sept premiers rangs de chacun des [15 états de SPY](../dated_spy/holdings.csv) déposés entre le 29 novembre 2017 et le 27 novembre 2024 représentent 105 observations et 12 lignes distinctes. Les classes A et C d’Alphabet conservent leurs identités propres. Le changement de symbole [FB vers META le 9 juin 2022](https://investor.atmeta.com/investor-news/press-release-details/2022/Meta-Platforms-Inc.-to-Change-Ticker-Symbol-to-META-on-June-9/default.aspx) conserve le CUSIP 30303M102. La ligne META vers METV du 31 janvier 2022 concerne le CUSIP 53656F417, un autre titre.

Le cache `data/universe/corporate_actions_dev.parquet` retrouve les huit divisions suivantes. La date d’effet est la première séance dans les unités nouvelles. Les sept acquisitions repérées à côté des divisions concernent des titres de la liste en qualité d’acquéreurs. Elles ne convertissent pas les actions de ces acquéreurs en un autre titre.

| Date d’effet | Symbole | Nouvelles actions pour une ancienne | Justificatif |
|---|---|---:|---|
| 31 août 2020 | AAPL | 4 | [Historique Apple](https://investor.apple.com/dividend-history/) |
| 31 août 2020 | TSLA | 5 | [Annonce Tesla de 2020](https://ir.tesla.com/press-release/tesla-announces-five-one-stock-split) |
| 20 juillet 2021 | NVDA | 4 | [Annonce NVIDIA de 2021](https://nvidianews.nvidia.com/news/nvidia-announces-four-for-one-stock-split-pending-stockholder-approval-at-annual-meeting-set-for-june-3) |
| 6 juin 2022 | AMZN | 20 | [Note OCC 50496](https://infomemo.theocc.com/infomemos?number=50496#page=1) |
| 18 juillet 2022 | GOOG | 20 | [Note OCC 50543 pour la classe C](https://infomemo.theocc.com/infomemos?number=50543#page=1) |
| 18 juillet 2022 | GOOGL | 20 | [Formulaire 8-K d’Alphabet, trois classes](https://www.sec.gov/Archives/edgar/data/1652044/000119312522167375/d294315d8k.htm) |
| 25 août 2022 | TSLA | 3 | [Annonce Tesla de 2022](https://ir.tesla.com/press-release/tesla-announces-three-one-stock-split) |
| 10 juin 2024 | NVDA | 10 | [Annonce NVIDIA de mai 2024](https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-first-quarter-fiscal-2025) |

Pour cette dernière division, NVIDIA mentionne l’inscription le 6 juin puis la distribution après la clôture du 7. Les champs `record_date` et `payable_date` d’Alpaca indiquent les 7 et 10 juin. L’annonce et le champ `ex_date` concordent sur le premier jour de négociation après division, le **10 juin**. Le dividende détaché le lendemain s’exprime donc déjà en actions nouvelles.

## Les dividendes en espèces des actions

Le cache `data/universe/cash_dividends_dev.parquet` contient **178 détachements** sans doublon par titre et par jour. AAPL, JNJ, JPM, MSFT, NVDA et XOM en ont chacun 28, à raison d’un par trimestre. META en a quatre et les deux classes d’Alphabet en ont trois chacune. Aucun détachement n’apparaît pour AMZN, BRK.B ou TSLA. Sur les 178 lignes, 52 antérieures à mai 2020 n’ont ni date d’inscription ni date de paiement. Les 126 autres indiquent un paiement au plus tard le 31 décembre 2024.

Quatorze lignes ont été confrontées aux publications des émetteurs sur le **montant brut**, la date d’inscription et la date de paiement. Les annonces ne donnent pas systématiquement le jour du détachement, qui reste celui du cache dans le tableau. La vérification de ces exemples ne garantit pas l’exhaustivité des distributions du fournisseur.

| Titre et publication | Détachement | Inscription | Paiement | USD par action de l’époque |
|---|---|---|---|---:|
| [AAPL](https://investor.apple.com/dividend-history/) | 07/08/2020 | 10/08/2020 | 13/08/2020 | 0,82 |
| [AAPL](https://investor.apple.com/dividend-history/) | 06/11/2020 | 09/11/2020 | 12/11/2020 | 0,205 |
| [NVDA](https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-first-quarter-fiscal-2022) | 09/06/2021 | 10/06/2021 | 01/07/2021 | 0,16 |
| [NVDA](https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-second-quarter-fiscal-2022) | 31/08/2021 | 01/09/2021 | 23/09/2021 | 0,04 |
| [NVDA](https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-first-quarter-fiscal-2025) | 11/06/2024 | 11/06/2024 | 28/06/2024 | 0,01 |
| [JPM](https://www.jpmorganchase.com/ir/news/2024/jpmc-declares-increased-common-stock-dividend-9-17) | 04/10/2024 | 04/10/2024 | 31/10/2024 | 1,25 |
| [AAPL](https://investor.apple.com/dividend-history/) | 08/11/2024 | 11/11/2024 | 14/11/2024 | 0,25 |
| [XOM](https://investor.exxonmobil.com/company-information/press-releases/detail/1174/exxonmobil-announces-third-quarter-2024-results) | 14/11/2024 | 14/11/2024 | 10/12/2024 | 0,99 |
| [MSFT](https://news.microsoft.com/source/2024/09/16/microsoft-announces-quarterly-dividend-increase-and-new-share-repurchase-program-3/) | 21/11/2024 | 21/11/2024 | 12/12/2024 | 0,83 |
| [JNJ](https://www.investor.jnj.com/investor-news/news-details/2024/Johnson--Johnson-Announces-Quarterly-Dividend-for-Fourth-Quarter-2024/default.aspx) | 26/11/2024 | 26/11/2024 | 10/12/2024 | 1,24 |
| [NVDA](https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2025/) | 05/12/2024 | 05/12/2024 | 27/12/2024 | 0,01 |
| [GOOG et GOOGL](https://abc.xyz/assets/a6/ed/2d93c69c502e17b1013cc22cc1cf/ec65d2ea589de70917d996e705227773.pdf#page=2) | 09/12/2024 | 09/12/2024 | 16/12/2024 | 0,20 chacune |
| [META](https://investor.atmeta.com/investor-news/press-release-details/2024/Meta-Announces-Quarterly-Cash-Dividend-93a5005a4/default.aspx) | 16/12/2024 | 16/12/2024 | 27/12/2024 | 0,50 |

## Reproduction du contrôle

La première commande travaille hors ligne. La seconde relit également le classeur public en mémoire et compare les quatre champs financiers et calendaires de chaque ligne SPY. Une édition mise à jour peut avoir une autre empreinte tout en donnant le même extrait.

```bash
venv/bin/python -IB reports/verify_retail_actions.py
venv/bin/python -IB reports/verify_retail_actions.py --source
```

| Pièce | Empreinte SHA-256 |
|---|---|
| Classeur consulté | `fab30dfad122e3a2fc5b1e119d28cbe3e78b1368bd280b0ca8a03e0e4fc3cb96` |
| Extrait archivé | `f0a376e35b7bafa76949a6055751a098aedc430b03877e85e7801e3c69ab0c15` |
