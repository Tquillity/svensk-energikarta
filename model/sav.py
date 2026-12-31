"""Weather-corrected SE4 power consumption since 2017 using eSett Open Data and SMHI daily temperatures.
Requires SMHI CSV files t{st}-corrected-archive.csv and t{st}-latest-months.csv for stations 52350 (Malmo), 64510 (Vaxjo), 62040 (Halmstad)."""
import json,os,time,urllib.request,pandas as pd,numpy as np
from concurrent.futures import ThreadPoolExecutor
def fetch(url):
    err=None
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'python'}),timeout=120) as r:
                return r.read().decode('utf8')
        except Exception as e:
            err=e;time.sleep(2*(i+1))
    raise RuntimeError(f'Failed to fetch {url}: {err}')
def g(y):
    p=f'e{y}.json'
    if not os.path.exists(p):
        # Start at Dec 31 23:00Z to cover Jan 1 00:00 CET
        t=fetch(f'https://api.opendata.esett.com/EXP15/Aggregate?start={y-1}-12-31T23:00:00.000Z&end={y+1}-01-01T00:00:00.000Z&mba=10Y1001A1001A47J&resolution=hour')
        open(p,'w').write(t)
    try:return pd.DataFrame(json.load(open(p)))
    except Exception as e:print(y,e,open(p).read()[:200])
with ThreadPoolExecutor(3) as e:D=[x for x in e.map(g,range(2017,2027)) if x is not None and len(x)]
a=pd.concat(D).drop_duplicates('timestampUTC');print(a.iloc[0].to_dict())
c=a.set_index(pd.to_datetime(a.timestampUTC,utc=True).dt.tz_convert('Europe/Stockholm'))['total'].abs().sort_index()
def T(st):
    o=[]
    for p in('corrected-archive','latest-months'):
        r=[l.split(';') for l in open(f't{st}-{p}.csv') if l[:2]=='20' and l.count(';')>=4];o.append(pd.Series({pd.Timestamp(x[2]):float(x[3]) for x in r}))
    s=pd.concat(o);return s[~s.index.duplicated()]
t=pd.concat([T(s) for s in(52350,64510,62040)],axis=1).mean(axis=1).sort_index()
# Keep only complete days (>=23 hours) before averaging
cnt=c.resample('D').count();d=c.resample('D').mean().where(cnt>=23);d.index=d.index.tz_localize(None)
# Compute temperature lag on complete daily grid BEFORE joining/dropping missing dates
h_all=(15-t.asfreq('D')).clip(lower=0);h1_all=h_all.shift(1)
q=pd.DataFrame(dict(c=d,t=t,h=h_all,h1=h1_all)).dropna()
q['we']=(q.index.dayofweek>=5)*1.
# Swedish winter holiday dummy (Christmas Eve through New Year's Day + Epiphany)
q['hol']=(((q.index.month==12)&(q.index.day>=24))|((q.index.month==1)&(q.index.day.isin([1,6]))))*1.
w=q[q.index.month.isin([10,11,12,1,2,3])].copy();w['s']=w.index.year-(w.index.month<7)
w['p']=w.index.strftime('%Y-%m')
X_fe=pd.concat([pd.get_dummies(w.s,prefix='s'),pd.get_dummies(w.index.month,prefix='m',drop_first=True)],axis=1).astype(float)
xx=pd.concat([w[['h','h1','we','hol']],X_fe],axis=1)
b=np.linalg.lstsq(xx.values,w.c.values,rcond=None)[0];print('MW per degree',(b[0]+b[1]).round(1) if b[0]>5 else b[:4])

w['r']=w.c-w[['h','h1','we','hol']].values@b[:4]
# Symmetric Nov 1 - Dec 25 window across all years (includes Nov 30, excludes post-Christmas Dec 26-29 absent in 2026)
g=w[(w.index.month==11)|((w.index.month==12)&(w.index.day<=25))];y=g.index.year;base=(g[['h','h1','we','hol']].values@b[:4]).mean()
print(pd.DataFrame(dict(level=g.r.groupby(y).mean()+base,raw=g.c.groupby(y).mean(),t=g.t.groupby(y).mean(),n=g.c.groupby(y).size())).round(1))
z=w.groupby('p').r.mean();print({k:round(v+base) for k,v in z.items() if k[-2:] in('10','11','12','01')})
