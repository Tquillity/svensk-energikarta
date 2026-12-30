import time
import model as m,numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
X=m.X
W={z:X['w_'+z].values for z in('SE1','SE2','SE3','SE4','DK1','DK2')};W['DE']=X.de_w.values
mm=lambda a:pd.Series(a).groupby(m.mon).transform('mean').values
C={'none':({},{}),'SE3+1':({'SE3':1},{}),'SE4+1':({'SE4':1},{}),'SE3+1.785':({'SE3':1.785},{}),'SE4 3.5 offshore':({'SE4':W['SE4']/W['SE4'].mean()*3.5*.49},{}),
'flat wind':({z:mm(a)-a for z,a in W.items()},dict(water_iters=1)),
'2xSE':({z:W[z] for z in W if z[:2]=='SE'},{}),'2xall':(W,{}),
'extreme':({**{z:W[z] for z in W if z[:2]=='SE'}},{})}
s=sum(W[z] for z in W if z[:2]=='SE');o=sum(W[z] for z in W if z[:2]!='SE')
C['extreme']=({z:W[z]*(1+o.mean()/s.mean()) for z in W if z[:2]=='SE'},{})
def f(k):
    t=time.time();r=m.run(*C[k][:1],**C[k][1]);return k,r,time.time()-t
if __name__=='__main__':
  with ProcessPoolExecutor(4) as ex:
    for k,r,t in ex.map(f,C):
      print(k,round(t),'s unsolved',r['unsolved'],'res',round(r['residual'],3),'water',round(r['water_err'],4),'spill',round(sum(r['spill'][z][r['year']==2026].sum() for z in m.Z)/1000,1),'used/extra TWh',{z:(round(r['used'][z][r['year']==2026].sum()/1000,1),round(r['extra'][z][r['year']==2026].sum()/1000,1)) for z in m.Z if abs(r['extra'][z]).sum()>0})
      for y in(2025,2026):
        q=r['year']==y;print('  ',y,' '.join(f"{z}:{r['p0'][z][q].mean():.0f}>{r['p'][z][q].mean():.0f}" for z in m.Z))
      if k=='flat wind':
        d=pd.DataFrame({z+a:r[a][z] for z in('SE2','SE3','SE4','DK1','DE') for a in('p0','p')},index=X.index)
        d['ws']=W['SE3']+W['SE4'];d['wn']=W['SE1']+W['SE2'];d['wd']=W['DE']+W['DK1']+W['DK2'];g=d.resample('D').mean();g=g-g.groupby(g.index.strftime('%Y%m')).transform('mean')
        for z in('SE2','SE3','SE4','DK1','DE'):print('   ',z,'sd before/after',g[z+'p0'].std().round(1),g[z+'p'].std().round(1),'corr with S wind',round(g[z+'p0'].corr(g.ws),2),round(g[z+'p'].corr(g.ws),2),'DE/DK wind',round(g[z+'p0'].corr(g.wd),2),round(g[z+'p'].corr(g.wd),2),'N',round(g[z+'p0'].corr(g.wn),2),round(g[z+'p'].corr(g.wn),2))
