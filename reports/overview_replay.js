// H51. On ne calcule aucun ordre ici. Chaque étape lit les pièces du compte archivé.
(function(){
  const dialog=$("replay"),content=$("stepContent"),next=$("stepNext"),back=$("stepBack");
  const entries=db.public.H51,esc=escapeHTML,dayFR=d=>d.split("-").reverse().join("/");
  const amount=v=>v.toLocaleString("fr-FR",{minimumFractionDigits:2,maximumFractionDigits:4})+" $";
  const performance=v=>v.toLocaleString("fr-FR",{minimumFractionDigits:2,maximumFractionDigits:2,signDisplay:"exceptZero"})+" %";
  const fields=pairs=>'<div class="stepBalance">'+pairs.map(([label,value])=>'<div><span>'+label+'</span><b>'+value+'</b></div>').join("")+'</div>';
  const heading=(date,label,title)=>'<p class="stepTag">'+dayFR(date)+' · '+label+'</p><h3>'+title+'</h3>';
  let scenario,index,part;
  function choices(){
    const items=(db.public.orderBooks[scenario][entries[index][0]]||[]).slice();
    if(index===entries.length-1)items.push(...db.public.orderBooks[scenario][""]);
    return items;
  }
  function situation(day,r){
    const held=r.symbol?fmt.format(r.shares)+" "+esc(r.symbol):"Aucun titre";
    const split=db.public.heldSplits[scenario].find(s=>s.date<=day&&s.date>entries[index-1]?.[0]);
    return fields([
      ["Position",held],["Espèces",amount(r.cash/100)],
      ["Dividendes acquis",amount(r.income/100)],["Total au signal",amount(r.net/100)]
    ])+'<p class="stepSource">'+(split?"Division de "+esc(split.symbol)+" par "+split.factor+" le "+dayFR(split.date)+". ":"")+
      (r.symbol?"Cours de "+esc(r.symbol)+" à la clôture du jour, "+amount(r.mark/10000)+". ":"")+
      'Les droits à dividendes sont comptés à part, sans réinvestissement.</p>';
  }
  function known(entry,r){
    const [day,,asOf,filed,doc,names,ranks,returns,ma]=entry;
    const rank=ranks.split("|"),scores=returns.split("|").map(Number),passes=ma.split("|");
    const list=names.split("|");
    const rows=list.map((name,i)=>{
      const k=rank.indexOf(name);
      return '<tr><td>'+(i+1)+'</td><td>'+esc(name)+'</td><td>'+performance(100*scores[k])+'</td><td>'+(passes[k]==="1"?"Oui":"Non")+'</td></tr>';
    }).join("");
    return heading(day,"Après clôture","Les informations disponibles")+
      '<p class="stepSource">Composition de SPY au '+dayFR(asOf)+', <a href="'+esc(db.public.links[doc])+'" target="_blank" rel="noopener noreferrer">publiée le '+dayFR(filed)+'&nbsp;↗</a>. Les lignes suivent le rang du fonds.</p>'+
      situation(day,r)+
      '<table class="stepRanks" aria-label="Les sept premières lignes publiées de SPY"><thead><tr><th>SPY</th><th>Titre</th><th>Variation sur<br>126 séances</th><th>Au-dessus de la<br>moyenne 200 j</th></tr></thead><tbody>'+rows+'</tbody></table>'+
      (list.includes("GOOG")&&list.includes("GOOGL")?'<p class="stepSource">GOOG et GOOGL sont deux classes d’actions d’Alphabet.</p>':"")+
      '<p>On examine le titre dont la variation est la plus élevée parmi les sept. Si elle est positive et que le cours dépasse sa moyenne sur 200 séances, ce titre est retenu. Sinon, le compte vise les espèces.</p>'+
      '<p class="stepSource">Variations de prix hors dividendes, corrigées des divisions déjà intervenues. Les égalités sont départagées dans l’ordre du fonds.</p>';
  }
  function decision(entry,r){
    const [day,,,,,,ranks,returns,ma,goal]=entry;
    const leader=esc(ranks.split("|")[0]),change=Number(returns.split("|")[0]);
    const higher=ma.split("|")[0]==="1",same=r.symbol===goal;
    const explanation=same?"Aucun ordre. "+(goal?"La position est conservée à l’identique.":"Le compte reste en espèces.") :
      r.symbol?"La première opération prévue est de vendre la totalité des "+esc(r.symbol)+"."+(goal?" Après la vente, il faudra attendre deux séances avant de préparer l’achat de "+esc(goal)+".":""):
      "Le compte est en espèces. Un achat de "+esc(goal)+" est prévu.";
    return heading(day,"Décision","Cible du mois · "+(goal?esc(goal):"Espèces"))+
      '<p>'+leader+' arrive en tête avec '+performance(100*change)+' sur 126 séances. Son cours '+(higher?"dépasse":"ne dépasse pas")+' la moyenne sur 200 séances.'+
      (!goal?" Les deux conditions ne sont pas réunies. On ne passe pas au titre suivant.":"")+'</p>'+
      situation(day,r)+'<p>'+explanation+'</p>'+
      (same?"":'<p class="stepSource">'+(scenario==="delay"?"Une séance de plus s’écoule avant la préparation du premier ordre. La cible du mois reste fixée.":"Le premier ordre est préparé ce soir, pour la clôture suivante.")+'</p>');
  }
  function preparation(o,final){
    const buy=o.side==="buy",label=buy?"Achat de ":final?"Vente finale de ":"Vente de ";
    return heading(o.placed,"Ordre préparé",label+fmt.format(o.qty)+" "+esc(o.symbol))+
      (final?'<p>La vente de fin de période est prévue par le protocole. Elle est indépendante du choix mensuel.</p>':"")+
      (buy&&o.saleCleared?'<p>Les deux séances d’attente sont écoulées. Le règlement de la vente précédente est estimé au '+dayFR(o.saleCleared)+'.</p>':"")+
      fields([["Espèces avant ordre",amount(o.cash)],["Dernière clôture",amount(o.last)],...(buy?[["Limite par action",amount(o.limit)],["Marge au plafond",amount(o.reserve)]]:[])])+
      (buy?'<p>La limite vaut 105 % de la dernière clôture, arrondie au centime inférieur. Le budget permet de prendre '+fmt.format(o.qty)+' actions entières à ce plafond, frais de 0,05 % inclus.</p><p>Le prix de l’enchère suivante doit être strictement inférieur à la limite. Le volume doit couvrir la quantité.</p>':
      '<p>Vente de toute la position au marché à la clôture suivante, sans limite de prix. Le solde de la vente ne peut pas être utilisé pour un achat immédiat.</p>')+
      '<p class="stepSource">Le prix d’exécution reste inconnu au moment de préparer l’ordre. Le courtier doit accepter ce type d’ordre pour cette quantité.</p>';
  }
  function filled(o,final){
    const buy=o.side==="buy";
    let view=heading(o.date,"Enchère de clôture",fmt.format(o.qty)+" "+esc(o.symbol)+(buy?" achetées à ":" vendues à ")+amount(o.price))+
      fields([["Frais de l’ordre",amount(o.fee)],["Solde comptable",amount(o.after)],["Volume de l’enchère",fmt.format(o.volume)]])+
      '<p>'+(buy?"Le prix est sous la limite de "+amount(o.limit)+". ":"La vente produit "+amount(o.after-o.cash)+" après frais. ")+
      'Règlement estimé '+(o.settlement?"le "+dayFR(o.settlement):"après la période")+'.</p>';
    if(final){
      const row=sorted.find(r=>r.key==="h51-"+scenario);
      const income=row.details[row.start+"/"+row.end].income;
      view+='<p>Le capital final de <b>'+amount(row.values.at(-1))+'</b> comprend '+amount(o.cash)+' d’espèces, '+amount(o.after-o.cash)+' de vente à régler et '+amount(income)+' de dividendes. Bénéfice sur les 10 000 $ de départ, '+amount(row.values.at(-1)-10000)+'.</p>'+
        '<p><a href="catalogue.html#H51/h51-'+scenario+'/verifications">Examiner les contrôles de ce compte ↗</a></p>';
    }
    return view+'<p class="stepSource">L’enchère a eu lieu. L’exécution de l’ordre au même prix et les frais sont simulés.</p>';
  }
  function paint(){
    const entry=entries[index],r=db.public.atDecision[scenario][entry[0]];
    const last=index===entries.length-1;
    $("stepScenario").textContent="H51 · "+(scenario==="delay"?"RETARD D’UNE SÉANCE":"RÈGLE PRINCIPALE");
    $("stepTitle").textContent=pretty(month(entry[0].slice(0,7)))+" · mois "+(index+1)+" sur "+entries.length;
    back.disabled=index===0&&part===0;
    if(part===0){
      content.innerHTML=known(entry,r);
      next.textContent="Voir la décision →";
    }else{
      const orders=choices(),i=Math.floor(part/2)-1,final=last&&i===orders.length-1;
      content.innerHTML=part===1?decision(entry,r):part%2===0?preparation(orders[i],final):filled(orders[i],final);
      const text=part===orders.length*2+1?(last?"Revenir au journal":"Mois suivant"):part%2===0?"Voir l’enchère":part===1?"Voir l’ordre":last&&i===orders.length-2?"Voir la vente finale":"Voir l’achat";
      next.textContent=text+" →";
    }
    content.scrollTop=0;
  }
  $("replayStart").onclick=()=>{
    if($("replayStart").hidden||$("publications").hidden)return;
    scenario=$("journalCase").value;
    index=$("journalDate").selectedIndex;
    part=0;paint();dialog.showModal();
  };
  next.onclick=()=>{
    if(part===0||part<1+2*choices().length)part++;
    else if(index<entries.length-1){index++;part=0}
    else{dialog.close();return}
    paint();
  };
  back.onclick=()=>{
    if(part>0)part--;
    else if(index>0){index--;part=1+2*choices().length}
    paint();
  };
  $("stepClose").onclick=()=>dialog.close();
  dialog.onclose=()=>{
    $("journalDate").selectedIndex=index;
    showMonth();
    $("replayStart").focus({preventScroll:true});
    $("publications").scrollIntoView({block:"start"});
  };
})();
