# Une sélection de vingt actions a battu l’indice sur 1972–1996

**H53 transforme 10 000 $ en 589 081 $ sur 25 ans, contre 189 257 $ pour le S&P 500 dividendes compris.** Elle passe les critères fixés avant ce test, y compris les deux sous-périodes, le doublement des frais et la comparaison avec l’ensemble de ses titres admissibles. Le résultat est historique. La durée des blocs statistiques, les autres stratégies examinées, les sorties de sociétés et les résultats plus récents limitent la conclusion.

[Courbes sur ces 25 années](../../../web/toutes_hypotheses.html?vue=public&debut=1972&fin=1996) · [Protocole](PROTOCOLE.md) · [Relecture avant lancement](AUDIT.md) · [Décisions](results/decisions.csv.gz) · [Comptes](results/accounts.csv)

## Comment les noms sont-ils choisis ?

H53 emploie les sociétés qui faisaient partie du S&P 500 **à la date du choix**. Le 3 janvier 1972, 444 lignes ont les observations requises. Vingt sont retenues pour la clôture du 4 janvier. Une entreprise éliminée en 1975 ou rachetée plus tard peut figurer au portefeuille. Les codes de l’archive ont parfois reçu plus tard un suffixe de radiation. Ces identifiants servent à relier les cours, sans entrer dans le calcul ni dans le départage.

Au début de chaque trimestre, la règle suit quatre étapes.

1. Exiger 505 clôtures consécutives dans l’indice, avec les contrôles de discontinuité de [H50](../rotation_publique/PROTOCOLE.md). Estimer sur les 252 premières variations quotidiennes la sensibilité de chaque action aux mouvements du marché, appelée bêta.
2. Sur les 231 variations suivantes, soustraire la variation de l’indice multipliée par ce bêta. Une action en hausse de 1,5 % quand le marché monte de 1 %, avec un bêta de 1,2, conserve environ 0,3 point de progression propre. Le calcul exact emploie les logarithmes. Les 21 dernières séances servent uniquement à vérifier l’admissibilité.
3. Diviser la moyenne des variations restantes par leur écart type. Cela favorise les progressions régulières. Conserver les titres déjà choisis encore dans les 40 premiers, compléter avec les mieux classés pour arriver à 20, puis viser 5 % par titre.
4. Négocier à la clôture suivante. Le compte supporte le mouvement de son ancien portefeuille jusqu’à cette exécution. Une société qui sort de l’indice est vendue. L’argent libéré reste en caisse jusqu’à la prochaine décision.

L’idée de [momentum résiduel](https://pure.eur.nl/ws/files/46882404/ResidualMomentum-2011.pdf) est adaptée ici à un seul indice et à des observations quotidiennes. L’[indice de prix S&P 500](../dated_caps/INDICE.md) sert au classement. Pour juger la performance, les deux références incluent les dividendes, le [S&P 500 annuel de Damodaran](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html) et le [marché de French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). H50 utilise un indice dividendes réinvestis pour le classement. Cette différence rend leur comparaison indirecte.

## Résultats avant 1997

Chaque colonne repart de 10 000 USD. Les coûts sont de 0,50 % dans chaque sens, liquidation finale comprise. Les comptes ont des fractions de titres, réinvestissent immédiatement les dividendes et peuvent utiliser les ventes à la même clôture. Les liquidités ne sont pas rémunérées. Fiscalité et change exclus.

| Compte | 1972–1983 | 1984–1996 | 1972–1996 | Par an sur 25 ans | Pire chute du compte |
|---|---:|---:|---:|---:|---:|
| S&P 500 avec dividendes | 27 784 $ | 68 116 $ | 189 257 $ | 12,48 % | Série annuelle |
| Marché américain de French | 29 572 $ | 62 203 $ | 183 945 $ | 12,35 % | — |
| H52 · Une des sept grandes capitalisations | 8 406 $ | 25 276 $ | 21 318 $ | 3,07 % | −57,11 % |
| **H53 · Vingt actions sur tendance propre** | **65 716 $** | **89 645 $** | **589 081 $** | **17,71 %** | **−48,97 %** |
| H54 · Moitié H52, moitié H53 au départ | 37 061 $ | 57 461 $ | 305 199 $ | 14,65 % | −39,70 % |

H52 transpose H47 aux sept plus grandes lignes de l’époque, d’après les [prix et quantités d’actions vieux d’au moins six mois](../dated_caps/PROVENANCE.md). Leur date de diffusion exacte manque. H52 perd face à l’indice même sans frais, avec 78 223 $. H54 place 5 000 $ dans chaque règle au départ sans rééquilibrer entre les deux. Son poids H52 finit à seulement 3,49 %. Le portefeuille mixte bat l’indice sur l’ensemble grâce à H53 et perd sur la seconde moitié.

### Les années difficiles et les coûts

H53 dépasse l’indice sur **17 des 25 années civiles** et quatre des cinq tranches non superposées. Elle perd 48,97 % de son sommet du 3 janvier 1974 au 3 octobre 1974. Chaque ligne du tableau suivant démarre sans positions, ce qui diffère d’un simple découpage du compte continu.

| Cinq ans | H53 | S&P 500 TR |
|---|---:|---:|
| 1972–1976 | 16 953 $ | 12 793 $ |
| 1977–1981 | 23 278 $ | 14 742 $ |
| 1982–1986 | 32 425 $ | 24 318 $ |
| 1987–1991 | 19 224 $ | 20 468 $ |
| 1992–1996 | 23 450 $ | 20 161 $ |

En achetant une seule fois les vingt premiers titres et en conservant les positions jusqu’à leurs sorties, le compte termine à 125 221 $. Le rééquilibrage trimestriel de toutes les actions admissibles à parts égales atteint 253 151 $. Ce deuxième témoin est lui-même exigeant. Négocier des centaines d’actions avec 10 000 $ dans les années 1970 n’était pas nécessairement accessible.

| Sensibilité de H53 sur 25 ans | Capital final |
|---|---:|
| Frais de 0,50 % par côté | 589 081 $ |
| Frais de 1 % par côté | 374 146 $ |
| Sans frais | 926 819 $ |
| Premier ordre décalé d’une séance | 579 940 $ |
| Ventes puis achats à deux clôtures successives | 577 284 $ |
| Marché de French pour le signal | 869 600 $ |
| Sorties sans cours au dernier prix disponible | 664 511 $ |
| Sorties sans cours considérées comme pertes intégrales | 190 414 $ |

La simulation centrale compte 2 878 mouvements, 62 799 $ de frais cumulés sur le capital en croissance, quatre opérations impossibles et 32 sorties. **Vingt-quatre sorties sans cours** reçoivent une décote forfaitaire de 10 %. Si chacune valait zéro, le solde dépasserait le S&P 500 de seulement 1 157 $. Le niveau exact du gain dépend donc du traitement des disparitions. La fréquence des transactions, les fractions, les délais de règlement et les commissions historiques limitent la portée pratique du résultat.

## Que vaut la réussite statistique ?

Le [test préenregistré](results/inference.csv) rééchantillonne les 25 écarts logarithmiques annuels en blocs de trois ans, 49 999 fois. L’avance estimée de H53 sur le S&P 500 est de 4,54 points logarithmiques par an. L’intervalle à 95 % va de +1,27 à +7,87 points. Il s’agit d’un autre calcul que la soustraction des deux taux composés.

| Règle | p face au S&P 500 | p face au marché de French | p corrigée sur les trois règles | Verdict historique |
|---|---:|---:|---:|---|
| H52 | 0,99874 | 0,99726 | 0,99874 | Échec |
| H53 | 0,00406 | 0,00698 | 0,02094 | Réussite historique |
| H54 | 0,09650 | 0,10958 | 0,21916 | Non concluant |

Pour chaque règle le test retient la plus grande des deux valeurs p, puis applique la correction de Holm aux trois règles. Pour H53, avec des blocs d’un an la valeur corrigée passe à 0,05778 et avec cinq ans à 0,00054. Une correction indicative de Bonferroni sur les 52 inscriptions du registre au moment du test donnerait 0,36296. Le résultat franchit le seuil de 5 % dans le protocole principal. L’incertitude est plus importante si l’on considère toute l’exploration. Les années anciennes ont en outre servi à H40 et H41.

## La fusion tient-elle sur les années récentes ?

La combinaison **H54** alloue initialement deux fois 5 000 $ aux comptes déjà observés H47 et H50, sans transfert ultérieur. Depuis 1997, la liste est celle des états publiés de SPY et le signal de marché de la sélection trimestrielle inclut les dividendes. Les frais suivent le [barème des deux composantes](../rotation_publique/PROTOCOLE.md). On sépare les fenêtres pour ne pas présenter une série artificiellement raccordée comme l’historique d’une règle inchangée.

| Période | H54 | S&P 500 TR | Pire chute H54 |
|---|---:|---:|---:|
| 1997–2006 | 27 151 $ | 22 447 $ | −57,60 % |
| 2007–2017 | 23 356 $ | 23 845 $ | −49,89 % |
| 1997–2017 | 57 269 $ | 53 525 $ | −59,34 % |
| 2018–2024 | 42 397 $ | 24 770 $ | −32,99 % |
| 1997–2024 | 200 237 $ | 132 578 $ | −59,34 % |

La fusion bat l’indice sur les trois grands intervalles 1972–1996, 1997–2017 et 2018–2024. Elle perd sur 1984–1996 et 2007–2017. Aux frais doubles elle échoue aussi en 1997–2017 à 50 428 $. En 2018–2024 la concentration de H47 compense le retard de H50, qui finit seule à 21 626 $. Le choix de les combiner tient aux performances déjà vues. Il ne valide donc pas la fusion sur ces périodes.

[Répartition après 1996](results/post_accounts.csv) · [Courbes mensuelles après 1996](results/post_monthly.csv.gz) · [Courbes quotidiennes centrales](results/post_daily.csv.gz)

## Réplication et portée

Les trois hypothèses ont été déclarées dans la révision locale `0843ece`, le calcul figé dans `0211249`. L’[archive historique des membres](https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12) est une reconstitution de plusieurs fournisseurs. Les erreurs d’identité, les ajustements et les prix manquants peuvent influer sur les résultats. Le classement chronologique et le maintien des entreprises disparues réduisent les risques de regarder l’avenir. La validation sur une période prospective reste ouverte.

La [vérification indépendante des choix](CHOIX.md) retrouve les 1 600 décisions et les 8 000 scores publiés sur les deux scénarios de données de H53. Parmi les 459 titres ciblés sur 25 ans, **172 ne sont plus membres fin 1996**. L’univers inclut bien des titres disparus de l’indice. Un volume n’est pas observé pour 2 708 des 2 846 opérations ordinaires. L’exécution exacte au prix simulé ne peut donc pas être établie. Le [second calcul des soldes](RELECTURE.md) retrouve les 51 comptes avant 1997 et les 33 combinaisons ultérieures. Les 24 retraits sans cours de sortie restent des approximations.

[Empreintes](results/manifest.json) · [Ordres des deux composantes](results/trades.csv.gz) · [Comptes quotidiens](results/daily.csv.gz) · [Soldes mensuels](results/monthly.csv.gz) · [Soldes annuels](results/annual.csv) · [Verdicts](results/verdicts.csv)

```bash
venv/bin/python -I reports/run_early_rotation.py --verify
venv/bin/python -I reports/verify_early_picks.py
venv/bin/python -I reports/reconcile_early.py
venv/bin/python -I -m unittest discover -s tests -p 'test_early*.py'
```
