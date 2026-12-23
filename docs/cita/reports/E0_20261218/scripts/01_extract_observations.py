"""Detect the ChArUco board and the Diamond in every E0 frame -> <cache>/obs.pkl.
Usage: python 01_extract_observations.py <cache>
"""
from _e0 import CALIB, SESSIONS, SRV  # noqa: F401  (also sets sys.path)
import sys, os, json, pickle, glob
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
cv2.setNumThreads(2)
from app.modules.ground_truth.reference_board import BoardSpec,_detect_board
from app.modules.artifact_pose.common import read_calibration, detect_diamond
CAL=read_calibration(SRV+"/data/camera_params/camera_params_lens_1.5.yaml")
SPEC=BoardSpec()
def work(a):
    sess,fr=a
    p=f"{SRV}/data/sessions/{sess}/{fr['file']}"
    im=cv2.imread(p); g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    cc,ci,mc,mi=_detect_board(g,SPEC.board())
    d=detect_diamond(im,CAL['K'],CAL['D'])
    s=cv2.resize(g,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA)
    return dict(sess=sess,fid=fr['frame_id'],role=fr['role'],rep=fr.get('rep'),pose=fr.get('pose_index'),target=fr.get('target'),
      odo=fr['odometry'],side=fr.get('approach_side'),t=fr['t_mono_s'],ts=fr.get('t_since_move_s'),lux=fr['camera_metadata'].get('Lux'),fom=fr['camera_metadata'].get('FocusFoM'),
      exp=fr['camera_metadata'].get('ExposureTime'),gain=fr['camera_metadata'].get('AnalogueGain'),
      bc=None if cc is None else np.asarray(cc,float).reshape(-1,2),bi=None if ci is None else np.asarray(ci).ravel(),
      dia=None if d is None else {k:np.asarray(d[k]) for k in('corners','obj_pts','rvec','tvec','rms_px')}|{'amb':d['ambiguous']},
      mean=float(g.mean()),bgr=im.reshape(-1,3).mean(0).tolist(),lap=float(cv2.Laplacian(g,cv2.CV_32F).var()))
if __name__=="__main__":
    jobs=[]
    for m in sorted(glob.glob(SRV+"/data/sessions/*/*/manifest.json")):
        sess='/'.join(m.replace('\\','/').split('/')[-3:-1]); M=json.load(open(m,encoding='utf-8'))
        jobs+=[(sess,f) for f in M['frames']]
    with ThreadPoolExecutor(5) as ex: out=list(ex.map(work,jobs))
    pickle.dump(out,open(sys.argv[1]+'/obs.pkl','wb')); print(len(out))
