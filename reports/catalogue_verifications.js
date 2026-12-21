// Les preuves concernent l'étude. Les mesures chiffrées suivent le compte et ses dates.
const evidenceLabels={
  journal:"Observations ou mouvements vérifiés",serie:"Séries de résultats vérifiées",
  synthese:"Résumés comparés",document:"Pièces relues",ecart:"Écart à examiner"
};
const auditRoot="reports/lab_2026-11/controle_2026-12-21/";
const incomeLabels={en_attente:"Sans position",reliquat:"Espèces restantes",distributions:"Revenus en attente",frais:"Frais"};
const signedUSD=n=>signed(n,2)+" $";
const pRange=(lo,hi)=>num(Math.floor(lo*1e5)/1e5,5)+" à "+num(Math.ceil(hi*1e5)/1e5,5);
const auditButtons=(items,selected,what)=>'<div class="auditChoices" role="group" aria-label="'+esc(what)+'">'+
  items.map(([key,label])=>'<button type="button" data-choice="'+esc(key)+'" aria-pressed="'+(key===selected)+'">'+esc(label)+'</button>').join("")+'</div>';
function auditLink(path,title){
  return '<a href="'+esc(link(path))+'">'+esc(title)+' ↗</a>';
}
function evidenceDocs(h){
  const v=h.verification;
  const docs=new Map();
  if(v)docs.set(v.rapport,"Rapport de vérification");
  if(v)docs.set(auditRoot+"chronologie/RAPPORT.md","Ordre des publications");
  if(["H42","H43"].includes(h.id))docs.set(auditRoot+"placements/JKP.md","Composition des paniers");
  if(["H51","H52","H53","H54","H55"].includes(h.id))docs.set(auditRoot+"indice/RAPPORT.md","Sources du S&P 500");
  if(account?.sensibilite_indice||account?.indices_historiques)docs.set(auditRoot+"rotations/INDICE.md","Influence de l’indice");
  if(h.id==="H51"){
    docs.set(auditRoot+"temoins/RAPPORT.md","Comparaison directe avec SPY");
    docs.set(auditRoot+"reglements/RAPPORT.md","Trésorerie et règlements");
    docs.set(auditRoot+"reglements/OFFRE.md","Ordres accessibles chez le courtier");
    for(const [file,title] of [
      ["CHRONOLOGIE","Chronologie des 84 choix"],["PRIX","Enchères et prix"],
      ["AVANCE","Origine de l’écart"],["DECALAGE","Les 27 détentions"],["DISTRIBUTIONS","Revenus et divisions"]
    ])docs.set("reports/lab_2026-11/retail/"+file+".md",title);
  }
  if(["H53","H55"].includes(h.id))docs.set(auditRoot+"sorties/RAPPORT.md","Règlement des sorties");
  if(account?.financement)docs.set(auditRoot+"financement/RAPPORT.md","Financement des achats");
  if(["H53","H55"].includes(h.id))docs.set(auditRoot+"cotations/RAPPORT.md","Vérification des cotations");
  if(["H53","H55"].includes(h.id)){
    docs.set(auditRoot+"classements/RAPPORT.md","Cours et sélection des titres");
    docs.set(auditRoot+"contributions/RAPPORT.md","Origine de l’avance par période");
  }
  if(h.id==="H55")docs.set(auditRoot+"classements/FORD.md","Droits de distribution de Ford");
  if(account?.diagnostic)docs.set(auditRoot+"selection/RESULTATS.md","Comparaison des 528 comptes");
  if(account?.probabilite)docs.set(auditRoot+"rotations/BLOCS.md","Vérification des probabilités");
  if(v?.source.startsWith("reports/")&&!docs.has(v.source))docs.set(v.source,"Pièce de référence");
  docs.set(auditRoot+"METHODE.md","Plan de contrôle");
  const replay=$("replayLink");
  $("auditDocs").innerHTML='<h2>Vérifier les sources</h2><div id="auditLinks">'+
    (replay&&h.id==="H51"?'<a id="auditReplay" href="'+esc(replay.getAttribute("href"))+'">Lire les ordres pas à pas ↗</a>':"")+
    [...docs.entries()].map(([file,label])=>auditLink(file,label)).join("")+
    '</div><details id="auditFiles"><summary>Fichiers utilisés</summary><p>Les documents sont accessibles depuis le dossier du projet. Les archives de marché locales peuvent être absentes d’une copie du site.</p>'+
    (account?.relecture_compte?'<p>'+esc(account.relecture_compte.piece)+'</p>':"")+
    (v?'<p>'+esc(v.source)+'</p>':"")+(account?'<p>'+esc(account.source)+'</p>':"")+'</details>';
}
function contributionBars(items,gap){
  const values=items.map(r=>r.value);
  const min=Math.min(...values,0), max=Math.max(...values,0);
  const x=value=>100*(value-min)/(max-min||1);
  const zero=x(0);
  const row=entry=>{
    const v=entry.value, end=x(v);
    return '<div class="partRow" title="'+esc(entry.tooltip)+'"><span>'+esc(entry.label)+'</span><span class="partTrack" aria-hidden="true"><i style="left:'+zero+'%"></i><b class="'+tone(v)+'" style="left:'+Math.min(end,zero)+'%;width:'+Math.abs(end-zero)+'%"></b></span><strong class="'+tone(v)+'">'+signedUSD(v)+'</strong></div>';
  };
  return '<div id="parts">'+items.map(row).join("")+'</div>'+
    '<div class="partTotal"><span>Écart final à l’indice</span><strong class="'+tone(gap)+'">'+signedUSD(gap)+'</strong></div>';
}
function renderLongParts(by=account.segment_rotation.length>1?"periode":"an"){
  const annual=by==="an", sections=account.segment_rotation;
  const data=annual?account.contribution_rotation:sections;
  const gap=account.final-account.sp500, lastYear=account.fin.slice(0,4);
  const items=data.map(r=>({
    label:annual?r.an:r.debut+"–"+r.fin, value:r.avance, tooltip:annual?"":
      "Compte "+signed(r.variation_pct)+" % · S&P 500 "+signed(r.marche_pct)+" %"
  }));
  let caption="";
  if(sections.length===3){
    caption="La période de 1972 à 1996 explique <b>"+num(100*sections[0].avance/gap,2)+" % de l’avance nette</b> du compte continu.";
  }else if(sections.length===2){
    caption="De 2018 à 2024, le compte gagne "+num(sections[1].variation_pct,2)+" % et l’indice "+num(sections[1].marche_pct,2)+" %. Cette période efface <b>"+num(-100*sections[1].avance/sections[0].avance,2)+" %</b> de l’avance acquise jusqu’en 2017.";
  }else{
    const best=data.reduce((a,b)=>a.avance>b.avance?a:b), worst=data.reduce((a,b)=>a.avance<b.avance?a:b);
    caption="L’année "+best.an+" contribue le plus à l’écart ("+signedUSD(best.avance)+"). L’année "+worst.an+" le réduit le plus ("+signedUSD(worst.avance)+").";
  }
  const buttons=sections.length>1?auditButtons([["periode","Par période"],["an","Par année"]],by,"Décomposer l’écart"):"";
  const container=$("auditParts");
  container.innerHTML='<div class="row"><h2>Quand l’écart au S&amp;P 500 se forme-t-il ?</h2>'+buttons+'</div>'+
    '<p>'+caption+'</p>'+contributionBars(items,gap)+
    '<p>Chaque montant mesure le gain ou le manque à gagner face à l’indice sur la même somme de départ. Il est ramené à fin '+lastYear+' en suivant l’indice. Les positions sont conservées entre les périodes. Les sommes s’additionnent avant arrondi.</p>';
  for(const button of container.querySelectorAll("button"))button.onclick=()=>{
    renderLongParts(button.dataset.choice);
    container.querySelector('[aria-pressed=true]').focus({preventScroll:true});
  };
}
function renderQuoteGaps(){
  const rows=account.ecarts_cotation;
  const ford=rows.find(r=>r.symbole==="F"&&r.date==="1998-04-08"&&r.source==="filiale");
  const source={enchere:"Enchère",barre:"Clôture",presse_et_avis:"Avis et presse",filiale:"Distribution",prix_seuls:"Prix seuls"};
  const note=ford?'<p><b>La distribution de Ford peut modifier le choix du 1er avril 1999.</b> Si le porteur reçoit 0,262085 action Associates par action Ford, le titre passe du 40ᵉ au 44ᵉ rang et perd sa priorité de conservation. L’archive valorise le compte '+money(ford.difference_jour_usd,2)+' plus haut le 8 avril 1998. L’effet final reste inconnu. '+auditLink(auditRoot+"classements/FORD.md","Vérifier le calcul")+'</p>':"";
  $("auditQuotes").innerHTML='<h2>Que changent les écarts de cotation ?</h2>'+note+
    '<p>Le tableau mesure la différence sur la position de la veille. Un montant positif indique que les cours de l’étude donnent une valeur plus élevée ce jour-là. Retirer ces montants du capital final serait trompeur, car les choix suivants peuvent aussi changer.</p>'+
    '<details class="evidenceDetail" id="priceDetails"><summary>'+num(rows.length)+' écarts de valorisation sur ce compte</summary>'+
    '<div class="auditTable"><table><thead><tr><th>Date</th><th>Titre</th><th>Comparaison</th><th>Écart du jour</th><th>Points de base</th></tr></thead><tbody>'+
    rows.map(r=>'<tr'+(r===ford?' class="focus"':'')+'><td>'+esc(r.date.split("-").reverse().join("/"))+'</td><td data-label="Titre">'+esc(r.symbole)+'</td><td data-label="Comparaison">'+esc(source[r.source])+'</td><td data-label="Écart du jour">'+signedUSD(r.difference_jour_usd)+'</td><td data-label="Points de base">'+signed(r.difference_jour_pb)+'</td></tr>').join("")+
    '</tbody></table></div><p>Un point de base représente 0,01 % de la valeur du compte la veille. Les pièces ne couvrent pas tous les titres et toutes les dates.</p></details>';
}
function showBookCheck(r){
  if(!r)return "";
  const limits=r.niveau==="serie"?
    "Les positions de ce modèle ont été déduites des résultats publiés. Les prévisions d’origine manquent.":
    "Les observations ou les mouvements à l’origine du résultat ont été rapprochés.";
  const count=r.chiffres===1?"Le solde final concorde.":num(r.chiffres)+" points concordent à la précision publiée.";
  return '<p id="auditBook"><b>Compte sélectionné.</b> '+limits+' '+count+' Solde recalculé de '+money(r.solde_calcule,2)+'.</p>';
}
function renderParts(by="poste"){
  const annual=by==="an", data=annual?account.contribution_annuelle:account.attribution;
  const changes=data.map(v=>v.contribution_usd), gap=account.final-account.sp500;
  const items=data.map(entry=>({
    value:entry.contribution_usd,
    label:annual?entry.an:(incomeLabels[entry.poste]||entry.poste),
    tooltip:entry.intervalles?entry.intervalles+" périodes entre deux clôtures":""
  }));
  const largest=data.reduce((a,b)=>a.contribution_usd>b.contribution_usd?a:b);
  const positive=changes.filter(x=>x>0).reduce((a,b)=>a+b,0);
  let caption="Chaque montant mesure une contribution à l’écart final, en dollars de fin 2024.";
  if(gap>0&&positive>0){
    const who=annual?"L’année "+largest.an:"La position sur "+(incomeLabels[largest.poste]||largest.poste);
    caption=esc(who)+" apporte <strong>"+signedUSD(largest.contribution_usd)+"</strong>, soit "+num(100*largest.contribution_usd/positive,1)+" % des contributions positives.";
  }
  const container=$("auditParts");
  container.innerHTML='<div class="row"><h2>D’où vient l’écart au S&amp;P 500 ?</h2>'+
    auditButtons([["poste","Par poste"],["an","Par année"]],by,"Décomposer l’écart")+'</div>'+
    '<p>'+caption+' Les deux vues décomposent la même somme.</p>'+
    contributionBars(items,gap)+
    '<p>La contribution de chaque période est ramenée à fin 2024 en suivant l’indice. '+
    (annual?"L’écart déjà acquis en début d’année est retiré du calcul.":"Les frais intègrent aussi la croissance que les sommes versées auraient connue dans l’indice. Les revenus sont comptés à part dès leur détachement.")+
    ' Cette lecture garde les transactions observées.</p>';
  for(const button of container.querySelectorAll("button"))button.onclick=()=>{
    renderParts(button.dataset.choice);
    container.querySelector('[aria-pressed=true]').focus({preventScroll:true});
  };
}
function renderDiagnostic(ref="sp500",block=6){
  const rows=account.diagnostic.filter(v=>v.reference===ref), main=rows.find(v=>v.bloc_mois===block);
  const pair=ref==="base";
  const switchable=account.diagnostic.some(v=>v.reference==="base");
  const bound=account.probabilite?.find(v=>v.reference===ref&&v.bloc===block);
  const overlap=main.borne_basse_pct<=0&&main.borne_haute_pct>=0;
  const target=pair?"la règle centrale de H51":"l’indice S&P 500 avec dividendes";
  const choice=auditButtons([["3","3 mois"],["6","6 mois"],["12","12 mois"]],String(block),"Durée des blocs");
  const numbers='<div class="auditKpi"><div><span>Écart logarithmique annuel</span><strong>'+signed(main.moyenne_log_annuelle_pct)+' points</strong></div>'+
    '<div><span>Valeur p individuelle</span><strong>'+num(main.p_seule,5)+'</strong></div>'+
    '<div><span>Après 528 comparaisons</span><strong>'+(pair?"Hors série":num(main.p_maximum,5))+'</strong></div></div>';
  const content=$("auditCompare");
  content.innerHTML='<div class="row"><h2>Incertitude sur 2018–2024</h2>'+choice+'</div>'+
    '<p>Comparaison avec '+target+'. Les mêmes mois sont réutilisés par blocs de '+block+' mois.</p>'+numbers+
    '<p><strong>Intervalle individuel à 95 %</strong> de '+signed(main.borne_basse_pct)+' à '+signed(main.borne_haute_pct)+' points par an. '+
    (overlap?"Il inclut zéro, les observations restent compatibles avec une absence d’écart moyen.":"Cet intervalle porte sur ce seul compte et cette période.")+'</p>'+
    (switchable?'<button id="switchRef">'+(pair?"Comparer au S&P 500":"Comparer directement à H51 centrale")+' ↗</button>':"")+
    '<details id="auditMore"><summary>Comment lire ces valeurs ?</summary>'+
    '<p>L’écart est calculé à partir du logarithme du rapport des capitaux finaux. Une petite valeur p indique un écart positif rare dans les tirages centrés sur zéro. Elle ne donne aucune probabilité de battre le marché à l’avenir.</p>'+
    '<p>Les 49 999 tirages utilisent des blocs circulaires sur sept années déjà connues. '+
    (pair?"Cette comparaison des deux calendriers est appariée et reste en dehors de la correction collective.":"La correction compare le score observé au meilleur score des 528 comptes dans chaque tirage. Aucun des 528 ne passe le seuil de 5 % après cette correction. La conclusion tient aussi en retirant les six séries déjà exposées au passage de 2017 à 2018.")+
    ' Ce diagnostic rétrospectif est distinct du verdict initial.</p>'+
    (bound?'<p>Un deuxième calcul sans tirage aléatoire encadre la valeur p individuelle de '+pRange(bound.p_min,bound.p_max)+'. La première estimation varie un peu selon les tirages.</p>':"")+'</details>';
  for(const button of content.querySelectorAll("[data-choice]"))button.onclick=()=>{
    renderDiagnostic(ref,Number(button.dataset.choice));
    content.querySelector('[aria-pressed=true]').focus({preventScroll:true});
  };
  if(switchable)$("switchRef").onclick=()=>{
    renderDiagnostic(pair?"sp500":"base",block);
    $("switchRef").focus({preventScroll:true});
  };
}
function renderBounds(){
  const data=account.probabilite, holm=data[0].holm3_min!==null;
  const annual=data.filter(r=>r.reference==="sp500").map(r=>{
    const other=data.find(item=>item.bloc===r.bloc&&item.reference==="french");
    const cell=(label,a,b)=>'<td data-label="'+label+'">'+pRange(a,b)+'</td>';
    return '<tr class="'+(r.bloc===3?"focus":"")+'"><td>'+r.bloc+(r.bloc>1?" ans":" an")+'</td>'+
      cell("S&amp;P 500",r.p_min,r.p_max)+cell("Marché de French",other.p_min,other.p_max)+
      (holm?cell("Holm sur trois règles",r.holm3_min,r.holm3_max):"")+'</tr>';
  });
  const interpretation=current.id==="H53"?
    "Sur 1972–1996, le décompte exact donne 0,02123 après correction pour les blocs de trois ans. Le résultat dépasse 0,05 avec des blocs d’un an.":
    current.id==="H55"&&account.debut==="1972-01"?
    "Le compte de 53 ans inclut les années de réussite historique de H53. Le test principal de H55 porte sur le départ de 1997.":
    current.id==="H55"?"Avec les blocs de trois ans prévus, la valeur p face à l’indice se situe autour de 0,41 sur 1997–2024.":
    "Les comparaisons portent sur le S&P 500 dividendes compris et le marché américain de Kenneth French.";
  $("auditBlocks").innerHTML='<h2>Que change la durée des blocs ?</h2><p>'+interpretation+'</p>'+
    '<div class="auditTable"><table><thead><tr><th>Bloc</th><th>S&amp;P 500</th><th>Marché de French</th>'+(holm?'<th>Holm sur trois règles</th>':"")+'</tr></thead><tbody>'+annual.join("")+'</tbody></table></div>'+
    '<p>Ces bornes encadrent la valeur p unilatérale sans aléa de simulation. Le protocole retient des blocs de trois ans. '+
    (holm?"Il conserve la moins favorable des deux comparaisons, puis corrige pour les trois études H52, H53 et H54. ":"")+
    'Une valeur sous 0,05 reste tributaire des données et des hypothèses du test.</p>';
}
function showHistory(v){
  const level={
    registre_et_protocole:"La règle et son inscription figée précèdent les premiers résultats archivés.",
    protocole_seul:"Un protocole précède les résultats. L’inscription au registre est plus tardive.",
    meme_revision:"Les premiers résultats et le texte de la méthode apparaissent dans la même révision."
  };
  const timepoint=(label,revision)=>'<span>'+label+' <code>'+esc(revision.slice(0,8))+'</code></span>';
  const items=[timepoint("Premier texte",v.premier_protocole)];
  if(v.gel_registre)items.push(timepoint("Gel au registre",v.gel_registre));
  if(v.protocole_avant&&v.protocole_avant!==v.premier_protocole)items.push(timepoint("Texte avant résultats",v.protocole_avant));
  items.push(timepoint("Premiers résultats",v.premier_resultat));
  return '<details class="evidenceDetail" id="auditHistory"><summary>La règle était-elle écrite à l’avance ?</summary>'+
    '<p>'+esc(level[v.antecedence])+(v.inspiration_declaree?" Le registre déclare que l’idée s’inspire de résultats déjà vus.":"")+'</p>'+
    '<div class="historyLine">'+items.join("")+'</div><p>L’historique Git donne un ordre local. Il ne date pas la première consultation des données.</p></details>';
}
function renderCash(){
  const cash=account.tresorerie;
  const lines=[
    ["Espèces hors dividendes",cash.solde_hors_dividendes],
    ["Dividendes échus",cash.dividendes_echus],
    ["Vente du 31 décembre à recevoir",cash.vente_a_recevoir],
    ["Dividendes à recevoir",cash.dividendes_a_recevoir]
  ];
  const rights=account.droits||[];
  const totals=lines.map(([label,amount])=>'<div class="cashLine"><span>'+label+'</span><b>'+money(amount/100,2)+'</b></div>').join("");
  const asDate=text=>text.split("-").reverse().join("/");
  const table=rights.length?'<details class="evidenceDetail" id="cashRights"><summary>'+rights.length+' droits à dividende et dates prévues de paiement</summary>'+
    '<div class="auditTable"><table><thead><tr><th>Titre</th><th>Détachement</th><th>Parts la veille</th><th>Montant</th><th>Paiement prévu</th></tr></thead><tbody>'+
    rights.map(r=>'<tr><td><a href="'+esc(r.source)+'">'+esc(r.symbole)+' ↗</a></td><td data-label="Détachement">'+asDate(r.detachement)+'</td>'+
      '<td data-label="Parts la veille">'+num(r.quantite_veille)+'</td><td data-label="Montant">'+money(r.droit_centimes/100,2)+'</td><td data-label="Paiement prévu">'+asDate(r.paiement_prevu)+'</td></tr>').join("")+
      '</tbody></table></div><p>Les montants sont mis à part dès le détachement. Le document de l’émetteur donne la date de paiement prévue. Les liens externes nécessitent un accès à Internet.</p></details>':"";
  const renew=cash.achats_apres_vente?
    'Les '+num(cash.achats_apres_vente)+' rachats ont été préparés à partir de la date estimée de règlement de la vente précédente. ':"";
  $("auditCash").innerHTML='<h2>Quelle somme était disponible le 31 décembre 2024 ?</h2>'+
    '<p>Les espèces et dividendes échus représentent <b>'+money((cash.solde_hors_dividendes+cash.dividendes_echus)/100,2)+'</b>. Le capital final comprend aussi les sommes restant à recevoir.</p>'+
    '<div class="cashBook">'+totals+'<div class="cashLine"><span>Valeur totale</span><strong>'+money(account.final,2)+'</strong></div></div>'+
    '<p>'+renew+'Au prix limite, la plus petite marge après frais est de <strong>'+money(cash.marge_min_centimes/100,2)+'</strong>. Sur '+num(account.ordres)+' ordres, '+num(cash.ordres_sous_cent)+' portent sur moins de 100 actions. La part maximale de l’enchère est de '+num(cash.part_max_pct,5)+' %. Un ordre simulé ne garantit aucune exécution réelle.</p>'+
    (["h51-base","h51-delay"].includes(series.key)?'<p>Les 15 premiers ordres précèdent l’annonce de la prise en charge des ordres de clôture par Alpaca en juillet 2019. L’accès à toutes ces opérations chez un même courtier reste à établir. '+auditLink(auditRoot+"reglements/OFFRE.md","Voir les documents des courtiers")+'</p>':"")+table;
}
const indexNames={archive:"Étude d’origine",BRK:"Berkshire",FTM:"First Trust mensuel",FTS:"First Trust semestriel",WIL:"Wiley",SD:"S&P DJI",niveaux:"Niveaux publiés"};
function indexTitle(key){
  return indexNames[key]||"S&P DJI avec "+indexNames[key.slice(0,3)]+" en 1972";
}
function renderHistorical(){
  const all=account.indices_historiques||[];
  const list=account.debut==="1972-01"?all:all.filter(r=>!r.reference.includes("1972_SD")||r.reference==="BRK1972_SD")
    .map(r=>r.reference==="BRK1972_SD"?{...r,reference:"SD"}:r);
  const checks=(account.sensibilite_indice||[]).filter(r=>r.bloc===3);
  const liquidation=series.key.endsWith("-total_loss");
  const pairKey=series.key.replace(/-(base|total_loss)$/,"")+(liquidation?"-base":"-total_loss");
  const other=current.comptes.find(s=>s.key===pairKey)?.cases.find(r=>r.debut===account.debut&&r.fin===account.fin&&r.indices_historiques);
  let title="Que change la source de l’indice ?",body="";
  if(list.length){
    const outside=list.filter(r=>r.reference!=="archive"), wins=outside.filter(r=>account.final>r.haut).length;
    const losses=outside.filter(r=>account.final<r.bas).length, ambiguous=outside.length-wins-losses;
    const archive=list.find(r=>r.reference==="archive");
    const table=list.map(r=>{
      const gap=account.final-r.valeur;
      const wins=r.victoires_min===r.victoires_max?r.victoires:r.victoires_min+" à "+r.victoires_max;
      const ambiguous=r.bas<=account.final&&account.final<=r.haut;
      return '<tr class="'+(r===archive?"focus":"")+'"><td>'+esc(indexTitle(r.reference))+'</td><td data-label="Indice">'+money(r.valeur,2)+'</td><td data-label="Écart" class="'+(ambiguous?"":tone(gap))+'">'+signedUSD(gap)+(ambiguous?" *":"")+'</td><td data-label="Années devant">'+wins+'</td></tr>';
    }).join("");
    const stress=other&&current.id==="H53"?
      (liquidation?"Avec les décotes de la règle centrale, la valeur finale atteint "+money(other.final,2)+".":
       "En cas de perte intégrale des 24 sorties sans cours, il reste "+money(other.final,2)+". L’avance dépend alors de la référence."):
      other&&current.id==="H55"?(liquidation?"Le compte central termine à ":"Si les 46 sorties sans cours sont entièrement perdues, le compte tombe à ")+money(other.final,2)+".":"";
    const note=Math.abs(account.sp500-archive.valeur)>.02?" Le graphe utilise l’indice mensuel à "+money(account.sp500,2)+". L’étude avait conservé la référence annuelle de "+money(archive.valeur,2)+".":"";
    const balance=money(account.final,2);
    const verdict=wins===outside.length?"devance les "+wins+" références comparées":losses===outside.length?"termine derrière les "+losses+" références comparées":
      "devance "+wins+" référence"+(wins===1?"":"s")+", en suit "+losses+" et laisse "+ambiguous+" comparaison"+(ambiguous===1?"":"s")+" incertaine"+(ambiguous===1?"":"s");
    const hasCumuls=current.cumuls&&bounds(account)==="1972–1996";
    const combined=hasCumuls?current.cumuls.filter(r=>r.compatible):[];
    const extra=hasCumuls?'<p>Trois contrôles cumulés de Nareit placent aussi l’indice entre <b>'+money(Math.min(...combined.map(r=>r.bas)),2)+'</b> et <b>'+money(Math.max(...combined.map(r=>r.haut)),2)+'</b>.'+(liquidation?" Les trois dépassent le solde du scénario de perte intégrale.":" Les trois restent sous le solde de la règle centrale.")+' Une quatrième publication présente des taux incompatibles entre eux.</p>':"";
    body='<p>Sur '+bounds(account)+', le compte de <strong>'+balance+'</strong> '+verdict+' après prise en compte des arrondis.'+note+'</p>'+
      (other?'<p>'+stress+' <button id="switchLoss">'+(liquidation?"Revenir à la règle centrale":"Voir la perte intégrale")+' ↗</button></p>':"")+
      extra+'<details class="evidenceDetail" id="archiveSources" '+(liquidation?"open":"")+'><summary>Comparer les montants publiés sur '+bounds(account)+'</summary>'+
      '<div class="auditTable"><table><thead><tr><th>Référence</th><th>Indice</th><th>Écart</th><th>Années devant</th></tr></thead><tbody>'+table+'</tbody></table></div>'+
      '<p>'+(ambiguous?"* L’arrondi des taux publiés ne permet pas de trancher. ":"")+
      'Les références portent sur les mêmes années.'+(account.debut==="1972-01"?" Quatre combinaisons complètent la première année civile du tableau S&amp;P DJI.":" Les versions identiques du tableau S&amp;P DJI sont regroupées.")+'</p></details>';
  }
  if(checks.length){
    const low=Math.min(...checks.map(r=>r.p_min)),high=Math.max(...checks.map(r=>r.p_max));
    const explanation=(current.id==="H55"&&account.debut==="1972-01")?" La valeur p isolée passe d’un côté à l’autre de 0,05. Le test principal porte sur les années à partir de 1997.":
      current.id==="H53"?" Après prise en compte du marché de French et de la famille de trois études, le résultat reste proche de 0,02123.":"";
    body+='<p>Pour les blocs de trois ans, les chiffres imprimés donnent une valeur p individuelle face au S&amp;P de '+pRange(low,high)+'.'+explanation+'</p>';
  }
  $("auditHistorical").innerHTML='<h2>'+title+'</h2>'+body;
  if($("switchLoss"))$("switchLoss").onclick=()=>{
    $("series").value=pairKey;
    selectSeries(account);
    remember();
    $("switchLoss").focus({preventScroll:true});
    $("auditHistorical").scrollIntoView({block:"start"});
  };
}
const evidenceGroups=[
  ["Historique des pièces",{
    registre_et_protocole:["Protocole et registre antérieurs",h=>h.verification?.antecedence==="registre_et_protocole"],
    protocole_seul:["Protocole antérieur seul",h=>h.verification?.antecedence==="protocole_seul"],
    meme_revision:["Texte et résultats simultanés",h=>h.verification?.antecedence==="meme_revision"],
    deja_vus:["Résultats déjà vus déclarés",h=>h.verification?.inspiration_declaree]
  }],
  ["Contrôles disponibles",{
    comptes:["Comparaison des 528 comptes",h=>h.comptes.some(s=>s.cases.some(c=>c.diagnostic))],
    tresorerie:["Financement des achats",h=>h.comptes.some(s=>s.cases.some(c=>c.tresorerie||c.financement))],
    sources:["Références alternatives",h=>h.comptes.some(s=>s.cases.some(c=>c.indices_historiques||c.sensibilite_indice))],
    sortants:["Retraits documentés",h=>["H53","H55"].includes(h.id)]
  }]
];
const proofMatches=Object.assign({},...evidenceGroups.map(([,filters])=>filters));
function renderPassive(ref="sp500"){
  const t=account.temoins.find(r=>r.reference===ref), index=ref==="sp500";
  const title=index?"le S&P 500 avec dividendes réinvestis":"SPY en parts entières, dividendes en espèces";
  const short=index?"S&P 500":"SPY", versus=index?"face au S&P 500":"face à SPY";
  const date=d=>d.split("-").reverse().join("/");
  const annual=account.temoins_annuels.filter(r=>r.reference===ref);
  const blocks=account.temoins_blocs.filter(r=>r.reference===ref);
  const primary=blocks.find(b=>b.bloc_mois===6);
  const container=$("auditPassive");
  const random=account.groupes_aleatoires;
  const samples=random?'<details class="evidenceDetail" id="drawGroups"><summary>Et si on avait tiré un titre au hasard dans la liste du mois ?</summary>'+
    '<p>La première comparaison tire un titre puis applique les deux filtres. La seconde garde les mois d’activité de la règle centrale et tire un nom parmi les titres admissibles.</p>'+
    '<div class="auditTable"><table><thead><tr><th>Tirages par groupe de 10 000</th><th>Médiane</th><th>Devant l’indice</th><th>Devant H51</th><th>Ordres médians</th></tr></thead><tbody>'+
    random.map(r=>'<tr><td>'+(r.cas==="draw"?"Avant filtrage":"Mêmes mois d’activité")+'</td><td data-label="Médiane">'+money(r.mediane)+'</td>'+
      '<td data-label="Devant l’indice">'+num(r.devant_indice)+'</td><td data-label="Devant H51">'+num(r.devant_compte)+'</td><td data-label="Ordres médians">'+num(r.ordres_medians)+'</td></tr>').join("")+
    '</tbody></table></div><p>Les tirages font davantage de transactions que les 54 ordres de la règle centrale. Ils partagent les mêmes sept années de marché. Ils ne donnent aucune probabilité de battre le marché à l’avenir.</p></details>':"";
  container.innerHTML='<div class="row"><h2>Et face à un placement conservé ?</h2>'+
    auditButtons([["sp500","S&P 500"],["spy","SPY"]],ref,"Placement de comparaison")+'</div>'+
    '<p>La comparaison avec '+title+' donne une avance de <b>'+money(t.avance,2)+'</b> sur '+money(t.temoin,2)+'. '+
    (index?"C’est la référence principale.":"Le témoin achète 35 parts le 3 janvier 2018. Il garde 528,81 $ en espèces après l’achat et ne réinvestit aucun dividende.")+'</p>'+
    '<div class="auditKpi"><div><span>Années gagnées</span><strong>'+num(t.annees)+' sur 7</strong></div><div><span>Mois gagnés</span><strong>'+num(t.mois)+' sur 84</strong></div><div><span>Séances en retard</span><strong>'+num(t.derriere)+' sur '+num(t.seances)+'</strong></div></div>'+
    '<p>Le capital reste inférieur au témoin pendant <b>'+num(t.suite)+' séances consécutives</b>, du '+date(t.debut_suite)+' au '+date(t.fin_suite)+'. Le retard relatif culmine à '+num(Math.abs(t.ecart_min_pct),2)+' % le '+date(t.date_min_pct)+'.</p>'+
    '<details class="evidenceDetail" id="passiveYears"><summary>Rendements annuels '+versus+'</summary><div class="auditTable"><table><thead><tr><th>Année</th><th>H51</th><th>'+short+'</th><th>Écart en points</th></tr></thead><tbody>'+
    annual.map(r=>'<tr><td>'+r.an+'</td><td data-label="H51">'+signed(r.compte_pct)+' %</td><td data-label="'+short+'">'+signed(r.temoin_pct)+' %</td><td class="'+tone(r.avance_points)+'" data-label="Écart en points">'+signed(r.avance_points)+'</td></tr>').join("")+
    '</tbody></table></div><p>Les victoires annuelles et mensuelles comparent les taux de rendement. Les séances de retard comparent les capitaux accumulés.</p></details>'+
    '<details class="evidenceDetail" id="passiveBlocks"><summary>Valeur p individuelle '+versus+' proche de '+num((primary.p_min+primary.p_max)/2,3)+'</summary>'+
    '<p>Le calcul par blocs de six mois sert de repère. Les bornes ci-dessous concernent la précision numérique du calcul sans tirage. Elles ne mesurent pas la probabilité d’un gain futur.</p>'+
    blocks.map(r=>'<p><b>'+r.bloc_mois+' mois</b> · '+pRange(r.p_min,r.p_max)+'</p>').join("")+
    '<p>Les sept années étaient déjà connues. Le contrôle a été ajouté après observation des résultats.</p></details>'+samples;
  for(const button of container.querySelectorAll("button"))button.onclick=()=>{
    renderPassive(button.dataset.choice);
    container.querySelector('[aria-pressed=true]').focus({preventScroll:true});
  };
}
function renderFinancing(){
  const f=account.financement;
  const date=f.premier_besoin.split("-").reverse().join("/");
  const adjusted=f.renforts+f.reductions;
  const volume=account.quantites?.find(r=>r.nature==="ensemble");
  const entries=account.quantites?.find(r=>r.nature==="entree");
  let extra="";
  if(volume){
    const from=volume.debut_cotations.slice(0,4);
    const example=account.debut==="2018-01"?" Le 3 avril 2018, H55 consacre 497,33 $ à Amazon. L’action cote 1 392,05 $, soit un achat de 0,357 action.":"";
    const labels={entree:"Nouvelle ligne",renfort:"Renfort",reduction:"Réduction",cession:"Cession",final:"Vente finale"};
    const body=Object.entries(labels).map(([key,title])=>{
      const row=account.quantites.find(q=>q.nature===key);
      if(!row)return "";
      return '<tr><td>'+title+'</td><td data-label="Ordres">'+num(row.lignes)+'</td><td data-label="Sous une action">'+num(row.moins_une_action)+'</td><td data-label="Sous une demi-action">'+num(row.moins_demi_action)+'</td></tr>';
    }).join("");
    extra='<p>Entre '+from+' et '+account.fin.slice(0,4)+', <b>'+num(volume.moins_une_action)+' sur '+num(volume.lignes)+'</b> mouvements rapprochés valent moins d’une action, dont '+num(entries.moins_une_action)+' ouvertures de ligne.'+example+'</p>'+
      '<details class="evidenceDetail" id="fractionDetails"><summary>Quantités implicites aux prix de l’époque</summary>'+
      '<div class="auditTable"><table><thead><tr><th>Type</th><th>Ordres</th><th>Sous une action</th><th>Sous une demi-action</th></tr></thead><tbody>'+body+'</tbody></table></div>'+
      '<p>Les montants hors frais ont été rapprochés de '+num(volume.encheres)+' enchères'+(volume.barres?" et "+num(volume.barres)+" clôtures quotidiennes":"")+'. Les retraits exceptionnels et les opérations bloquées sont exclus. On ne connaît pas le rendement qu’aurait produit un arrondi des quantités.</p></details>';
  }
  $("auditFinancing").innerHTML='<h2>Les achats pouvaient-ils être financés la veille ?</h2>'+
    '<p>Sur '+num(f.jours_achat)+' séances avec achat, <b>'+num(f.jours_vente_necessaire)+' nécessitent des ventes du jour</b>. Cela représente '+num(f.part_meme_jour_pct,2)+' % des dépenses d’achat. Le premier besoin atteint '+money(f.premiere_somme,2)+' le '+date+'.</p>'+
    '<p>Les titres sont choisis avant l’exécution. Le montant exact est calculé à la clôture suivante, avec des fractions de titres.'+(adjusted?" Le compte renforce ou réduit "+num(adjusted)+" positions conservées.":"")+' Le réemploi des ventes au même instant dépend du courtier.</p>'+extra;
}
function renderVerification(){
  const h=current,v=h.verification;
  $("auditSummary").innerHTML=!v?"<h2>Aucun contrôle complémentaire publié</h2>":
    '<div class="row"><h2>Contrôles de '+esc(h.id)+'</h2><span class="auditLabel">'+esc(evidenceLabels[account?.relecture_compte?.niveau||v.niveau])+' · '+esc(v.date_revue.split("-").reverse().join("/"))+'</span></div>'+
    '<div class="auditGrid"><section><h3>Ce qui a été vérifié</h3>'+esc(v.controle)+'</section>'+
    '<section><h3>Ce qui limite la conclusion</h3>'+esc(v.limite)+'</section></div>'+
    '<p>La vérification porte sur les archives de l’étude. Elle ne fournit aucune nouvelle période indépendante.</p>'+showBookCheck(account?.relecture_compte)+showHistory(v);
  const hasParts=!!(account?.attribution||account?.contribution_rotation), hasDiag=!!account?.diagnostic, hasBounds=account?.probabilite?.[0]?.unite==="ans";
  $("auditSwitch").hidden=!account;
  if(account){
    const other=series.cases.filter(r=>r!==account&&(r.probabilite||r.diagnostic||r.contribution_rotation));
    const gap=account.final-account.sp500;
    $("auditSelection").innerHTML='<b>'+money(account.final,2)+'</b> contre '+money(account.sp500,2)+' pour le S&amp;P 500. Écart <b class="'+tone(gap)+'">'+signedUSD(gap)+'</b>.'+
      (other.length?'<div>Autres périodes contrôlées · '+other.map(r=>'<button data-idx="'+series.cases.indexOf(r)+'">'+bounds(r)+' ↗</button>').join("")+'</div>':"");
    for(const button of $("auditSelection").querySelectorAll("button"))button.onclick=()=>{
      $("window").value=button.dataset.idx;
      renderAccount();
      remember();
      $("window").focus({preventScroll:true});
    };
  }
  const hasIndex=!!(account?.indices_historiques||account?.sensibilite_indice);
  for(const [panel,show] of [["auditPassive",!!account?.temoins],["auditQuotes",!!account?.ecarts_cotation],["auditFinancing",!!account?.financement],["auditCash",!!account?.tresorerie],["auditHistorical",hasIndex],["auditParts",hasParts],["auditCompare",hasDiag],["auditBlocks",hasBounds]]){
    $(panel).hidden=!show;
    if(!show)$(panel).replaceChildren();
  }
  if(account?.temoins)renderPassive();
  if(account?.financement)renderFinancing();
  if(account?.tresorerie)renderCash();
  if(hasIndex)renderHistorical();
  if(account?.ecarts_cotation)renderQuoteGaps();
  if(account?.contribution_rotation)renderLongParts();
  else if(account?.attribution)renderParts();
  if(hasDiag)renderDiagnostic();
  if(hasBounds)renderBounds();
  evidenceDocs(h);
}
