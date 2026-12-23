"""ORB counts if L0 frames had more light (SIMULATED gain; noise is amplified too).
Usage: python 08_orb_vs_light.py
"""
from _e0 import CALIB, SESSIONS, SRV  # noqa: F401  (also sets sys.path)
import sys,numpy as np,cv2
R=SRV
from app.modules.artifact_pose.common import extract_orb,read_calibration
from app.modules.artifact_pose.geometry import *
from app.modules.ground_truth.reference_board import BoardSpec,detect_reference_board,board_mask
from app.experiments.session import load_session
C=read_calibration(R+"/data/camera_params/camera_params_lens_1.5.yaml");K,D=C['K'],C['D']; spec=BoardSpec()
s=load_session(R+"/data/sessions/E0.3/E03_P000",verify=False); L=s.golden_frames()[0].load(); Rr=s.stereo_right().load()
def m_(im): d=detect_reference_board(im,K,D,spec); return board_mask(im.shape,d.get('hull_polygon_px'),spec.mask_dilate_px)
mL,mR=m_(L),m_(Rr); painting=lambda p:(p[:,0]<2600).sum()
lin=lambda g:np.clip(255*np.where((v:=np.clip(np.where((x:=np.arange(256)/255.)<=.04045,x/12.92,((x+.055)/1.055)**2.4)*g,0,1))<=.0031308,12.92*v,1.055*v**(1/2.4)-.055),0,255).astype(np.uint8)
for g in(1,2.9,5.8):
    a,b=cv2.LUT(L,lin(g)),cv2.LUT(Rr,lin(g)); _,dl,kl=extract_orb(a,backend='python',mask=mL); _,dr,kr=extract_orb(b,backend='python',mask=mR); mm=match_descriptors(dl,dr)
    print('gain x%.1f mean gray %.0f ORB kept L/R %d/%d on painting %d matches %d of which on painting %d'%(g,a.mean(),len(kl),len(kr),painting(kl),len(mm),sum(kl[x.queryIdx][0]<2600 for x in mm)))
