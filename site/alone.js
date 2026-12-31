// Charts on the Going it alone page. Numbers come from islanded/ in the project files.
{
const $=i=>document.getElementById(i);
const R=[['What happened',0,1.24,'1.24','ink'],['No export south in dear hours',.66,1.00,'0.66–1.00','wind'],['Links to the continent cut',.55,.93,'0.55–0.93','hydro'],['All links cut',.10,.26,'0.10–0.26','hot']];
$('aAvg').innerHTML=R.map(([t,a,b,l,c])=>`<div><span>${t}</span><b><i style="margin-inline-start:${70*a/1.24}%;width:${70*(b-a)/1.24}%;background:var(--${c})"></i><span>${l}</span></b></div>`).join('');
const N=["What happened", "No export south in dear hours", "All links cut"],C=['ink','wind','hot'];
const M=[[1.13, 1.13, 0.85, 0.67, 0.95, 1.04, 0.86, 0.8, 1.2, 1.57, 2.64, 2.24], [1.02, 1.07, 0.6, 0.68, 0.62, 0.6, 0.45, 0.71, 0.78, 0.72, 1.62, 0.86], [0.07, 0.14, 0.02, 0.05, 0.02, 0, 0.14, 0.03, 0.07, 0.29, 1.55, 0.89]],L=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const months=()=>{const el=$('aMonths'),W=el.clientWidth;if(!W)return;const top=Math.ceil(Math.max(...M.flat())*2)/2,h=320,x=i=>34+i/11*(W-52),y=v=>280-v/top*262,ticks=[];for(let v=0;v<=top;v+=.5)ticks.push(v);
el.innerHTML=`<ul class="key">${N.map((n,i)=>`<li><i style="background:var(--${C[i]});height:4px;vertical-align:middle"></i>${n}</li>`).join('')}</ul><svg height="${h}" viewBox="0 0 ${W} ${h}" role="img" aria-label="Average SE4 price per month in three cases">`+ticks.map(v=>`<line x1="34" x2="${x(11)}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="27" y="${y(v)+4}" text-anchor="end">${v}</text>`).join('')+L.map((t,i)=>W<560&&i%2?'':`<text x="${x(i)}" y="306" text-anchor="middle">${t}</text>`).join('')+'<line class="cur" y1="18" y2="280" stroke="var(--soft)" visibility="hidden"/>'+M.map((d,k)=>`<polyline fill="none" stroke="var(--${C[k]})" stroke-width="2.5" stroke-linejoin="round" points="${d.map((v,i)=>x(i)+','+y(v)).join(' ')}"/>`).join('')+'</svg><div class="tip" hidden></div>';
const cur=el.querySelector('.cur'),tip=el.querySelector('.tip');let ki=-1;
const showAt=i=>{ki=i;cur.setAttribute('x1',x(i));cur.setAttribute('x2',x(i));cur.setAttribute('visibility','visible');tip.hidden=false;tip.innerHTML=`<b>${L[i]} 2026</b><br>`+N.map((n,k)=>`${n} ${M[k][i].toFixed(2)} kr`).join('<br>');tip.style.left=Math.max(0,Math.min(W-tip.offsetWidth,x(i)+12))+'px'};
const hide=()=>{cur.setAttribute('visibility','hidden');tip.hidden=true};
el.tabIndex=0;
el.onpointermove=el.onpointerdown=e=>showAt(Math.max(0,Math.min(11,Math.round((e.clientX-el.getBoundingClientRect().left-34)/(W-52)*11))));
el.onkeydown=e=>{if(e.key==='ArrowRight'){e.preventDefault();showAt(Math.min(11,ki<0?0:ki+1))}else if(e.key==='ArrowLeft'){e.preventDefault();showAt(Math.max(0,ki<0?11:ki-1))}else if(e.key==='Escape')hide()};
el.onpointerleave=el.onblur=hide};
const monthsRo=new ResizeObserver(months);monthsRo.observe($('aMonths'));
}
