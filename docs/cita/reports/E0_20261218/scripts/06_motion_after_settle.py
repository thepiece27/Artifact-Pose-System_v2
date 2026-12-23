"""Image motion between the repeated frames of one stop (is 2 s of settling enough on E0.3 / E0.6?).
Usage: python 06_motion_after_settle.py <cache>
"""
from _e0 import CALIB, SESSIONS, SRV  # noqa: F401  (also sets sys.path)
import sys,pickle,numpy as np
o=pickle.load(open(sys.argv[1]+'/obs.pkl','rb')); g={}
for f in o:
    if f['role']=='golden' or f['bc'] is None: continue
    if any(k in f['sess'] for k in('E06','E03')): 
        k=(f['sess'],round(f['odo']['x_steps']/800),round(f['odo']['z_steps']/800),f['pose']); g.setdefault(k,[]).append(f)
for s in sorted({k[0] for k in g}):
    r={}
    for k,v in g.items():
        if k[0]!=s or len(v)<3: continue
        v=sorted(v,key=lambda f:f['rep']); L=v[-1]; idl=list(np.ravel(L['bi']))
        for f in v[:-1]:
            ids=[i for i in np.ravel(f['bi']) if i in idl]; a=np.array([f['bc'][list(np.ravel(f['bi'])).index(i)] for i in ids]).reshape(-1,2); b=np.array([L['bc'][idl.index(i)] for i in ids]).reshape(-1,2)
            r.setdefault(f['rep'],[]).append(np.linalg.norm((a-b).mean(0)))
    print(s,{k:'med %.2f max %.2f px'%(np.median(v),max(v)) for k,v in sorted(r.items())})
