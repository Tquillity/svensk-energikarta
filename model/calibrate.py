"""Fit the model's free parameters so that one extra GW moves prices as measured in 2025-2026 (regression on daily averages; hydro water value fixed)."""
import os;os.environ['MODEL_STEP']='11'
import model as m,numpy as np,json
from scipy.optimize import least_squares
# area with +1 GW -> measured price change (EUR/MWh, weight)
T_={'SE3':dict(SE2=(-2,2),SE3=(-11,1.5),SE4=(-14.5,2),DK1=(-3,2.5)),'SE4':dict(SE3=(-8.5,3),SE4=(-15,3)),'SE2':dict(SE2=(-10,1),SE3=(-2,1),SE4=(0,1.5)),
'DE':dict(DE=(-3.1,.2),DK1=(-2.7,.2),SE4=(-1.7,.2),SE3=(-1.1,.15),SE2=(-.4,.15)),'DK1':dict(DK1=(-6.4,1.3),SE4=(-2.9,1.5),SE3=(-1.3,1.1),DE=(-.3,1))}
grp={'SE2-SE3':0,'SE3-SE4':1,'SE4-DK2':2,'SE4-DE':2,'SE4-PL':2,'SE4-LT':2,'SE3-DK1':3,'SE3-NO1':3,'SE3-FI':3,'DK1-DE':4,'DK2-DE':4,'DK1-DK2':4}
lo,hi=np.log([1e-4]*6+[5e-4,.1,.1,.3]),np.log([.05,.3,.15,.05,.3,.02,.02,10,10,2])
def setp(x):
    x=np.exp(x);m.PAR['soft']=np.array([x[grp.get(n,5)] for n in m.LN]);m.PAR['hyd']=x[6];m.PAR['gam']=np.array([x[7] if z.startswith(('SE','NO','FI')) else x[8] for z in m.Z]);m.PAR['de']=x[9]
def model():
    o={}
    for a in T_:
        r=m.run({a:1.},water_iters=1);o[a]={z:(r['p'][z]-r['p0'][z]).mean() for z in m.Z}
    return o
def res(x):
    setp(x);o=model();return np.array([(o[a][z]-t)/w for a in T_ for z,(t,w) in T_[a].items()]+list(.15*(x-x0)))
x0=np.log([.005,.03,.02,.005,.03,.003,.0026,1,1,.7])
if __name__=='__main__':
    q=least_squares(res,x0,bounds=(lo,hi),diff_step=.05,max_nfev=14);setp(q.x);o=model()
    for a in T_:print('+1 GW',a,{z:(t,round(o[a][z],1)) for z,(t,w) in T_[a].items()})
    print('cost',q.cost,np.exp(q.x).round(4))
    json.dump(dict(soft=dict(zip(m.LN,m.PAR['soft'])),hyd=m.PAR['hyd'],gam=dict(zip(m.Z,m.PAR['gam'])),de=m.PAR['de']),open(m.HERE+'/par.json','w'),indent=1)
