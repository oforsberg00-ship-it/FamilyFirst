// Väljaren "Vagn och babyskydd": vad har ni, märke, modell. Används på startsidan och på passar/.
(function(){
var f=document.getElementById('valjare');if(!f)return;
var bas=f.dataset.bas||'',mk=f.querySelector('[name=marke]'),mo=f.querySelector('[name=modell]'),kn=f.querySelector('.btn'),tva=document.getElementById('hemForm'),D;
var lagen=f.querySelector('.harval'),rad=f.querySelector('.bilval'),inget=document.getElementById('valjInget'),L={vagn:['Se babyskydd som passar','passar/'],skydd:['Se vagnar som passar','babyskydd/']};
function typ(){return f.querySelector('[name=har]:checked').value}
function opt(t,v){var o=document.createElement('option');o.textContent=t;o.value=v;return o}
function fel(t){f.querySelector('.valfel').textContent=t||''}
function modeller(){var r=D&&D[typ()][mk.value];mo.textContent='';mo.append(opt('Välj modell',''));mo.disabled=!r;if(r){r.forEach(function(x){mo.append(opt(x[0],x[1]))});if(r.length===1)mo.selectedIndex=1}}
function marken(){mk.textContent='';mk.append(opt('Välj märke',''));if(D)Object.keys(D[typ()]).forEach(function(m){mk.append(opt(m,m))});modeller()}
function lista(){var g=D&&D[typ()];return g?Object.keys(g).flatMap(function(m){return g[m].map(function(x){return{m:m,n:x[0],v:x[1]}})}):[]}
var sok=window.sokval&&sokval(rad,{items:lista,etikett:function(){return typ()==='skydd'?'Ert babyskydd':'Er barnvagn'},exempel:function(){return typ()==='skydd'?'Sök, t.ex. Cloud T':'Sök, t.ex. Bugaboo Fox'}});
function byt(){var t=typ(),b=!L[t];fel();rad.hidden=b;if(tva)tva.hidden=t!=='bada';inget.hidden=t!=='inget';if(!b){kn.textContent=L[t][0];marken();if(sok)sok.byt()}f.dispatchEvent(new CustomEvent('valjbyte',{bubbles:true,detail:t}))}
lagen.addEventListener('change',byt);
mk.addEventListener('change',function(){fel();modeller()});mo.addEventListener('change',function(){fel()});
f.addEventListener('submit',function(e){e.preventDefault();var t=typ();if(!L[t])return;if(!mo.value){fel(mk.value?'Välj modell också.':'Välj märke och modell först.');(mk.value?mo:mk).focus();return}location.href=bas+L[t][1]+mo.value+'/'});
fetch(bas+'vagnval.json').then(function(r){return r.json()}).then(function(j){D=j;if(L[typ()]){marken();if(sok)sok.byt()}},function(){fel('Listan kunde inte hämtas. Ladda om sidan.')});
byt();
})();
