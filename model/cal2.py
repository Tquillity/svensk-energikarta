from paths import OUT
import cal,pickle,numpy as np
from cal import R,FO,ProcessPoolExecutor
K2={}
for s in(.25,.35,.5,.75,1.):K2['R',s,'s',1.,40]=dict(extra={'SE3':R},cap={'SE3-SE4':2.1/1.084*s*R,'SE2-SE3':1.8/1.084*s*R})
for fl in(.5,.7,1.4,2.):
    K2['R',.5,'s',fl,40]=dict(extra={'SE3':R},cap={'SE3-SE4':2.1/1.084*.5*R,'SE2-SE3':1.8/1.084*.5*R},flex=fl)
    K2['FO',0,0,fl,40]=dict(extra={'SE3':FO},flex=fl)
if __name__=='__main__':
    cal.K.clear();cal.K.update(K2)
    O=pickle.load(open(OUT/'cal.pkl','rb'))[0]
    with ProcessPoolExecutor(4) as e:
        for k,d,u in e.map(cal.f,K2):O[k]=d
    pickle.dump((O,R,FO,cal.X.index),open(OUT/'cal.pkl','wb'))
