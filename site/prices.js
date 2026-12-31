// The Prices tab: hourly prices and energy sources, read from the averages in prices.json.
// The hours of a single day come straight from elprisetjustnu.se, and only after the reader asks for them.
{
const $=i=>document.getElementById(i),N=['hydro','nuclear','wind','solar','thermal','other'],
L={hydro:'Hydro',nuclear:'Nuclear',wind:'Wind',solar:'Solar',thermal:'Thermal',other:'Storage and other'},M='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' '),
where={se1:'SE1 (Luleå)',se2:'SE2 (Sundsvall)',se3:'SE3 (Stockholm)',se4:'SE4 (Malmö)'};
let S={area:'se4',year:2026,season:'all',scope:'area',date:'2026-11-16'};let D,hours=false,maxDate='2026-12-27';const got={};const hh=h=>String(h).padStart(2,'0')+':00',avg=a=>a.length?a.reduce((x,y)=>x+y,0)/a.length:NaN,f0=x=>Math.round(x).toLocaleString('en-GB'),
dn=k=>+k.slice(8)+' '+M[+k.slice(5,7)-1],get=async(u,ms=15000)=>{const ac=new AbortController(),tm=setTimeout(()=>ac.abort(),ms);try{const r=await fetch(u,{signal:ac.signal});if(!r.ok)throw Error(u);return await r.json()}finally{clearTimeout(tm)}};
// one day's quarter-hour or hourly prices as whole hours, öre (cache in-flight Promise, evict on failure)
const dayHours=(a,k)=>{const key=a+k;if(!got[key])got[key]=get(`https://www.elprisetjustnu.se/api/v1/prices/${k.slice(0,4)}/${k.slice(5)}_${a.toUpperCase()}.json`).then(q=>{if(!Array.isArray(q)||!q.length)throw Error('empty');const m=new Map();for(const x of q){const v=100*Number(x.SEK_per_kWh);if(!Number.isFinite(v)||!x.time_start)continue;const t=x.time_start.slice(0,13)+x.time_start.slice(19);if(!m.has(t))m.set(t,[]);m.get(t).push(v)}if(!m.size)throw Error('empty');return[...m].map(([t,v])=>({h:+t.slice(11,13),o:+t.slice(14,16),p:avg(v)}))}).catch(e=>{delete got[key];throw e});return got[key]};
const night=h=>h>=22||h<6;
function seg(id,opts){$(id).innerHTML=opts.map(([v,t])=>`<button type="button" data-v="${v}">${t}</button>`).join('');$(id).onclick=e=>{const b=e.target.closest('button');if(!b)return;S[id]=id==='year'?+b.dataset.v:b.dataset.v;if(id==='year')S.date=S.year+S.date.slice(4);if(S.date>maxDate)S.date=maxDate;draw()}}
seg('area',[['se1','SE1'],['se2','SE2'],['se3','SE3'],['se4','SE4']]);seg('year',[[2025,'2025'],[2026,'2026']]);seg('season',[['all','All year'],['winter','Winter'],['summer','Summer']]);seg('scope',[['area','This area'],['all','All of Sweden']]);
const step=m=>{const span=Math.max(1e-6,m),p=10**Math.floor(Math.log10(span/4||1));return[1,2,5,10].map(k=>k*p).find(k=>span/k<=5)||p*10};
// n equal columns; ser(i) html for marks comes from body(); tip(i) returns tooltip lines
function plot(id,{n,lo=0,hi,h=300,lab,body,tip,all,left=40,fmt=f0}){const el=$(id),W=el.clientWidth;if(!W||!n)return;const span=hi-lo||1,st=step(span),a=Math.floor(lo/st)*st,b=Math.max(a+st,Math.ceil(hi/st)*st),cw=(W-left-6)/n,x=i=>left+cw*i,y=v=>12+(h-40)*(1-(v-a)/(b-a));let s='';
for(let v=a;v<=b+st*1e-6;v+=st)s+=`<line x1="${left}" x2="${W-6}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"${Math.abs(v)<st*1e-6?' style="stroke:var(--soft)"':''}/><text x="${left-7}" y="${y(v)+4}" text-anchor="end">${fmt(Math.abs(v)<st*1e-6?0:v)}</text>`;
const sk=all?1:W<520&&n>12?6:n>12?3:1;for(let i=0;i<n;i+=sk){const lb=lab(i);if(lb!=='')s+=`<text x="${x(i)+cw/2}" y="${h-6}" text-anchor="middle">${lb}</text>`}
const bd=body(x,y,cw,W);el.innerHTML=`<svg height="${h}" viewBox="0 0 ${W} ${h}">${bd.under||''}${s}${bd.over}<line class="x" y1="12" y2="${h-28}" stroke="var(--ink)" visibility="hidden"/></svg><div class="tip" hidden></div>`;
const t=el.querySelector('.tip'),xl=el.querySelector('.x');let ki=-1;const off=()=>{t.hidden=true;xl.setAttribute('visibility','hidden')};
const showAt=i=>{if(i<0||i>=n)return off();ki=i;t.innerHTML=tip(i);t.hidden=false;const c=x(i)+cw/2;xl.setAttribute('x1',c);xl.setAttribute('x2',c);xl.setAttribute('visibility','visible');t.style.left=Math.max(0,Math.min(W-t.offsetWidth,c>W/2?c-t.offsetWidth-10:c+10))+'px'};
el.tabIndex=0;
el.onpointermove=el.onpointerdown=e=>showAt(Math.floor((e.clientX-el.getBoundingClientRect().left-left)/cw));
el.onkeydown=e=>{if(e.key==='ArrowRight'){e.preventDefault();showAt(Math.min(n-1,ki<0?0:ki+1))}else if(e.key==='ArrowLeft'){e.preventDefault();showAt(Math.max(0,ki<0?n-1:ki-1))}else if(e.key==='Escape')off()};
el.onpointerleave=el.onblur=off}
const bar=(x,y,w,v,c)=>{const a=y(0),b=y(v);return`<rect x="${x+1}" width="${Math.max(1,w-2)}" y="${Math.min(a,b)}" height="${Math.max(1,Math.abs(a-b))}" rx="2" fill="${c}"/>`};
let tick=0;
async function draw(){const me=++tick;for(const id of['area','year','season','scope'])for(const b of $(id).children)b.setAttribute('aria-pressed',b.dataset.v===String(S[id]));
try{D??=await get('prices.json')}catch(e){$('figs').textContent='The price data could not be loaded. Reload the page to try again.';return}
if(me!==tick)return;const A=D.areas[S.area],V=A[S.year],F=V[S.season],P={2025:A[2025][S.season].p,2026:A[2026][S.season].p},c=P[S.year],mn=c.indexOf(Math.min(...c)),mx=c.indexOf(Math.max(...c));
$('figs').innerHTML=[['Night average, 22 to 06',F.night],['Day average, 06 to 22',F.day],['Cheapest hour starts '+hh(mn),c[mn]],['Dearest hour starts '+hh(mx),c[mx]]].map(([t,v])=>`<div><dt>${t}</dt><dd>${f0(v)} <small>öre</small></dd></div>`).join('');
plot('cPrice',{n:24,lo:Math.min(0,...P[2025],...P[2026]),hi:Math.max(...P[2025],...P[2026]),lab:hh,tip:i=>`<b>${hh(i)} to ${hh((i+1)%24)}</b><br>2026: ${f0(P[2026][i])} öre<br>2025: ${f0(P[2025][i])} öre`,body(x,y,w,W){const ln=(d,k)=>`<polyline fill="none" stroke="${k}" stroke-width="3" stroke-linejoin="round" points="${d.map((v,i)=>x(i)+w/2+','+y(v)).join(' ')}"/>`,at=yr=>`<text class="b" x="${x(13)+w/2}" y="${y(P[yr][13])-12}" text-anchor="middle">${yr}</text>`;
return{under:`<rect x="${x(0)}" width="${w*6}" y="12" height="260" fill="var(--night)"/><rect x="${x(22)}" width="${w*2}" y="12" height="260" fill="var(--night)"/>`,over:ln(P[2025],'var(--old)')+ln(P[2026],'var(--hot)')+at(2025)+at(2026)}}});
// mix
const Q4=(S.scope==='all'?Object.values(D.areas):[A]).map(a=>a[S.year][S.season]),G=F.mix.map((g,h)=>g.map((_,j)=>Q4.reduce((t,q)=>t+q.mix[h][j],0))),prod=G.flat().reduce((a,b)=>a+b),use=Q4.reduce((t,q)=>t+q.use,0);
const pc=G.map(g=>{const t=g.reduce((a,b)=>a+b);return g.map(v=>100*v/t)}),nm=S.scope==='all'?'Sweden as a whole':where[S.area],q=100*prod/use;
$('mixN').textContent=`Share of electricity produced in ${nm} in ${S.year}${S.season==='all'?'':', '+S.season+' months'}. `+(q<100?`The area made ${f0(q)}% of what it used; the rest came in from neighbouring areas and countries.`:`It made ${f0(q)}% of what it used and sent the surplus elsewhere.`);
$('key').innerHTML=N.map(k=>`<li><i style="background:var(--${k})"></i>${L[k]}</li>`).join('');
plot('cMix',{n:24,hi:100,lab:hh,fmt:v=>v+'%',left:46,tip:i=>`<b>${hh(i)} to ${hh((i+1)%24)}</b><br>`+N.map((k,j)=>`${L[k]}: ${pc[i][j].toFixed(1)}%`).join('<br>'),body(x,y,w){let o='';pc.forEach((p,i)=>{let a=0;p.forEach((v,j)=>{const h=y(a)-y(a+v);if(h>.6)o+=`<rect x="${x(i)+1}" width="${w-2}" y="${y(a+v)+(h>3?1:0)}" height="${h>3?h-2:h}" fill="var(--${N[j]})"/>`;a+=v})});return{over:o}}});
const grp=f=>{const g=[0,0,0,0,0,0];G.forEach((r,h)=>f(h)&&r.forEach((v,i)=>g[i]+=v));const t=g.reduce((a,b)=>a+b);return g.map(v=>(100*v/t).toFixed(1)+'%')};
$('mixT').innerHTML=`<thead><tr><th></th>${N.map(k=>`<th>${L[k]}</th>`).join('')}</tr></thead><tbody>${[['Night',night],['Day',h=>!night(h)],['All hours',()=>true]].map(([t,f])=>`<tr><td>${t}</td>${grp(f).map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody>`;
// batteries
const gv=V.gap,ga=V.gapYear;$('gapH').textContent=`Average daily gap in ${S.year}: ${f0(ga)} öre per kWh`;
plot('cGap',{n:12,hi:Math.max(...gv),h:250,lab:i=>$('cGap').clientWidth<480?M[i][0]:M[i],tip:i=>`<b>${M[i]} ${S.year}</b><br>${f0(gv[i])} öre gap`,body:(x,y,w)=>({over:gv.map((v,i)=>bar(x(i),y,w,v,'var(--hot)')).join('')})});
const B=['1 to 4 hours','5 to 12 hours','13 to 24 hours','Over 24 hours'].map((t,i)=>[t,0,V.runs[i]]);
const tot=B.reduce((a,b)=>a+b[2],0),bm=Math.max(1,...B.map(b=>b[2]));$('runH').textContent=tot?`${f0(tot)} hours above 2 kr in ${S.year}, ${f0(100*B[0][2]/tot)}% of them in spells of 4 hours or less`:`No hours above 2 kr in ${S.year}`;
$('runs').innerHTML=B.map(b=>`<div><span>${b[0]}</span><b><i style="width:${70*b[2]/bm}%"></i>${f0(b[2])} h</b></div>`).join('');
// long stretch, always SE4
const lk=D.long;plot('cLong',{n:lk.length,hi:Math.max(...lk.map(d=>d[1])),h:280,lab:i=>{const k=lk[i][0];return k.endsWith('-01')?dn(k):''},all:true,tip:i=>`<b>${dn(lk[i][0])}</b><br>Average ${f0(lk[i][1])} öre<br>${f0(lk[i][2])} to ${f0(lk[i][3])} öre`,body:(x,y,w)=>({over:lk.map(([k,v],i)=>`<rect x="${x(i)+w*.1}" width="${w*.8}" y="${y(v)}" height="${Math.max(1,y(0)-y(v))}" fill="var(--${k>='2026-10-28'&&k<='2026-12-23'?'hot':'other'})"/>`).join('')})});
$('longT').innerHTML='<thead><tr><th>Week</th><th>Average</th><th>Cheapest</th><th>Dearest</th><th>Peak hour</th><th>Hours above 2 kr</th></tr></thead><tbody>'+D.weeks.map(w=>`<tr><td>${dn(w[0])+' to '+dn(w[1])+' '+w[1].slice(0,4)}</td>${w.slice(2,6).map(v=>`<td>${f0(v)}</td>`).join('')}<td>${w[6]} of 168</td></tr>`).join('')+'</tbody>';
// wind
const wq=F.wind,wm=Math.max(...wq);
$('windN').textContent=`Average price in ${where[S.area]}, ${S.year}${S.season==='all'?'':', '+S.season+' months'}, with hours split into four equal groups by how much wind power the area produced.`;
$('windR').innerHTML=['Least wind','Below middle','Above middle','Most wind'].map((t,i)=>`<div><span>${t}</span><b><i style="width:${Math.max(0,68*wq[i]/wm)}%"></i>${f0(wq[i])} öre</b></div>`).join('');
// day
maxDate=D.to||new Date(Date.parse(D.from)+(A.days.length-1)*864e5).toISOString().slice(0,10);
if(S.date>maxDate)S.date=maxDate;
$('date').max=maxDate;$('date').value=S.date;$('prev').disabled=S.date<=D.from;$('next').disabled=S.date>=maxDate;const [da,...dg]=A.days[(Date.parse(S.date)-Date.parse(D.from))/864e5],made=dg.length&&dg.slice(0,6).reduce((a,b)=>a+b);
$('dayT').innerHTML=`<thead><tr>${N.map(k=>`<th>${L[k]}</th>`).join('')}<th>Produced, MWh</th><th>Used, MWh</th></tr></thead><tbody><tr>${N.map((k,j)=>`<td>${made?f0(100*dg[j]/made)+'%':'–'}</td>`).join('')}<td>${made?f0(made):'–'}</td><td>${made?f0(dg[6]):'–'}</td></tr></tbody>`;
const say=x=>$('dayN').textContent=`${where[S.area]}, öre per kWh. Day average ${f0(da)}${x}.`+(made?'':' Production figures for this day are not published yet.');
if(!hours){say('');$('cDay').removeAttribute('role');$('cDay').innerHTML='<div class="day"><button type="button">Show the price hour by hour</button></div><p class="note">Fetches the day from elprisetjustnu.se.</p>';$('cDay').querySelector('button').onclick=()=>{hours=true;draw()};return}
let Q;try{Q=await dayHours(S.area,S.date)}catch(e){if(me===tick){say('');$('cDay').removeAttribute('role');$('cDay').innerHTML='<p class="note">The hours could not be fetched from elprisetjustnu.se. Try again in a while.</p>'}return}
if(me!==tick)return;$('cDay').setAttribute('role','img');const ps=Q.map(r=>r.p),zone=r=>hh(r.h)+(Q.filter(z=>z.h===r.h).length>1?(r.o===2?' (summer)':' (winter)'):'');
plot('cDay',{n:Q.length,lo:Math.min(0,...ps),hi:Math.max(10,...ps),h:250,lab:i=>hh(Q[i].h),tip:i=>`<b>${zone(Q[i])}</b><br>${Q[i].p.toFixed(1)} öre`,body:(x,y,w)=>({over:ps.map((v,i)=>bar(x(i),y,w,v,'var(--hot)')).join('')})});
say(`, from ${f0(Math.min(...ps))} to ${f0(Math.max(...ps))}`)}
const move=n=>{const d=new Date(S.date+'T12:00Z');d.setUTCDate(d.getUTCDate()+n);S.date=d.toISOString().slice(0,10);draw()};
$('prev').onclick=()=>move(-1);$('next').onclick=()=>move(1);$('date').onchange=e=>{const v=e.target.value;if(v>=(D?.from||'2025-01-01')&&v<=maxDate){S.date=v;draw()}else e.target.value=S.date};
let w0=0;const ro=new ResizeObserver(()=>{const w=$('cPrice').clientWidth;if(w&&w!==w0){w0=w;draw()}});
ro.observe($('prices'));
}
