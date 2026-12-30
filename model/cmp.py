from paths import OUT
import pickle,numpy as np,pandas as pd,sys
O,R,FO,ix=pickle.load(open(OUT/'cal.pkl','rb'));d=pd.read_pickle(OUT/'daily.pkl')
Zs=['SE2','SE3','SE4','DE','DK2'];M={k:pd.DataFrame(v,index=ix,columns=Zs).resample('D').mean().reindex(d.index) for k,v in O.items()}
xs=['w4','w3','wN','wDK','rDE','wNO','wFI','wPL','c4','c3','cN','cNO','cFI']
def fe(q,k):return q-q.groupby(k).transform('mean')
def ols(q,Y,cols,cl):
    A=q[cols].values;b=np.linalg.lstsq(A,Y,rcond=None)[0];e=Y-A@b;B=np.linalg.pinv(A.T@A);S=sum(np.outer(s,s) for s in [A[cl==c].T@e[cl==c] for c in np.unique(cl)]);return b,np.sqrt(np.diag(B@S@B))
rows=[]
for lab,key in(('month',lambda i:i.strftime('%Y%m')),('quarter',lambda i:np.array([f'{t.year}{t.quarter}' for t in i]))):
  for nm,sel in(('all',d.index.year>0),('2025',d.index.year==2025),('to Aug26',d.index<'2026-09-01'),('from Sep26',d.index>='2026-09-01')):
    k=d[sel];g=key(k.index);q=fe(k[xs+['R','FO','pDE','pSE2','pSE3','pSE4']],g);cl=np.arange(len(q))//10;c=['R','FO']+xs+['pDE']
    print('==',lab,nm)
    for z in('SE3','SE4'):
        b,s=ols(q,q['p'+z].values,c,cl);o='  %s real: R %.1f±%.1f FO %.1f±%.1f | model FO'%(z,b[0],s[0],b[1],s[1])
        for kk in M:
            if kk[0]=='FO':o+=' f%s/w%d:%.1f'%(kk[3],kk[4],ols(q,fe(M[kk][sel],g)[z].values,c,cl)[0][1])
        o+=' | R'
        for kk in M:
            if kk[0]=='R' and kk[3]==1 :o+=' a%s,%s/w%d:%.1f'%(kk[1],kk[2],kk[4],ols(q,fe(M[kk][sel],g)[z].values,c,cl)[0][0])
        print(o)
