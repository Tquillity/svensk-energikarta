import model as m,numpy as np,pandas as pd
X=m.X;L=X.index.tz_convert('Europe/Stockholm')
D=pd.DataFrame(index=L)
D['w4']=X.w_SE4.values+X.s_SE4.values;D['w3']=X.w_SE3.values+X.s_SE3.values;D['wN']=X.w_SE1.values+X.s_SE1.values+X.w_SE2.values+X.s_SE2.values;D['nuc']=X.n_SE3.values
D['wDK1']=X.w_DK1.values+X.s_DK1.values;D['wDK2']=X.w_DK2.values+X.s_DK2.values;D['rDE']=(X.de_nl if 'de_nl' in X else X.de_load-X.de_w-X.de_s).values;D['wNO']=X.no_w.values;D['wFI']=X.fi_w.values;D['rPL']=(X.pl_load-X.pl_w-X.pl_s).values
D['c4']=X.c_SE4.values;D['c3']=X.c_SE3.values;D['cN']=X.c_SE1.values+X.c_SE2.values;D['cNO']=X.no_load.values;D['cFI']=X.fi_load.values
xs=list(D);P=pd.DataFrame({z:m.P0[:,m.zi[z]] for z in m.Z},index=L)
for lab,fr in(('daily','D'),('weekly','W')):
    d=D.join(P,rsuffix='_p').resample(fr).mean().dropna()
    g=d.index.strftime('%Y%m') if fr=='D' else pd.Index([f'{t.year}{(t.month-1)//3}' for t in d.index])
    q=d-d.groupby(g).transform('mean')
    for y in((2025,2026),(2025,),(2026,)):
        k=q[d.index.year.isin(y)];A=k[xs].values;n_fe=g[d.index.year.isin(y)].nunique();dof=max(1,len(k)-len(xs)-n_fe)
        print(lab,y,len(k))
        for z in('SE2','SE3','SE4','DK1','DK2','DE'):
            Y=k[z].values;b,*_=np.linalg.lstsq(A,Y,rcond=None);e=Y-A@b;s2=(e@e)/dof
            se=np.sqrt(np.diag(np.linalg.pinv(A.T@A))*s2)
            print('  ',z,'R2',round(1-(e@e)/max(Y@Y,1e-9),2),{x:f'{b[i]:.1f}±{se[i]:.1f}' for i,x in enumerate(xs) if x in('w4','w3','wN','nuc','wDK1','wDK2','rDE')})
