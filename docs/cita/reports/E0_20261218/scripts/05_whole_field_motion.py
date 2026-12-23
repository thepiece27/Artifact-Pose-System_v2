"""Relative camera motion from the whole image field (plane-induced homography), 6-DoF and R = I -> <cache>/wf.pkl.
Usage: python 05_whole_field_motion.py <cache>
"""
from _e0 import CALIB, SESSIONS, SRV  # noqa: F401  (also sets sys.path)
import sys,pickle,numpy as np,cv2
from scipy.optimize import least_squares
from app.modules.ground_truth.reference_board import BoardSpec
from app.modules.artifact_pose.common import read_calibration
from app.modules.artifact_pose.motion import *
C=read_calibration(CALIB);K,D=C['K'],C['D']
F=pickle.load(open(sys.argv[1]+'/feat.pkl','rb')); B=BoardSpec().board().getChessboardCorners().astype(float); Kd=np.zeros(5)
np.set_printoptions(precision=3,suppress=True,linewidth=170)
def und(p,DD=D): return cv2.undistortPoints(np.asarray(p,float).reshape(-1,1,2),K,DD).reshape(-1,2)
def board_T(f):
    ok,r,t=cv2.solvePnP(B[f['bi']],f['bc'],K,D,flags=cv2.SOLVEPNP_IPPE); return as_T(*cv2.solvePnPRefineLM(B[f['bi']],f['bc'],K,D,r,t))
bf=cv2.BFMatcher(cv2.NORM_L2)
def matches(g,f):
    m=bf.knnMatch(f['des'].astype(np.float32),g['des'].astype(np.float32),k=2); m=[a for a,b in m if a.distance<.7*b.distance]
    pg=np.array([g['kp'][a.trainIdx] for a in m]); pf=np.array([f['kp'][a.queryIdx] for a in m])
    H,k=cv2.findHomography(pg,pf,cv2.RANSAC,3.); k=k.ravel()>0
    c=[i for i in range(24)]
    return np.r_[pg[k],g['bc'],g['dc']],np.r_[pf[k],f['bc'],f['dc']],int(k.sum())
def fit(g,f,n,d,rot=True,DD=D):
    pg,pf,nk=matches(g,f); xg=np.c_[und(pg,DD),np.ones(len(pg))]; xf=und(pf,DD)
    w=np.ones(len(pg)); 
    def res(p):
        R=cv2.Rodrigues(p[:3])[0] if rot else np.eye(3); q=xg@(R+np.outer(p[-3:],n)/d).T
        return ((q[:,:2]/q[:,2:]-xf)*2930*w[:,None]).ravel()
    s=least_squares(res,np.zeros(6) if rot else np.zeros(3),loss='huber',f_scale=1.0,x_scale=[1e-3]*6 if rot else [1e-3]*3)
    R=cv2.Rodrigues(s.x[:3])[0] if rot else np.eye(3); t=s.x[-3:]; J=s.jac; cov=np.linalg.inv(J.T@J)*2*s.cost/(len(s.fun)-len(s.x))
    return np.r_[-R.T@t*1000,np.degrees(s.x[:3]) if rot else np.zeros(3)],np.sqrt(np.mean(res(s.x)**2)*2),nk
by={}
for f in F: by.setdefault(f['sess'],[]).append(f)
g0=[f for f in by['E0.5/E05_burst']][0]
def plane(g): T=board_T(g); n=T[:3,2]; return n,float(n@T[:3,3])
R0={}
for s in('E0.5/E05_burst','E0.6/E06_X','E0.6/E06_Z','E0.3/E03_P000','E0.4/E04_rep_x','E0.4/E04_rep_z'):
    L=by[s]; gs=[f for f in L if f['role']=='golden']; g=gs[0] if gs else L[0]; n,d=plane(g); 
    print(s,'plane normal',n,'d mm %.1f'%(d*1000)); acc={}
    for f in L:
        if f is g: continue
        a,r,nk=fit(g,f,n,d); b,r2,_=fit(g,f,n,d,False)
        k=('golden',0) if f['role']=='golden' else (f['odo']['x_steps']/800,f['odo']['z_steps']/800); acc.setdefault(k,[]).append((a,r,nk,b,r2))
    for k in sorted(acc,key=str): 
        v=acc[k]; print('  ',k,len(v),'6dof c,rot',np.mean([x[0] for x in v],0),'sd',np.std([x[0] for x in v],0),'rms %.2f'%np.mean([x[1] for x in v]),'n',v[0][2],'| R=I c',np.mean([x[3] for x in v],0)[:3],'rms %.2f'%np.mean([x[4] for x in v]))
    R0[s]={k:np.mean([x[0] for x in v],0) for k,v in acc.items()}
pickle.dump(R0,open(sys.argv[1]+'/wf.pkl','wb'))
for s,ax in(('E0.6/E06_X',0),('E0.6/E06_Z',1)):
    ks=[k for k in R0[s] if k[0]!='golden']; x=np.array([k[ax] for k in ks]); Y=np.array([R0[s][k] for k in ks])
    A=np.c_[x,np.ones(len(x))]; p,_,_,_=np.linalg.lstsq(A,Y,rcond=None); r=Y-A@p
    print(s,'slope per mm',p[0],'|a| %.4f'%np.linalg.norm(p[0][:3]),'resid rms',np.sqrt((r**2).mean(0)),'range',np.ptp(Y,0))
