"""Hourly output of the six closed reactors if they had run at the same share of capacity as the six still open.
Net MW from World Nuclear Association. Output: GW per price area, indexed by UTC hour."""
from paths import DATA
import pandas as pd
CSV=DATA/'sweden-hourly-electricity-2025-2026.csv'
OPEN={'Forsmark 1':1103,'Forsmark 2':1121,'Forsmark 3':1172,'Oskarshamn 3':1400,'Ringhals 3':1084,'Ringhals 4':1134}
CLOSED={'SE4':{'Barsebäck 1':600,'Barsebäck 2':600},'SE3':{'Oskarshamn 1':473,'Oskarshamn 2':638,'Ringhals 1':881,'Ringhals 2':852}}
def load():
    d=pd.read_csv(CSV);d['t']=pd.to_datetime(d.hour_start_utc,utc=True)
    n=d.pivot(index='t',columns='price_area',values='nuclear_mwh').sum(axis=1,min_count=1)
    share=(n/sum(OPEN.values())).clip(0,1)
    return share,{z:share*sum(v.values())/1000 for z,v in CLOSED.items()}
if __name__=='__main__':
    s,x=load();L=s.index.tz_convert('Europe/Stockholm')
    print(s.isna().sum(),s.groupby(L.year).agg(['mean','max','min']))
    for z in x:print(z,x[z].groupby(L.year).agg(['mean','sum','max']))
    m=(L>='2026-10-28')&(L<'2026-12-24');print('57 days share',s[m].mean(),{z:x[z][m].mean() for z in x})
    print('lowest hours',s[s<.1].index[:3],(s<.1).sum())
