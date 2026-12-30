from paths import OUT
import cal,pickle,numpy as np
from cal import *
K2={}
for s in(.25,.35,.5,.75,1.):K2['R',s,'s',1.,40]=dict(extra={'SE3':R},cap={'SE3-SE4':1.9*s*R,'SE2-SE3':1.66*s*R})
for fl in(.5,.7,1.4,2.):
    K2['R',.5,'s',fl,40]=dict(extra={'SE3':R},cap={'SE3-SE4':.95*R,'SE2-SE3':.83*R},flex=fl)
    K2['FO',0,0,fl,40]=dict(extra={'SE3':FO},flex=fl)
cal.K.clear();cal.K.update(K2)
if __name__=='__main__':
    O=pickle.load(open(OUT/'cal.pkl','rb'))[0]
    with ProcessPoolExecutor(4) as e:
        for k,d,u in e.map(cal.f,K2):O[k]=d
    pickle.dump((O,R,FO,X.index),open(OUT/'cal.pkl','wb'))
