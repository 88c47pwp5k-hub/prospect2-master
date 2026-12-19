/* Onglet « Référencement » — rendu commun aux deux tableaux de bord.
   Maquettes approuvées par Benoit le 17 déc. 2026. Source unique :
   ~/Library/SolariumReferencement/dashboard_referencement.json (relevé du lundi).
   Ce fichier ne calcule rien : il affiche. Copie identique dans
   ~/Library/SolariumDashboard et ~/Documents/prospect2/dashboard. */
(function () {
  var CSS = '.rf{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#1f2937}'
  + '.rf h1{font-size:19px;color:#1B3A6B;margin:0 0 2px}.rf .sub{font-size:12px;color:#6b7280;margin-bottom:14px}'
  + '.rf .site{margin-bottom:26px}.rf .site h2{font-size:16px;color:#1B3A6B;margin:0 0 10px;padding-bottom:6px;border-bottom:2px solid #dfe3ea}'
  + '.rf .url{font-size:11px;font-weight:500;color:#6b7280;margin-left:6px}'
  + '.rf .tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:12px}'
  + '.rf .tile,.rf .card{background:#fff;border-radius:12px;padding:12px 14px;box-shadow:0 1px 3px rgba(0,0,0,.06)}'
  + '.rf .tt,.rf .ct{font-size:12px;font-weight:800;color:#374151;margin-bottom:6px}.rf .row{display:grid;grid-template-columns:1fr 1fr;gap:8px}'
  + '.rf .src{font-size:10px;color:#6b7280;font-weight:700}.rf .big{font-size:24px;font-weight:800;color:#1B3A6B}.rf .sm{font-size:10px;color:#6b7280}'
  + '.rf .up{color:#15803d;font-weight:700}.rf .dn{color:#b91c1c;font-weight:700}.rf .neu{color:#6b7280}'
  + '.rf .two{display:grid;grid-template-columns:1.25fr 1fr;gap:12px;margin-bottom:12px}'
  + '.rf table{width:100%;border-collapse:collapse;font-size:11.5px}.rf th{text-align:left;font-size:10px;color:#6b7280;border-bottom:1px solid #e5e7eb;padding:4px}'
  + '.rf table td,.rf table th{font-size:11.5px;line-height:1.35}.rf td{padding:5px 4px;border-bottom:1px solid #f1f2f4}.rf .pill{font-size:10px;font-weight:700;border-radius:10px;padding:2px 8px;white-space:nowrap}'
  + '.rf .ok{background:#dcfce7;color:#166534}.rf .or{background:#fff4d6;color:#92400e}.rf .mut{font-size:10px;color:#6b7280}'
  + '.rf .note{background:#fff8e6;border:1px solid #f1d58a;border-radius:8px;padding:8px 12px;font-size:12px;margin-bottom:10px}'
  + '.rf .badge{font-size:10px;font-weight:700;background:#fee2e2;color:#991b1b;border-radius:8px;padding:2px 8px;margin-left:8px}'
  + '.rf details summary{cursor:pointer;font-size:10px;color:#1B3A6B;margin-top:4px}';
  var MOIS = ['janv.','févr.','mars','avr.','mai','juin','juil.','août','sept.','oct.','nov.','déc.'];
  function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
  function jour(iso){var d=iso.split('-');return (+d[2])+' '+MOIS[+d[1]-1];}
  function nb(v,dec){if(v==null)return '—';return dec?String(v.toFixed(1)).replace('.',','):Math.round(v).toLocaleString('fr-CA');}
  function delta(a,b,moinsEstMieux){
    if(a==null||b==null)return '<span class="neu">—</span>';
    if(moinsEstMieux){var d=Math.round((b-a)*10)/10; if(d===0)return '<span class="neu">= </span>';
      return d>0?'<span class="up">▲ '+nb(d,1)+' rang</span>':'<span class="dn">▼ '+nb(-d,1)+' rang</span>';}
    if(b===0)return a===0?'<span class="neu">= 0 %</span>':'<span class="up">▲ nouveau</span>';
    var p=Math.round((a-b)/b*100); return p>0?'<span class="up">▲ '+p+' %</span>':p<0?'<span class="dn">▼ '+(-p)+' %</span>':'<span class="neu">= 0 %</span>';}
  function derniers(serie){var s=serie||[];return [s[s.length-1]||{},s[s.length-2]||{}];}
  function moteur(nom,m,champ,dec,moinsEstMieux){
    if(!m||!m.relie)return '<div><div class="src">'+nom+'</div><div class="big" style="color:#9aa3b2">—</div><div class="sm">pas relié</div></div>';
    var d=derniers(m.serie);
    return '<div><div class="src">'+nom+'</div><div class="big">'+nb(d[0][champ],dec)+'</div><div class="sm">'+delta(d[0][champ],d[1][champ],moinsEstMieux)+' vs sem. d\'avant</div></div>';}
  function tuile(t,s,champ,dec,moinsEstMieux){return '<div class="tile"><div class="tt">'+t+'</div><div class="row">'+moteur('Google',s.google,champ,dec,moinsEstMieux)+moteur('Bing',s.bing,champ,dec,moinsEstMieux)+'</div></div>';}
  function courbe(m,col,titre){
    if(!m||!m.relie)return '<div class="mut" style="padding:8px 0">'+titre+' : pas relié.</div>';
    var s=m.serie, V=s.map(function(x){return x.apparitions;}), ok=V.filter(function(v){return v!=null;});
    if(!ok.length)return '<div class="mut" style="padding:8px 0">'+titre+' : pas encore de données.</div>';
    var w=560,h=105,pad=34,iw=w-pad-10,ih=h-34,n=s.length,mx=Math.max.apply(null,ok.concat([1]))*1.15;
    function X(k){return pad+k*iw/(n-1);} function Y(v){return 6+ih-(v/mx)*ih;}
    var p='',pts='';V.forEach(function(v,k){if(v==null)return;p+=(p?'L':'M')+X(k).toFixed(1)+','+Y(v).toFixed(1);pts+='<circle cx="'+X(k).toFixed(1)+'" cy="'+Y(v).toFixed(1)+'" r="2.6" fill="'+col+'"><title>sem. du '+jour(s[k].lundi)+' : '+nb(v)+' apparitions, '+nb(s[k].clics)+' clics</title></circle>';});
    var g=[0,1].map(function(f){var v=mx*f/1.15;return '<line x1="'+pad+'" x2="'+(w-10)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="#e5e7eb"/><text x="'+(pad-6)+'" y="'+(Y(v)+4)+'" font-size="9" text-anchor="end" fill="#6b7280">'+Math.round(v)+'</text>';}).join('');
    var xl=s.map(function(x,k){return k%2?'':'<text x="'+X(k)+'" y="'+(h-8)+'" font-size="9" text-anchor="middle" fill="#6b7280">'+x.lundi.slice(8)+'/'+x.lundi.slice(5,7)+'</text>';}).join('');
    return '<div style="font-size:10px;font-weight:700;color:'+col+'">'+titre+'</div><svg viewBox="0 0 '+w+' '+h+'" style="width:100%;max-width:'+w+'px;height:auto">'+g+'<path d="'+p+'" fill="none" stroke="'+col+'" stroke-width="2.2"/>'+pts+xl+'</svg>';}
  function mots(s){
    var g=(s.google&&s.google.relie&&s.google.mots)||[], b=(s.bing&&s.bing.relie&&s.bing.mots)||[];
    var liste=(g.length?g:b).map(function(x){return x.mot;});
    if(!liste.length&&s.mots)liste=s.mots;
    function cel(arr,mot){var x=arr.filter(function(y){return y.mot===mot;})[0];if(!x||x.position==null)return '—';
      return nb(x.position,1)+(x.avant!=null&&x.avant!==x.position?' <span class="mut">('+(x.avant>x.position?'▲':'▼')+' '+nb(Math.abs(x.avant-x.position),1)+')</span>':'');}
    return '<table><tr><th>Mot suivi</th><th>Google</th><th>Bing</th></tr>'+liste.map(function(m){return '<tr><td>'+esc(m)+'</td><td>'+(s.google&&s.google.relie?cel(g,m):'<span class="mut">pas relié</span>')+'</td><td>'+(s.bing&&s.bing.relie?cel(b,m):'<span class="mut">pas relié</span>')+'</td></tr>';}).join('')+'</table><div class="mut" style="margin-top:4px">« — » : le site n\'apparaît pas pour ce mot cette semaine. Entre parenthèses : le changement depuis la semaine d\'avant (▲ = mieux placé).</div>';}
  function erreurs(e){
    var n=(e.liste||[]).length, col=n?'#b91c1c':'#15803d';
    var txt=e.plan_du_site_absent?'plan du site introuvable':(e.verifiees==null?'pas encore vérifié':'sur '+e.verifiees+' adresses vérifiées lundi (échantillon du plan du site)');
    var det=n?'<details><summary>voir les '+n+' adresses</summary>'+e.liste.map(function(x){return '<div class="mut">'+esc(x.code)+' — '+esc(x.url)+'</div>';}).join('')+'</details>':'';
    return '<div class="tile"><div class="tt">Pages en erreur</div><div class="big" style="color:'+col+'">'+(e.verifiees==null&&!n?'—':n)+'</div><div class="sm">'+txt+'</div>'+det+'</div>';}
  function actions(a){
    if(!a.length)return '<div class="mut">Aucune action cette semaine.</div>';
    var faites=a.filter(function(x){return x.statut==='faite';}), autres=a.filter(function(x){return x.statut!=='faite';});
    function ligne(x){var cls=x.statut==='faite'?'ok':'or';var lab=x.statut==='faite'&&x.fait_le?'faite le '+jour(x.fait_le):x.etiquette;return '<tr><td>'+esc(x.titre)+'</td><td><span class="pill '+cls+'">'+lab+'</span></td></tr>';}
    var visibles=autres.concat(faites.slice(-6).reverse()), reste=faites.length-Math.min(6,faites.length);
    return '<table><tr><th>Action</th><th>État</th></tr>'+visibles.map(ligne).join('')+'</table>'+(reste>0?'<details><summary>+ '+reste+' autres faites</summary><table>'+faites.slice(0,reste).map(ligne).join('')+'</table></details>':'');}
  function bloc(s){
    var gl=s.google&&s.google.relie, bl=s.bing&&s.bing.relie;
    var badge=(!gl&&!bl)?'<span class="badge">pas encore relié à Search Console ni à Bing</span>':(!gl?'<span class="badge">Search Console pas encore relié</span>':(!bl?'<span class="badge">Bing pas encore relié</span>':''));
    var note='';
    if(!gl)note+=(s.google&&s.google.raison?'Google : '+esc(s.google.raison)+'. ':'');
    if(!bl)note+=(s.bing&&s.bing.raison?'Bing : '+esc(s.bing.raison)+'. ':'');
    if(bl&&s.bing.depuis)note+='Bing garde les chiffres depuis le '+jour(s.bing.depuis)+' : sa courbe se remplit au fil des semaines.';
    return '<section class="site"><h2>'+esc(s.nom)+' <span class="url">'+esc(s.url)+'</span>'+badge+'</h2>'+(note?'<div class="note">'+note+'</div>':'')
     +'<div class="tiles">'+tuile('Clics',s,'clics')+tuile('Apparitions',s,'apparitions')+tuile('Position moyenne',s,'position',1,true)+erreurs(s.erreurs||{})+'</div>'
     +'<div class="two"><div class="card"><div class="ct">Tendance sur 3 mois (13 semaines)</div>'+courbe(s.google,'#1B3A6B','Google — apparitions par semaine')+courbe(s.bing,'#0f766e','Bing — apparitions par semaine')+'</div>'
     +'<div class="card"><div class="ct">Position des mots suivis</div>'+mots(s)+'</div></div>'
     +'<div class="card"><div class="ct">Actions de la semaine</div>'+actions(s.actions||[])+'</div></section>';}
  window.refRendre = function (el, d, cles, titre) {
    if (!document.getElementById('rf-css')) { var st=document.createElement('style'); st.id='rf-css'; st.textContent=CSS; document.head.appendChild(st); }
    if (!d || !d.sites) { el.innerHTML='<div class="rf"><div class="note">Données de référencement pas encore produites : elles arrivent avec le relevé du lundi, 5 h 45.</div></div>'; return; }
    var age=d.genere_le?Math.round((Date.now()-new Date(d.genere_le).getTime())/86400000):null;
    var h='<div class="rf"><h1>'+esc(titre)+'</h1><div class="sub">Semaine du '+jour(d.semaine.du)+' au '+jour(d.semaine.au)+' · mis à jour chaque lundi à 5 h 45 par le relevé · Google (Search Console) et Bing'
      +(d.genere_le?' · données du '+jour(d.genere_le.slice(0,10))+(age>8?' <b style="color:#b91c1c">(plus d\'une semaine : le relevé du lundi n\'est pas passé)</b>':''):'')+'</div>';
    cles.forEach(function(k){ if(d.sites[k]) h+=bloc(d.sites[k]); });
    el.innerHTML=h+'</div>';
  };
})();
