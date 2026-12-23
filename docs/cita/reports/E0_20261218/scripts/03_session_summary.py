"""Per-session summary: board / Diamond detection, reprojection rms, distance, brightness, coplanarity.
Usage: python 03_session_summary.py <cache>
"""
from _e0 import CALIB, SESSIONS, SRV  # noqa: F401  (also sets sys.path)
import sys,pickle,numpy as np,cv2
from app.modules.ground_truth.reference_board import BoardSpec
from app.modules.artifact_pose.common import read_calibration
C=read_calibration(CALIB);K,D=C['K'],C['D']
O=pickle.load(open(sys.argv[1]+'/obs.pkl','rb')); B=BoardSpec().board().getChessboardCorners().astype(float)
def pose(o):
    ob=B[o['bi']]; ok,r,t=cv2.solvePnP(ob,o['bc'],K,D,flags=cv2.SOLVEPNP_IPPE); r,t=cv2.solvePnPRefineLM(ob,o['bc'],K,D,r,t)
    e=cv2.projectPoints(ob,r,t,K,D)[0].reshape(-1,2)-o['bc']; return r.ravel(),t.ravel(),np.sqrt((e**2).sum(1).mean()),e
from collections import defaultdict
G=defaultdict(list)
for o in O:
    if o['bc'] is not None and len(o['bi'])>=6: o['p']=pose(o)
    G[o['sess']].append(o)
print("session, n, n_corner(min/med/max), board rms px med/max, diamond found, diamond rms, dist board cm, dist dia cm, mean gray first..last, FoM range")
for s,L in G.items():
    P=[o for o in L if 'p' in o]; dd=[o for o in L if o['dia']]
    print(s,len(L),'board',len(P),(min(len(o['bi']) for o in P),max(len(o['bi']) for o in P)) if P else None,
      'rms %.2f/%.2f'%(np.median([o['p'][2] for o in P]),max(o['p'][2] for o in P)) if P else '',
      'dia',len(dd),'rms %.2f'%np.median([o['dia']['rms_px'] for o in dd]) if dd else '', 'amb',sum(o['dia']['amb'] for o in dd),
      'zB %.1f'%(100*np.median([o['p'][1][2] for o in P])) if P else '','zD %.1f'%(100*np.median([o['dia']['tvec'].ravel()[2] for o in dd])) if dd else '',
      'gray %.2f..%.2f'%(L[0]['mean'],L[-1]['mean']),'lux %.1f-%.1f'%(min((o['lux'] or 0) for o in L),max((o['lux'] or 0) for o in L)),'FoM %d-%d'%(min((o['fom'] or 0) for o in L),max((o['fom'] or 0) for o in L)))
o=G['E0.1/E01_P000'][0]; print('board px center',o['bc'].mean(0),'dia center',o['dia']['corners'].mean(0) if o['dia'] else None)
r,t=o['p'][0],o['p'][1]; print('board r deg',np.degrees(r),'t mm',t*1000)
print('dia r deg',np.degrees(o['dia']['rvec']).ravel(),'t mm',o['dia']['tvec'].ravel()*1000)
e=np.mean([q['p'][3] for q in G['E0.1/E01_P000'] if len(q['bi'])==len(o['bi'])],0); print('mean systematic residual px (static)',np.sqrt((e**2).sum(1).mean()),'max',np.sqrt((e**2).sum(1)).max())
print(np.round(np.c_[o['bi'],e],2).tolist())
print('normal angle board vs diamond deg'); 
Rb=cv2.Rodrigues(np.asarray(r))[0]; Rd=cv2.Rodrigues(o['dia']['rvec'])[0]
print(np.degrees(np.arccos(abs(Rb[:,2]@Rd[:,2])))); 
# coplanarity
n=Rb[:,2]; print('distance of diamond centre to board plane mm', n@(o['dia']['tvec'].ravel()-t)*1000)
