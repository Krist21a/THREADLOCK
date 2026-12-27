"""Physical pickup, compliant support, planar feed and a single possible retreat.

The controller is given a biased coarse registration, a socket load cell and only
line-of-sight-limited noisy relative pose reads. Ground truth is kept in the scorer.
"""
from pathlib import Path
import time,json
import numpy as np
import mujoco as mj
from cell import *
MODES=('once','blind_retry','adaptive','lead_only','inspect_first')
VIEW=np.array([.116,-.062,.250])
OFFSETS=np.array([[0,-WIDTH/2,-THICK/2],[0,WIDTH/2,-THICK/2],[0,-WIDTH/2,THICK/2],[0,WIDTH/2,THICK/2]])
def observe(m,d,case):
    # Calibrated stereo surrogate: all three 3D fiducials must lie in the
    # inspection window and their actual MuJoCo sight lines must be clear.
    film=d.geom('film18')
    tip=film.xpos+film.xmat.reshape(3,3)@np.array([.0047,0,THICK/2+.00002])
    fids=[d.geom('fiducial'+str(i)).xpos+np.array([0,0,.0003]) for i in range(2)]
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
    socket_est=np.mean(fids,axis=0)-np.array([.015,0,-.0044])
    tip_est=tip+np.array([.0003,0,-THICK/2-.00002])
    return np.array(ok),socket_est-tip_est

def arr(a):return np.asarray(a,dtype=float)
class Trial:
    def __init__(self,rig,seed,mode,debug=False):
        self.r=rig;self.m=rig.m;self.d=rig.reset(seed);self.sc=rig.case
        self.mode=mode;self.debug=debug;self.seed=seed
        self.drop=mode=='lead_only'
        self.frames=[];self.samples=[];self.controls=[]
        self.q=rig.seed_q.copy();self.g=arr([.021,.021])
        self.n=0;self.stage='ready';self.attempt=0;self.retried=False
        self.sock=self.m.body('socket').id
        self.stop=self.m.geom('stop').id
        self.tipid=self.m.body('tape18').id
        self.tape_ids=[self.m.body(f'tape{i:02}').id for i in range(N)]
        self.isfilm=np.isin(self.m.geom_bodyid,[self.m.body(f'tape{i:02}').id for i in range(N)])
        self.issock=self.m.geom_bodyid==self.sock
        self.fingers={self.m.geom(f'{a}_{i}_liner').id:2*k+j for k,a in enumerate(ARMS) for j,i in enumerate(('left','right'))}
        self.grip=arr([.021 if self.drop else .0045,.0045])
        self.xids=[self.m.joint(f'bend{i:02}').qposadr[0] for i in range(1,N)]
        self.jam=[];self.viewlog=[];self.force=np.empty(6);self.seed_pose=rig.pick.copy()
        self.obs_count=0;self.cmd_effort=0.
        self.frame()
    def frame(self):
        m,d=self.m,self.d
        coords=np.stack([d.site(a+'_tcp').xpos for a in ARMS])
        tip=d.site('tip').xpos.copy()
        pts=tip+OFFSETS@d.xmat[self.tipid].reshape(3,3).T
        rel=(pts-self.sc.center)*1000.
        depth=rel[:,0].min()
        clear_y=GAP_Y*500.-np.abs(rel[:,1]).max()
        clear_z=GAP_Z*500.-np.abs(rel[:,2]).max()
        grasp=np.stack([d.site(a+'_target').xpos for a in ARMS])
        force=stop_force=clash=0.;grip=np.zeros(4)
        for j,c in enumerate(d.contact):
            u,v=c.geom1,c.geom2
            if self.isfilm[u]:u,v=v,u
            if self.isfilm[v] and (u in self.fingers or self.issock[u]):
                mj.mj_contactForce(m,d,j,self.force)
                normal=max(0.,self.force[0])
                if u in self.fingers:grip[self.fingers[u]]+=normal
                else:
                    force+=normal;clash=max(clash,-1000*c.dist)
                    if u==self.stop:stop_force+=normal
        record=dict(t=d.time,qpos=d.qpos.copy(),qvel=d.qvel.copy(),ctrl=d.ctrl.copy(),phase=self.stage,tip=tip,tcp=coords,
            corner_mm=rel,depth=depth,max_depth=rel[:,0].max(),clear_y=clear_y,clear_z=clear_z,contact_N=force,
            stop_N=stop_force,penetration_mm=clash,grip_N=grip,attempt=self.attempt,
            tab_error_mm=1000*np.linalg.norm(grasp-coords,axis=1),bend_rad=np.max(np.abs(d.qpos[self.xids])),
            tape_xyz=d.xpos[self.tape_ids].copy(),grasp_xyz=grasp,
            sag_mm=(.5*(grasp[0,2]+grasp[1,2])-TAB_Z-d.xpos[m.body('tape08').id,2])*1000.)
        self.frames.append(record)
        return record

    def move(self,name,duration,target=None,g=None,guard=False):
        m,d,r=self.m,self.d,self.r
        self.stage=name
        if target is None:q1=self.q.copy()
        else:
            target=target.copy()
            if self.drop:target[0]=self.seed_pose[0]+arr([0.,0.,.055])
            q1=r.solve(target,self.q.copy(),22)
        g1=self.g.copy() if g is None else g.copy()
        n=int(round(duration/DT));assert n%10==0
        start=d.ctrl.copy();end=d.ctrl.copy()
        for i,sl in enumerate(r.cmd):end[sl]=q1[i];end[sl.stop]=g1[i]
        x=np.arange(1,n+1,dtype=float)/n
        schedule=start+(x*x*(3.-2.*x))[:,None]*(end-start)
        for i in range(0,n,10):
            block=schedule[i:i+10]
            if np.array_equal(start,end):
                d.ctrl[:]=end;mj.mj_step(m,d,nstep=10)
            else:
                for cmd in block:
                    d.ctrl[:]=cmd;mj.mj_step(m,d)
            self.n+=10;self.controls.append(block.copy())
            mj.mj_forward(m,d)
            frame=self.frame()
            # In hardware this would require instrumenting the socket nest. Scalar load
            # does not identify the contact face. The early/late gate uses joint FK.
            projected=d.site('lead_tcp').xpos[0]+.035-MOUTH[0]
            if guard and frame['contact_N']>.025 and projected<.003:
                self.jam.append(float(d.time))
                self.q=np.stack([d.qpos[sl].copy() for sl in r.sl]);self.g=g1
                if self.debug:print('JAM',d.time,frame['contact_N'],projected)
                return False
        self.q=q1;self.g=g1
        if self.debug:
            f=self.frames[-1]
            print(f'{d.time:.3f}',name,'tip',np.round((f['tip']-self.sc.center)*1000,3),
                  'contact',round(f['contact_N'],3),'grip',f['grip_N'].round(2),'error',f['tab_error_mm'].round(2),'bend',round(f['bend_rad'],4))
        return True

    def fine_read(self,purpose):
        visible,error=observe(self.m,self.d,self.sc)
        actual=visible.all()
        measured=error+self.sc.noise[self.obs_count]*np.array([.00015,.00019,.00018])
        measured[2]+=self.sc.stage
        self.obs_count+=1
        self.viewlog.append(dict(t=self.d.time,purpose=purpose,visible=visible.tolist(),
                                 relative_mm=(measured*1000).tolist() if actual else None))
        if self.debug:print('READ',purpose,visible,measured*1000)
        return measured if actual else None

    def inspect(self,target,purpose):
        correction=self.fine_read(purpose)
        if correction is None:return target
        new=target.copy()
        new[:,1:]+=np.clip(correction[1:],-.004,.004)
        self.move('align',.19,new);self.move('settle',.28)
        return new

    def prepare(self):
        pick=self.seed_pose
        self.move('approach',.4,pick);self.move('settle',.28)
        self.move('close',.24,pick,self.grip);self.move('grasp',.18)
        self.move('lift',.45,pick+[0,0,.050]);self.move('lift',.17)
        # Coarse calibration, supplied by a noisy first camera alignment; no exact
        # alignment or disturbance metadata in the policy's fine correction.
        coarse=self.sc.center+self.sc.approach[[0,0,1]]*np.array([0.,1.,1.])
        goal=pick+(coarse-(X0+[LENGTH,0,0]))+arr([-.009,0.,.00026])
        self.move('transfer',.52,goal);self.move('approach_slot',.40)
        return goal

    def insert(self,goal,name):
        self.attempt+=1
        final=goal+arr([.01517,0.,0.])
        ok=self.move(name,.40,final,guard=True)
        if ok:ok=self.move('seat',.38,guard=True)
        if ok:
            # Low-speed force search after a nominally full stroke. This measures
            # aggregate fixture load, never the identity or pose of the contact face.
            for j in range(6):
                if self.frames[-1]['contact_N']>=.035:break
                final=final+arr([.00011,0.,0.])
                self.move('press',.10,final)
        if not ok:self.move('brake',.05)
        view,_=observe(self.m,self.d,self.sc)
        self.viewlog.append(dict(t=self.d.time,purpose='inserted_or_blocked',visible=view.tolist(),relative_mm=None))
        return ok

    def run(self,withdraw=False):
        goal=self.prepare()
        if self.mode=='inspect_first':goal=self.inspect(goal,'before_feed')
        clear=self.insert(goal,'feed')
        if not clear and self.mode in ('adaptive','blind_retry','lead_only'):
            self.retried=True
            self.move('retreat',.32,goal);self.move('reobserve',.31)
            if self.mode!='blind_retry':goal=self.inspect(goal,'after_retreat')
            else:self.move('blind_pause',.47)
            clear=self.insert(goal,'retry')
        self.move('hold',.18)
        seated=self.summary()
        if withdraw:
            self.move('withdraw',.38,goal);self.move('withdrawn',.4)
        return seated

    def summary(self):
        end=self.frames[-11:]
        ok=lambda f:f['depth']>=5.5 and f['max_depth']<=6.20 and f['clear_y']>=-.02 and f['clear_z']>=-.02 and f['penetration_mm']<=.20
        f=end[-1];last=self.frames
        grasp=[z for z in last if z['phase']=='lift']
        final_grip=np.stack([z['grip_N'] for z in end])
        geometric=all(ok(z) for z in end)
        n_stop=sum(z['stop_N']>=.025 for z in end)
        return dict(seed=int(self.seed),mode=self.mode,success=int(geometric and n_stop>=8),
                    geometric=int(geometric),stop_samples=int(n_stop),retry=int(self.retried),
                    early_contact=len(self.jam),first_contact_s=self.jam[0] if self.jam else None,
                    duration_s=float(round(f['t'],3)),depth_mm=float(f['depth']),clear_y_mm=float(f['clear_y']),
                    clear_z_mm=float(f['clear_z']),stop_N=float(f['stop_N']),contact_peak_N=float(max(z['contact_N'] for z in last)),
                    peak_penetration_mm=float(max(z['penetration_mm'] for z in last)),bend_peak_rad=float(max(z['bend_rad'] for z in last)),
                    sag_peak_mm=float(max(abs(z['sag_mm']) for z in last)),
                    tail_min_mm=float(min(z['tape_xyz'][0,2] for z in last if z['phase'] in ('transfer','approach_slot','feed','retry','seat','hold'))*1e3),
                    lead_slip_mm=float(max(z['tab_error_mm'][1] for z in last if z['phase'] in ('transfer','approach_slot','feed','retry','seat','hold'))),
                    lift_four_pad_fraction=float(np.mean([np.all(z['grip_N']>.05) for z in grasp])),
                    lift_lead_fraction=float(np.mean([np.all(z['grip_N'][2:]>.05) for z in grasp])),
                    final_grip_min_N=float(final_grip.min()),tip_visible_at_feed=int(all(next(z for z in self.viewlog if z['purpose']=='inserted_or_blocked')['visible'])),
                    fine_reads=sum(z['relative_mm'] is not None and z['purpose']!='inserted_or_blocked' for z in self.viewlog))

    def save(self,path):
        arrays={k:np.stack([z[k] for z in self.frames]) for k in self.frames[0]}
        arrays.update(seed=np.array(self.seed),mode=np.array(self.mode),socket_m=self.sc.center,
            applied=np.concatenate(self.controls),view_log=np.array(json.dumps(self.viewlog)),jam_s=np.array(self.jam))
        np.savez_compressed(path,**arrays)
if __name__=='__main__':
    import sys
    rig=Rig(build())
    for arg in sys.argv[1:] or ['0:adaptive']:
        sid,mode=arg.split(':');t=time.time()
        trial=Trial(rig,int(sid),mode,True)
        print(trial.run(),time.time()-t,flush=True)
        trial.save(ROOT/f'pilot_{sid}_{mode}.npz')
