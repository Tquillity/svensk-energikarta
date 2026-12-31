// Draws the "Heavy users in SE4" tab. Tab switching lives in index.html. Data: se4-users.json, se4-cities.json, se4-kommuner.json.
{
const $=i=>document.getElementById(i),esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),safeUrl=u=>/^https?:\/\//i.test(u||'')?esc(u):'#',n0=x=>Math.round(x).toLocaleString('en-GB');
const kind={m:'Reported',p:'Permit or older report',e:'Estimate'};
const get=async f=>{const r=await fetch(f);if(!r.ok)throw Error(f);return r.json()};
let loaded=false;
const loadUsers=()=>{if(loaded)return;loaded=true;(async()=>{
const [U,C,K]=await Promise.all(['se4-users.json','se4-cities.json','se4-kommuner.json'].map(get));
const max=U[0].use,W=1000,H=+$('umap').dataset.h;
// a site counts as self-supplied when it buys under a fifth of what it uses
const own=u=>u.buy!=null&&u.buy<u.use*.2,R=u=>9+46*Math.sqrt(u.use/max);
$('umap').innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="group" aria-label="Map of southern Sweden with the 20 sites marked by size"><defs><pattern id="hatch" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="12" height="12" fill="var(--bg)"/><rect width="6" height="12" fill="var(--night)"/></pattern></defs>`+K.map(k=>`<path class="${esc(k.z)}" d="${esc(k.d)}"><title>${esc(k.n)}</title></path>`).join('')+U.map((u,i)=>`<g class="m${own(u)?' own':''}" data-i="${i}" tabindex="0" role="button" aria-label="${i+1}. ${esc(u.n)}, ${n0(u.use)} GWh"><title>${esc(u.n)}, ${n0(u.use)} GWh</title><circle cx="${+u.xy[0]}" cy="${+u.xy[1]}" r="${R(u)}"/><text x="${+u.xy[0]}" y="${+u.xy[1]+8}">${i+1}</text></g>`).join('')+'</svg>';
$('ulist').innerHTML=U.map((u,i)=>{const w=v=>90*v/max+'%',b=u.buy==null?`<i class="k-na" style="width:${w(u.use)}"></i>`:`<i class="k-buy" style="width:${w(u.buy)}"></i><i class="k-own" style="width:${w(u.use-u.buy)}"></i>`;
return `<li class="u" data-i="${i}" tabindex="0"><b>${i+1}</b><span><b>${esc(u.n)}</b>, ${esc(u.place)}</span><span class="val">${u.basis==='e'?'about ':''}${n0(u.use)} <small>GWh</small></span><span class="bars">${b}</span><p>${esc(u.sector)}. ${u.buy==null?'':u.buy===u.use?'All bought from the grid. ':`Buys ${n0(u.buy)} GWh, ${n0(u.buy/8.76)} MW on average. `}${esc(u.note)} <span class="tag">${kind[u.basis]}, ${esc(u.year)}:</span> <a href="${safeUrl(u.url)}">${esc(u.src)}</a></p></li>`}).join('');
const pick=(i,go)=>{for(const e of document.querySelectorAll('#users [data-i]'))e.classList.toggle('on',e.dataset.i===i);if(go)document.querySelector(`#ulist [data-i="${i}"]`).scrollIntoView({block:'nearest'})};
$('umap').onclick=e=>{const m=e.target.closest('.m');if(m)pick(m.dataset.i,true)};
$('umap').onkeydown=e=>{if(e.key==='Enter'||e.key===' '){const m=e.target.closest('.m');if(m){e.preventDefault();pick(m.dataset.i,true)}}};
$('umap').onpointerover=e=>{const m=e.target.closest('.m');if(m&&e.pointerType==='mouse')pick(m.dataset.i)};
$('ulist').onclick=e=>{const m=e.target.closest('.u');if(m&&!e.target.closest('a'))pick(m.dataset.i)};
$('ulist').onkeydown=e=>{if(e.key==='Enter'||e.key===' '){const m=e.target.closest('.u');if(m&&!e.target.closest('a')){e.preventDefault();pick(m.dataset.i)}}};
$('ulist').onpointerover=e=>{const m=e.target.closest('.u');if(m&&e.pointerType==='mouse')pick(m.dataset.i)};
const cm=C[0].total;
$('cities').innerHTML=C.map(c=>`<div class="city"><b>${esc(c.n)}</b><span class="bars"><i class="k-buy" style="width:${68*c.ind/cm}%"></i><i class="k-na" style="width:${68*(c.total-c.ind)/cm}%"></i><span>${n0(c.total)} GWh</span></span></div>`).join('');
})().catch(()=>{loaded=false;$('ulist').textContent='The list could not be loaded. Reload the page to try again.'})};
// Lazy-load the three SE4 JSON files only when the #users page is opened.
const maybeLoad=()=>{if(!$('users').hidden)loadUsers()};
addEventListener('hashchange',maybeLoad);maybeLoad();
}
