// Charts on the Wind power page. Numbers come from the back-test scripts (wind/scen.py and wind/page.py in the project files).
{
const $=i=>document.getElementById(i),bar=(id,rows,max)=>$(id).innerHTML=rows.map(([t,v,l,c])=>`<div><span>${t}</span><b><i style="width:${70*v/max}%;background:var(--${c})"></i><span>${l}</span></b></div>`).join('');
const N=['What happened','Sweden doubles','All three double','Sweden builds all three fleets'],C=['ink','wind','hydro','hot'];
const avg=[1.24, 1.0, 0.75, 0.52];
bar('wAvg',avg.map((v,i)=>[N[i],v,v.toFixed(2),C[i]]),avg[0]);
const calm=[11, 20, 22, 27, 37];
bar('wCalm',['Calmest fifth of hours','Second fifth','Middle fifth','Fourth fifth','Windiest fifth'].map((t,i)=>[t,calm[i],calm[i]+' öre','wind']),Math.max(...calm));
const M=[[1.13, 1.13, 0.85, 0.67, 0.95, 1.04, 0.86, 0.8, 1.2, 1.57, 2.64, 2.24], [0.86, 0.89, 0.59, 0.46, 0.75, 0.86, 0.69, 0.65, 0.94, 1.29, 2.34, 1.91], [0.47, 0.56, 0.45, 0.31, 0.57, 0.65, 0.5, 0.49, 0.72, 1.01, 1.94, 1.44], [0.24, 0.43, 0.31, 0.19, 0.33, 0.4, 0.39, 0.37, 0.53, 0.71, 1.46, 0.96]],L=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const months=()=>{const el=$('wMonths'),W=el.clientWidth;if(!W)return;const top=Math.ceil(Math.max(...M.flat())*2)/2,h=320,x=i=>34+i/11*(W-52),y=v=>280-v/top*262,ticks=[];for(let v=0;v<=top;v+=.5)ticks.push(v);
el.innerHTML=`<ul class="key">${N.map((n,i)=>`<li><i style="background:var(--${C[i]});height:4px;vertical-align:middle"></i>${n}</li>`).join('')}</ul><svg height="${h}" viewBox="0 0 ${W} ${h}" role="img" aria-label="Average SE4 price per month in four cases">`+ticks.map(v=>`<line x1="34" x2="${x(11)}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="27" y="${y(v)+4}" text-anchor="end">${v}</text>`).join('')+L.map((t,i)=>W<560&&i%2?'':`<text x="${x(i)}" y="306" text-anchor="middle">${t}</text>`).join('')+'<line class="cur" y1="18" y2="280" stroke="var(--soft)" visibility="hidden"/>'+M.map((d,k)=>`<polyline fill="none" stroke="var(--${C[k]})" stroke-width="2.5" stroke-linejoin="round" points="${d.map((v,i)=>x(i)+','+y(v)).join(' ')}"/>`).join('')+'</svg><div class="tip" hidden></div>';
const cur=el.querySelector('.cur'),tip=el.querySelector('.tip');let ki=-1;
const showAt=i=>{ki=i;cur.setAttribute('x1',x(i));cur.setAttribute('x2',x(i));cur.setAttribute('visibility','visible');tip.hidden=false;tip.innerHTML=`<b>${L[i]} 2026</b><br>`+N.map((n,k)=>`${n} ${M[k][i].toFixed(2)} kr`).join('<br>');tip.style.left=Math.max(0,Math.min(W-tip.offsetWidth,x(i)+12))+'px'};
const hide=()=>{cur.setAttribute('visibility','hidden');tip.hidden=true};
el.tabIndex=0;
el.onpointermove=el.onpointerdown=e=>showAt(Math.max(0,Math.min(11,Math.round((e.clientX-el.getBoundingClientRect().left-34)/(W-52)*11))));
el.onkeydown=e=>{if(e.key==='ArrowRight'){e.preventDefault();showAt(Math.min(11,ki<0?0:ki+1))}else if(e.key==='ArrowLeft'){e.preventDefault();showAt(Math.max(0,ki<0?11:ki-1))}else if(e.key==='Escape')hide()};
el.onpointerleave=el.onblur=hide};
const monthsRo=new ResizeObserver(months);monthsRo.observe($('wMonths'));
}
