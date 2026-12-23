"""SIFT on the painting area of selected frames (contrast x3) -> <cache>/feat.pkl.
Usage: python 02_cache_features.py <cache>
"""
from _e0 import CALIB, SESSIONS, SRV  # noqa: F401  (also sets sys.path)
import sys,pickle,json,numpy as np,cv2
from concurrent.futures import ThreadPoolExecutor
R=SESSIONS
O=pickle.load(open(sys.argv[1]+'/obs.pkl','rb')); cv2.setNumThreads(2)
want=[]
for o in O:
    s=o['sess']
    if s in('E0.6/E06_X','E0.6/E06_Z') and (o['role']=='golden' or o['rep'] in(0,1)): want.append(o)
    if s=='E0.3/E03_P000' and (o['role'] in('golden','stereo_right') or o['rep']==0): want.append(o)
    if s=='E0.5/E05_burst' and int(o['fid'][1:6])%6==0: want.append(o)
    if s in('E0.4/E04_rep_x','E0.4/E04_rep_z') and (o['role']=='golden' or o['rep'] in(0,4,9)): want.append(o)
def f(o):
    g=cv2.imread(R+o['sess']+'/'+o['fid']+'.png',0); p=o['dia']['corners']; 
    x0=int(p[:,0].min()-2300); x0=max(x0,0); x1=int(p[:,0].min()-150)   # painting area = left of the marker column
    c=g[380:1760,x0:x1]; c=cv2.convertScaleAbs(c,alpha=3.0)
    sift=cv2.SIFT_create(nfeatures=2500,contrastThreshold=.02); k,d=sift.detectAndCompute(c,None)
    return dict(sess=o['sess'],fid=o['fid'],role=o['role'],odo=o['odo'],kp=np.array([q.pt for q in k])+[x0,380],des=d.astype(np.uint8),bc=o['bc'],bi=o['bi'],dc=o['dia']['corners'])
with ThreadPoolExecutor(4) as ex: out=list(ex.map(f,want))
pickle.dump(out,open(sys.argv[1]+'/feat.pkl','wb')); print(len(out),np.median([len(x['kp']) for x in out]))
