"""Shared price model for the Swedish Energy map: what if there had been more production in 2025-2026?

Starts from the real hour, so run() without changes returns the real prices exactly. Then it adds production per price
area and finds new prices where every area balances. Rules:
- Lines move freely up to capacity in hours when two prices matched. When they differed the line answers only weakly (fitted), up to its average allotted capacity.
- Hydro answers to price inside its observed hourly range, but uses the same water over each period (default: the calendar year).
- Germany follows a fitted price curve against residual load. Other areas answer linearly (thermal plants, demand, trade beyond the model).
- New output is curtailed first when the price reaches zero (or the real price, if that was already below zero).
  If that is not enough, existing wind is also shut off and hydro water spilled ('spill'); so useful extra energy = used - spill.

    from model import run, X, Z
    r = run(extra={'SE3': gw_array_or_number, 'SE4': ...})
    r['p'][z], r['p0'][z]  EUR/MWh, new and real;  r['flow']['SE3-SE4'] GW, + = towards the second area;  r['used'][z] extra GW after curtailment
Options
    flex=1        size of all price responses. 0.5 = prices move about twice as much, 2 = about half as much
    hydro_flex=1  extra factor on hydro only;  hydro_period='Y'|'Q'|'M'  period over which the water must balance
    dispatch=[{'area':'SE4','gw':.6,'cost':200}]  plants that run only when the price covers their fuel cost
    cap={'SE3-SE4':+.9}  add capacity (GW) in both directions, negative removes;  also lifts the limit in hours when the line was full
    shift={'DE':20,...}  fuel-cost change (EUR/MWh) of the plants in an area, for cheap-gas and dear-gas futures
    soft34, de_flex  factors on how much room the 'full' SE3-SE4 line has left, and on Germany's response
    cap=ringhals(gw)  the lines that come with output at Ringhals (version 2, 30 Dec 2026)
    limit={'DK2-SE4':0}  hard ceiling (GW) on flow in the named direction, e.g. no import from DK2
"""
from paths import DATA
import numpy as np,pandas as pd,os
HERE=os.path.dirname(os.path.abspath(__file__))
X=pd.read_pickle(os.environ.get('MODEL_DATA',DATA/'X.pkl'))
X=X[X.c_SE4.notna()&X.c_DK1.notna()&X.de_load.notna()&X.no_load.notna()&X.p_SE4.notna()].copy()
X=X.interpolate(limit=6).ffill().bfill() if X.isna().any().any() else X
_step=max(1,int(os.environ.get('MODEL_STEP',1)))
_L_tz=X.index.tz_convert('Europe/Stockholm')
T_full=len(X)
Z=['SE1','SE2','SE3','SE4','NO4','NO3','NO1','NO2','FI','DK1','DK2','DE','PL','LT','NL'];zi={z:i for i,z in enumerate(Z)}
P0_full=np.column_stack([X['p_'+{'DE':'DE-LU'}.get(z,z)].values for z in Z])
v=lambda c:X[c].values
# ---- lines: name, capacity forward, backward (GW)
L=[('SE1','SE2',3.3,3.3),('SE2','SE3',6.3,6.3),('SE3','SE4',4.5,2.8),('SE1','NO4',.6,.7),('SE2','NO4',.3,.25),('SE2','NO3',1.,.6),('SE3','NO1',2.1,2.1),
('SE1','FI',2.0,1.9),('SE3','FI',1.2,1.2),('SE3','DK1',.715,.715),('SE4','DK2',1.3,1.7),('SE4','DE',.615,.6),('SE4','PL',.6,.6),('SE4','LT',.7,.7),
('NO4','NO3',1.2,.4),('NO3','NO1',.6,.6),('NO1','NO2',3.5,3.5),('NO2','DK1',1.63,1.63),('NO2','DE',1.4,1.4),('NO2','NL',.7,.7),
('FI','LT',1.,1.),('DK1','DK2',.6,.6),('DK1','DE',2.5,2.5),('DK1','NL',.7,.7),('DK2','DE',.985,.985),('DE','PL',2.8,2.8),('DE','NL',5.,5.),('LT','PL',.5,.5)]
LN=[a+'-'+b for a,b,*_ in L];li={n:i for i,n in enumerate(LN)};A=np.array([zi[a] for a,*_ in L]);B=np.array([zi[l[1]] for l in L])
F0=np.zeros((T_full,len(L)));CF=np.tile([l[2] for l in L],(T_full,1)).astype(float);CB=np.tile([l[3] for l in L],(T_full,1)).astype(float)
def setf(n,x):F0[:,li[n]]=x
setf('SE4-DE',-v('f_se_Germany'));setf('SE4-PL',-v('f_se_Poland'));setf('SE4-LT',-v('f_se_Lithuania'));setf('SE4-DK2',v('x_DK2_se'));setf('SE3-DK1',v('x_DK1_se'))
setf('NO2-DK1',v('x_DK1_no'));setf('NO2-DE',v('f_de_Norway'));setf('NO2-NL',-v('f_no_Netherlands'));setf('FI-LT',-v('f_fi_Estonia'))
setf('DK1-DE',-v('x_DK1_de'));setf('DK2-DE',-v('x_DK2_de'));setf('DK1-NL',-v('x_DK1_nl'));setf('DK1-DK2',v('x_DK2_gb'));setf('DE-PL',-v('f_de_Poland'));setf('DE-NL',-v('f_de_Netherlands'))
net={z:v('pr_'+z)-v('c_'+z) for z in('SE1','SE2','SE3','SE4')} # + = export
f34=-net['SE4']+F0[:,li['SE4-DE']]+F0[:,li['SE4-PL']]+F0[:,li['SE4-LT']]+F0[:,li['SE4-DK2']];setf('SE3-SE4',f34)
# internal Swedish and Norwegian/Finnish links are not published per line: least squares around a simple split, honouring area balances and country totals
u=['SE1-SE2','SE2-SE3','SE1-NO4','SE2-NO4','SE2-NO3','SE3-NO1','SE1-FI','SE3-FI'];no=-v('f_se_Norway');fi=-v('f_se_Finland')
M=np.zeros((5,8));M[0,[0,2,6]]=1;M[1,[0]]=-1;M[1,[1,3,4]]=1;M[2,1]=-1;M[2,[5,7]]=1;M[3,[2,3,4,5]]=1;M[4,[6,7]]=1
b=np.column_stack([net['SE1'],net['SE2'],net['SE3']-f34-F0[:,li['SE3-DK1']],no,fi])
pr=np.column_stack([0*no+2,0*no+5,no*.15,no*.07,no*.23,no*.55,fi*.6,fi*.4]);Wi=np.diag([4,4,.15,.05,.2,.6,.4,.4])
adj=(b-pr@M.T)@np.linalg.pinv(M@Wi@M.T,rcond=1e-6)@(M@Wi);sol=pr+adj
for k,n in enumerate(u):setf(n,sol[:,k])
# ---- Germany: price against residual load, scaled by the month's price level (fitted on full hourly data before MODEL_STEP slicing)
RL_full=v('de_load')-v('de_w')-v('de_s');pde=P0_full[:,zi['DE']];mon_full=(_L_tz.year*12+_L_tz.month).values
lev_full=pd.Series(pde).groupby(mon_full).transform('median').values
bins=np.arange(-14,74,3.);mid=(bins[1:]+bins[:-1])/2;k=np.digitize(RL_full,bins)-1
md=np.array([np.median((pde/lev_full)[k==i]) if (k==i).sum()>15 else np.nan for i in range(len(mid))]);cnt=np.array([(k==i).sum() for i in range(len(mid))])
g=~np.isnan(md);mid,md,cnt=mid[g],md[g],cnt[g]
def iso(y,w):
    o=[]
    for a,c in zip(y,w):
        o.append([a,c,1])
        while len(o)>1 and o[-2][0]>=o[-1][0]:
            q=o.pop();r=o.pop();o.append([(q[0]*q[1]+r[0]*r[1])/(q[1]+r[1]),q[1]+r[1],q[2]+r[2]])
    return np.concatenate([[a]*n for a,_,n in o])
fy=iso(md,cnt)+np.arange(len(md))*.004;fxg=np.concatenate([[mid[0]-150],mid,[mid[-1]+40]])
fy=np.concatenate([[fy[0]-.6],fy,[fy[-1]+40*.05]])
f_=lambda rl:np.interp(rl,fxg,fy);inv=lambda y:np.interp(y,fy,fxg)
slope_inv=lambda y:np.interp(y+.02,fy,fxg)-np.interp(y-.02,fy,fxg)
# ---- linear responses, GW per EUR/MWh (demand, thermal, trade outside the model)
GAM=dict(SE1=.001,SE2=.001,SE3=.012,SE4=.006,NO4=.001,NO3=.002,NO1=.004,NO2=.008,FI=.02,DK1=.012,DK2=.010,DE=0,PL=.09,LT=.012,NL=.10)
gam=np.array([GAM[z] for z in Z])
H_full=np.zeros((T_full,len(Z)))
for z in('SE1','SE2','SE3'):H_full[:,zi[z]]=v('h_'+z)
for z,s in dict(NO4=.15,NO3=.13,NO1=.37,NO2=.35).items():H_full[:,zi[z]]=v('no_h')*s
H_full[:,zi['FI']]=v('fi_h')
hs=pd.DataFrame(H_full).groupby(mon_full);HMIN_full=hs.transform(lambda s:s.quantile(.01)).values;HMAX_full=np.maximum(pd.DataFrame(H_full).quantile(.995).values*np.ones((T_full,1)),H_full);HMIN_full=np.minimum(HMIN_full,H_full)
BH=H_full.mean(0)
yr_full=np.array(_L_tz.year);qtr_full=np.array(_L_tz.quarter)
W0_full=np.zeros((T_full,len(Z)))
for z in('SE1','SE2','SE3','SE4','DK1','DK2'):W0_full[:,zi[z]]=v('w_'+z)
for z,s_ in dict(NO4=.35,NO3=.35,NO1=.1,NO2=.2).items():W0_full[:,zi[z]]=v('no_w')*s_
W0_full[:,zi['FI']]=v('fi_w');W0_full[:,zi['DE']]=v('de_w');W0_full[:,zi['PL']]=v('pl_w');W0_full[:,zi['LT']]=1;W0_full[:,zi['NL']]=2
# markets are tighter at dear hours: compute daily ranks on full hourly data BEFORE MODEL_STEP slicing
rk_full=pd.DataFrame(P0_full).groupby(_L_tz.strftime('%Y%m%d').values).rank(pct=True).values
TI_full=np.where(rk_full<=1/3,1.6,np.where(rk_full<=2/3,.85,.65))
# ---- apply MODEL_STEP subsampling consistently after full-series statistics
X=X.iloc[::_step];T=len(X);fx=X.fx.values
P0=P0_full[::_step];F0=F0[::_step];CF=CF[::_step];CB=CB[::_step]
RL=RL_full[::_step];mon=mon_full[::_step];lev=lev_full[::_step]
H=H_full[::_step];HMIN=HMIN_full[::_step];HMAX=HMAX_full[::_step]
yr=yr_full[::_step];qtr=qtr_full[::_step];W0=W0_full[::_step];TI=TI_full[::_step]
# Remaining spillable existing output once hydro has already ramped down to HMIN (prevents negative hydro generation)
SPILL_H=np.maximum(HMIN,0.);SPILL=W0+SPILL_H
sp=P0[:,B]-P0[:,A];TOL=.75
HI0=np.maximum(CF,F0);LO0=np.minimum(-CB,F0);SG=np.where(sp>TOL,1,np.where(sp<-TOL,-1,0))
K=.5
# Fitted values (calibrate.py). soft: GW of extra flow per EUR/MWh wider price gap when a line is already 'full' (flow-based trade leaves some room), up to its capacity
PAR=dict(soft=np.full(len(L),.005),hyd=.0026,gam=np.ones(len(Z)),de=.8)
try:
    import json as _j;_q=_j.load(open(HERE+'/par.json'));PAR=dict(soft=np.array([_q['soft'][n] for n in LN]),hyd=_q['hyd'],gam=np.array([_q['gam'][z] for z in Z]),de=_q['de'])
except FileNotFoundError:pass
RINGHALS=.5 # share of the official line cuts that matches the measured price effect (Svenska kraftnat: Ringhals 3 [1,084 MW] out = 2,100 MW less SE3-SE4, 1,800 less SE2-SE3)
def ringhals(gw,s=None):
    """Lines that come with gw of output at Ringhals. Use: run(extra={'SE3':gw},cap=ringhals(gw)). For units beyond Ringhals 3 and 4 use half: ringhals(gw,RINGHALS/2)."""
    s=RINGHALS if s is None else s;return {'SE3-SE4':2.1/1.084*s*gw,'SE2-SE3':1.8/1.084*s*gw}
def run(extra=None,flex=1.,hydro_flex=1.,hydro_period='Y',dispatch=(),cap=None,limit=None,verbose=False,water_iters=40,shift=None,soft34=1.,de_flex=1.):
    E=np.zeros((T,len(Z)))
    for z,a in (extra or {}).items():E[:,zi[z]]=a
    Epos=np.maximum(E,0.);Eneg=np.minimum(E,0.)
    floor=np.minimum(P0,0.);hi,lo=HI0.copy(),LO0.copy()
    for n,c in (cap or {}).items():
        i=li[n];hi[:,i]=np.maximum(0.,hi[:,i]+c);lo[:,i]=np.minimum(0.,lo[:,i]-c)
    for n,c in (limit or {}).items():
        if n in li:hi[:,li[n]]=np.minimum(hi[:,li[n]],c)
        else:
            i=li['-'.join(n.split('-')[::-1])];lo[:,i]=np.maximum(lo[:,i],-c)
    lo=np.minimum(lo,hi)
    add=np.zeros((T,len(L)))
    for n,c in (cap or {}).items():add[:,li[n]]=c*SG[:,li[n]]
    # Positive capacity additions ramp smoothly to 0 as spread approaches 0 (prevents price inversion on low-spread hours)
    add_pos=np.where(add*SG>0,add,0.);add_neg=np.where(add*SG<0,add,0.)
    SH=np.zeros((T,len(Z)))
    for z,a in (shift or {}).items():SH[:,zi[z]]=a
    soft=PAR['soft'].copy();soft[li['SE3-SE4']]*=soft34;dfl=flex*de_flex
    ga=gam*PAR['gam']*flex*TI;bh=BH*PAR['hyd']*flex*hydro_flex*TI;de=zi['DE'];y0=f_(RL)
    per={'Y':yr,'Q':yr*10+qtr,'M':mon}[hydro_period];ps=np.unique(per);dv=np.zeros((T,len(Z)));hz=np.where(BH>0)[0]
    p=P0.copy()
    def ev(p,idx):
        d=p-P0[idx];S=ga[idx]*(d-SH[idx]);D=ga[idx].copy()
        h=bh[idx]*(d-dv[idx]);a,bb=(HMIN-H)[idx],(HMAX-H)[idx];S=S+np.clip(h,a,bb);D+=bh[idx]*((h>a)&(h<bb))
        y=y0[idx]+(d[:,de]-SH[idx][:,de])/lev[idx];S[:,de]+=(inv(y)-RL[idx])*dfl*PAR['de'];D[:,de]+=slope_inv(y)/.04/lev[idx]*dfl*PAR['de']
        # Curtail only positive extra generation near/below floor; never curtail negative E (charging, demand growth, removals)
        w=np.clip(p-floor[idx]+1,0,1);S+=Epos[idx]*w+Eneg[idx];D+=Epos[idx]*((w>0)&(w<1))
        ws=np.clip(floor[idx]-1-p,0,1);S-=SPILL[idx]*ws;D+=SPILL[idx]*((ws>0)&(ws<1))
        for q in dispatch:
            j=zi[q['area']];c_=np.broadcast_to(q['cost'],T)[idx];g__=np.broadcast_to(q['gw'],T)[idx];wd_=np.clip(p[:,j]-c_+.5,0,1);S[:,j]+=g__*wd_;D[:,j]+=g__*((wd_>0)&(wd_<1))
        s=p[:,B]-p[:,A];s0=sp[idx];g_=SG[idx];ka=soft*flex;f0_=F0[idx]
        ap=add_pos[idx];aw=np.clip(g_*s/2.,0.,1.)
        # Continuous, monotone congested-line curve: cap narrowing slope at |f0_|/|s0| on intuitive hours so
        # flow never reverses uphill while g_*s > 0, with exact C0 continuity at both s = s0 and s = 0.
        ka_nar=np.where((g_*f0_>=0)&(g_*s0>0),np.minimum(ka,np.abs(f0_)/np.maximum(np.abs(s0),1e-6)),ka)
        gs=g_*s;gs0=g_*s0
        df_c=np.where(gs>=gs0,ka*(s-s0),np.where(gs>=0,ka_nar*(s-s0),ka_nar*(-s0)+K*s))
        fl_c=ap*aw+add_neg[idx]+f0_+df_c
        fl=np.where(g_==0,f0_+K*(s-s0),fl_c);l,u_=lo[idx],hi[idx]
        dadd=np.where((g_!=0)&(np.abs(ap)>0)&(gs>0)&(gs<2),np.abs(ap)/2.,0.)
        slope_c=np.where(gs>=gs0,ka,np.where(gs>=0,ka_nar,K))+dadd
        on=((fl>l)&(fl<u_))*np.where(g_==0,K,slope_c);fl=np.clip(fl,l,u_)
        dF=fl-f0_
        for i in range(len(L)):S[:,A[i]]-=dF[:,i];S[:,B[i]]+=dF[:,i]
        return S,D,on,fl
    def clear(p,tol=2e-3,it=400):
        idx=np.arange(T);st=np.ones(T);rng=np.random.default_rng(1);last=np.full(T,1e9)
        for n in range(it):
            S,D,on,_=ev(p[idx],idx);r=np.abs(S).max(1);bad=r>tol
            if not bad.any():return p,0
            worse=r>last[idx]*.999;st[idx]=np.where(worse,np.maximum(st[idx]*.6,.08),np.minimum(st[idx]*1.3,1));last[idx]=r
            idx,S,D,on=idx[bad],S[bad],D[bad],on[bad]
            J=np.zeros((len(idx),len(Z),len(Z)));q=np.arange(len(Z));J[:,q,q]=D+(1e-5 if n<30 else 10.**rng.uniform(-4,-1.5))
            for i in range(len(L)):
                a,b_,o=A[i],B[i],on[:,i];J[:,a,a]+=o;J[:,b_,b_]+=o;J[:,a,b_]-=o;J[:,b_,a]-=o
            dp=-np.linalg.solve(J,S[:,:,None])[:,:,0];m=np.abs(dp).max(1);dp*=np.minimum(1,60/np.maximum(m,1e-9))[:,None]
            p[idx]+=dp*(st[idx] if n<30 else rng.uniform(.1,1.,len(idx)))[:,None]
        return p,int(bad.sum())
    left=0;err=0.;h=np.zeros_like(H)
    for w in range(max(1,water_iters)):
        p,left=clear(p)
        d=p-P0;h=np.clip(bh*(d-dv),HMIN-H,HMAX-H);act=bh*((bh*(d-dv)>HMIN-H)&(bh*(d-dv)<HMAX-H))
        ws_h=np.clip(floor-1-p,0,1);h_spill=SPILL_H*ws_h
        err=0.;step_dv=np.zeros_like(dv)
        for q in ps:
            m=per==q
            for z in hz:
                # Net water-use delta: turbined delta minus additional negative-price hydro curtailment (spilled over dam or held)
                e=(h[m,z]-h_spill[m,z]).mean();err=max(err,abs(e)/max(H[m,z].mean(),.1))
                step_dv[m,z]=np.clip(e/max(act[m,z].mean(),.15*bh[m,z].mean())*(1.6 if w>2 else 1),-60,60)
        if verbose:print('water',w,'unsolved hours',left,'imbalance %.4f'%err)
        if water_iters<=1 or err<.002 or w==water_iters-1:break
        dv+=step_dv
    S,D,on,fl=ev(p,np.arange(T));wd=np.clip(p-floor+1,0,1);spill=SPILL*np.clip(floor-1-p,0,1)
    used_all=Epos*wd+Eneg
    return dict(p0={z:P0[:,i] for z,i in zi.items()},p={z:p[:,i] for z,i in zi.items()},flow={n:fl[:,i] for n,i in li.items()},flow0={n:F0[:,i] for n,i in li.items()},
      used={z:used_all[:,i] for z,i in zi.items()},extra={z:E[:,i] for z,i in zi.items()},hydro={Z[i]:h[:,i] for i in hz},dv={Z[i]:dv[:,i] for i in hz},spill={z:spill[:,i] for z,i in zi.items()},unsolved=left,residual=float(np.abs(S).max()),water_err=err,index=X.index,year=yr)
