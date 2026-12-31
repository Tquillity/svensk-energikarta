"""Roadmap back test: measures added step by step (1, 2, 5, 10 years, later) on the shared price model.
Usage: python3 roadmap.py OUT.json   (about a minute, 4 cores)
Value = system value: extra energy at the mid price, minus fuel, plus line room at the mid price gap. No CO2, no reserve income."""
import os,sys,json
import numpy as np,pandas as pd,model as m
from paths import DATA,HERE
from concurrent.futures import ProcessPoolExecutor
X=m.X;T=m.T;L=X.index.tz_convert('Europe/Stockholm');mo=np.array(L.month);dom=np.array(L.day);yr=np.array(L.year);day=L.strftime('%Y-%m-%d').values;ym=L.strftime('%Y-%m').values
kr=np.asarray(m.fx)/1000;zi=m.zi;SE=['SE1','SE2','SE3','SE4']
sc=1 if X.c_SE3.mean()<100 else 1000;LOAD={z:X['c_'+z].values/sc for z in SE}
W={'2025':yr==2025,'2026':yr==2026,'57d':(day>='2026-10-28')&(day<='2026-12-23')}
fp={q['month']:(q['ttf_eur_per_mwh'],q['eua_eur_per_t']) for q in json.load(open(HERE/'fuel_prices.json'))['monthly']}
ttf=np.array([fp[k][0] for k in ym]);eua=np.array([fp[k][1] for k in ym]);gas=ttf/.496+eua*.367+3
wint=np.isin(mo,[10,11,12,1,2,3])*1.;nucw=np.isin(mo,[11,12,1,2,3])|((mo==10)&(dom>=28));work=(day>='2026-10-28')&(day<='2026-12-01')
nuc=X.n_SE3.values
# reactor by reactor: raise winter output to 90%. Ringhals 3 and 4 also hold up the lines south (Svenska kraftnat; factor from the real-stop test)
CAP={'Forsmark 1':1.103,'Forsmark 2':1.121,'Forsmark 3':1.172,'Oskarshamn 3':1.4,'Ringhals 3':1.084,'Ringhals 4':1.134}
a=pd.read_pickle(DATA/'open-reactors-availability.pkl').reindex(X.index).ffill().bfill()
want=np.where(nucw,np.maximum(0,.9*sum(CAP.values())-nuc),0) # same total as the quick-fix card
miss={k:np.where(nucw,np.maximum(0,.9-a[k].values)*c,0) for k,c in CAP.items()};tm=sum(miss.values())
ring=np.where(tm>.01,(miss['Ringhals 3']+miss['Ringhals 4'])/np.maximum(tm,.01),2.218/7.014)*want
r_open=a['Ringhals 3'].values*1.084+a['Ringhals 4'].values*1.134
RK34,RK23=(m.ringhals(1.)[k] for k in('SE3-SE4','SE2-SE3')) # needs model version 2
D=lambda gw,cost:dict(area='SE4',gw=gw,cost=cost)
cfw={z:X['w_'+z].values/g for z,g in(('SE4',2.602),('SE3',4.5),('SE2',7.4))}
def clip_yield(shape,cap_gw,target_twh):
    """Scale hourly wind shape to target_twh/yr while clipping at cap_gw nameplate."""
    s=np.maximum(shape,0.);target=target_twh*1000/8760
    x=s/max(s.mean(),1e-9)*target
    for _ in range(12):
        x=np.minimum(x,cap_gw)
        if x.mean()>=target*.9999 or (x>=cap_gw).all():break
        free=x<cap_gw
        x[free]*=max(0.,(target-x[~free].sum()/len(x))/max(x[free].sum()/len(x),1e-9))
    return np.minimum(x,cap_gw)
off=clip_yield(X.w_DK2.values,.65,2.7)/.65 # per GW, Danish shape clipped at 0.65 GW nameplate, Vattenfall's 2.7 TWh/yr yield
def batt(p,gw,eff=.86,dur=4):
    """Causal daily battery arbitrage with AC power limit <= gw and SoC in [0, gw*dur].
    Pairs the cheapest earlier charging hours with dearest later discharging hours (no time-travel)."""
    q=np.zeros(T);sq=eff**.5;cap_gwh=gw*dur;u=pd.Series(np.arange(T)).groupby(day).apply(np.array)
    for ix in u:
        if len(ix)<20:continue
        px=p[ix];n=len(ix)
        # Dynamic programming over discrete 1-hour charge steps (0..dur) respecting chronology & SoC
        dp=np.full((n+1,dur+1),-1e18);act=np.zeros((n,dur+1),int);dp[0,0]=0.
        for t in range(n):
            for s in range(dur+1):
                if dp[t,s]<-1e17:continue
                # idle
                if dp[t,s]>dp[t+1,s]:dp[t+1,s]=dp[t,s];act[t,s]=0
                # charge 1h at AC power gw (adds gw*sq to stored energy, margin 2.5 EUR/MWh per leg)
                if s<dur:
                    v=dp[t,s]-px[t]*gw-2.5*gw
                    if v>dp[t+1,s+1]:dp[t+1,s+1]=v;act[t,s+1]=1
                # discharge 1h at AC power gw*eff (or symmetric <= gw AC)
                if s>0:
                    v=dp[t,s]+px[t]*gw*eff-2.5*gw
                    if v>dp[t+1,s-1]:dp[t+1,s-1]=v;act[t,s-1]=-1
        s=0 # return to 0 SoC at end of day
        if dp[n,0]<=0:continue
        for t in range(n-1,-1,-1):
            a_=act[t,s]
            if a_==1:q[ix[t]]=-gw;s-=1
            elif a_==-1:q[ix[t]]=gw*eff;s+=1
    return q
G=lambda a34,a23:dict(cap={'SE3-SE4':a34,'SE2-SE3':a23})
def merge(*q):
    o=dict(extra={},dispatch=[],cap={})
    for k in q:
        for f in('extra','cap'):
            for z,v in k.get(f,{}).items():o[f][z]=o[f].get(z,0)+v
        o['dispatch']=o['dispatch']+k.get('dispatch',[])
    return o
M={'reactors':dict(extra={'SE3':want},cap={'SE3-SE4':RK34*ring,'SE2-SE3':RK23*ring}),
 'standby':dict(dispatch=[D(.38,gas),D(.33,205.)]),'lines1':dict(cap={'SE3-SE4':np.where(work,.88,.43),'SE2-SE3':np.full(T,.3)}),
 'saving':dict(extra={'SE4':wint*.06}),
 'homes':dict(extra={'SE4':wint*.096}),'chp':dict(extra={'SE4':wint*.05}),
 'wind5':dict(extra={'SE4':cfw['SE4']*.8,'SE3':cfw['SE3']*1.2}),'lines5':G(.4,0.),'forest':dict(extra={'SE4':wint*.11}),
 'nordsyd':G(.6,2.05),'wind10':dict(extra={'SE3':cfw['SE3']*1.,'SE2':cfw['SE2']*1.}),
 'offshore':dict(extra={'SE4':off*.65}),'gas':dict(dispatch=[D(.5,gas)]),'solar':dict(extra={'SE4':X.s_SE4.values/.95*.5}),
 'smr':dict(extra={'SE3':np.full(T,1.255)},cap={'SE3-SE4':1.255*RK34/2,'SE2-SE3':1.255*RK23/2}),
 # keep3: closing 3 of the 6 open reactors removes half of post-Step-1 nuclear output (nuc + want) and half of Ringhals line support
 'keep3':dict(extra={'SE3':-.5*(nuc+want)},cap={'SE3-SE4':-.5*RK34*(r_open+ring),'SE2-SE3':-.5*RK23*(r_open+ring)})}
STEPS=[('0',[]),('1',['reactors','standby','lines1','saving']),('2',['homes','chp','batt2']),('5',['wind5','lines5','forest']),('10',['nordsyd','wind10'])]
TEST={'1':['reactors','standby','lines1','saving'],'2':['homes','chp','batt2'],'5':['wind5','lines5','forest','offshore','gas','solar'],'10':['nordsyd','wind10','offshore','gas','smr'],'later':['keep3','smr']}
grow=lambda t:dict(extra={z:-t*s/8.76 for z,s in(('SE1',.3),('SE2',.15),('SE3',.46),('SE4',.09))}) # t TWh a year of new use
# Total added room: up to 6,200 MW nominal SE3-SE4 (+1.7 GW) and 8,300 MW SE2-SE3 (+2.0 GW) before NordSyd;
# once NordSyd (+2.05 GW) is included, SE2-SE3 rises to +4.05 GW (~10,350 MW total, matching the ~10,500 MW post-NordSyd limit).
LIM={'SE3-SE4':1.7,'SE2-SE3':2.0}
def run(q,flex=1.):
    c={}
    for n,v in q['cap'].items():
        arr=np.asarray(v,float)+np.zeros(T)
        hi_lim=4.05 if n=='SE2-SE3' and np.min(arr)>=2.0 else LIM[n]
        c[n]=np.clip(arr,-hi_lim,hi_lim)
    q=dict(q,cap=c)
    r=m.run(extra=q['extra'],dispatch=q['dispatch'],cap=c,flex=flex)
    if r['unsolved']:raise RuntimeError(f"roadmap.run: {r['unsolved']} unsolved hours (max residual {r['residual']:.4f} GW)")
    r['q']=q;return r
def val(r0,r1): # system value of going from r0 to r1, million kr per window (uses realized flow delta & net spill)
    v=np.zeros(T);p0,p1=r0['p'],r1['p']
    for z in m.Z:
        du=(r1['used'][z]-r1['spill'][z])-(r0['used'][z]-r0['spill'][z])
        v+=du*(p0[z]+p1[z])/2
    for n in set(r0['q']['cap'])|set(r1['q']['cap']):
        x,y=n.split('-')
        dc=np.asarray(r1['q']['cap'].get(n,0))-np.asarray(r0['q']['cap'].get(n,0))
        df=r1['flow'][n]-r0['flow'][n]
        sm=((p0[y]-p0[x])+(p1[y]-p1[x]))/2
        v+=np.where(dc>0,np.maximum(0.,df*sm),np.where(dc<0,np.minimum(0.,df*sm),0.))
    on=lambda r:[(d['gw']*np.clip(r['p']['SE4']-d['cost']+.5,0,1),d['cost']) for d in r['q']['dispatch']]
    pm=(p0['SE4']+p1['SE4'])/2
    v+=sum(g*(pm-c) for g,c in on(r1))-sum(g*(pm-c) for g,c in on(r0))
    return {w:float((v*kr)[k].sum()) for w,k in W.items()}
def lvl(r):return {w:{z:float((r['p'][z]*kr)[k].mean()) for z in SE}|{'h2':int(((r['p']['SE4']*kr)[k]>2).sum())} for w,k in W.items()}
def buy(r0,r1):return {w:{z:float(((r0['p'][z]-r1['p'][z])*kr*LOAD[z])[k].sum()) for z in SE} for w,k in W.items()}
GR={'1':0,'2':0,'5':18,'10':36,'later':50} # TWh of new Swedish use, Svenska kraftnat's lowest scenario (136 in 2026, 186 in 2040), straight line
SKIP=os.environ.get('SKIP','').split(',') # steps whose single options are not rerun
def job(a):
    kind,flex=a;g=lambda n:grow(GR[n]) if kind=='grow' else {}
    out={'levels':{},'opt':{},'step':{}};base=merge();first=run(base,flex);out['levels']['0']=lvl(first)
    for n,names in STEPS[1:]+[('later',['keep3','smr'])]:
        prev=run(merge(base,g(n)),flex)
        if kind=='grow' and GR[n]:out['levels']['nothing|'+n]=lvl(run(merge(g(n)),flex));out['levels'][n+'|before']=lvl(prev)
        if n=='2':
            # Two-pass damped battery dispatch so schedule reflects its own price impact
            b0=batt(prev['p']['SE4'],.5);r_b=run(merge(base,g(n),dict(extra={'SE4':b0})),flex)
            M['batt2']=dict(extra={'SE4':batt(.5*(prev['p']['SE4']+r_b['p']['SE4']),.5)})
        for o in TEST[n] if n not in SKIP else []:
            r=run(merge(base,g(n),M[o]),flex);out['opt'][n+'|'+o]=dict(value=val(prev,r),lv=lvl(r),buy=buy(prev,r),bad=r['unsolved'])
        if n=='later':break
        base=merge(base,*[M[o] for o in names if not(kind=='flat' and o=='wind10')]);r=run(merge(base,g(n)),flex);out['levels'][n]=lvl(r);out['step'][n]=dict(value=val(prev,r),buy=buy(prev,r),bad=r['unsolved'],water=r['water_err'])
        if kind=='flat':out['step'][n]|=dict(total=val(first,r),totbuy=buy(first,r))
    return a,out
if __name__=='__main__':
    # python3 roadmap.py OUT.json [cases]; cases: flat:1 grow:1 flat:.5 flat:2
    J=[(c.split(':')[0],float(c.split(':')[1])) for c in sys.argv[2:]] or [('flat',1.),('grow',1.),('flat',.5),('flat',2.)]
    with ProcessPoolExecutor(4) as ex:O={f'{k[0]}:{k[1]}':v for k,v in ex.map(job,J)}
    json.dump(O,open(sys.argv[1],'w'),indent=1)
    for c,o in O.items():
        print('=====',c)
        for k,v in o['levels'].items():print('LEVEL',k,{w:round(v[w]['SE4'],3) for w in W},'SE3',{w:round(v[w]['SE3'],2) for w in W},v['2026']['h2'])
        for k,v in o['opt'].items():print(f"{k:14s} value 25/26 {v['value']['2025']:.0f}/{v['value']['2026']:.0f} SE4 57d {v['lv']['57d']['SE4']:.3f} 26 {v['lv']['2026']['SE4']:.3f} 25 {v['lv']['2025']['SE4']:.3f} bad {v['bad']}")
