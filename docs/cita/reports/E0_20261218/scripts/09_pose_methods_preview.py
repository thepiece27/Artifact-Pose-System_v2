"""DIAGNOSTIC ONLY, never a paper result: M1 / M2 / M4 / M4-T on E0.3 with the golden stereo transform
taken from the whole-field fit (05). Default sigmas (0.5 / 1.5 px): no noise model exists yet.
Usage: python 09_pose_methods_preview.py <cache> <light gain: 1.0 = as captured, 2.9 = simulated>
"""
from _e0 import CALIB, SESSIONS, SRV  # noqa: F401  (also sets sys.path)
import sys,pickle,tempfile,numpy as np,cv2
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
R=SRV; S,gain=sys.argv[1],float(sys.argv[2])
import app.modules.artifact_pose.methods as M, app.modules.artifact_pose.markerless as ML
from app.modules.artifact_pose.common import read_calibration
from app.modules.artifact_pose.motion import *
from app.modules.ground_truth.reference_board import *
from app.experiments.session import load_session
C=read_calibration(R+"/data/camera_params/camera_params_lens_1.5.yaml");K,D=C['K'],C['D']; spec=BoardSpec(); np.set_printoptions(precision=2,suppress=True,linewidth=160)
wf=pickle.load(open(S+'/wf.pkl','rb'))['E0.3/E03_P000'][(100.0,0.0)]; Tw=np.eye(4); Tw[:3,:3]=cv2.Rodrigues(np.radians(wf[3:]))[0]; Tw[:3,3]=-Tw[:3,:3]@wf[:3]/1000
x=np.arange(256)/255.; v=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)*gain; v=np.clip(v,0,1); lut=np.clip(255*np.where(v<=.0031308,12.92*v,1.055*v**(1/2.4)-.055),0,255).astype(np.uint8)
s=load_session(R+"/data/sessions/E0.3/E03_P000",verify=False); g=s.golden_frames(); r=s.stereo_right()
def ld(f): 
    im=f.load(); d=detect_reference_board(im,K,D,spec); return cv2.LUT(im,lut),d,board_mask(im.shape,d.get('hull_polygon_px'),spec.mask_dilate_px)
gl,dg,mg=ld(g[0]); gr,_,mr=ld(r); Tg=average_poses([np.asarray(ld(f)[1]['T_cb']) for f in g]); mk=(mg,mr)
real=M.triangulate
def tri_wf(a,b,K_,D_,T,q=M.DEFAULT_QUALITY): return real(a,b,K_,D_,Tw,q)
M.triangulate=tri_wf
cfg1=M.PoseMethodConfig(method='M1',backend='python'); cfg4=M.PoseMethodConfig(method='M4',backend='python',covariance=True); q=M.DEFAULT_QUALITY
gm=M.build_golden_model(gl,gr,K,D,cfg=cfg4,workdir=tempfile.mkdtemp(),stereo_source='commanded',masks=mk)
n3=len(gm.hybrid['points_3d']); onp=(np.asarray(gm.hybrid['points_2d'])[:,0]<2600).sum() if 'points_2d' in gm.hybrid else -1
print('gain',gain,'golden landmarks',n3)
m2={}
for nm,rs in(('M2 848',(848,480)),('M2-full',None)):
    for src in('R=I','wf'):
        ML.triangulate=real if src=='R=I' else tri_wf
        try: m2[nm+' '+src]=ML.build_markerless_golden(gl,gr,K,D,baseline_m=.1,ratio=.6,resize_to=rs,masks=mk)
        except ValueError as e: print(nm,src,e)
cT=M.PoseMethodConfig(method='M4-T',backend='python',covariance=True,lock_mode='soft',lock_sigma_deg=.05)
def one(f):
    im,d,m=ld(f); o={'t':f.get('target'),'gtb':camera_center_in_golden(relative_motion_gt(Tg,d))*1000}
    for nm,c in(('M1',cfg1),('M4',cfg4),('M4-T',cT)):
        e=M.estimate_pose([im],gm,c,masks=[m]); o[nm]=(e.camera_center_in_golden_m*1000,e.strategy_used,e.n_orb_inliers,e.status) if e.ok else None
    for nm,gg in m2.items():
        e=ML.estimate_markerless(im,gg,K,D,mask=m); o[nm]=(camera_center_in_golden(e['dT'])*1000,'m',e['n_inliers'],e['status']) if e['ok'] else None
    return o
cv2.setNumThreads(2)
with ThreadPoolExecutor(3) as ex: O=list(ex.map(one,s.evaluation_frames()))
ax,az=np.array([1.,0,-.017]),np.array([.027,.019,1.]); ref=lambda t:t['x_mm']*ax/np.linalg.norm(ax)+t['z_mm']*az/np.linalg.norm(az)
P=lambda e:'med %.2f p90 %.2f max %.2f'%(np.median(e),np.percentile(e,90),max(e)) if len(e) else '-'
print('frames',len(O),'| GT-B vs commanded:',P([np.linalg.norm(o['gtb']-ref(o['t'])) for o in O]))
for nm in['M1','M4','M4-T']+list(m2):
    ok=[o for o in O if o[nm]]; print('%-14s ok %d/%d hybrid %d inl med %s | vs commanded %s | vs GT-B %s | mean err xyz vs cmd %s'%(nm,len(ok),len(O),sum(o[nm][1]!='diamond' for o in ok),np.median([o[nm][2] for o in ok]) if ok else '-',P([np.linalg.norm(o[nm][0]-ref(o['t'])) for o in ok]),P([np.linalg.norm(o[nm][0]-o['gtb']) for o in ok]),np.mean([o[nm][0]-ref(o['t']) for o in ok],0) if ok else ''),{k:sum(o[nm][3]==k for o in ok) for k in {o[nm][3] for o in ok}})
