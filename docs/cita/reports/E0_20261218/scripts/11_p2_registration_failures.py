"""How often P2 (roi_homography, ECC off) registers E0 frames; same matching code, golden features cached.
Usage: python 11_p2_registration_failures.py
"""
from _e0 import CALIB, SESSIONS, SRV  # noqa: F401  (also sets sys.path)
import sys,numpy as np,cv2; R=SRV
from concurrent.futures import ThreadPoolExecutor
from app.experiments.session import load_session
import app.modules.change_detection.registration as RG
cv2.setNumThreads(2); poly=np.array([[318,170],[1004,172],[999,686],[318,682]],float)/.4
p201=np.array([[755,425],[2555,430],[2545,1712],[750,1712]],float)
x=np.arange(256)/255.; v=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)*2.9; v=np.clip(v,0,1); lut=np.clip(255*np.where(v<=.0031308,12.92*v,1.055*v**(1/2.4)-.055),0,255).astype(np.uint8)
_s=RG._sift_matches; cache={}
def sm(cur,ref,ratio=.65,nfeatures=3000):   # same computation as the repo, golden features cached
    sift=cv2.SIFT_create(nfeatures=nfeatures); k=id(ref)
    if k not in cache: cache[k]=sift.detectAndCompute(RG._gray(ref),None)
    k1,d1=sift.detectAndCompute(RG._gray(cur),None); k2,d2=cache[k]
    good=[m for m,n in cv2.FlannBasedMatcher({"algorithm":1,"trees":5},{"checks":50}).knnMatch(d1,d2,k=2) if m.distance<ratio*n.distance]
    return np.float64([k1[m.queryIdx].pt for m in good]).reshape(-1,2),np.float64([k2[m.trainIdx].pt for m in good]).reshape(-1,2)
RG._sift_matches=sm; RG._warp=lambda c,s,H:(c,np.full(s[:2],255,np.uint8))
def do(sess,pl,L=None):
    s=load_session(R+'/data/sessions/'+sess,verify=False); g=s.golden_frames(); f=lambda i:i if L is None else cv2.LUT(i,L); ref=f(g[0].load())
    fs=[a for a in s.evaluation_frames() if a.get('rep') in(0,1)]
    def one(a):
        r=RG.roi_homography(f(a.load()),ref,pl,ecc=False); return (a.get('target')['x_mm'],a.get('target')['z_mm'],r.notes['n_roi_matches'],r.n_inliers,r.notes.get('failure','ok'))
    sm(ref,ref)
    with ThreadPoolExecutor(3) as e: o=list(e.map(one,fs))
    ok=sum(q[4]=='ok' for q in o); print(sess,'as captured' if L is None else 'x2.9 light (simulated)','P2 registration ok %d/%d'%(ok,len(o)),'ROI matches min/med/max',np.percentile([q[2] for q in o],[0,50,100]).astype(int),'failed at',[q[:3] for q in o if q[4]!='ok'],flush=True)
do('E0.6/E06_X',poly); do('E0.3/E03_P000',poly); do('E0.6/E06_X',poly,lut); do('E0.L1/E0L1_P201_r2',p201)
