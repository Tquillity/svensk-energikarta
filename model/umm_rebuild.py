"""Rebuilds the hourly availability of each of the six open reactors from the outage messages their owners publish (Nord Pool UMM), split in planned and unplanned."""
from paths import DATA
import json,re,sys,numpy as np,pandas as pd,collections
R=json.load(open(DATA/'umm-messages.json'))
ix=pd.date_range('2018-01-01','2026-12-28',freq='h',tz='UTC',inclusive='left');t0=ix[0].timestamp();H=len(ix)
def unit(u,g):
    n=((u.get('productionUnitName') or '')+' '+u['name']) if g else u['name']
    m=re.search(r'(Forsmark|Ringhals|Oskarshamn)\D*(\d)',n)
    if m:return m[1]+' '+m[2]
    # Only map Oskarshamn 3 / OKG3 explicitly (avoid matching G31/G32 on Ringhals/Forsmark or legacy OKG 1/2)
    return 'Oskarshamn 3' if re.search(r'\b(O3|OKG\s*3|G3)\b',n) else None
U=['Forsmark 1','Forsmark 2','Forsmark 3','Oskarshamn 3','Ringhals 3','Ringhals 4']
CAP={'Forsmark 1':1103,'Forsmark 2':1121,'Forsmark 3':1172,'Oskarshamn 3':1400,'Ringhals 3':1084,'Ringhals 4':1134}
blk={u:np.zeros(H) for u in U};gen={u:collections.defaultdict(lambda:np.zeros(H)) for u in U}
pblk={u:np.zeros(H) for u in U};pgen={u:collections.defaultdict(lambda:np.zeros(H)) for u in U};names=collections.Counter()
for i in R:
    if i['eventStatus']!=1 or i['isOutdated']:continue
    for g,key in((0,'productionUnits'),(1,'generationUnits')):
        for u in i.get(key) or []:
            n=unit(u,g);names[(n,u.get('productionUnitName'),u['name'])]+=1
            if n not in U:continue
            for p in u['timePeriods']:
                a=(pd.Timestamp(p['eventStart']).timestamp()-t0)/3600;b=(pd.Timestamp(p['eventStop']).timestamp()-t0)/3600
                a,b=max(0,int(round(a))),min(H,int(round(b)))
                if b<=a:continue
                f=p['unavailableCapacity']/max(u['installedCapacity'],1)
                val=min(f,1)*(1 if g==0 else u['installedCapacity'])
                T=blk[n] if g==0 else gen[n][u['name']]
                T[a:b]=np.maximum(T[a:b],val)
                if i['unavailabilityType']==2:
                    # Track planned outages with exact block/turbine capacity and sum across twin turbines (matching total outage logic)
                    PT=pblk[n] if g==0 else pgen[n][u['name']]
                    PT[a:b]=np.maximum(PT[a:b],val)
print(names)
D=pd.DataFrame(index=ix)
for u in U:
    g=sum(gen[u].values()) if gen[u] else np.zeros(H);D[u]=1-np.clip(np.maximum(blk[u],g/CAP[u]),0,1)
    pg=sum(pgen[u].values()) if pgen[u] else np.zeros(H);D['plan '+u]=np.minimum(np.clip(np.maximum(pblk[u],pg/CAP[u]),0,1),1-D[u])
D.to_pickle(DATA/'open-reactors-availability.pkl')
D=D[U]
print(D.groupby(D.index.year).mean().round(3))
from fleet import load
s,_=load();e=(D*pd.Series(CAP)).sum(axis=1)/sum(CAP.values());k=s.dropna().index.intersection(e.index)
print('corr',np.corrcoef(s[k],e[k])[0,1],'MAE',(s[k]-e[k]).abs().mean());c=pd.DataFrame({'real':s[k],'umm':e[k]});print(c.groupby(c.index.strftime('%Y-%m')).mean().round(2).T.to_string())
