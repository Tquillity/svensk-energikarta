"""Back test: the six closed reactors kept, on the shared price model (model.py). Writes nuclear.json and nuclear-hours.npz (hourly prices in EUR/MWh)."""
from paths import OUT
import sys,json,numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
import model as m
from fleet import load,CLOSED,OPEN
share,fl=load();sh=share.reindex(m.X.index).ffill().bfill().values
G={z:sum(v.values())/1000 for z,v in CLOSED.items()};R=lambda *n:{z:sh*sum(w for k,w in v.items() if k in n)/1000 for z,v in CLOSED.items()}
six={z:sh*g for z,g in G.items()}
RQ=m.RINGHALS/2 # Ringhals 1 and 2 stood beside 3 and 4, so they get half of the measured line effect
rc=lambda gw,cap=None:{k:v+(cap or {}).get(k,0) for k,v in m.ringhals(gw,RQ).items()}
gR=1.733;r12=sh*gR
nodk={'DK2-SE4':0,'DK1-SE3':0}
# Note: 'six + 700 MW line' tests +700 MW on SE2-SE3 WITHOUT also stacking rc(r12) on SE2-SE3 (avoids double-counting Snitt 2 voltage support)
CASES={'six':dict(extra=six,cap=rc(r12)),'no Ringhals line effect':dict(extra=six),'full Ringhals line effect':dict(extra=six,cap=m.ringhals(r12)),'low response':dict(extra=six,flex=2,cap=rc(r12)),'high response':dict(extra=six,flex=.5,cap=rc(r12)),'hydro half':dict(extra=six,hydro_flex=.5,cap=rc(r12)),
 'six + 700 MW line':dict(extra=six,cap={'SE2-SE3':.7}),'six + 700 + 900 SE3-SE4':dict(extra=six,cap={'SE2-SE3':.7,'SE3-SE4':.9}),
 'Barsebäck only':dict(extra=R('Barsebäck 1','Barsebäck 2')),'Oskarshamn only':dict(extra=R('Oskarshamn 1','Oskarshamn 2')),'Ringhals only':dict(extra=R('Ringhals 1','Ringhals 2'),cap=rc(r12)),
 'four in SE3':dict(extra={'SE3':six['SE3']},cap=rc(r12)),'85% uptime':dict(extra={z:g*.85 for z,g in G.items()},cap=rc(.85*gR)),
 'no Danish import':dict(limit=nodk),'no Danish import, six':dict(extra=six,limit=nodk,cap=rc(r12))}
idx=m.X.index;L=idx.tz_convert('Europe/Stockholm');day=L.strftime('%Y-%m-%d').values;yr=np.array(L.year);S4=['SE1','SE2','SE3','SE4']
C={z:m.X['c_'+z].values/(1 if m.X.c_SE3.mean()<100 else 1000) for z in S4};PR={z:m.X['pr_'+z].values/(1 if m.X.c_SE3.mean()<100 else 1000) for z in S4}
kr=m.fx/1000 # EUR/MWh to kr/kWh
W={'2025':yr==2025,'2026':yr==2026,'57d':(day>='2026-10-28')&(day<='2026-12-23'),'week':(day>='2026-12-03')&(day<='2026-12-09'),'autumn25':(day>='2025-10-28')&(day<='2025-12-23')}
lo=C['SE1']+C['SE2']+C['SE3']+C['SE4'];t26=np.zeros(len(lo),bool);j=np.where(yr==2026)[0];t26[j[np.argsort(-lo[j])[:100]]]=True;W['peak100_26']=t26
def stat(r):
    o={}
    for w,k in W.items():
        d={}
        for z in S4:
            a,b=r['p0'][z]*kr,r['p'][z]*kr;c=C[z];net_used=r['used'][z]-r['spill'][z]
            d[z]=dict(avg0=a[k].mean(),avg=b[k].mean(),lw0=(a*c)[k].sum()/c[k].sum(),lw=(b*c)[k].sum()/c[k].sum(),buyers=((a-b)*c)[k].sum(),oldprod=((a-b)*PR[z])[k].sum(),
              h2_0=int((a[k]>2).sum()),h2=int((b[k]>2).sum()),h1_0=int((a[k]>1).sum()),h1=int((b[k]>1).sum()),mx0=a[k].max(),mx=b[k].max(),zero=int((b[k]<=.005).sum()),zero0=int((a[k]<=.005).sum()),
              twh=r['used'][z][k].sum()/1000,cut=(r['extra'][z]-r['used'][z])[k].sum()/1000,spill=r['spill'][z][k].sum()/1000,earn=(b*r['used'][z])[k].sum(),value=((a+b)/2*net_used)[k].sum())
        d['flow34']=[r['flow0']['SE3-SE4'][k].mean(),r['flow']['SE3-SE4'][k].mean()]
        ex=lambda f:-sum(f[n][k].sum()*s for n,s in EXP.items())/1000
        d['netexport']=[ex(r['flow0']),ex(r['flow'])];d['hours']=int(k.sum());d['others']={z:[r['p0'][z][k].mean(),r['p'][z][k].mean()] for z in('DK1','DK2','DE','NO1','NO2','FI','LT','PL')};o[w]=d
    return o
EXP={n:(-1 if n.split('-')[0] in S4 else 1) for n in m.LN if (n.split('-')[0] in S4)!=(n.split('-')[1] in S4)}
def f(kv):
    r=m.run(**kv[1]);return kv[0],stat(r),r['unsolved'],r['water_err'],np.array([r['p'][z] for z in S4],'f4')
if __name__=='__main__':
    names=sys.argv[1:] or list(CASES);out={};P={}
    with ProcessPoolExecutor(4) as ex:
        bad=[]
        for n,s,u,e,p in ex.map(f,[(n,CASES[n]) for n in names]):
            out[n]=s;out[n]['check']=[u,float(e)];P[n]=p;print(n,'unsolved',u,'water %.4f'%e,flush=True)
            if u:bad.append((n,u))
    if not sys.argv[1:]:json.dump(out,open(OUT/'nuclear.json','w'),default=float);np.savez_compressed(OUT/'nuclear-hours.npz',p0=np.array([m.P0[:,m.zi[z]] for z in S4]),**P)
    for n,s in out.items():
        print('==',n)
        for w in('2025','2026','57d','peak100_26'):
            print('  ',w,{z:(round(s[w][z]['avg0'],2),round(s[w][z]['avg'],2),round(s[w][z]['buyers']/1000,1)) for z in S4},'h2 SE4',s[w]['SE4']['h2_0'],s[w]['SE4']['h2'],'f34',np.round(s[w]['flow34'],2),'exp',np.round(s[w]['netexport'],1),'cut',round(s[w]['SE3']['cut']+s[w]['SE4']['cut'],2))
    if bad:sys.exit(f'ERROR: unsolved hours in backtest.py: {bad}')
