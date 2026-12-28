from rig import *
import time,json
from math import tanh,exp
VIEW=np.array([.148,-.035,.210])
OFFSETS=np.array([[0,-WIDTH/2,-END_THICK/2],[0,WIDTH/2,-END_THICK/2],[0,-WIDTH/2,END_THICK/2],[0,WIDTH/2,END_THICK/2]])
def observe(m,d,case):
    # Calibrated stereo surrogate: all three 3D fiducials must lie in the
    # inspection window and their actual MuJoCo sight lines must be clear.
    film=d.geom('film18')
    tip=film.xpos+film.xmat.reshape(3,3)@np.array([.0047,0,END_THICK/2+.00002])
    fids=[d.geom('fiducial'+str(i)).xpos+np.array([0,0,.00005]) for i in range(2)]
    obj=np.stack([tip,*fids])
    mask=np.array([1,1,1,0,1,1],np.uint8)
    ok=[]
    for point in obj:
        ray=point-VIEW;span=np.linalg.norm(ray);direction=ray/span
        dest=np.array([-1],np.int32)
        dist=mj.mj_ray(m,d,VIEW,direction,mask,True,-1,dest)
        # Intersect the ray with the known horizontal inspection plane.
        uv=VIEW+(MOUTH[2]-VIEW[2])*direction/direction[2]
        ok.append(bool(abs(uv[0]-.092)<.022 and abs(uv[1])<.024 and (dist<0 or dist>=span-.00008)))
    socket_est=np.mean(fids,axis=0)-np.array([.015,0,BOARD+.00010])
    tip_est=tip+np.array([.0003,0,-END_THICK/2-.00002])
    return np.array(ok),socket_est-tip_est

def arr(a):return np.asarray(a,dtype=float)
def detent(q):
    return .00083*tanh((q-.300)/.090)*exp(-(q/.750)**2)


def registration_sensor(case):
    """Coarse metrology simulator, two biased axes, one nominal fixture coordinate."""
    obs=np.array([MOUTH[0],case.center[1]+case.approach[0],case.center[2]+case.approach[1]])
    return obs-MOUTH
def encoder_center(frame,noise):
    """Noisy FK reconstruction from the hand's two pad sites, nominal 5 um."""
    return frame['grip_center'][2]+noise*5e-6
