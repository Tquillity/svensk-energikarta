"""Back test of the 'fix it fast' options on the shared price model (local copy; only change: a plant's cost and size may vary by hour)."""
from paths import DATA,OUT,HERE
import os,sys,json
import numpy as np,pandas as pd,model as m
from backtest import stat,W,L,day,C as CONS,kr
kr=pd.Series(np.asarray(kr))
from concurrent.futures import ProcessPoolExecutor
X=m.X;T=m.T;mo=np.array(L.month);ym=L.strftime('%Y-%m').values
fp={q['month']:(q['ttf_eur_per_mwh'],q['eua_eur_per_t']) for q in json.load(open(HERE/'fuel_prices.json'))['monthly']}
ttf=np.array([fp[k][0] for k in ym]);eua=np.array([fp[k][1] for k in ym])
gas=ttf/.496+eua*.367+3
wint=np.isin(mo,[10,11,12,1,2,3]);nucw=np.isin(mo,[11,12,1,2,3])|((mo==10)&(np.array(L.day)>=28))
work=(day>='2026-10-28')&(day<='2026-12-01')
nuc=X.n_SE3.values
D=lambda gw,cost:dict(area='SE4',gw=gw,cost=cost)
AV=pd.read_pickle(DATA/'open-reactors-availability.pkl').reindex(X.index).ffill().bfill()
# Align Ringhals shortfall weighting with roadmap.py (shortfall below 90% target, not 100%)
_R=(np.maximum(0,.9-AV['Ringhals 3'])*1.084+np.maximum(0,.9-AV['Ringhals 4'])*1.134).values
_O=(np.maximum(0,.9-AV['Forsmark 1'])*1.103+np.maximum(0,.9-AV['Forsmark 2'])*1.121+np.maximum(0,.9-AV['Forsmark 3'])*1.172+np.maximum(0,.9-AV['Oskarshamn 3'])*1.4).values
RS=_R/np.maximum(_R+_O,.01);RS=np.where(_R+_O>.01,RS,2.218/7.014) # share of the missing reactor output that is missing at Ringhals
def reactors(t,s=None):
    e=np.where(nucw,np.maximum(0,t-nuc),0);return dict(extra={'SE3':e},cap=m.ringhals(e*RS,s))
def reserve(o,k):return dict(dispatch=[D(o,gas),D(k,205)])
def grid(base,wk,n):return dict(cap={'SE3-SE4':np.where(work,wk,base),'SE2-SE3':n})
# saving: from SE4's weather-corrected use now down to the level of Nov-Dec 2022 (own calculation on eSett and SMHI data, matches the official 11-12 %)
def save(h,f):return dict(extra={'SE4':wint*h},dispatch=[D(f,226)] if f else [])
def merge(*q):
    o=dict(extra={},dispatch=[],cap={})
    for k in q:
        for z,a in k.get('extra',{}).items():o['extra'][z]=o['extra'].get(z,0)+a
        o['dispatch']+=k.get('dispatch',[])
        for z,a in k.get('cap',{}).items():o['cap'][z]=o['cap'].get(z,0)+a
    return o
def _clip_yield(shape,cap_gw,target_twh):
    s=np.maximum(shape,0.);target=target_twh*1000/8760
    x=s/max(s.mean(),1e-9)*target
    for _ in range(12):
        x=np.minimum(x,cap_gw)
        if x.mean()>=target*.9999 or (x>=cap_gw).all():break
        free=x<cap_gw
        x[free]*=max(0.,(target-x[~free].sum()/len(x))/max(x[free].sum()/len(x),1e-9))
    return np.minimum(x,cap_gw)
w2=_clip_yield(X.w_DK2.values,.65,2.7) # Kriegers Flak clipped at 0.65 GW nameplate, 2.7 TWh/yr yield
sol=X.s_SE4.values/.95*.5
A={'reactors':[reactors(t) for t in(5.611,6.313,6.804)],'reserve':[reserve(.16,.28),reserve(.38,.33),reserve(.448,.335)],
 'grid':[grid(0,.4,0),grid(.43,.88,.3),grid(.8,1.4,.3)],'saving':[save(0,0),save(.06,0),save(.135,.08)]}
A['fast4']=[merge(*(A[k][i] for k in('reactors','reserve','grid','saving'))) for i in range(3)]
C={}
def smr(g,s):return dict(extra={'SE3':g},cap=m.ringhals(g,s))
for k,v in A.items():
    for n,q in zip(('low','mid','high'),v):C[k+'|'+n]=q
C.update({'biomass|mid':dict(extra={'SE4':wint*.11}),'heatplants|mid':dict(extra={'SE4':wint*.05}),'efficiency|mid':dict(extra={'SE4':wint*.096}),
 'offshore|mid':dict(extra={'SE4':w2}),'solar|mid':dict(extra={'SE4':sol}),'rental|mid':dict(dispatch=[D(.2,436)]),
 'newgas|mid':dict(dispatch=[D(.5,gas)]),'gas3000|mid':dict(dispatch=[D(3.,gas)]),'smr|mid':smr(1.255,.25),'smr|low':smr(.85,0),'smr|high':smr(1.37,.5),
 'oresund|mid':dict(dispatch=[D(.38,gas)]),'karlshamn|mid':dict(dispatch=[D(.33,205)])})
C['all|mid']=merge(A['fast4'][1],C['biomass|mid'],C['heatplants|mid'],C['efficiency|mid'],C['offshore|mid'],C['solar|mid'])
EXPORT=('SE4-DK2','SE4-DE','SE4-PL','SE4-LT','SE3-NO1','SE3-DK1','SE3-FI','SE2-NO4','SE2-NO3','SE1-NO4','SE1-FI')
C['sweden_first|mid']=dict(limit={n:0 for n in EXPORT});C['sweden_first|flex05']=dict(limit={n:0 for n in EXPORT},flex=.5);C['sweden_first|flex2']=dict(limit={n:0 for n in EXPORT},flex=2)
# twostep intentionally uses water_iters=1 (fixed water values, no annual re-optimisation) to bracket sweden_first (water_iters=40)
for n_,fl in(('mid',1),('flex05',.5),('flex2',2)):C['twostep|'+n_]=dict(limit={n:0 for n in EXPORT},flex=fl,water_iters=1)
# Hydro NAP 1.50 TWh/yr guide values by bidding zone (#hydro-ahead): SE1 0.16, SE2 0.57, SE3 0.61, SE4 0.16 TWh/yr (/ 8.76 = GW)
C['hydro_back|mid']=dict(extra={'SE4':.0011,'SE3':.0029});C['hydro_plan|mid']=dict(extra={'SE4':-.16/8.76,'SE3':-.61/8.76,'SE2':-.57/8.76,'SE1':-.16/8.76})
for z_ in('SE3','SE4'):
    for fl in(.5,1.,2.):C[f'{z_}+1GW|flex{fl}']=dict(extra={z_:1.},flex=fl)
for k in('reactors','reserve','grid','saving','fast4'):
    for n,fl in(('flex05',.5),('flex2',2.)):C[k+'|'+n]=dict(**A[k][1],flex=fl)
def f(kv):
    k,q=kv;r=m.run(**q);s=stat(r);s['check']=[r['unsolved'],float(r['water_err'])]
    p=r['p']['SE4'];on=0
    for d in q.get('dispatch',[]):on=on+np.broadcast_to(d['gw'],T)*np.clip(p-d['cost']+.5,0,1);
    rent=sum((np.broadcast_to(d['gw'],T)*np.clip(p-d['cost']+.5,0,1)*(p-np.broadcast_to(d['cost'],T)))*kr.values for d in q.get('dispatch',[]))+np.zeros(T)
    on=on+np.zeros(T)
    s['plant']={w:dict(gwh=float(on[z].sum()),hours=int((on[z]>.01).sum()),margin_msek=float(rent[z].sum())) for w,z in W.items()}
    return k,s,(p*kr.values).astype('f4')
assert 4<nuc.mean()<6 and .05<sol.mean()<.1 and .25<w2.mean()<.35,(nuc.mean(),sol.mean(),w2.mean())
if __name__=='__main__':
    print('top-up GW 57d',[round(float(A['reactors'][i]['extra']['SE3'][W['57d']].mean()),2) for i in range(3)],'2025 mean',round(float(A['reactors'][1]['extra']['SE3'][W['2025']].mean()),2),'solar 57d MW',round(float(sol[W['57d']].mean()*1000)),'offshore 57d',round(float(w2[W['57d']].mean()),2))
    # Saves hourly SE4 prices in kr/kWh (hours.npz) and summary statistics (results.json)
    names=sys.argv[1:] or list(C);out={};P={'p0':(m.P0[:,m.zi['SE4']]*kr.values).astype('f4')}
    with ProcessPoolExecutor(3) as ex:
        bad=[]
        for k,s,p in ex.map(f,[(n,C[n]) for n in names]):
            out[k]=s;P[k]=p;a=lambda w,q:s[w]['SE4'][q]
            if s['check'][0]:bad.append((k,s['check'][0]))
            print(f"{k:16s} uns {s['check'][0]} avg25 {a('2025','avg'):.3f} avg26 {a('2026','avg'):.3f} 57d {a('57d','avg'):.3f} h2 {a('2026','h2')} buyers SE4 25/26 {a('2025','buyers'):.0f}/{a('2026','buyers'):.0f} SE3 {s['2025']['SE3']['buyers']:.0f}/{s['2026']['SE3']['buyers']:.0f} plant {s['plant']['2025']['gwh']:.0f}/{s['plant']['2026']['gwh']:.0f}GWh 57d SE3 {s['57d']['SE3']['avg']:.2f}",flush=True)
    json.dump(out,open(OUT/'results.json','w'),default=float);np.savez_compressed(OUT/'hours.npz',**P)
    if bad:sys.exit(f'ERROR: unsolved hours in bt.py: {bad}')
