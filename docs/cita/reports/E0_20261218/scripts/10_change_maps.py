"""P2 / PN difference maps on unchanged E0 frames: glossy P201 (L1) and matte P000 (L0). No calibrated threshold.
Usage: python 10_change_maps.py <cache> P201|P000 <printed width mm> ["<ROI polygon px>"]
"""
from _e0 import CALIB, SESSIONS, SRV  # noqa: F401  (also sets sys.path)
import sys,numpy as np,cv2; R=SRV; S=sys.argv[1]
from app.experiments.profiles import load_profile; from app.experiments.session import load_session
from app.modules.change_detection.pipelines import compare; from app.modules.change_detection.regions import *
from app.modules.change_detection.roi import auto_detect_quad
cfg=load_profile('P2').inspection; cpn=load_profile('PN').inspection; cv2.setNumThreads(3); which=sys.argv[2]
def run(sess,poly,sel):
    s=load_session(R+'/data/sessions/'+sess,verify=False); g=s.golden_frames(); ref=g[0].load(); ppm=np.linalg.norm(poly[1]-poly[0])/float(sys.argv[3])
    if 'P201' in sess: v=cv2.convertScaleAbs(ref,alpha=1.6); cv2.polylines(v,[poly.astype(np.int32)],True,(0,0,255),6); cv2.imwrite(S+'/v_p201.jpg',cv2.resize(v,None,fx=.35,fy=.35,interpolation=cv2.INTER_AREA))
    fs=[('gold1',g[1])]+sel(s)
    for nm,f in fs:
        im=f.load()
        for code,c in (('P2',cfg),('PN',cpn)):
            r=compare(code,ref,im,c,poly); out=[]
            for tau in ((.2,.3,.4,.5,.6) if code=='P2' else (.03,.05,.08,.12,.2)):
                m,_=threshold_map(r['d'],r['diff_uint8'],'fixed',tau,close=code=='P2'); m=cv2.bitwise_and(m,r['valid']); out.append(len(extract_regions(m,r['d'],min_area=4*ppm**2,px_per_mm=ppm)))
            print(sess[5:],nm,code,'score %.3f'%image_score(r['d'],r['valid']),'mean d %.3f'%r['d'][r['valid']>0].mean(),'AFD',None if r['reg'].roi_afd_px is None else round(r['reg'].roi_afd_px,1),'ecc',r['reg'].ecc_ok,'regions@tau',out,flush=True)
            if code=='P2' and 'P201' in sess: cv2.imwrite(S+'/v_d_%s.jpg'%nm,cv2.resize((r['d']*255).astype(np.uint8),None,fx=.35,fy=.35,interpolation=cv2.INTER_AREA))
T=lambda s,xs:[('x%+d z%+d'%(x,z),next(f for f in s.evaluation_frames() if f.get('target')['x_mm']==x and f.get('target')['z_mm']==z and f.get('rep')==0)) for x,z in xs]
if which=='P201': 
    s=load_session(R+'/data/sessions/E0.L1/E0L1_P201_r2',verify=False); q=auto_detect_quad(s.golden_frames()[0].load()); print('auto quad',None if q is None else q.round()); 
    poly=q if len(sys.argv)<5 else np.array(eval(sys.argv[4]),float)
    run('E0.L1/E0L1_P201_r2',poly,lambda s:T(s,[(0,0),(10,0)]))
else:
    poly=np.array([[318,170],[1004,172],[999,686],[318,682]],float)/.4
    run('E0.6/E06_X',poly,lambda s:T(s,[(0,0),(10,0),(20,0),(40,0)]))
