// Charts for the "How we got here" card: the 1990s reform page and the neighbours page.
{
const $=i=>document.getElementById(i);
const bars=(id,rows,max)=>$(id).innerHTML=rows.map(([t,v,label,hot])=>`<div><span>${t}</span><b><i${hot?' class="hot"':''} style="width:${Math.max(.6,62*v/max)}%"></i><span>${label}</span></b></div>`).join('');
bars('cPlants',[['Closed',3786,'3,786 MW',1],['Added',657,'657 MW']],3786);
bars('cOut',[['Norway, from SE3',1035,'about 1,035 MW',1],['Denmark',641,'641 MW',1],['Finland, from SE3',371,'371 MW',1],['Poland',148,'148 MW',1],['Lithuania',51,'51 MW',1],['Germany',4,'about zero']],1035);
// Yearly average price, öre per kWh in 2025 money. 2000-2011 Nordic system price, 2012 on SE4. 2026 is not adjusted.
const P=[17.9,34.5,39,51.9,40.5,41.4,67.4,38.1,61.5,52,69.4,57.3,40,46.1,38.7,28.3,36.6,39.8,59.9,52.1,33.3,97.9,179.3,78,58.3,67,124];
const draw=()=>{const el=$('cReal'),W=el.clientWidth;if(!W)return;const h=300,l=38,w=(W-l-4)/P.length,y=v=>264-v/200*244;
el.innerHTML=`<svg height="${h}" viewBox="0 0 ${W} ${h}">`+[0,50,100,150,200].map(v=>`<line x1="${l}" x2="${W-4}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="${l-8}" y="${y(v)+4}" text-anchor="end">${v}</text>`).join('')+
P.map((v,i)=>`<rect x="${l+i*w+1}" width="${Math.max(2,w-2)}" y="${y(v)}" height="${y(0)-y(v)}" rx="2" fill="var(--${i>20?'hot':'other'})"/>`+(i%5===0?`<text x="${l+i*w+w/2}" y="290" text-anchor="middle">${2000+i}</text>`:'')).join('')+
`<text class="b" x="${l+22.5*w}" y="${y(179.3)-8}" text-anchor="middle">179</text></svg><div class="tip" hidden></div>`;
const t=el.querySelector('.tip');let ki=-1;
const showAt=i=>{if(i<0||i>=P.length){t.hidden=true;return}ki=i;t.innerHTML=`<b>${2000+i}</b><br>${Math.round(P[i])} öre`;t.hidden=false;t.style.left=Math.max(0,Math.min(W-t.offsetWidth,l+i*w+w+6))+'px'};
el.tabIndex=0;
el.onpointermove=el.onpointerdown=e=>showAt(Math.floor((e.clientX-el.getBoundingClientRect().left-l)/w));
el.onkeydown=e=>{if(e.key==='ArrowRight'){e.preventDefault();showAt(Math.min(P.length-1,ki<0?0:ki+1))}else if(e.key==='ArrowLeft'){e.preventDefault();showAt(Math.max(0,ki<0?P.length-1:ki-1))}else if(e.key==='Escape')t.hidden=true};
el.onpointerleave=el.onblur=()=>t.hidden=true};
new ResizeObserver(draw).observe($('cReal'));
}
