"""E0.5 static noise of GT-B and of the Diamond; slider positions seen by the board and by the Diamond.
Usage: python 04_board_noise_and_slider.py <cache>
"""
from _e0 import CALIB, SESSIONS, SRV  # noqa: F401  (also sets sys.path)
import sys,pickle,numpy as np,cv2
from app.modules.ground_truth.reference_board import BoardSpec
from app.modules.artifact_pose.common import read_calibration
from app.modules.artifact_pose.motion import *
C=read_calibration(CALIB);K,D=C['K'],C['D']
O=pickle.load(open(sys.argv[1]+'/obs.pkl','rb')); B=BoardSpec().board().getChessboardCorners().astype(float)
def T_of(ob,ip,r=None,t=None):
    ok,r,t=cv2.solvePnP(ob,ip,K,D,flags=cv2.SOLVEPNP_IPPE); r,t=cv2.solvePnPRefineLM(ob,ip,K,D,r,t); return as_T(r,t)
def Td(o):
    d=o['dia']; r,t=cv2.solvePnPRefineLM(d['obj_pts'].astype(float),d['corners'].astype(float),K,D,d['rvec'].reshape(3,1).astype(float),d['tvec'].reshape(3,1).astype(float)); return as_T(r,t)
S={}
for o in O:
    if o['bc'] is not None and len(o['bi'])==24:
        o['Tb']=T_of(B[o['bi']],o['bc']); o['Td']=Td(o) if o['dia'] else None; S.setdefault(o['sess'],[]).append(o)
def ct(Tg,T): dT=relative_motion(Tg,T); return np.r_[camera_center_in_golden(dT)*1000,np.degrees(rotvec(dT[:3,:3]))]
np.set_printoptions(precision=3,suppress=True,linewidth=170)
bu=S['E0.5/E05_burst']
for nm in('Tb','Td'):
    Tg=average_poses([o[nm] for o in bu]); X=np.array([ct(Tg,o[nm]) for o in bu]); t=np.array([o['t'] for o in bu]); t-=t[0]
    print(nm,'burst std [cx cy cz rx ry rz]',X.std(0,ddof=1),'norm rms c %.3f mm'%np.sqrt((X[:,:3]**2).sum(1).mean()),'median |c| %.3f'%np.median(np.linalg.norm(X[:,:3],axis=1)),'corr(cx,ry) %.4f corr(cy,rx) %.4f'%(np.corrcoef(X[:,0],X[:,4])[0,1],np.corrcoef(X[:,1],X[:,3])[0,1]))
    X3=X[:60].reshape(20,3,6).mean(1); print('   3-frame mean std',X3.std(0,ddof=1),'norm rms %.3f'%np.sqrt((X3[:,:3]**2).sum(1).mean()),'span s %.0f'%t[-1],'drift first10-last10',X[:10].mean(0)-X[-10:].mean(0))
g=np.array([o['mean'] for o in bu]); print('burst gray first/last/std',g[0],g[-1],g.std())
print('--- positions, board GT rel. to mean of golden of that session')
for s in('E0.6/E06_X','E0.6/E06_Z','E0.3/E03_P000','E0.4/E04_rep_x','E0.4/E04_rep_z'):
    L=S[s]; go=[o for o in L if o['role']=='golden']
    for nm in('Tb','Td'):
        Tg=average_poses([o[nm] for o in go]); P={}
        for o in L:
            if o['role']=='golden': continue
            k=(o['odo']['x_steps']/800,o['odo']['z_steps']/800) if 'rep' not in s else ('side',o['side'])
            P.setdefault(k,[]).append(ct(Tg,o[nm]))
        print(s,nm,'n golden',len(go))
        for k in sorted(P): v=np.array(P[k]); print('  ',k,len(v),v.mean(0),'sd',v.std(0,ddof=1) if len(v)>1 else '')
