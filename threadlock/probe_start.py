from opening import *
def diagnose(seed,dt,impratio=15):
 t=Hook(seed,dt=dt,debug=False)
 t.m.opt.impratio=impratio
 orig=mj.mj_step
 peak=[0,None]
 def trace(m,d):
    orig(m,d)
    for j,c in enumerate(d.contact):
        if -c.dist>peak[0]:
            force=np.zeros(6);mj.mj_contactForce(m,d,j,force)
            detail=dict(time=d.time-dt,um=-c.dist*1e6,pair=[m.geom(i).name for i in c.geom],force=force[:3].tolist(),normal=c.frame[:3].tolist(),pos=c.pos.tolist())
            # Independent separating-axis overlap of world-space oriented box projections
            a,b=c.geom;A=d.geom_xmat[a].reshape(3,3);B=d.geom_xmat[b].reshape(3,3)
            axes=[*A.T,*B.T]+[np.cross(x,y) for x in A.T for y in B.T]
            axes=np.array([x/np.linalg.norm(x) for x in axes if np.linalg.norm(x)>1.e-8])
            def shadow(i,R):return np.abs(axes@R)@m.geom_size[i]
            bound=shadow(a,A)+shadow(b,B)-np.abs(axes@(d.geom_xpos[b]-d.geom_xpos[a]))
            detail['SAT_um']=float(min(bound)*1e6)
            detail['geom_types']=[int(m.geom_type[i]) for i in c.geom]
            peak[:]=[-c.dist,detail]
 mj.mj_step=trace
 try:t.hookmove('position',250,-.9,-.018)
 finally:mj.mj_step=orig
 return dict(seed=seed,dt=dt,imp=impratio,peak=peak[1])
if __name__=='__main__':
 data=[]
 for dt in [.0005,.00025,.000125]:
    r=diagnose(48211,dt);data.append(r);print(r)
 (ROOT/'audit/initial_contact.json').write_text(json.dumps(data,indent=2))
