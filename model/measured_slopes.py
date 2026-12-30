import model as m,numpy as np,pandas as pd
X=m.X;L=X.index.tz_convert('Europe/Stockholm')
D=pd.DataFrame(index=X.index)
D['w4']=X.w_SE4+X.s_SE4;D['w3']=X.w_SE3+X.s_SE3;D['wN']=X.w_SE1+X.w_SE2;D['nuc']=X.n_SE3
D['wDK']=X.w_DK1+X.w_DK2+X.s_DK1+X.s_DK2;D['rDE']=X.de_nl if 'de_nl' in X else X.de_load-X.de_w-X.de_s;D['wNO']=X.no_w;D['wFI']=X.fi_w;D['wPL']=X.pl_load-X.pl_w-X.pl_s
D['c4']=X.c_SE4;D['c3']=X.c_SE3;D['cN']=X.c_SE1+X.c_SE2;D['cNO']=X.no_load;D['cFI']=X.fi_load
xs=list(D);P=pd.DataFrame({z:m.P0[:,m.zi[z]] for z in m.Z},index=X.index)
for lab,fr in(('daily','D'),('weekly','W')):
    d=D.join(P,rsuffix='_p').resample(fr).mean().dropna()
    g=d.index.strftime('%Y%m') if fr=='D' else pd.Index([f'{t.year}{(t.month-1)//3}' for t in d.index])
    q=d-d.groupby(g).transform('mean')
    for y in((2025,2026),(2025,),(2026,)):
        k=q[d.index.year.isin(y)];A=k[xs].values
        print(lab,y,len(k));
        for z in('SE2','SE3','SE4','DK1','DE'):
            Y=k[z].values;b,*_=np.linalg.lstsq(A,Y,rcond=None);e=Y-A@b;se=np.sqrt(np.diag(np.linalg.inv(A.T@A))*e.var()*1.5)
            print('  ',z,'R2',round(1-e.var()/Y.var(),2),{x:f'{b[i]:.1f}±{se[i]:.1f}' for i,x in enumerate(xs) if x in('w4','w3','wN','nuc','wDK','rDE')})
