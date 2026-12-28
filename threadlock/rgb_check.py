"""Measure exposed contact length from real raster pixels. Restricted to closed-cover views."""
from rgb import *
from scipy.ndimage import gaussian_filter
from scipy.signal import find_peaks
import csv
def read(im):
 y,x=im.shape[:2]
 r,g,b=im.astype('f').transpose(2,0,1)
 copper=(r>180)&(g>150)&(b<130)&(r>g+20)
 dark=(r<100)&(g<95)&(b<113)
 # Restrict matching to the central, calibrated measurement window
 cols=np.flatnonzero(dark[220:410,:].mean(0)>.8)
 cols=cols[(cols>370)&(cols<555)]
 cover=int(cols.min()) if len(cols) else None
 a=np.flatnonzero(copper[150:485].mean(0)>.25)
 a=a[(a>240)&(a<(cover or 570))]
 if not len(a):return -1,None,None
 lo,hi=min(a),max(a)
 profile=gaussian_filter1d(copper[:,lo:hi+1].mean(axis=1),.9)
 peaks,_=find_peaks(profile,height=.45,distance=9,prominence=.32)
 pitch=(peaks[-1]-peaks[0])/(len(peaks)-1) if len(peaks)>1 else None
 depth=None if not pitch or not cover or len(peaks)!=30 else 4.66-.5*(cover-lo)/pitch
 return len(peaks),pitch,depth
def trial():
 m=build('relief');d=mj.MjData(m)
 m.vis.global_.fovy=32;m.vis.map.znear=.0004
 opt=mj.MjvOption();opt.geomgroup[3]=0
 cam=mj.MjvCamera();cam.type=mj.mjtCamera.mjCAMERA_FREE;cam.lookat[:]=[.09,0,.105];cam.distance=.043;cam.azimuth=90;cam.elevation=-90
 rng=np.random.default_rng(8128);rows=[]
 with mj.Renderer(m,height=640,width=880) as renderer:
    for p in sorted((ROOT/'trajectories').glob('P1_*.npz')):
        z=np.load(p);m.body('socket').pos[:]=z['socket_m'];d.qpos[:]=z['qpos'][-1];mj.mj_forward(m,d)
        renderer.update_scene(d,camera=cam,scene_option=opt)
        im=renderer.render()
        if '29010' in p.stem:Image.fromarray(im).save(P/(p.stem+'.png'))
        for kind in ['raw','blur_noise']:
            pic=im if kind=='raw' else gaussian_filter(im.astype('f'),(.85,.85,0))+rng.normal(0,6,im.shape)
            n,period,estimate=read(pic)
            actual=float(z['depth'][-1]);error=None if estimate is None else (estimate-actual)
            rows.append([p.stem,kind,n,period,estimate,actual,error,estimate is not None and estimate>=3.2,actual>=3.2])
 with (P/'pixels.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow('name condition lanes pitch_px estimate_mm truth_min_mm error_mm accepted deep'.split());w.writerows(rows)
 print(read(np.asarray(Image.open(P/'supply.png'))))
 for key in ('raw','blur_noise'):
    r=[x for x in rows if x[1]==key]
    print(key,'n, missing, shallow accepted, deep rejected, mean abs mm',len(r),sum(x[4] is None for x in r),sum(x[7] and not x[8] for x in r),sum(not x[7] and x[8] for x in r),np.mean([abs(x[6]) for x in r if x[6] is not None]))
if __name__=='__main__':trial()
