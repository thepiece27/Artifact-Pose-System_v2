"""Monte Carlo of the planned TOST (H2a) and E2 (H4) tests with the functions of the repo.
Usage: python 12_planned_tests_simulation.py
"""
from _e0 import CALIB, SESSIONS, SRV  # noqa: F401  (also sets sys.path)
import sys,numpy as np; 
from eval_change import tost,tau_block
rng=np.random.default_rng(1)
def U(pr,k,o,g=0,c=0,key=None): return {"_cluster":pr,"_key":key or (pr,k),"n_out":int(o),"n_gt":g,"n_covered":c}
def one(n_print,n_img,p0,flip,seed):
    a=[];b=[]
    for pr in range(n_print):
        for k in range(n_img):
            x=rng.random()<p0; y=x or (rng.random()<flip); a.append(U(pr,k,x)); b.append(U(pr,k,y))
    return tost(a,b,"far_out",margin=.05,seed=seed,n_boot=300)
print("TOST FAR_out, 2 prints x 12 zero-offset images = 24 paired units (plan 14.3), baseline FAR_out 5 %")
for flip in(0,.01,.03,.06,.10,.15):
    r=[one(2,12,.05,flip,i) for i in range(300)]; e=np.mean([x['equivalent'] for x in r]); z=np.mean([x['ci90'][0]==x['ci90'][1] for x in r])
    print(" true extra FAR %.3f -> declared equivalent %.2f of runs, zero-width CI in %.2f; H2a needs 16 tests: approx P(all, FAR part 8 indep)=%.3f"%(flip*.95,e,z,e**8))
# wilson / McNemar for E2, n=16
from app.experiments.stats import wilson_ci,mcnemar
from scipy.stats import binom
for k in(13,14,15,16): print('E2 n=16, within tau',k,'->',round(k/16,3),'Wilson',np.round(wilson_ci(k,16),2))
for pa,pc in((.0,.9),(.3,.9),(.5,.9)):
    n=16; ok=0
    for i in range(4000):
        a=rng.random(n)<pa; c=rng.random(n)<pc; m=mcnemar(a,c); ok+=(c.mean()>=.8 and c.mean()>a.mean() and m['p_exact']<.05)
    print('E2 power H4: rate a %.1f c %.1f -> %.2f'%(pa,pc,ok/4000))
print('P(c-rate >=0.8 | true .80, n=16)=%.2f'%(1-binom.cdf(12,16,.8)))
