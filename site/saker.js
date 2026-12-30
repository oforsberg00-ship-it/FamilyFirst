// Mina saker: listan ligger bara i besökarens egen webbläsare. Används av knappen "Jag har den här" och av sidan mina-saker/.
// En sak är {t, id} där t är v (vagn), s (babyskydd), t (bilbarnstol) eller b (bil). Bilen har även årsmodell: {t:'b', id:'volvo/xc60', y:2021}.
(function(){
var NYCKEL='oobilo-mina-saker',bas=(document.currentScript&&document.currentScript.src||'').replace(/saker\.js.*$/,'');
var minne=null; // om webbläsaren inte låter oss spara finns listan kvar tills fliken stängs
function giltig(x){return x&&/^[vstb]$/.test(x.t)&&(x.t==='b'?/^[a-z0-9-]+\/[a-z0-9-]+$/:/^[a-z0-9-]+$/).test(x.id)}
function las(){var o=null;try{o=JSON.parse(localStorage.getItem(NYCKEL)||'null')}catch(e){}o=minne||o||{};
 return{saker:(Array.isArray(o.saker)?o.saker:[]).filter(giltig),barn:o.barn&&+o.barn.cm>0?{cm:+o.barn.cm,d:String(o.barn.d||'')}:null}}
function spara(o){try{localStorage.setItem(NYCKEL,JSON.stringify(o));minne=null;if(o.saker.length&&navigator.storage&&navigator.storage.persist)navigator.storage.persist().catch(function(){});return true}catch(e){minne=o;return false}finally{marke()}}
function har(t,id){return las().saker.some(function(x){return x.t===t&&x.id===id})}
function lagg(t,id,y){var o=las();if(o.saker.some(function(x){return x.t===t&&x.id===id&&(!y||x.y===y)}))return true;
 var x={t:t,id:id};if(y)x.y=y;o.saker.push(x);rakna('lagt-till-'+{v:'vagn',s:'babyskydd',t:'stol',b:'bil'}[t]);return spara(o)}
// Räknar bara att knappen användes, aldrig vilken sak det gäller.
function rakna(vad){try{window.goatcounter&&goatcounter.count&&goatcounter.count({path:'mina-saker-'+vad,title:'Mina saker',event:true})}catch(e){}}
function marke(){var n=las().saker.length;document.querySelectorAll('a[href$="mina-saker/"]').forEach(function(a){if(!a.closest('header'))return;a.textContent='Mina saker'+(n?' ('+n+')':'')});
 var h=document.getElementById('msHem');if(h&&n){h.querySelector('.kp').textContent=n===1?'Ni har sparat en sak. Se vad som passar till den.':'Ni har sparat '+n+' saker. Se vad som passar och vad som är dags att byta.';h.querySelector('.kl').textContent='Öppna'}}
window.MinaSaker={las:las,spara:spara,har:har,lagg:lagg,rakna:rakna,giltig:giltig};
document.querySelectorAll('.sparsak').forEach(function(p){
 var b=p.querySelector('button'),L=p.dataset.sak.split(' ').map(function(x){return{t:x[0],id:x.slice(2)}});
 function rita(){if(L.every(function(x){return har(x.t,x.id)}))p.innerHTML='<span><b>Sparad i Mina saker.</b> <a href="'+bas+'mina-saker/">Öppna listan</a></span>'}
 b.addEventListener('click',function(){L.forEach(function(x){lagg(x.t,x.id)});rita();var a=p.querySelector('a');if(a)a.focus()});rita()});
marke();
})();
