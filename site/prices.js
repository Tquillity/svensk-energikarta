// The Prices tab: hourly prices and energy sources, read from the se*.csv files.
{
const $=i=>document.getElementById(i),H=36e5,T0=Date.UTC(2024,11,31,23),N=['hydro','nuclear','wind','solar','thermal','other'],
L={hydro:'Hydro',nuclear:'Nuclear',wind:'Wind',solar:'Solar',thermal:'Thermal',other:'Storage and other'},M='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' '),
where={se1:'SE1 (Luleå)',se2:'SE2 (Sundsvall)',se3:'SE3 (Stockholm)',se4:'SE4 (Malmö)'};
let S={area:'se4',year:2026,season:'all',scope:'area',date:'2026-11-16'};const D={},tips={};
const hh=h=>String(h).padStart(2,'0')+':00',avg=a=>a.length?a.reduce((x,y)=>x+y,0)/a.length:NaN,f0=x=>Math.round(x).toLocaleString('en-GB'),
lastSun=(y,m)=>{const d=new Date(Date.UTC(y,m+1,0,1));return d-d.getUTCDay()*864e5};
const dst={};for(const y of[2025,2026])dst[y]=[lastSun(y,2),lastSun(y,9)];
const local=i=>{const t=T0+i*H,y=new Date(t+H).getUTCFullYear(),s=dst[y],o=s&&t>=s[0]&&t<s[1]?2:1,d=new Date(t+o*H);return{y:d.getUTCFullYear(),m:d.getUTCMonth(),h:d.getUTCHours(),k:d.toISOString().slice(0,10),o}};
async function load(a){if(D[a])return D[a];const r=await fetch(a+'.csv');if(!r.ok)throw Error(a);const x=(await r.text()).trim().split('\n').slice(1);
return D[a]=x.map((l,i)=>{const c=l.split(','),g=c[1]===''?null:c.slice(1,7).map(Number);return{...local(i),p:+c[0],g,c:g?+c[7]:null}})}
const season=r=>S.season==='all'||(S.season==='winter'?[11,0,1]:[5,6,7]).includes(r.m),night=h=>h>=22||h<6;
function seg(id,opts){$(id).innerHTML=opts.map(([v,t])=>`<button type="button" data-v="${v}">${t}</button>`).join('');$(id).onclick=e=>{const b=e.target.closest('button');if(!b)return;S[id]=id==='year'?+b.dataset.v:b.dataset.v;if(id==='year')S.date=S.year+S.date.slice(4);if(S.date>'2026-12-27')S.date='2026-12-27';draw()}}
seg('area',[['se1','SE1'],['se2','SE2'],['se3','SE3'],['se4','SE4']]);seg('year',[[2025,'2025'],[2026,'2026']]);seg('season',[['all','All year'],['winter','Winter'],['summer','Summer']]);seg('scope',[['area','This area'],['all','All of Sweden']]);
const step=m=>{const p=10**Math.floor(Math.log10(m/4||1));return[1,2,5,10].map(k=>k*p).find(k=>m/k<=5)};
// n equal columns; ser(i) html for marks comes from body(); tip(i) returns tooltip lines
function plot(id,{n,lo=0,hi,h=300,lab,body,tip,all,left=40,fmt=f0}){const el=$(id),W=el.clientWidth;if(!W)return;const st=step(hi-lo),a=Math.floor(lo/st)*st,b=Math.ceil(hi/st)*st,cw=(W-left-6)/n,x=i=>left+cw*i,y=v=>12+(h-40)*(1-(v-a)/(b-a));let s='';
for(let v=a;v<=b+1e-9;v+=st)s+=`<line x1="${left}" x2="${W-6}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"${v===0?' style="stroke:var(--soft)"':''}/><text x="${left-7}" y="${y(v)+4}" text-anchor="end">${fmt(v)}</text>`;
const sk=all?1:W<520&&n>12?6:n>12?3:1;for(let i=0;i<n;i+=sk)s+=`<text x="${x(i)+cw/2}" y="${h-6}" text-anchor="middle">${lab(i)}</text>`;
const bd=body(x,y,cw,W);el.innerHTML=`<svg height="${h}" viewBox="0 0 ${W} ${h}">${bd.under||''}${s}${bd.over}<line class="x" y1="12" y2="${h-28}" stroke="var(--ink)" visibility="hidden"/></svg><div class="tip" hidden></div>`;
const t=el.querySelector('.tip'),xl=el.querySelector('.x');const off=()=>{t.hidden=true;xl.setAttribute('visibility','hidden')};
el.onpointermove=el.onpointerdown=e=>{const i=Math.floor((e.clientX-el.getBoundingClientRect().left-left)/cw);if(i<0||i>=n)return off();t.innerHTML=tip(i);t.hidden=false;const c=x(i)+cw/2;xl.setAttribute('x1',c);xl.setAttribute('x2',c);xl.setAttribute('visibility','visible');t.style.left=Math.max(0,Math.min(W-t.offsetWidth,c>W/2?c-t.offsetWidth-10:c+10))+'px'};el.onpointerleave=off}
const bar=(x,y,w,v,c)=>{const a=y(0),b=y(v);return`<rect x="${x+1}" width="${Math.max(1,w-2)}" y="${Math.min(a,b)}" height="${Math.max(1,Math.abs(a-b))}" rx="2" fill="${c}"/>`};
let tick=0;
async function draw(){const me=++tick;for(const id of['area','year','season','scope'])for(const b of $(id).children)b.setAttribute('aria-pressed',b.dataset.v===String(S[id]));
let R,all;try{R=await load(S.area);if(S.scope==='all')all=await Promise.all(['se1','se2','se3','se4'].map(load))}catch(e){$('figs').textContent='The price data could not be loaded. Reload the page to try again.';return}
if(me!==tick)return;const Y=R.filter(r=>r.y===S.year),F=Y.filter(season),by=y=>{const b=Array.from({length:24},()=>[]);for(const r of R)if(r.y===y&&season(r))b[r.h].push(r.p);return b.map(avg)},P={2025:by(2025),2026:by(2026)},c=P[S.year],mn=c.indexOf(Math.min(...c)),mx=c.indexOf(Math.max(...c));
$('figs').innerHTML=[['Night average, 22 to 06',avg(F.filter(r=>night(r.h)).map(r=>r.p))],['Day average, 06 to 22',avg(F.filter(r=>!night(r.h)).map(r=>r.p))],['Cheapest hour starts '+hh(mn),c[mn]],['Dearest hour starts '+hh(mx),c[mx]]].map(([t,v])=>`<div><dt>${t}</dt><dd>${f0(v)} <small>öre</small></dd></div>`).join('');
plot('cPrice',{n:24,lo:Math.min(0,...P[2025],...P[2026]),hi:Math.max(...P[2025],...P[2026]),lab:hh,tip:i=>`<b>${hh(i)} to ${hh((i+1)%24)}</b><br>2026: ${f0(P[2026][i])} öre<br>2025: ${f0(P[2025][i])} öre`,body(x,y,w,W){const ln=(d,k)=>`<polyline fill="none" stroke="${k}" stroke-width="3" stroke-linejoin="round" points="${d.map((v,i)=>x(i)+w/2+','+y(v)).join(' ')}"/>`,at=yr=>`<text class="b" x="${x(13)+w/2}" y="${y(P[yr][13])-12}" text-anchor="middle">${yr}</text>`;
return{under:`<rect x="${x(0)}" width="${w*6}" y="12" height="260" fill="var(--night)"/><rect x="${x(22)}" width="${w*2}" y="12" height="260" fill="var(--night)"/>`,over:ln(P[2025],'var(--old)')+ln(P[2026],'var(--hot)')+at(2025)+at(2026)}}});
// mix
const sum=()=>Array.from({length:24},()=>[0,0,0,0,0,0]),G=sum();let prod=0,use=0;for(const q of(S.scope==='all'?all:[R]))for(const r of q)if(r.y===S.year&&season(r)&&r.g){r.g.forEach((v,i)=>{G[r.h][i]+=v;prod+=v});use+=r.c}
const pc=G.map(g=>{const t=g.reduce((a,b)=>a+b);return g.map(v=>100*v/t)}),nm=S.scope==='all'?'Sweden as a whole':where[S.area],q=100*prod/use;
$('mixN').textContent=`Share of electricity produced in ${nm} in ${S.year}${S.season==='all'?'':', '+S.season+' months'}. `+(q<100?`The area made ${f0(q)}% of what it used; the rest came in from neighbouring areas and countries.`:`It made ${f0(q)}% of what it used and sent the surplus elsewhere.`);
$('key').innerHTML=N.map(k=>`<li><i style="background:var(--${k})"></i>${L[k]}</li>`).join('');
plot('cMix',{n:24,hi:100,lab:hh,fmt:v=>v+'%',left:46,tip:i=>`<b>${hh(i)} to ${hh((i+1)%24)}</b><br>`+N.map((k,j)=>`${L[k]}: ${pc[i][j].toFixed(1)}%`).join('<br>'),body(x,y,w){let o='';pc.forEach((p,i)=>{let a=0;p.forEach((v,j)=>{const h=y(a)-y(a+v);if(h>.6)o+=`<rect x="${x(i)+1}" width="${w-2}" y="${y(a+v)+(h>3?1:0)}" height="${h>3?h-2:h}" fill="var(--${N[j]})"/>`;a+=v})});return{over:o}}});
const grp=f=>{const g=[0,0,0,0,0,0];G.forEach((r,h)=>f(h)&&r.forEach((v,i)=>g[i]+=v));const t=g.reduce((a,b)=>a+b);return g.map(v=>(100*v/t).toFixed(1)+'%')};
$('mixT').innerHTML=`<thead><tr><th></th>${N.map(k=>`<th>${L[k]}</th>`).join('')}</tr></thead><tbody>${[['Night',night],['Day',h=>!night(h)],['All hours',()=>true]].map(([t,f])=>`<tr><td>${t}</td>${grp(f).map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody>`;
// batteries
const days={};for(const r of Y)(days[r.k]??=[]).push(r.p);const gm=M.map(()=>[]);for(const k in days){const d=days[k].sort((a,b)=>a-b);gm[+k.slice(5,7)-1].push(avg(d.slice(-4))-avg(d.slice(0,4)))}
const gv=gm.map(avg),ga=avg(gm.flat());$('gapH').textContent=`Average daily gap in ${S.year}: ${f0(ga)} öre per kWh`;
plot('cGap',{n:12,hi:Math.max(...gv),h:250,lab:i=>$('cGap').clientWidth<480?M[i][0]:M[i],tip:i=>`<b>${M[i]} ${S.year}</b><br>${f0(gv[i])} öre gap`,body:(x,y,w)=>({over:gv.map((v,i)=>bar(x(i),y,w,v,'var(--hot)')).join('')})});
const B=[['1 to 4 hours',4],['5 to 12 hours',12],['13 to 24 hours',24],['Over 24 hours',1e9]].map(b=>[...b,0]);let run=0;for(const r of[...Y,{p:0}]){if(r.p>200)run++;else if(run){B.find(b=>run<=b[1])[2]+=run;run=0}}
const tot=B.reduce((a,b)=>a+b[2],0),bm=Math.max(1,...B.map(b=>b[2]));$('runH').textContent=tot?`${f0(tot)} hours above 2 kr in ${S.year}, ${f0(100*B[0][2]/tot)}% of them in spells of 4 hours or less`:`No hours above 2 kr in ${S.year}`;
$('runs').innerHTML=B.map(b=>`<div><span>${b[0]}</span><b><i style="width:${70*b[2]/bm}%"></i>${f0(b[2])} h</b></div>`).join('');
// long stretch, always SE4
const E4=await load('se4');if(me!==tick)return;const dd={};for(const r of E4)(dd[r.k]??=[]).push(r.p);const ks=Object.keys(dd),av=k=>avg(dd[k]),lk=ks.filter(k=>k>='2026-10-01'),dn=k=>+k.slice(8)+' '+M[+k.slice(5,7)-1];
plot('cLong',{n:lk.length,hi:Math.max(...lk.map(av)),h:280,lab:i=>{const k=lk[i];return k.endsWith('-01')?dn(k):''},all:true,tip:i=>`<b>${dn(lk[i])}</b><br>Average ${f0(av(lk[i]))} öre<br>${f0(Math.min(...dd[lk[i]]))} to ${f0(Math.max(...dd[lk[i]]))} öre`,body:(x,y,w)=>({over:lk.map((k,i)=>`<rect x="${x(i)+w*.1}" width="${w*.8}" y="${y(av(k))}" height="${Math.max(1,y(0)-y(av(k)))}" fill="var(--${k>='2026-10-28'&&k<='2026-12-23'?'hot':'other'})"/>`).join('')})});
const wk=[];for(let i=ks.findIndex(k=>new Date(k+'T12:00Z').getUTCDay()===1);i+7<=ks.length;i+=7){const q=ks.slice(i,i+7),a=q.flatMap(k=>dd[k]),e=(f)=>avg(q.map(k=>avg(f(dd[k].slice().sort((a,b)=>a-b)))));wk.push([dn(q[0])+' to '+dn(q[6])+' '+q[6].slice(0,4),avg(a),e(d=>d.slice(0,4)),e(d=>d.slice(-4)),Math.max(...a),a.filter(v=>v>200).length])}
$('longT').innerHTML='<thead><tr><th>Week</th><th>Average</th><th>Cheapest</th><th>Dearest</th><th>Peak hour</th><th>Hours above 2 kr</th></tr></thead><tbody>'+wk.sort((a,b)=>b[1]-a[1]).slice(0,8).map(w=>`<tr><td>${w[0]}</td>${w.slice(1,5).map(v=>`<td>${f0(v)}</td>`).join('')}<td>${w[5]} of 168</td></tr>`).join('')+'</tbody>';
// wind
const W=F.filter(r=>r.g).sort((a,b)=>a.g[2]-b.g[2]),k4=W.length/4,wq=[0,1,2,3].map(i=>avg(W.slice(Math.round(i*k4),Math.round((i+1)*k4)).map(r=>r.p))),wm=Math.max(...wq);
$('windN').textContent=`Average price in ${where[S.area]}, ${S.year}${S.season==='all'?'':', '+S.season+' months'}, with hours split into four equal groups by how much wind power the area produced.`;
$('windR').innerHTML=['Least wind','Below middle','Above middle','Most wind'].map((t,i)=>`<div><span>${t}</span><b><i style="width:${Math.max(0,68*wq[i]/wm)}%"></i>${f0(wq[i])} öre</b></div>`).join('');
// day
$('date').value=S.date;$('prev').disabled=S.date<='2025-01-01';$('next').disabled=S.date>='2026-12-27';const Q=R.filter(r=>r.k===S.date),ps=Q.map(r=>r.p);
const zone=r=>hh(r.h)+(Q.filter(z=>z.h===r.h).length>1?(r.o===2?' (summer)':' (winter)'):'');
plot('cDay',{n:Q.length,lo:Math.min(0,...ps),hi:Math.max(10,...ps),h:250,lab:i=>hh(Q[i].h),tip:i=>`<b>${zone(Q[i])}</b><br>${Q[i].p.toFixed(1)} öre`+(Q[i].g?'<br>'+N.map((k,j)=>[L[k],100*Q[i].g[j]/Q[i].g.reduce((a,b)=>a+b)]).filter(z=>z[1]>=.5).map(z=>`${z[0]}: ${f0(z[1])}%`).join('<br>'):''),body:(x,y,w)=>({over:ps.map((v,i)=>bar(x(i),y,w,v,'var(--hot)')).join('')})});
$('dayN').textContent=`${where[S.area]}, öre per kWh. Day average ${f0(avg(ps))}, from ${f0(Math.min(...ps))} to ${f0(Math.max(...ps))}.`+(Q[0].g?'':' Production figures for this day are not published yet.');
$('dayT').innerHTML=`<thead><tr><th>Hour</th><th>Öre/kWh</th>${N.map(k=>`<th>${L[k]}</th>`).join('')}<th>Produced, MWh</th><th>Used, MWh</th></tr></thead><tbody>${Q.map(r=>{const t=r.g&&r.g.reduce((a,b)=>a+b);return`<tr><td>${zone(r)}</td><td>${r.p.toFixed(1)}</td>${N.map((k,j)=>`<td>${t?f0(100*r.g[j]/t)+'%':'–'}</td>`).join('')}<td>${t?f0(t):'–'}</td><td>${r.c?f0(r.c):'–'}</td></tr>`}).join('')}</tbody>`}
const move=n=>{const d=new Date(S.date+'T12:00Z');d.setUTCDate(d.getUTCDate()+n);S.date=d.toISOString().slice(0,10);draw()};
$('prev').onclick=()=>move(-1);$('next').onclick=()=>move(1);$('date').onchange=e=>{const v=e.target.value;if(v>='2025-01-01'&&v<='2026-12-27'){S.date=v;draw()}else e.target.value=S.date};
let w0=0;const ro=new ResizeObserver(()=>{const w=$('cPrice').clientWidth;if(w!==w0){w0=w;draw()}});
const start=d=>{if(d&&d.area)S={...S,...d};ro.observe($('prices'))};start();
}
