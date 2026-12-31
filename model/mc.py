"""Monte Carlo: all uncertain values drawn together, and cheap-gas / dear-gas futures. mc.py mc N | mc.py gas"""
from paths import OUT
import os,sys,json
mode=sys.argv[1];N=int(sys.argv[2]) if len(sys.argv)>2 else 0;sys.argv=sys.argv[:1]
if mode=='mc':os.environ['MODEL_STEP']='13'
from bt import *
import bt
from fleet import load,CLOSED
sh=load()[0].reindex(X.index).ffill().bfill().values
W_={z:X['w_'+z].values for z in('SE1','SE2','SE3','SE4')}
w=lambda lo,mid,hi,q:np.interp(q,[0,.5,1],[lo,mid,hi]) # piecewise draw: half the draws on each side of the middle
CS=['reactors','reserve','grid','saving','fast4','biomass','efficiency','newgas','offshore','smr','six','wind']
Q50=dict(flex=1.,s=.5,xs=.5,hyd=1.,soft=1.,de=1.,gc=1.,q=dict.fromkeys(('rea','o','k','g','sv','bio','eff','off','smr','six'),.5))
def draw(r):
    u=lambda:r.triangular(0,.5,1)
    # Allow s down to 0 (no Ringhals line effect) and draw independent size quantiles per case
    return dict(flex=float(np.exp(r.normal(0,.35))),s=float(np.interp(u(),[0,.5,1],[0.,.5,1.])),xs=float(u()),hyd=float(np.exp(r.normal(0,.3))),soft=float(np.exp(r.normal(0,.4))),de=float(np.exp(r.normal(0,.25))),gc=float(np.clip(r.normal(1,.08),.8,1.25)),q={k:float(u()) for k in Q50['q']})
def case(k,d):
    q=d['q'];rea=lambda:reactors(w(5.611,6.313,6.804,q['rea']),d['s'])
    res=lambda:dict(dispatch=[D(w(.16,.38,.448,q['o']),gas*d['gc']),D(w(.28,.33,.335,q['k']),205*d['gc'])])
    gr=lambda:grid(w(0,.43,.8,q['g']),w(.4,.88,1.4,q['g']),w(0,.3,.3,q['g']));sv=lambda:save(w(0,.06,.135,q['sv']),w(0,0,.08,q['sv']))
    if k=='reactors':return rea()
    if k=='reserve':return res()
    if k=='grid':return gr()
    if k=='saving':return sv()
    if k=='fast4':return merge(rea(),res(),gr(),sv())
    if k=='biomass':return dict(extra={'SE4':wint*.11*w(.7,1,1.3,q['bio'])})
    if k=='efficiency':return dict(extra={'SE4':wint*.096*w(.7,1,1.3,q['eff'])})
    if k=='newgas':return dict(dispatch=[D(.5,gas*d['gc'])])
    if k=='offshore':return dict(extra={'SE4':w2*w(.9,1,1.1,q['off'])})
    if k=='smr':return smr(w(.85,1.255,1.37,q['smr']),d['s']*d['xs'])
    if k=='six':
        a=sh*w(.93,1,1.07,q['six']);return dict(extra={x:a*sum(v.values())/1000 for x,v in CLOSED.items()},cap=m.ringhals(a*1.733,d['s']*d['xs']))
    if k=='wind':return dict(extra=W_)
    return {}
WN={'2025':W['2025'],'2026':W['2026'],'57d':W['57d']};K=kr.values
def cut(r):
    a=(r['p0']['SE4']-r['p']['SE4'])*K*100;return [float(a[k].mean()) for k in WN.values()]
def one(i):
    d=Q50 if i<0 else draw(np.random.default_rng(7000+i));o={}
    for k in CS:
        r=m.run(**case(k,d),flex=d['flex'],hydro_flex=d['hyd'],soft34=d['soft'],de_flex=d['de'],water_iters=15);o[k]=cut(r)+[r['unsolved'],float(r['water_err'])]
    return i,d,o
# gas futures: CCGT marginal cost moves ~2.02 EUR/MWh per EUR of TTF gas; clamp downward shifts at thermal floor (CCGT/coal+EUA) so prices never drop unphysically negative
PT=dict(DE=2.02,NL=2.1,DK1=2.02,DK2=2.02,PL=1.66,LT=1.4,NO2=.8)
def shift(g):
    ccgt_new=g/.496+eua*.367+3
    # Bound pass-through multiplier at 1.0 (peak hours do not exceed 100% CCGT pass-through)
    wt=np.clip(m.P0[:,m.zi['DE']]/np.maximum(m.lev,1.),0,1.0)
    raw=(g-ttf)*wt
    out={}
    for z,p in PT.items():
        sh=p*raw
        # For cheaper gas, do not push a thermal-setting hour below the new CCGT marginal cost floor
        p0z=m.P0[:,m.zi[z]]
        sh=np.where(sh<0,np.maximum(sh,np.minimum(0.,ccgt_new-p0z)),sh)
        out[z]=sh
    return out
def gasrun(a):
    g,k=a;global gas
    sf=None if g is None else shift(g);G=gas if g is None else g/.496+eua*.367+3
    d=dict(Q50);old=gas
    try:
        gas=G
        c=case(k,d)
    finally:
        gas=old
    r=m.run(**c,shift=sf);return a,[[float((r['p'][z]*K)[q].mean()) for q in WN.values()] for z in('SE4','DE')]+[r['unsolved']]
if __name__=='__main__':
    if mode=='mc':
        import time;t=time.time();R=[]
        with ProcessPoolExecutor(4) as e:
            for i,x in enumerate(e.map(one,range(-1,N),chunksize=4)):
                R.append(x)
                if i%100==0:print(i,round(time.time()-t),flush=True);json.dump(R,open(OUT/'mc.json','w'))
        json.dump(R,open(OUT/'mc.json','w'))
    else:
        J=[(g,k) for g in(None,25.,30.,45.,60.,90.) for k in ['none']+CS]
        with ProcessPoolExecutor(4) as e:O=list(e.map(gasrun,J))
        json.dump(O,open(OUT/'gas.json','w'));B={g:v for (g,k),v in O if k=='none'}
        for (g,k),v in O:
            if k=='none':print('GAS',g,'SE4 25/26/57d',np.round(v[0],3),'DE',np.round(v[1],3),v[2])
            else:print('   ',k,'cut öre',np.round((np.array(B[g][0])-v[0])*100,1))
