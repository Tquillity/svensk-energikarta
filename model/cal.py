from paths import DATA,OUT
import model as m,numpy as np,pandas as pd,pickle
from concurrent.futures import ProcessPoolExecutor
X=m.X
AV=pd.read_pickle(DATA/'open-reactors-availability.pkl').reindex(X.index).ffill().bfill()
R=((1-AV['Ringhals 3'])*1.084+(1-AV['Ringhals 4'])*1.134).values
FO=((1-AV['Forsmark 1'])*1.103+(1-AV['Forsmark 2'])*1.121+(1-AV['Forsmark 3'])*1.172+(1-AV['Oskarshamn 3'])*1.4).values
# predicted price effect of the real outages: refill them, compare with the real price
K={}
for wi in(1,40):
    K['FO',0,0,1.,wi]=dict(extra={'SE3':FO})
    for a in(0,.3,.6,1.,1.5,2.):K['R',a,0,1.,wi]=dict(extra={'SE3':R},cap={'SE3-SE4':a*R})
    for a in(.6,1.):K['R',a,.5*a,1.,wi]=dict(extra={'SE3':R},cap={'SE3-SE4':a*R,'SE2-SE3':.5*a*R})
for fl in(.5,2.):
    K['FO',0,0,fl,40]=dict(extra={'SE3':FO},flex=fl)
    for a in(0,.6,1.,1.5):K['R',a,0,fl,40]=dict(extra={'SE3':R},cap={'SE3-SE4':a*R},flex=fl)
def f(k):
    r=m.run(**K[k],water_iters=k[4]);return k,np.array([r['p0'][z]-r['p'][z] for z in('SE2','SE3','SE4','DE','DK2')],'f4').T,r['unsolved']
if __name__=='__main__':
    O={}
    with ProcessPoolExecutor(4) as e:
        for k,d,u in e.map(f,K):O[k]=d
    pickle.dump((O,R,FO,X.index),open(OUT/'cal.pkl','wb'))
