PRAGMA foreign_keys=ON;
PRAGMA user_version=1;

CREATE TABLE hypothese(
  id TEXT PRIMARY KEY, inscrite_le TEXT NOT NULL, titre TEXT NOT NULL, famille TEXT NOT NULL,
  hypothese TEXT NOT NULL, source TEXT NOT NULL, inspiree_de_resultats_vus TEXT NOT NULL,
  donnees TEXT NOT NULL, conception TEXT NOT NULL, validation TEXT NOT NULL, variantes_max INTEGER NOT NULL,
  statut TEXT NOT NULL, protocole TEXT NOT NULL, resultat TEXT NOT NULL, rapport TEXT NOT NULL,
  liee_a TEXT NOT NULL, verdict TEXT NOT NULL, type_resultat TEXT NOT NULL,
  note TEXT NOT NULL, cle_testee TEXT
);
CREATE TABLE lien(
  hypothese_id TEXT REFERENCES hypothese(id), precedente TEXT REFERENCES hypothese(id),
  PRIMARY KEY(hypothese_id,precedente)
) WITHOUT ROWID;
CREATE TABLE serie(
  cle TEXT PRIMARY KEY, hypothese_id TEXT NOT NULL REFERENCES hypothese(id),
  nom TEXT NOT NULL, principal INTEGER NOT NULL CHECK(principal IN (0,1)),
  test_reussi INTEGER NOT NULL CHECK(test_reussi IN (0,1)),
  debut TEXT NOT NULL, fin TEXT NOT NULL, CHECK(debut<=fin), UNIQUE(hypothese_id,nom)
);
CREATE TABLE compte(
  id INTEGER PRIMARY KEY, serie TEXT NOT NULL REFERENCES serie(cle),
  debut TEXT NOT NULL, fin TEXT NOT NULL, type TEXT NOT NULL CHECK(type IN ('courbe','solde')),
  initial REAL NOT NULL CHECK(initial>0), final REAL NOT NULL CHECK(final>=0),
  indice TEXT NOT NULL, sp500 REAL NOT NULL CHECK(sp500>0),
  reference_etude REAL, frais REAL, dividendes REAL, ordres INTEGER, baisse_max_pct REAL,
  note TEXT NOT NULL, source TEXT NOT NULL, UNIQUE(serie,debut,fin), CHECK(debut<=fin)
);
CREATE TABLE solde(
  compte_id INTEGER NOT NULL REFERENCES compte(id), mois TEXT NOT NULL, capital REAL NOT NULL CHECK(capital>=0),
  PRIMARY KEY(compte_id,mois)
) WITHOUT ROWID;
CREATE TABLE annee(
  compte_id INTEGER NOT NULL REFERENCES compte(id), an INTEGER NOT NULL,
  debut TEXT NOT NULL, fin TEXT NOT NULL, capital_debut REAL NOT NULL, capital_fin REAL NOT NULL,
  rendement_pct REAL NOT NULL, sp500_pct REAL,
  complete INTEGER NOT NULL CHECK(complete IN (0,1)), PRIMARY KEY(compte_id,an)
) WITHOUT ROWID;
CREATE TABLE mesure(
  hypothese_id TEXT NOT NULL REFERENCES hypothese(id), rang INTEGER NOT NULL,
  periode TEXT NOT NULL, indicateur TEXT NOT NULL, valeur REAL NOT NULL, unite TEXT NOT NULL,
  decimales INTEGER NOT NULL, source TEXT NOT NULL, PRIMARY KEY(hypothese_id,rang)
) WITHOUT ROWID;
CREATE TABLE indice(
  nom TEXT NOT NULL, mois TEXT NOT NULL, niveau REAL NOT NULL CHECK(niveau>0),
  PRIMARY KEY(nom,mois)
) WITHOUT ROWID;
CREATE VIEW comparaison AS
SELECT c.id AS compte_id, s.hypothese_id, c.serie, s.nom, s.principal, s.test_reussi AS regle_reussie,
       (s.test_reussi AND c.debut=s.debut AND c.fin=s.fin) AS test_reussi, c.type,
       c.debut, c.fin, c.initial, c.final, c.indice, c.sp500,
       c.final-c.initial AS benefice, c.final-c.sp500 AS avance, 100*(c.final/c.sp500-1) AS ecart_pct, c.reference_etude, c.frais, c.dividendes, c.ordres, c.baisse_max_pct,
       c.note, c.source
FROM compte c JOIN serie s ON c.serie=s.cle;

-- Les trois reconstitutions mensuelles conservent les preuves du choix initial.
CREATE TABLE depot(
  accession TEXT PRIMARY KEY, composition TEXT NOT NULL, publication TEXT NOT NULL,
  url TEXT NOT NULL CHECK(url LIKE 'https://www.sec.gov/Archives/%'),
  CHECK(composition<publication)
) WITHOUT ROWID;
CREATE TABLE decision(
  hypothese_id TEXT NOT NULL REFERENCES hypothese(id), signal TEXT NOT NULL,
  prochaine_cloture TEXT NOT NULL, accession TEXT NOT NULL REFERENCES depot(accession),
  PRIMARY KEY(hypothese_id, signal), CHECK(signal<prochaine_cloture)
) WITHOUT ROWID;
CREATE TABLE candidat(
  hypothese_id TEXT NOT NULL, signal TEXT NOT NULL, symbole TEXT NOT NULL,
  rang_publie INTEGER NOT NULL CHECK(rang_publie>0),
  classement INTEGER NOT NULL CHECK(classement>0), variation_126 REAL NOT NULL,
  au_dessus_moyenne INTEGER NOT NULL CHECK(au_dessus_moyenne IN (0,1)),
  retenu INTEGER NOT NULL CHECK(retenu IN (0,1)),
  PRIMARY KEY(hypothese_id, signal, classement),
  FOREIGN KEY(hypothese_id,signal) REFERENCES decision(hypothese_id,signal),
  UNIQUE(hypothese_id,signal,symbole), UNIQUE(hypothese_id,signal,rang_publie)
) WITHOUT ROWID;
CREATE TABLE ordre(
  id INTEGER PRIMARY KEY, hypothese_id TEXT NOT NULL REFERENCES hypothese(id),
  serie TEXT NOT NULL REFERENCES serie(cle),
  signal TEXT, preparation TEXT NOT NULL, execution TEXT NOT NULL,
  sens TEXT NOT NULL CHECK(sens IN ('achat','vente')), symbole TEXT NOT NULL,
  quantite INTEGER NOT NULL CHECK(quantite>0), dernier_cours REAL NOT NULL, limite REAL,
  prix REAL NOT NULL, frais REAL NOT NULL, avant REAL NOT NULL, apres REAL NOT NULL, statut TEXT NOT NULL,
  CHECK((signal IS NULL OR signal<=preparation) AND preparation<execution),
  FOREIGN KEY(hypothese_id,signal) REFERENCES decision(hypothese_id,signal)
);
CREATE VIEW journal AS
SELECT d.hypothese_id, d.signal, d.prochaine_cloture, f.composition, f.publication,
       f.url, a.symbole, a.rang_publie, a.classement, 100*a.variation_126 AS progression_pct,
       a.au_dessus_moyenne, a.retenu
FROM decision d JOIN candidat a USING(hypothese_id,signal) JOIN depot f USING(accession);

-- État connu à la clôture du signal, sans champ lié à l'exécution future.
CREATE TABLE situation_choix(
  hypothese_id TEXT NOT NULL, serie TEXT NOT NULL REFERENCES serie(cle),
  signal TEXT NOT NULL, symbole TEXT, quantite INTEGER NOT NULL,
  cours_usd REAL NOT NULL, especes_centimes INTEGER NOT NULL,
  droits_centimes INTEGER NOT NULL, frais_centimes INTEGER NOT NULL, net_centimes INTEGER NOT NULL,
  CHECK((symbole IS NULL AND quantite=0 AND cours_usd=0)
     OR (symbole IS NOT NULL AND quantite>0 AND cours_usd>0)),
  CHECK(min(especes_centimes,droits_centimes,frais_centimes,net_centimes)>=0),
  PRIMARY KEY(serie,signal),
  FOREIGN KEY(hypothese_id,signal) REFERENCES decision(hypothese_id,signal)
) WITHOUT ROWID;

-- Les rapprochements ne changent ni le verdict du registre, ni les conditions de réussite.
CREATE TABLE verification(
  hypothese_id TEXT PRIMARY KEY REFERENCES hypothese(id), date_revue TEXT NOT NULL,
  niveau TEXT NOT NULL CHECK(niveau IN ('journal','serie','synthese','document','ecart')),
  controle TEXT NOT NULL, limite TEXT NOT NULL, source TEXT NOT NULL, rapport TEXT NOT NULL
) WITHOUT ROWID;
CREATE TABLE diagnostic(
  compte_id INTEGER NOT NULL REFERENCES compte(id),
  reference TEXT NOT NULL CHECK(reference IN ('sp500','base')),
  bloc_mois INTEGER NOT NULL CHECK(bloc_mois IN (3,6,12)),
  moyenne_log_annuelle_pct REAL NOT NULL, borne_basse_pct REAL NOT NULL, borne_haute_pct REAL NOT NULL,
  erreur_type_pct REAL NOT NULL CHECK(erreur_type_pct>0), score REAL NOT NULL,
  p_seule REAL NOT NULL CHECK(p_seule BETWEEN 0 AND 1),
  p_maximum REAL CHECK(p_maximum BETWEEN p_seule AND 1),
  CHECK(borne_basse_pct<=borne_haute_pct),
  CHECK((reference='base')=(p_maximum IS NULL)),
  PRIMARY KEY(compte_id,reference,bloc_mois)
) WITHOUT ROWID;
CREATE TABLE probabilite(
  compte_id INTEGER NOT NULL REFERENCES compte(id),
  reference TEXT NOT NULL CHECK(reference IN ('sp500','base','french')),
  unite TEXT NOT NULL CHECK(unite IN ('mois','ans')),
  bloc INTEGER NOT NULL CHECK(bloc>0), p_49999 REAL NOT NULL CHECK(p_49999 BETWEEN 0 AND 1),
  p_min REAL NOT NULL CHECK(p_min BETWEEN 0 AND 1), p_max REAL NOT NULL CHECK(p_max BETWEEN p_min AND 1),
  holm3_min REAL CHECK(holm3_min BETWEEN 0 AND 1), holm3_max REAL CHECK(holm3_max BETWEEN holm3_min AND 1),
  CHECK((holm3_min IS NULL)=(holm3_max IS NULL)),
  PRIMARY KEY(compte_id,reference,unite,bloc)
) WITHOUT ROWID;
CREATE TABLE attribution(
  compte_id INTEGER NOT NULL REFERENCES compte(id), poste TEXT NOT NULL,
  intervalles INTEGER CHECK(intervalles>0), contribution_usd REAL NOT NULL,
  PRIMARY KEY(compte_id,poste)
) WITHOUT ROWID;
CREATE TABLE contribution_annuelle(
  compte_id INTEGER NOT NULL, an INTEGER NOT NULL, contribution_usd REAL NOT NULL,
  PRIMARY KEY(compte_id,an), FOREIGN KEY(compte_id,an) REFERENCES annee(compte_id,an)
) WITHOUT ROWID;

-- Antériorité vérifiable dans l’historique local, sans garantie d’horodatage externe.
CREATE TABLE chronologie(
  hypothese_id TEXT PRIMARY KEY REFERENCES verification(hypothese_id),
  antecedence TEXT NOT NULL CHECK(antecedence IN ('meme_revision','protocole_seul','registre_et_protocole')),
  inscription TEXT NOT NULL, premier_protocole TEXT NOT NULL, gel_registre TEXT, protocole_avant TEXT,
  premier_resultat TEXT NOT NULL, premiere_archive TEXT NOT NULL,
  version_au_resultat TEXT NOT NULL, document_modifie_ensuite INTEGER NOT NULL CHECK(document_modifie_ensuite IN (0,1)),
  inspiration_declaree INTEGER NOT NULL CHECK(inspiration_declaree IN (0,1)),
  CHECK((antecedence='registre_et_protocole')=(gel_registre IS NOT NULL)),
  CHECK((antecedence='meme_revision')=(protocole_avant IS NULL))
) WITHOUT ROWID;
CREATE TABLE reglement(
  ordre_id INTEGER PRIMARY KEY REFERENCES ordre(id), reglement_estime TEXT,
  vente_reglee_depuis TEXT, horodatage_ny TEXT NOT NULL, place TEXT NOT NULL,
  volume INTEGER NOT NULL CHECK(volume>0), part_pct REAL NOT NULL CHECK(part_pct>0 AND part_pct<=100),
  marge_limite_centimes INTEGER CHECK(marge_limite_centimes>=0), ecart_limite_pct REAL CHECK(ecart_limite_pct>0)
);
CREATE TABLE droit(
  compte_id INTEGER NOT NULL REFERENCES compte(id), symbole TEXT NOT NULL,
  detachement TEXT NOT NULL, quantite_veille INTEGER NOT NULL CHECK(quantite_veille>0),
  taux_usd REAL NOT NULL CHECK(taux_usd>0), droit_centimes INTEGER NOT NULL CHECK(droit_centimes>0),
  paiement_prevu TEXT NOT NULL, source TEXT NOT NULL, CHECK(detachement<paiement_prevu),
  PRIMARY KEY(compte_id,detachement,symbole)
) WITHOUT ROWID;
CREATE TABLE tresorerie(
  compte_id INTEGER PRIMARY KEY REFERENCES compte(id),
  solde_hors_dividendes INTEGER NOT NULL CHECK(solde_hors_dividendes>=0),
  vente_a_recevoir INTEGER NOT NULL CHECK(vente_a_recevoir>=0),
  dividendes_echus INTEGER NOT NULL CHECK(dividendes_echus>=0),
  dividendes_a_recevoir INTEGER NOT NULL CHECK(dividendes_a_recevoir>=0),
  achats_apres_vente INTEGER NOT NULL CHECK(achats_apres_vente>=0),
  marge_min_centimes INTEGER NOT NULL CHECK(marge_min_centimes>=0),
  part_max_pct REAL NOT NULL CHECK(part_max_pct>0 AND part_max_pct<=100),
  ordres_sous_cent INTEGER NOT NULL CHECK(ordres_sous_cent>=0)
);
CREATE TABLE indice_historique(
  compte_id INTEGER NOT NULL REFERENCES compte(id), reference TEXT NOT NULL,
  valeur REAL NOT NULL, bas REAL NOT NULL, haut REAL NOT NULL,
  victoires INTEGER NOT NULL, victoires_min INTEGER NOT NULL, victoires_max INTEGER NOT NULL,
  CHECK(0<bas AND bas<=valeur AND valeur<=haut),
  CHECK(0<=victoires_min AND victoires_min<=victoires AND victoires<=victoires_max),
  PRIMARY KEY(compte_id,reference)
) WITHOUT ROWID;
CREATE TABLE sensibilite_indice(
  compte_id INTEGER NOT NULL REFERENCES compte(id), reference TEXT NOT NULL,
  bloc INTEGER NOT NULL CHECK(bloc IN (1,3,5)), solde_indice REAL NOT NULL CHECK(solde_indice>0),
  p_min REAL NOT NULL, p_max REAL NOT NULL, arrondi_min REAL NOT NULL, arrondi_max REAL NOT NULL,
  holm3_min REAL, holm3_max REAL, holm3_arrondi_min REAL, holm3_arrondi_max REAL,
  CHECK(0<=arrondi_min AND arrondi_min<=p_min AND p_min<=p_max AND p_max<=arrondi_max AND arrondi_max<=1),
  CHECK(0<=holm3_arrondi_min AND holm3_arrondi_min<=holm3_min AND holm3_min<=holm3_max AND holm3_max<=holm3_arrondi_max AND holm3_arrondi_max<=1),
  PRIMARY KEY(compte_id,reference,bloc)
) WITHOUT ROWID;
CREATE TABLE rendement_spy(
  an INTEGER PRIMARY KEY, hausse_pct REAL NOT NULL CHECK(hausse_pct>-100), source TEXT NOT NULL
);
CREATE TABLE indice_cumule(
  fin_observation INTEGER PRIMARY KEY, source TEXT NOT NULL, compatible INTEGER NOT NULL CHECK(compatible IN (0,1)),
  valeur REAL NOT NULL, bas REAL NOT NULL, haut REAL NOT NULL, CHECK(0<bas AND bas<=valeur AND valeur<=haut)
);
CREATE TABLE financement(
  compte_id INTEGER PRIMARY KEY REFERENCES compte(id),
  decisions INTEGER NOT NULL, blocages INTEGER NOT NULL, entrees INTEGER NOT NULL,
  part_cloture INTEGER NOT NULL CHECK(part_cloture>=0 AND part_cloture<=entrees),
  renforts INTEGER NOT NULL, reductions INTEGER NOT NULL, jours_achat INTEGER NOT NULL,
  jours_vente_necessaire INTEGER NOT NULL CHECK(jours_vente_necessaire BETWEEN 0 AND jours_achat),
  part_meme_jour_pct REAL NOT NULL CHECK(part_meme_jour_pct BETWEEN 0 AND 100),
  premier_besoin TEXT NOT NULL, premiere_somme REAL NOT NULL CHECK(premiere_somme>0)
);
CREATE TABLE quantite_implicite(
  compte_id INTEGER NOT NULL REFERENCES financement(compte_id), nature TEXT NOT NULL,
  debut_cotations TEXT NOT NULL, lignes INTEGER NOT NULL, encheres INTEGER NOT NULL, barres INTEGER NOT NULL,
  moins_une_action INTEGER NOT NULL, incompatibles_entiers INTEGER NOT NULL, moins_demi_action INTEGER NOT NULL,
  CHECK(encheres+barres=lignes AND moins_demi_action<=moins_une_action AND moins_une_action<=incompatibles_entiers AND incompatibles_entiers<=lignes),
  PRIMARY KEY(compte_id,nature)
) WITHOUT ROWID;

CREATE TABLE relecture_compte(
  compte_id INTEGER PRIMARY KEY REFERENCES compte(id),
  niveau TEXT NOT NULL CHECK(niveau IN ('serie','journal')),
  chiffres INTEGER NOT NULL CHECK(chiffres>0), solde_calcule REAL NOT NULL,
  ecart_max_usd REAL NOT NULL CHECK(ecart_max_usd BETWEEN 0 AND 0.005001), piece TEXT NOT NULL
);
CREATE TABLE contribution_rotation(
  compte_id INTEGER NOT NULL, an INTEGER NOT NULL,
  reference REAL NOT NULL CHECK(reference>0), brut_titres REAL NOT NULL,
  decotes REAL NOT NULL CHECK(decotes<=0), frais REAL NOT NULL CHECK(frais<=0),
  indice REAL NOT NULL, avance REAL NOT NULL,
  PRIMARY KEY(compte_id,an),
  FOREIGN KEY(compte_id,an) REFERENCES annee(compte_id,an)
) WITHOUT ROWID;
CREATE TABLE segment_rotation(
  compte_id INTEGER NOT NULL, debut INTEGER NOT NULL, fin INTEGER NOT NULL,
  initial REAL NOT NULL, final REAL NOT NULL, variation_pct REAL NOT NULL, marche_pct REAL NOT NULL,
  brut_titres REAL NOT NULL, decotes REAL NOT NULL, frais REAL NOT NULL,
  indice REAL NOT NULL, avance REAL NOT NULL,
  PRIMARY KEY(compte_id,debut), CHECK(fin>=debut),
  FOREIGN KEY(compte_id,debut) REFERENCES contribution_rotation(compte_id,an),
  FOREIGN KEY(compte_id,fin) REFERENCES contribution_rotation(compte_id,an)
) WITHOUT ROWID;
CREATE TABLE ecart_cotation(
  compte_id INTEGER NOT NULL REFERENCES compte(id), date TEXT NOT NULL, symbole TEXT NOT NULL,
  source TEXT NOT NULL, position_veille REAL NOT NULL CHECK(position_veille>0),
  compte_veille REAL NOT NULL CHECK(compte_veille>0), difference_jour_usd REAL NOT NULL,
  difference_jour_pb REAL NOT NULL,
  PRIMARY KEY(compte_id,date,symbole)
) WITHOUT ROWID;

CREATE TABLE comparaison_passive(
  compte_id INTEGER NOT NULL REFERENCES compte(id),
  reference TEXT NOT NULL CHECK(reference IN ('sp500','spy')), temoin REAL NOT NULL,
  avance REAL NOT NULL, croissance_pct REAL NOT NULL, croissance_temoin_pct REAL NOT NULL,
  log_annuel_pct REAL NOT NULL, annees INTEGER NOT NULL CHECK(annees BETWEEN 0 AND 7),
  mois INTEGER NOT NULL CHECK(mois BETWEEN 0 AND 84), seances INTEGER NOT NULL,
  devant INTEGER NOT NULL, egalite INTEGER NOT NULL, derriere INTEGER NOT NULL,
  suite INTEGER NOT NULL, debut_suite TEXT NOT NULL, fin_suite TEXT NOT NULL,
  ecart_min_usd REAL NOT NULL, date_min_usd TEXT NOT NULL, ecart_min_pct REAL NOT NULL, date_min_pct TEXT NOT NULL,
  PRIMARY KEY(compte_id,reference), CHECK(suite BETWEEN 0 AND derriere),
  CHECK(devant+egalite+derriere=seances AND seances=1761), CHECK(debut_suite<=fin_suite)
) WITHOUT ROWID;
CREATE TABLE comparaison_passive_an(
  compte_id INTEGER NOT NULL, reference TEXT NOT NULL, an INTEGER NOT NULL,
  compte_pct REAL NOT NULL, temoin_pct REAL NOT NULL, avance_points REAL NOT NULL,
  gagne INTEGER NOT NULL CHECK(gagne IN (0,1)),
  PRIMARY KEY(compte_id,reference,an),
  FOREIGN KEY(compte_id,reference) REFERENCES comparaison_passive(compte_id,reference),
  FOREIGN KEY(compte_id,an) REFERENCES annee(compte_id,an)
) WITHOUT ROWID;
CREATE TABLE comparaison_passive_bloc(
  compte_id INTEGER NOT NULL, reference TEXT NOT NULL,
  bloc_mois INTEGER NOT NULL CHECK(bloc_mois IN (3,6,12)),
  p_min REAL NOT NULL, p_max REAL NOT NULL,
  PRIMARY KEY(compte_id,reference,bloc_mois),
  FOREIGN KEY(compte_id,reference) REFERENCES comparaison_passive(compte_id,reference),
  CHECK(p_min>=0 AND p_min<=p_max AND p_max<=1)
) WITHOUT ROWID;
CREATE TABLE groupe_aleatoire(
  compte_id INTEGER NOT NULL REFERENCES compte(id), cas TEXT NOT NULL CHECK(cas IN ('draw','activity')),
  effectif INTEGER NOT NULL CHECK(effectif=10000), p05 REAL NOT NULL, mediane REAL NOT NULL,
  p95 REAL NOT NULL, devant_indice INTEGER NOT NULL, devant_compte INTEGER NOT NULL,
  egalite INTEGER NOT NULL, ordres_medians REAL NOT NULL, PRIMARY KEY(compte_id,cas),
  CHECK(p05<=mediane AND mediane<=p95),
  CHECK(devant_compte+egalite<=effectif AND devant_indice<=effectif)
) WITHOUT ROWID;
