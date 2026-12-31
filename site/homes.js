// Draws the two charts in the Home batteries tab. Figures come from the home battery back-test.
{
const $=i=>document.getElementById(i);
// extra value per battery and year, kr; hot rows are what a battery must earn to cover its price and running costs in 20 years
const steps=[['Needed, bought alone',10700,1],['Needed, six together',6900,1],['First 10,000',4880],['10,000 to 50,000',4610],['50,000 to 100,000',4170],['100,000 to 150,000',3740],['150,000 to 200,000',3370],['200,000 to 250,000',3020],['250,000 to 300,000',2710],['300,000 to 350,000',2440],['350,000 to 400,000',2160]];
$('cHomeStep').innerHTML=steps.map(([t,v,hot])=>`<div><span>${t}</span><b><i${hot?' class="hot"':''} style="width:${62*v/10700}%"></i><span>${v.toLocaleString('en')} kr</span></b></div>`).join('');

// value in billion kr a year for each amount spent, billion kr
const spent=[0,1,2.5,5,10,15,20,25,30,35,40,45,50];
const lines=[['Large parks','ink',[0,.12,.29,.54,.95,1.26,1.49,1.64,1.72,1.78,1.81,1.84,1.86]],['Six together','wind',[0,.06,.15,.29,.55,.77,.96,1.13,1.28,1.4,1.51,1.59,1.65]],['One per home','hot',[0,.04,.1,.19,.37,.53,.68,.82,.94,1.06,1.16,1.25,1.34]]];
const draw=()=>{const el=$('cHomeMoney'),W=el.clientWidth;if(!W)return;
const x=v=>34+v/50*(W-150),y=v=>270-v/2*245;
el.innerHTML=`<svg height="312" viewBox="0 0 ${W} 312" role="img" aria-label="Value a year against money spent, for large parks, groups of six and one battery per home">`+
[0,.5,1,1.5,2].map(v=>`<line x1="34" x2="${x(50)}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="26" y="${y(v)+4}" text-anchor="end">${v}</text>`).join('')+
[0,10,20,30,40,50].map(v=>`<text x="${x(v)}" y="290" text-anchor="middle">${v}</text>`).join('')+`<text x="${x(25)}" y="309" text-anchor="middle">Billion kr spent</text>`+
`<line class="cur" y1="20" y2="270" stroke="var(--soft)" visibility="hidden"/>`+
lines.map(([n,c,d])=>`<polyline fill="none" stroke="var(--${c})" stroke-width="3" stroke-linejoin="round" points="${d.map((v,i)=>x(spent[i])+','+y(v)).join(' ')}"/><text class="b" x="${x(50)+10}" y="${y(d.at(-1))+4}">${n}</text>`).join('')+'</svg><div class="tip" hidden></div>';
const cur=el.querySelector('.cur'),tip=el.querySelector('.tip');let ki=-1;
const showAt=i=>{ki=i;cur.setAttribute('x1',x(spent[i]));cur.setAttribute('x2',x(spent[i]));cur.setAttribute('visibility','visible');tip.hidden=false;
tip.innerHTML=`<b>${spent[i]} billion kr spent</b>`+lines.map(([n,,d])=>`<br>${n} ${d[i].toFixed(2)}`).join('');tip.style.left=Math.max(0,Math.min(W-tip.offsetWidth,x(spent[i])+12))+'px'};
const hide=()=>{cur.setAttribute('visibility','hidden');tip.hidden=true};
el.tabIndex=0;
el.onpointermove=el.onpointerdown=e=>{const v=(e.clientX-el.getBoundingClientRect().left-34)/(W-150)*50;let i=0;spent.forEach((s,k)=>{if(Math.abs(s-v)<Math.abs(spent[i]-v))i=k});showAt(i)};
el.onkeydown=e=>{if(e.key==='ArrowRight'){e.preventDefault();showAt(Math.min(spent.length-1,ki<0?0:ki+1))}else if(e.key==='ArrowLeft'){e.preventDefault();showAt(Math.max(0,ki<0?spent.length-1:ki-1))}else if(e.key==='Escape')hide()};
el.onpointerleave=el.onblur=hide};
const homesRo=new ResizeObserver(draw);homesRo.observe($('cHomeMoney'));
}
