// Ett sökfält i stället för två rullistor: skriv "xc60" eller "fox" och tryck på träffen. Rullistorna ligger kvar dolda och bär värdet.
// sokval(rad, {items, etikett, exempel}) där items() ger [{m: märke, n: modell, v: värde}] eller ett löfte om det.
(function(){
var VANLIGA=['Volvo','Volkswagen','Toyota','Kia','Tesla','BMW','Audi','Skoda','Mercedes-Benz','Ford'],nr=0;
function norm(s){return String(s).toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,' ').trim()}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
window.sokval=function(rad,o){
 var sel=rad.querySelectorAll('select'),mk=sel[0],mo=sel[1],form=rad.closest('form'),id='sokval'+(++nr),L=[],T=[],i=-1,kor=0,vald=false;
 mk.parentNode.hidden=mo.parentNode.hidden=true;rad.classList.add('soks');
 var d=document.createElement('div');d.className='kfalt';
 d.innerHTML='<label for="'+id+'"></label><input id="'+id+'" type="text" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" role="combobox" aria-expanded="false" aria-autocomplete="list" aria-controls="'+id+'l"><ul id="'+id+'l" class="klista" role="listbox" hidden></ul>';
 rad.prepend(d);var lab=d.querySelector('label'),inp=d.querySelector('input'),ul=d.querySelector('ul');
 function namn(x){return norm(x.n).indexOf(norm(x.m))===0?x.n:x.m+' '+x.n}
 function hamta(){var k=++kor;return Promise.resolve(o.items()).then(function(r){if(k!==kor)return;L=(r||[]).map(function(x){var t=namn(x);return{m:x.m,n:x.n,v:x.v,t:t,q:norm(x.m+' '+x.n),q2:norm(x.m+' '+x.n).replace(/ /g,''),qn:norm(x.n)}});if(document.activeElement===inp&&!ul.hidden)visa()})}
 function stang(){ul.hidden=true;inp.setAttribute('aria-expanded','false');inp.removeAttribute('aria-activedescendant');i=-1}
 function visa(){
  var q=norm(inp.value),ord=q.split(' ').filter(Boolean),ihop=q.replace(/ /g,'');
  if(!q){var M=[];L.forEach(function(x){if(M.indexOf(x.m)<0)M.push(x.m)});M.sort(function(a,b){return a.localeCompare(b,'sv')});
   var topp=o.bil?VANLIGA.filter(function(m){return M.indexOf(m)>=0}):[];T=topp.concat(M.filter(function(m){return topp.indexOf(m)<0})).map(function(m){return{marke:m,t:m}})}
  else{T=L.filter(function(x){return ord.every(function(w){return x.q.indexOf(w)>=0})||x.q2.indexOf(ihop)>=0});
   var p=function(x){return x.qn===q||x.q===q?0:x.qn.indexOf(q)===0||x.q.indexOf(q)===0?1:(' '+x.q).indexOf(' '+q)>=0?2:3};
   T=T.map(function(x,k){return[p(x),o.bil?(VANLIGA.indexOf(x.m)+1||99):0,k,x]}).sort(function(a,b){return a[0]-b[0]||a[1]-b[1]||a[2]-b[2]}).map(function(x){return x[3]}).slice(0,80)}
  // Ingen exakt träff: visa det närmaste, till exempel YOYO när någon skriver yoyo2.
  var nara=false;if(q&&!T.length){var bitar=q.replace(/([a-z])(\d)/g,'$1 $2').split(' ').filter(function(w){return w.length>2});T=L.filter(function(x){return bitar.some(function(w){return(' '+x.q).indexOf(' '+w)>=0})}).slice(0,40);nara=T.length>0}
  i=-1;ul.innerHTML=(nara?'<li class="tom">Ingen exakt träff. Det här ligger närmast:</li>':'')+(T.length?T.map(function(x,k){return'<li role="option" id="'+ul.id+k+'" data-k="'+k+'">'+esc(x.t)+(x.marke?'<small class="vidare">Visa modeller</small>':'')+'</li>'}).join(''):'<li class="tom">'+(L.length?'Ingen träff. Prova att bara skriva märket.':'Hämtar listan…')+'</li>');
  ul.hidden=false;ul.scrollTop=0;inp.setAttribute('aria-expanded','true')}
 function satt(m,n,v){mk.replaceChildren(new Option(m,m));mo.replaceChildren(new Option(n,v));mo.disabled=!v;vald=!!v;mo.dispatchEvent(new Event('change',{bubbles:true}))}
 function valj(x){if(x.marke){inp.value=x.marke+' ';inp.focus();visa();return false}inp.value=x.t;satt(x.m,x.n,x.v);stang();return true}
 inp.addEventListener('focus',function(){if(vald)inp.select();visa();
  // På telefonen täcker tangentbordet halva skärmen: flytta upp fältet så att träffarna syns.
  if(innerWidth<700)setTimeout(function(){if(document.activeElement===inp)d.scrollIntoView({block:'start',behavior:'smooth'})},250)});
 inp.addEventListener('click',function(){if(ul.hidden)visa()});
 inp.addEventListener('input',function(){if(vald)satt('','','');visa()});
 inp.addEventListener('keydown',function(e){
  if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();if(ul.hidden)visa();if(!T.length)return;i=Math.max(0,Math.min(T.length-1,i+(e.key==='ArrowDown'?1:-1)));
   ul.querySelectorAll('[data-k]').forEach(function(x,k){x.classList.toggle('akt',k===i);x.setAttribute('aria-selected',k===i)});var a=ul.querySelector('[data-k="'+i+'"]');a.scrollIntoView({block:'nearest'});inp.setAttribute('aria-activedescendant',a.id)}
  else if(e.key==='Enter'&&!vald){e.preventDefault();if(!ul.hidden&&T.length&&(i>=0||norm(inp.value)&&!ul.querySelector('.tom')))valj(T[Math.max(0,i)])}
  else if(e.key==='Escape')stang()});
 ul.addEventListener('mousedown',function(e){e.preventDefault()});
 ul.addEventListener('click',function(e){var li=e.target.closest('[data-k]');if(li&&valj(T[+li.dataset.k]))inp.blur()});
 inp.addEventListener('blur',stang);
 // Skrivet men inte valt: en enda träff räcker, annars visas listan igen.
 form.addEventListener('submit',function(e){if(rad.hidden||vald)return;var q=norm(inp.value);if(q){visa();if(T.length===1&&!T[0].marke&&!ul.querySelector('.tom')){valj(T[0]);return}var ex=T.filter(function(x){return norm(x.t)===q});if(ex.length===1){valj(ex[0]);return}}
  e.preventDefault();e.stopImmediatePropagation();var f=form.querySelector('.valfel');if(f)f.textContent=q?'Tryck på er modell i listan.':'Skriv er modell först.';inp.focus();if(ul.hidden)visa()},true);
 function byt(){lab.textContent=typeof o.etikett==='function'?o.etikett():o.etikett;inp.placeholder=typeof o.exempel==='function'?o.exempel():o.exempel;inp.value='';vald=false;L=[];stang();return hamta()}
 byt();return{byt:byt}};
})();
