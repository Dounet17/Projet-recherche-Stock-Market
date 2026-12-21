# H51 · Les cours changent-ils le classement ou les transactions ?

**Les deux archives donnent les mêmes 84 classements et les mêmes prix au centime sur les 274 lignes d’ordres.** Deux prix intermédiaires de SPY diffèrent de 7 et 14 centimes. Aucun ordre ne dépend de ces deux prix. Les soldes finaux restent inchangés.

Le [vérificateur](../../check_retail_quotes.py) rapproche l’archive d’enchères Alpaca utilisée par H51 et les historiques Yahoo Finance déjà archivés pour les [membres de l’indice](../dated_members/PROVENANCE.md) et pour [SPY](../index_rotation/sources.json). Les archives peuvent reprendre un même flux boursier en amont. L’accord montre que le résultat ne repose pas sur des cours propres à une extraction. Il ne garantit ni le prix qu’un courtier aurait obtenu ni l’absence de corrections rétrospectives dans les deux sources.

## Les sept lignes, dans l’ordre

Les 12 titres ont chacun 2 264 séances de 2016 à 2024. Pour chaque décision, le programme limite la lecture aux sept lignes publiées et à leurs 200 dernières séances. Il emploie la clôture corrigée des divisions, hors dividendes. Une division postérieure au signal multiplie ou divise toutes les clôtures de sa fenêtre par le même nombre. Le classement par rapport de deux prix et la comparaison à la moyenne restent alors identiques. La [relecture chronologique](CHRONOLOGIE.md) vérifie séparément le calcul à partir des prix bruts et des seules divisions déjà effectives.

- Les 588 filtres de tendance concordent. Les 84 listes classées, y compris les rangs après le premier, coïncident. On retrouve 77 cibles et sept décisions de rester en espèces.
- L’écart absolu maximal de progression sur 126 séances atteint **0,350 point de base**, soit 0,00350 point de pourcentage. Le plus petit écart entre les deux premiers atteint 14,68 points de base, le 1er avril 2021 entre GOOG et GOOGL. Deux classes du même émetteur ont alors occupé les deux premiers rangs.
- Les symboles FB et META désignent la même action dans les deux archives. BRK.B correspond à BRK-B. Le [contrôle des dépôts](CHRONOLOGIE.md) documente la provenance et les limites de ces rapprochements.

## L’identité des enchères avant comparaison aux barres

La base partagée avec les études de nuit rapproche parfois les symboles en utilisant le cours de clôture de la séance. Pour contrôler le risque d’un mauvais rapprochement, le vérificateur retourne aux fichiers d’enchères antérieurs à cette étape. Il joint chaque date au symbole de l’époque directement, sans comparaison de prix. Pour Meta il retient FB jusqu’au 8 juin 2022 et META à partir du lendemain.

Les **29 432 couples titre-séance**, SPY compris, ont le même prix de clôture, le même volume d’enchère, le même horodatage et la même place de cotation dans les deux tables, absences comprises. Aucune séance ne propose deux correspondances. Quatre échouent au seuil de proximité avec la barre quotidienne. H51 conserve ces quatre enchères, comme prévu au protocole. Ce rapprochement ne remonte pas aux transactions unitaires à l’intérieur de chaque enchère.

## Les ordres et les positions

Pour comparer les prix en dollars de l’époque, le programme rétablit l’unité nominale à l’aide des huit divisions documentées. Cette opération sert uniquement au contrôle des prix déjà enregistrés. Pour les 272 ordres d’actions et les deux ordres sur SPY, la dernière clôture de préparation et le cours de transaction coïncident au centime. L’écart absolu maximal non arrondi est inférieur à **0,00015 USD**. Ces 274 lignes partagent 126 couples date-titre distincts. Le compte hors distributions réutilise les ordres du compte central.

Les [journaux quotidiens](results/daily.csv.gz) contiennent 10 971 lignes où une position est détenue, soit 3 699 couples date-titre. Les enchères peuvent porter sur des fractions de centime. Hors SPY, l’écart maximal de valorisation est de 0,005018 USD par action. Les deux seules différences supérieures à 0,0051 USD concernent les 35 parts du témoin.

| Date | Cours de valorisation H51 | Clôture Yahoo | Écart du compte ce jour-là | Explication |
|---|---:|---:|---:|---|
| 16 juillet 2019 | 299,71 | 299,78 | −2,45 USD | L’enchère de 16 h à New York donne 299,71, la barre de séance donne 299,78. |
| 12 août 2019 | 287,93 | 288,07 | −4,90 USD | L’enchère à 288,07 est horodatée à 20 h 08 à New York. Le protocole retient la barre de séance pour la valorisation. |

Dans les deux cas, le nombre de parts reste le même et le prix de fin de mois est commun. La différence ne se cumule pas.

## Reproduire le rapprochement

Depuis la racine, avec les archives locales dont les empreintes sont vérifiées par le programme, exécuter `venv/bin/python -IB reports/check_retail_quotes.py`. Le script n’importe pas le moteur de H51. Il ne télécharge rien et ne modifie aucun compte. Voir aussi la [comptabilité complète des sept comptes](RELECTURE.md) et [l’explication de l’écart entre les deux calendriers d’exécution](DECALAGE.md).
