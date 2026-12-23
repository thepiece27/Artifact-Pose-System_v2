"""Why the hybrid golden cannot be built on E0.3: ORB counts, true matches, epipolar error. Needs 05.
Usage: python 07_stereo_golden_diagnosis.py <cache>
"""
from _e0 import CALIB, SESSIONS, SRV  # noqa: F401  (also sets sys.path)
import sys,pickle,json,numpy as np,cv2
R=SRV
from app.modules.artifact_pose.common import extract_orb,read_calibration
from app.modules.artifact_pose.geometry import *
from app.modules.ground_truth.reference_board import BoardSpec,detect_reference_board,board_mask
from app.experiments.session import load_session
C=read_calibration(R+"/data/camera_params/camera_params_lens_1.5.yaml");K,D=C['K'],C['D']; np.set_printoptions(precision=2,suppress=True)
s=load_session(R+"/data/sessions/E0.3/E03_P000",verify=False); L=s.golden_frames()[0].load(); Rr=s.stereo_right().load(); spec=BoardSpec()
fr={f.get('target') and (f.get('target')['x_mm'],f.get('target')['z_mm'],f.get('rep')):f for f in s.evaluation_frames()}
def mask(im): d=detect_reference_board(im,K,D,spec); return board_mask(im.shape,d.get('hull_polygon_px'),spec.mask_dilate_px)
def sift(im,m): 
    k,d=cv2.SIFT_create(4000).detectAndCompute(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),m); return np.array([p.pt for p in k]),d
mL=mask(L); sL=sift(L,mL); _,dl,kl=extract_orb(L,backend='python',mask=mL)
print('golden ORB kept',len(kl),'x-hist by region: painting/other see plot; mean gray',L.mean())
def study(im,name):
    m=mask(im); sR=sift(im,m); mt=[a for a,b in cv2.BFMatcher().knnMatch(sR[1],sL[1],k=2) if a.distance<.7*b.distance]
    H,k=cv2.findHomography(sL[0][[a.trainIdx for a in mt]],sR[0][[a.queryIdx for a in mt]],cv2.RANSAC,4.); 
    _,dr,kr=extract_orb(im,backend='python',mask=m)
    pl=cv2.perspectiveTransform(kl.reshape(-1,1,2).astype(float),H).reshape(-1,2)
    from scipy.spatial import cKDTree
    dd,_=cKDTree(kr).query(pl); rep=(dd<4).sum()
    out={}
    for ratio in(.6,.75,.85):
        mm=match_descriptors(dl,dr,ratio=ratio); il=np.array([x.queryIdx for x in mm],int); ir=np.array([x.trainIdx for x in mm],int)
        e=np.linalg.norm(pl[il]-kr[ir],axis=1) if len(mm) else np.zeros(0); out[ratio]=(len(mm),int((e<6).sum())); 
        if ratio==.75: keep=(il,ir,e)
    print(name,'SIFT inl',int(k.sum()),'/',len(mt),'ORB kept',len(kr),'repeatable(<4px)',int(rep),'matches(total,true<6px) by ratio',out); return kr,keep,H
kr,(il,ir,e),H=study(Rr,'stereo_right +100mm')
for t in ((0.,0.,0),(20.,0.,0),(-20.,-10.,0),(20.,10.,0)):
    if t in fr: study(fr[t].load(),t)
wf=pickle.load(open(sys.argv[1]+'/wf.pkl','rb'))['E0.3/E03_P000'][(100.0,0.0)]
Rw=cv2.Rodrigues(np.radians(wf[3:]))[0]; Tw=np.eye(4); Tw[:3,:3]=Rw; Tw[:3,3]=-Rw@wf[:3]/1000
for nm,T in (('commanded R=I',np.array([[1,0,0,-.1],[0,1,0,0],[0,0,1,0],[0,0,0,1.]])),('whole-field 6dof',Tw)):
    tri=triangulate(kl[il],kr[ir],K,D,T); g=e<6
    print(nm,'valid',tri['num_valid'],'true matches',g.sum(),'sampson(true) med %.1f p90 %.1f'%tuple(np.percentile(tri['sampson_px'][g],[50,90])) if g.any() else '','reproj med',np.median(tri['reprojection_left_px'][g]) if g.any() else '')
im=L.copy(); 
for p in kl: cv2.circle(im,tuple(int(v) for v in p),9,(0,255,0),3)
im=cv2.convertScaleAbs(im,alpha=2.2); cv2.imwrite(sys.argv[1]+'/v_orb.jpg',cv2.resize(im,None,fx=.4,fy=.4,interpolation=cv2.INTER_AREA))
