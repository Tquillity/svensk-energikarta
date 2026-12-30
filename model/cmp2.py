from paths import OUT,HERE as ROOT
import sys;src=open(ROOT/'cmp.py').read().split("for lab,key")[0];exec(src)
for lab,key in(('month',lambda i:i.strftime('%Y%m')),('quarter',lambda i:np.array([f'{t.year}{t.quarter}' for t in i]))):
  for nm,sel in(('all',d.index.year>0),('to Aug26',d.index<'2026-09-01'),('from Sep26',d.index>='2026-09-01')):
    k=d[sel];g=key(k.index);q=fe(k[xs+['R','F','O','FO','pDE','pSE3','pSE4']],g);cl=np.arange(len(q))//10;c=['R','FO']+xs+['pDE']
    for z in('SE3','SE4'):
        b,s=ols(q,q['p'+z].values,c,cl);b3,s3=ols(q,q['p'+z].values,['R','F','O']+xs+['pDE'],cl)
        print(lab,nm,z,'real R %.1f±%.1f F %.1f±%.1f O %.1f±%.1f'%tuple(x for i in range(3) for x in(b3[i],s3[i])),'| model R',{f's{kk[1]} f{kk[3]}':round(ols(q,fe(M[kk][sel],g)[z].values,c,cl)[0][0],1) for kk in M if kk[2]=='s'},'FO',{f'f{kk[3]}':round(ols(q,fe(M[kk][sel],g)[z].values,c,cl)[0][1],1) for kk in M if kk[0]=='FO' and kk[4]==40})
# events: sudden changes >=0.6 GW, 4 days before vs 4 days after
b,s_=ols(q0:=fe(d[xs+['R','FO','pDE','pSE3','pSE4']],d.index.strftime('%Y%m')),q0['pSE4'].values,['R','FO']+xs+['pDE'],np.arange(len(d))//10)
cx=xs+['pDE'];bc=b[2:]
b3,_=ols(q0,q0['pSE3'].values,['R','FO']+xs+['pDE'],np.arange(len(d))//10)
rows=[]
for grp in('R','FO'):
    x=d[grp];ch=x.shift(-1).rolling(1).mean()-x.shift(1);big=ch.abs()>.6;last=None
    for t in d.index[big.fillna(False)]:
        if last is not None and (t-last).days<5:continue
        last=t;a=d.loc[t-pd.Timedelta('4D'):t-pd.Timedelta('1D')];z=d.loc[t+pd.Timedelta('1D'):t+pd.Timedelta('4D')]
        if len(a)<4 or len(z)<4:continue
        D=z.mean()-a.mean()
        if abs(D[grp])<.5:continue
        pr={}
        for nm,kR in(('old',('R',0,0,1.,40)),('new',('R',.5,'s',1.,40))):
            pr[nm]=sum((M[kk].loc[z.index].mean()-M[kk].loc[a.index].mean())['SE4'] for kk in(kR,('FO',0,0,1.,40)))
        rows.append((grp,str(t.date()),round(D['R'],2),round(D['FO'],2),round(D.pSE4,1),round(D.pSE4-D[cx]@bc,1),round(pr['old'],1),round(pr['new'],1)))
e=pd.DataFrame(rows,columns='grp day dR dFO raw adj old new'.split());print(e.to_string())
for g_ in('R','FO'):
    w=e[e.grp==g_];print(g_,len(w),{k:(round(np.polyfit(w[k],w.adj,0)[0],1),'slope0 %.2f'%((w[k]@w.adj)/(w[k]@w[k])),'corr %.2f'%np.corrcoef(w[k],w.adj)[0,1],'rmse %.1f'%((w.adj-w[k])**2).mean()**.5) for k in('old','new')},'same sign',(np.sign(w.adj)==np.sign(w.new)).mean())
e.to_pickle(OUT/'events.pkl')
