from paths import OUT
import pickle,numpy as np,pandas as pd
xs=['w4','w3','wN','wDK','rDE','wNO','wFI','wPL','c4','c3','cN','cNO','cFI']
Zs=['SE2','SE3','SE4','DE','DK2']
def load_cmp():
    O,R,FO,ix=pickle.load(open(OUT/'cal.pkl','rb'));d=pd.read_pickle(OUT/'daily.pkl')
    M={k:pd.DataFrame(v,index=ix.tz_convert('Europe/Stockholm'),columns=Zs).resample('D').mean().reindex(d.index) for k,v in O.items()}
    return O,R,FO,ix,d,M
def fe(q,k):return q-q.groupby(k).transform('mean')
def ols(q,Y,cols,cl,n_fe=0):
    """OLS with CR1 small-sample cluster-robust standard errors."""
    A=q[cols].values;N,K=A.shape;b=np.linalg.lstsq(A,Y,rcond=None)[0];e=Y-A@b;B=np.linalg.pinv(A.T@A)
    ug=np.unique(cl);G=len(ug)
    S=sum(np.outer(s,s) for s in [A[cl==c].T@e[cl==c] for c in ug])
    scale=(G/max(G-1,1))*((N-1)/max(N-K-n_fe,1))
    return b,np.sqrt(np.maximum(0.,np.diag(B@S@B)*scale))
if __name__=='__main__':
    O,R,FO,ix,d,M=load_cmp()
    for lab,key in(('month',lambda i:i.strftime('%Y%m')),('quarter',lambda i:np.array([f'{t.year}{t.quarter}' for t in i]))):
      for nm,sel in(('all',d.index.year>0),('2025',d.index.year==2025),('to Aug26',d.index<'2026-09-01'),('from Sep26',d.index>='2026-09-01')):
        k=d[sel];g=key(k.index);n_fe=len(np.unique(g));q=fe(k[xs+['R','FO','pDE','pSE2','pSE3','pSE4']],g);cl=np.arange(len(q))//10
        # Compare without post-treatment pDE bias as primary check, and with pDE for reference
        c=['R','FO']+xs
        print('==',lab,nm)
        for z in('SE3','SE4'):
            b,s=ols(q,q['p'+z].values,c,cl,n_fe);o='  %s real: R %.1f±%.1f FO %.1f±%.1f | model FO'%(z,b[0],s[0],b[1],s[1])
            for kk in M:
                if kk[0]=='FO':o+=' f%s/w%d:%.1f'%(kk[3],kk[4],ols(q,fe(M[kk][sel],g)[z].values,c,cl,n_fe)[0][1])
            o+=' | R'
            for kk in M:
                if kk[0]=='R' and kk[3]==1 :o+=' a%s,%s/w%d:%.1f'%(kk[1],kk[2],kk[4],ols(q,fe(M[kk][sel],g)[z].values,c,cl,n_fe)[0][0])
            print(o)
