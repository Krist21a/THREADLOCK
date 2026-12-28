"""Triangulated marker proxy. Output is a noisy visible measurement or missing."""
from rig import *
VIEWS=[np.array(v) for v in ([.148,-.035,.210],[.05,.082,.15],[.055,-.081,.152],[.14,.035,.21])]
def read_tags(m,d,rng,view=0,std_um=12):
    # Two printed targets 8 mm from leading edge on upper surface, rear of contacts.
    f=d.geom('film18')
    locs=[f.xpos+f.xmat.reshape(3,3)@np.array([-.003,y,.000151]) for y in [-.0062,.0062]]
    locs.extend(d.geom('fiducial'+str(i)).xpos+[0,0,.000025] for i in range(2))
    visible=[];obs=[];cam=VIEWS[view]
    for pt in locs:
        v=pt-cam;dist=np.linalg.norm(v)
        hit=np.array([-1],np.int32)
        r=mj.mj_ray(m,d,cam,v/dist,np.array([1,1,1,0,1,1],np.uint8),True,-1,hit)
        ok=(r<0 or r>=dist-.00004) and abs(pt[1])<.026 and abs(pt[0]-.092)<.023
        visible.append(ok)
        obs.append(pt+rng.normal(0,std_um*1e-6,3) if ok else np.full(3,np.nan))
    # Affine extrapolation of printed span to full width. Ignores curvature and pitch bias.
    mid=np.mean(obs[:2],0)
    center=np.mean(obs[2:],0)-[.015,0,BOARD+.00005]
    mean=1e3*(mid[0]-center[0])+8
    delta=(obs[1][0]-obs[0][0])*625.
    return dict(view=view,visible=visible,depth_mm=[mean-delta,mean+delta],observed_m=np.array(obs).tolist())
if __name__=='__main__':
    m=build();d=mj.MjData(m)
    for name in ['dev01','dev02']:
        z=np.load(ROOT/'trajectories'/(name+'.npz'));m.body('socket').pos[:]=z['socket_m']
        for ix in (z['hold_idx'].item(),-1):
            d.qpos[:]=z['qpos'][ix];mj.mj_forward(m,d)
            for i in range(4):
                a=read_tags(m,d,np.random.default_rng(0),i)
                print(name,ix,i,a['visible'],np.round(a['depth_mm'],3))

