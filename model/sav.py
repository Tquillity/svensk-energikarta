import json,subprocess,pandas as pd,numpy as np,io,os
from concurrent.futures import ThreadPoolExecutor
def g(y):
    p=f'e{y}.json'
    if not os.path.exists(p):
        t=subprocess.run(['curl','-sS','-m','120',f'https://api.opendata.esett.com/EXP15/Aggregate?start={y}-01-01T00:00:00.000Z&end={y+1}-01-01T00:00:00.000Z&mba=10Y1001A1001A47J&resolution=hour'],capture_output=True,text=True).stdout;open(p,'w').write(t)
    try:return pd.DataFrame(json.load(open(p)))
    except Exception as e:print(y,open(p).read()[:200])
with ThreadPoolExecutor(3) as e:D=[x for x in e.map(g,range(2017,2027)) if x is not None and len(x)]
a=pd.concat(D);print(a.iloc[0].to_dict());c=a.set_index(pd.to_datetime(a.timestampUTC,utc=True).dt.tz_convert('Europe/Stockholm'))['total'].abs()
def T(st):
    o=[]
    for p in('corrected-archive','latest-months'):
        r=[l.split(';') for l in open(f't{st}-{p}.csv') if l[:2]=='20' and l.count(';')>=4];o.append(pd.Series({pd.Timestamp(x[2]):float(x[3]) for x in r}))
    s=pd.concat(o);return s[~s.index.duplicated()]
t=pd.concat([T(s) for s in(52350,64510,62040)],axis=1).mean(axis=1).sort_index()
d=c.resample('D').mean();d.index=d.index.tz_localize(None);q=pd.DataFrame(dict(c=d,t=t)).dropna()
q['h']=(15-q.t).clip(lower=0);q['h1']=q.h.shift(1);q['we']=(q.index.dayofweek>=5)*1.;q=q.dropna()
w=q[q.index.month.isin([10,11,12,1,2,3])].copy();w['s']=w.index.year-(w.index.month<7)
w['p']=w.index.strftime('%Y-%m');X=pd.get_dummies(w.s).astype(float);xx=pd.concat([w[['h','h1','we']],X],axis=1)
b=np.linalg.lstsq(xx.values,w.c.values,rcond=None)[0];print('MW per degree',(b[0]+b[1]).round(1) if b[0]>5 else b[:3])

w['r']=w.c-w[['h','h1','we']].values@b[:3]
g=w[w.index.month.isin([11,12])&(w.index.day<=29)];y=g.index.year;base=(g[['h','h1','we']].values@b[:3]).mean()
print(pd.DataFrame(dict(level=g.r.groupby(y).mean()+base,raw=g.c.groupby(y).mean(),t=g.t.groupby(y).mean(),n=g.c.groupby(y).size())).round(1))
z=w.groupby('p').r.mean();print({k:round(v+base) for k,v in z.items() if k[-2:] in('10','11','12','01')})
