"""Build model input table (hourly, UTC, GW and EUR/MWh) from the raw downloads. Usage: python3 prepare_data.py RAWDIR OUT.pkl"""
from paths import DATA
import json,sys,numpy as np,pandas as pd
RAW,OUT=sys.argv[1:3]
F=DATA/'sweden-hourly-electricity-2025-2026.csv'
d=pd.read_csv(F);d['t']=pd.to_datetime(d.hour_start_utc,utc=True)
piv=lambda c:d.pivot(index='t',columns='price_area',values=c)
ix=piv('price_eur_per_kwh').index;X=pd.DataFrame(index=ix)
# Guard near-zero EUR prices (avoid +/-inf and rounding amplification) and aggregate by Stockholm delivery day
_sek,_eur=piv('price_sek_per_kwh'),piv('price_eur_per_kwh')
_fx_hr=(_sek/_eur.where(_eur.abs()>.01)).median(axis=1)
_day_se=ix.tz_convert('Europe/Stockholm').strftime('%Y-%m-%d')
X['fx']=_fx_hr.groupby(_day_se).transform('median').ffill().bfill()
def ser(j,v):return pd.Series(v,index=pd.to_datetime(j['unix_seconds'],unit='s',utc=True),dtype=float)
def load(p):return [json.load(open(f'{RAW}/{p}_{y}.json')) for y in(2025,2026)]
def join(l):
    s=pd.concat(l);return s[~s.index.duplicated()].resample('h').mean().reindex(ix)
for z in 'SE1 SE2 SE3 SE4 DK1 DK2 DE-LU NO1 NO2 NO3 NO4 NO5 FI PL LT NL'.split():X['p_'+z]=join([ser(j,j['price']) for j in load('p_'+z)])
P=piv('price_eur_per_kwh')*1000
for z in P:X['p_'+z]=P[z].fillna(X['p_'+z])
# Preserve NaN when eSett total production is missing instead of turning missing hours into phantom 0 GW blackouts
PR=piv('total_production_mwh')/1000
g=lambda c:piv(c).fillna(0).where(PR.notna())/1000
C,W,S,H,N=piv('consumption_mwh')/1000,g('wind_onshore_mwh')+g('wind_offshore_mwh'),g('solar_mwh'),g('hydro_mwh'),g('nuclear_mwh')
for z in P:
    for k,q in dict(c=C,w=W,s=S,h=H,n=N,pr=PR).items():X[f'{k}_{z}']=q[z]
for c in('de','no','fi','pl'):
    J=load('g_'+c);names={q['name'] for j in J for q in j['production_types']}
    G={n:join([ser(j,next((q['data'] for q in j['production_types'] if q['name']==n),[None]*len(j['unix_seconds']))) for j in J])/1000 for n in names}
    X[c+'_load']=G['Load'];X[c+'_w']=sum(G[n].fillna(0) for n in G if n.startswith('Wind')).where(G['Load'].notna());X[c+'_s']=(G['Solar'].fillna(0) if 'Solar' in G else pd.Series(0.,index=ix)).where(G['Load'].notna())
    X[c+'_h']=sum(G[n].fillna(0) for n in G if n.startswith('Hydro') and 'consumption' not in n).where(G['Load'].notna())
r=pd.concat([pd.DataFrame(json.load(open(f'{RAW}/dg_{y}.json'))['records']) for y in(2025,2026)])
r['t']=pd.to_datetime(r.TimeUTC,utc=True)
if 'Version' in r.columns:r=r.sort_values('Version',ascending=False)
r=r.drop_duplicates(['t','PriceArea'])
for z in('DK1','DK2'):
    q=r[r.PriceArea==z].set_index('t').drop(columns=['TimeUTC','TimeDK','PriceArea','Version']).astype(float).resample('h').mean().reindex(ix)/1000
    X['c_'+z]=q.GrossCon;X['w_'+z]=q.OffshoreWindPower+q.OnshoreWindPower;X['s_'+z]=q.SolarPower
    for a,b in dict(GreatBelt='gb',Germany='de',Sweden='se',Norway='no',Netherlands='nl',GreatBritain='uk').items():X[f'x_{z}_{b}']=q['Exchange'+a]
# country flows, + = import to first country, GW
for c in('se','no','fi','de'):
    J=load('x_'+c)
    for n in {q['name'] for j in J for q in j['countries']}-{'sum'}:
        X[f'f_{c}_{n}']=join([ser(j,next((q['data'] for q in j['countries'] if q['name']==n),[None]*len(j['unix_seconds']))) for j in J])
X=X.copy();X.to_pickle(OUT)
print(X.index[0],X.index[-1]);n=X.isna().sum();print(n[n>0].to_string())
print(X.groupby(X.index.year)[[c for c in X if c[:2] in('p_','w_') or c.endswith('_w')]].mean().T.round(2).to_string())
