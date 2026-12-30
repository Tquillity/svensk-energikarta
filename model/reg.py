from paths import DATA,OUT
import model as m,numpy as np,pandas as pd
print(list(m.X.columns)[53:]);X=m.X
AV=pd.read_pickle(DATA/'open-reactors-availability.pkl')
CAP={'Forsmark 1':1.103,'Forsmark 2':1.121,'Forsmark 3':1.172,'Oskarshamn 3':1.400,'Ringhals 3':1.084,'Ringhals 4':1.134}
AV=AV.reindex(X.index).ffill().bfill()
tot=sum((1-AV[u])*c for u,c in CAP.items());pl=sum(AV['plan '+u]*c for u,c in CAP.items());un=(tot-pl).clip(lower=0)
D=pd.DataFrame(index=X.index);D['nuc']=X.n_SE3;D['tot']=tot;D['un']=un;D['pl']=pl
D['w4']=X.w_SE4+X.s_SE4;D['w3']=X.w_SE3+X.s_SE3;D['wN']=X.w_SE1+X.w_SE2;D['wDK']=X.w_DK1+X.w_DK2+X.s_DK1+X.s_DK2;D['rDE']=m.RL;D['wNO']=X.no_w;D['wFI']=X.fi_w;D['wPL']=X.pl_load-X.pl_w-X.pl_s
D['c4']=X.c_SE4;D['c3']=X.c_SE3;D['cN']=X.c_SE1+X.c_SE2;D['cNO']=X.no_load;D['cFI']=X.fi_load
xs=[c for c in D if c not in('nuc','tot','un','pl')]
for z in('SE2','SE3','SE4','DE','DK1','DK2','NO1','FI'):D['p'+z]=m.P0[:,m.zi[z]]
d=D.resample('D').mean().dropna();print(d[['nuc','tot','un','pl']].describe().round(2));print(d[['nuc','tot','un','pl']].corr().round(2))
print(d.groupby(d.index.strftime('%Y-%m'))[['nuc','tot','un','pl','pSE3','pSE4','pDE']].mean().round(2).to_string())
def fe(q,k):return q-q.groupby(k).transform('mean')
def iv(q,y,xend,z,xs,cl):
    W=q[xs].values;P=lambda a:a-W@np.linalg.lstsq(W,a,rcond=None)[0]
    Y,E,ZZ=P(q[y].values),P(q[xend].values),P(q[z].values);b=(ZZ@Y)/(ZZ@E);e=(Y-b*E)*ZZ;g=pd.Series(e).groupby(cl).sum().values;return b,np.sqrt((g**2).sum()*len(g)/(len(g)-1))/abs(ZZ@E)
for lab,key in(('month FE',lambda i:i.strftime('%Y%m')),('quarter FE',lambda i:np.array([f'{t.year}{t.quarter}' for t in i])),('year FE',lambda i:i.strftime('%Y'))):
  for y0 in((2025,2026),(2025,),(2026,)):
    k=d[np.isin(d.index.year,y0)];q=fe(k,key(k.index));cl=np.arange(len(q))//10
    print(lab,y0,{z:' OLS %.1f±%.1f IVtot %.1f±%.1f IVun %.1f±%.1f'%(*iv(q,'p'+z,'nuc','nuc',xs,cl),*iv(q,'p'+z,'nuc','tot',xs,cl),*iv(q,'p'+z,'nuc','un',xs,cl)) for z in('SE3','SE4')},'+DE price',{z:'%.1f±%.1f'%iv(q,'p'+z,'nuc','tot',xs+['pDE'],cl) for z in('SE3','SE4')})
print('==== by plant')
R=((1-AV['Ringhals 3'])*1.084+(1-AV['Ringhals 4'])*1.134);O=(1-AV['Oskarshamn 3'])*1.4;F=tot-R-O
d['R']=R.resample('D').mean();d['F']=F.resample('D').mean();d['O']=O.resample('D').mean();d['FO']=d.F+d.O
fl=pd.Series(m.F0[:,m.LN.index('SE3-SE4')],index=X.index).resample('D').mean();d['f34']=fl
f23=pd.Series(m.F0[:,m.LN.index('SE2-SE3')],index=X.index).resample('D').mean();d['f23']=f23
for lab,key in(('month FE',lambda i:i.strftime('%Y%m')),('quarter FE',lambda i:np.array([f'{t.year}{t.quarter}' for t in i]))):
  for y0 in((2025,2026),(2025,),(2026,)):
    k=d[np.isin(d.index.year,y0)];q=fe(k,key(k.index));cl=np.arange(len(q))//10
    for y in('pSE2','pSE3','pSE4','pDK2','pDE','f34','f23'):
      a='%.2f±%.2f'%iv(q,y,'R','R',xs+['FO'],cl);b='%.2f±%.2f'%iv(q,y,'FO','FO',xs+['R'],cl);print(lab,y0,y,'Ringhals out',a,'Forsm+Osk out',b)
print('==== control')
d['pDEn']=d.pDE; 
for y in('SE2','SE3','SE4','DK2','NO1','FI'):d['g'+y]=d['p'+y]
d['nR']=X.n_SE3.resample('D').mean()
for lab,key in(('month FE',lambda i:i.strftime('%Y%m')),('quarter FE',lambda i:np.array([f'{t.year}{t.quarter}' for t in i]))):
  for nm,sel in(('all',d.index.year>0),('2025',d.index.year==2025),('2026',d.index.year==2026),('to Aug26',d.index<'2026-09-01'),('from Sep26',d.index>='2026-09-01')):
    k=d[sel];q=fe(k,key(k.index));cl=np.arange(len(q))//10
    print(lab,nm,'| sd R %.2f'%q.R.std(),{y:'R %.1f±%.1f FO %.1f±%.1f'%(*iv(q,'p'+y,'R','R',xs+['FO','pDE'],cl),*iv(q,'p'+y,'FO','FO',xs+['R','pDE'],cl)) for y in('SE2','SE3','SE4','DK2')})
print('--- Ringhals daily outage changes')
r=d[['R','F','O']];s=r.rolling(3).mean()
for c in r:
    j=r[c].diff().abs()>.4;print(c,[(str(t.date()),round(r[c].diff()[t],2)) for t in r.index[j]])
d.to_pickle(OUT/'daily.pkl')
