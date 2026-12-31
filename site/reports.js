// Switches between the start page, cards and tabs, and draws the charts in the Overview, Battery study, Back-test and History tabs.
{
const $=i=>document.getElementById(i),navs=[...document.querySelectorAll('.tabs')],baseTitle=document.title;
let curMain=null,startY=0;
// The hash is a tab name, or the id of a heading inside a tab.
const show=(init)=>{
if(curMain==='start')startY=scrollY;
const t=$(location.hash.slice(1)),m=t?.closest('main')||$('start');
for(const x of document.querySelectorAll('main'))x.hidden=x!==m;
// The first tab bar with a tab for this page shows. A .home link only leads up a level, so it doesn't count.
const nav=navs.find(n=>n.querySelector(`a[href="#${m.id}"]:not(.home)`));
for(const n of navs){n.hidden=n!==nav;for(const a of n.children){const on=a.hash==='#'+m.id;if(on){a.setAttribute('aria-current','page');n.scrollLeft=a.offsetLeft-90}else a.removeAttribute('aria-current')}}
const h1=m.querySelector('h1')?.textContent?.trim();
document.title=m.id==='start'||!h1?baseTitle:`${h1} — ${document.querySelector('.site .name')?.textContent||baseTitle}`;
if(t&&t!==m)t.scrollIntoView();else if(m.id==='start'&&!init)scrollTo(0,startY);else scrollTo(0,0);
if(!init&&curMain!==m.id){m.tabIndex=-1;m.focus({preventScroll:true})}
curMain=m.id};
addEventListener('hashchange',()=>show(false));show(true);

const bars=(id,rows,max)=>$(id).innerHTML=rows.map(([t,v,label,hot])=>`<div><span>${t}</span><b><i${hot?' class="hot"':''} style="width:${Math.max(.6,62*v/max)}%"></i><span>${label}</span></b></div>`).join('');
bars('cSize',[['Four hours of power for Hylte',.21,'0.21 GWh',1],['Largest Tesla site found, Memphis',2.8,'about 2.8 GWh'],['One week for Hylte',8.9,'8.9 GWh'],['Never paying above 2 kr, 2025 and 2026',33,'about 33 GWh']],33);
bars('cSpell',[['Up to 4 hours',265,'265 h, 19% (109 stretches)'],['5 to 8 hours',218,'218 h, 16% (37 stretches)'],['9 to 24 hours',258,'258 h, 18% (19 stretches)'],['Over 24 hours',655,'655 h, 47% (5 stretches)',1]],900);

// years to earn back the battery: size, low, high
const P=[['2 hours',6,7],['4 hours',7,9],['8 hours',10,13],['12 hours',13,17],['1 day',23,31],['2 days',37,51],['1 week',107,162]];
$('cPay').innerHTML=`<div class="life"><span></span><b><em style="left:${20/162*68}%">Longest Tesla warranty: 20 years</em></b></div>`+P.map(([t,a,b])=>`<div><span>${t}</span><b><u style="left:${20/162*68}%"></u><i${t==='4 hours'?' class="hot"':''} style="margin-inline-start:${a/162*68}%;width:${(b-a)/162*68}%"></i><span>${a}–${b}</span></b></div>`).join('');

// electricity produced in Sweden, TWh per year
const Y=[2001,2005,2010,2015,2020,2025],G=[['Hydropower','hydro',[78.4,72,66.8,74.8,71.9,66.9]],['Nuclear','nuclear',[69.2,69.8,55.6,54.3,47.3,44.8]],['Wind','wind',[.5,.9,3.5,16.3,27.5,39]]];
const line=()=>{const el=$('cGen'),W=el.clientWidth;if(!W)return;const h=300,x=v=>34+(v-2001)/24*(W-160),y=v=>270-v/80*250;
el.innerHTML=`<svg height="${h}" viewBox="0 0 ${W} ${h}">`+[0,20,40,60,80].map(v=>`<line x1="34" x2="${x(2025)}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="26" y="${y(v)+4}" text-anchor="end">${v}</text>`).join('')+Y.map(v=>`<text x="${x(v)}" y="294" text-anchor="middle">${v}</text>`).join('')+
G.map(([n,c,d])=>`<polyline fill="none" stroke="var(--${c})" stroke-width="3" points="${d.map((v,i)=>x(Y[i])+','+y(v)).join(' ')}"/>`+d.map((v,i)=>`<circle cx="${x(Y[i])}" cy="${y(v)}" r="5" fill="var(--${c})" stroke="var(--bg)" stroke-width="2"><title>${n} ${Y[i]}: ${v} TWh</title></circle>`).join('')+`<text class="b" x="${x(2025)+12}" y="${y(d[5])+4}">${n} ${Math.round(d[5])}</text>`).join('')+'</svg>'};
const genRo=new ResizeObserver(line);genRo.observe($('cGen'));

// Back-test: extra value of each 1 GWh park, million kr a year
bars('cExtra',[336, 286, 244, 208, 177, 147, 118, 88, 64, 47].map((v,i)=>['Park '+(i+1),v,v,v>=248]),336);
// Back-test: SE4 price by hour, without and with ten 2.8 GWh parks
const H=[[2.01, 1.98, 1.95, 1.91, 1.92, 1.97, 2.32, 2.73, 2.89, 2.79, 2.67, 2.59, 2.56, 2.63, 2.78, 3.03, 3.19, 3.26, 3.16, 2.98, 2.73, 2.42, 2.25, 2.02], [2.13, 2.11, 2.09, 2.06, 2.08, 2.11, 2.39, 2.63, 2.7, 2.69, 2.62, 2.58, 2.56, 2.59, 2.69, 2.8, 2.87, 2.91, 2.85, 2.78, 2.63, 2.42, 2.27, 2.1]],N=['Without parks','With ten parks'];
const hours=()=>{const el=$('cHours'),W=el.clientWidth;if(!W)return;const h=300,x=i=>34+i/23*(W-46),y=v=>266-v/3.5*246,path=d=>d.map((v,i)=>x(i)+','+y(v)).join(' ');
el.innerHTML=`<ul class="key"><li><i style="background:var(--ink);height:3px;vertical-align:middle"></i>${N[0]}</li><li><i style="background:var(--hot);height:3px;vertical-align:middle"></i>${N[1]}</li></ul><svg height="${h}" viewBox="0 0 ${W} ${h}" role="img" aria-label="Price by hour with and without parks">`+[0,1,2,3].map(v=>`<line x1="34" x2="${x(23)}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="26" y="${y(v)+4}" text-anchor="end">${v}</text>`).join('')+[0,6,12,18,23].map(i=>`<text x="${x(i)}" y="292" text-anchor="middle">${String(i).padStart(2,0)}</text>`).join('')+
`<line class="cur" y1="20" y2="266" stroke="var(--soft)" visibility="hidden"/>`+['ink','hot'].map((c,k)=>`<polyline fill="none" stroke="var(--${c})" stroke-width="2.5" stroke-linejoin="round" points="${path(H[k])}"/>`).join('')+`<text class="b" x="${x(17)}" y="${y(3.26)-10}" text-anchor="middle">3.26</text><text class="b" x="${x(17)}" y="${y(2.91)+20}" text-anchor="middle">2.91</text><text class="b" x="${x(3)}" y="${y(2.06)-10}" text-anchor="middle">2.06</text><text class="b" x="${x(3)}" y="${y(1.91)+20}" text-anchor="middle">1.91</text></svg><div class="tip" hidden></div>`;
const cur=el.querySelector('.cur'),tip=el.querySelector('.tip');
let ki=-1;const showAt=i=>{ki=i;cur.setAttribute('x1',x(i));cur.setAttribute('x2',x(i));cur.setAttribute('visibility','visible');tip.hidden=false;tip.innerHTML=`<b>${String(i).padStart(2,0)}:00</b><br>${N[0]} ${H[0][i].toFixed(2)} kr<br>${N[1]} ${H[1][i].toFixed(2)} kr`;tip.style.left=Math.max(0,Math.min(W-tip.offsetWidth,x(i)+12))+'px'};
const hide=()=>{cur.setAttribute('visibility','hidden');tip.hidden=true};
el.tabIndex=0;
el.onpointermove=el.onpointerdown=e=>{const r=el.getBoundingClientRect();showAt(Math.max(0,Math.min(23,Math.round((e.clientX-r.left-34)/(W-46)*23))))};
el.onkeydown=e=>{if(e.key==='ArrowRight'){e.preventDefault();showAt(Math.min(23,ki<0?0:ki+1))}else if(e.key==='ArrowLeft'){e.preventDefault();showAt(Math.max(0,ki<0?23:ki-1))}else if(e.key==='Escape')hide()};
el.onpointerleave=el.onblur=hide};
const hoursRo=new ResizeObserver(hours);hoursRo.observe($('cHours'));
}
