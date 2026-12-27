"""Physical pickup, compliant support, planar feed and a single possible retreat.

The controller is given a biased coarse registration, a socket load cell and only
line-of-sight-limited noisy relative pose reads. Ground truth is kept in the scorer.
"""
from pathlib import Path
import time,json
import numpy as np
import mujoco as mj
from cell import *
from math import tanh, exp
MODES=('legacy','single','servo','wide')
VIEW=np.array([.073,-.018,.195])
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
class Trial:
    def __init__(self,rig,seed,mode,debug=False,bias_um=(0.,0.)):
        self.r=rig;self.m=rig.m;self.d=rig.reset(seed);self.sc=rig.case
        self.mode=mode;self.debug=debug;self.seed=seed
        self.cam=1.; self.detached=False;self.no_shoe=False
        self.desired_cover=0.;self.pull=0.;self.proof=0.
        self.external=[];self.actual_cam=0.
        self.hinge_v=int(self.m.joint('cover_hinge').dofadr[0])
        self.shoe_ix=int(self.m.joint('shoe_slide').qposadr[0])
        self.shoe_geom=self.m.geom('pressure_pad').id
        self.tail=self.m.body('tape01').id
        self.m.geom_contype[self.shoe_geom]=16
        self.m.geom_conaffinity[self.shoe_geom]=2
        self.factor=int(round(.001/self.m.opt.timestep))
        self.drop=False; self.bias=np.array(bias_um)*1e-6
        self.gy=.0165 if mode=='wide' else GAP_Y;self.gz=.0009 if mode=='wide' else GAP_Z
        self.latch=self.m.joint('cover_hinge').qposadr[0]
        self.frames=[];self.samples=[];self.controls=[]
        self.load_1khz=[]
        self.q=rig.seed_q.copy();self.g=arr([.021,.021])
        self.n=0;self.stage='ready';self.attempt=0;self.retried=False
        self.sock=self.m.body('socket').id
        self.stop=self.m.geom('stop').id
        self.tipid=self.m.body('tape18').id
        self.tape_ids=[self.m.body(f'tape{i:02}').id for i in range(N)]
        self.isfilm=np.isin(self.m.geom_bodyid,[self.m.body(f'tape{i:02}').id for i in range(N)])
        self.issock=np.isin(self.m.geom_bodyid,[self.sock,self.m.body('cover').id,self.m.body('shoe').id])
        self.issock[self.m.geom('rest_rail').id]=False
        self.fingers={self.m.geom(f'{a}_{i}_{seg}').id:2*k+j for k,a in enumerate(ARMS) for j,i in enumerate(('left','right')) for seg in ('liner','lip','cap')}
        self.grip=arr([GRIP,GRIP])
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
        clear_y=self.gy*500.-np.abs(rel[:,1]).max()
        clear_z=self.gz*500.-np.abs(rel[:,2]).max()
        axis=d.xmat[self.tipid].reshape(3,3)[:,0]
        direction=axis/max(1.e-8,axis[0])
        mouth=rel-rel[:,:1]*direction
        rear=rel-(rel[:,:1]-2.70)*direction
        channel=min(clear_y,clear_z,self.gy*500.-np.abs(mouth[:,1]).max(),
                    self.gz*500.+mouth[:,2].min(),self.gz*500.-rear[:,2].max())
        grasp=np.stack([d.site(a+'_target').xpos for a in ARMS])
        pressure=force=stop_force=clash=0.;grip=np.zeros(4)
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
                    if u==self.shoe_geom:pressure+=normal
        record=dict(pressure_N=pressure,shoe_um=float(d.qpos[self.shoe_ix]*1e6),drive_Nm=float(d.ctrl[-1]),
            spring_Nm=self.actual_cam,pull_N=self.pull,challenge_Nm=self.proof,detached=int(self.detached),
            latch_angle=d.qpos[self.latch],t=d.time,qpos=d.qpos.copy(),qvel=d.qvel.copy(),ctrl=d.ctrl.copy(),phase=self.stage,tip=tip,tcp=coords,
            corner_mm=rel,depth=depth,max_depth=rel[:,0].max(),clear_y=clear_y,clear_z=clear_z,contact_N=force,channel_mm=channel,
            stop_N=stop_force,penetration_mm=clash,grip_N=grip,attempt=self.attempt,
            tab_error_mm=1000*np.linalg.norm(grasp-coords,axis=1),bend_rad=np.max(np.abs(d.qpos[self.xids])),
            tape_xyz=d.xpos[self.tape_ids].copy(),grasp_xyz=grasp,
            sag_mm=(.5*(grasp[0,2]+grasp[1,2])-TAB_Z-d.xpos[m.body('tape08').id,2])*1000.)
        self.frames.append(record)
        return record

    def fast_load(self):
        # Passive recorder only. mj_step solves constraints at the input state.
        d=self.d
        force=0.
        for j,(u,v) in enumerate(d.contact.geom):
            if (self.isfilm[u] and self.issock[v]) or (self.isfilm[v] and self.issock[u]):
                mj.mj_contactForce(self.m,d,j,self.force)
                force+=max(0.,self.force[0])
        return force

    def step(self,cmd):
        d,m=self.d,self.m
        q=float(d.qpos[self.latch])
        v=float(d.qvel[self.hinge_v])
        # 1 kHz position servo with explicit disconnection (zero applied torque).
        drive=0. if self.detached else min(.004,max(-.004,.018*(cmd[-1]-q)-.00011*v))
        self.desired_cover=float(cmd[-1])
        cmd[-1]=drive
        d.ctrl[:]=cmd
        if self.stage=='proof_pull':
            # A tensile spring advances 2.5 mm in 100 ms, remains extended, then is released.
            # At the 1 kHz boundary, xipos may lag by one physics substep.
            rel=min(1.,max(0.,(d.time-self.pull_start)/.1))
            stretch=float(d.xipos[self.tail,0])-self.anchor+.0025*rel*rel*(3.-2.*rel)
            self.pull=min(.065,max(0.,20.*stretch))
        d.xfrc_applied[self.tail,0]=-self.pull
        for sub in range(self.factor):
            q=float(d.qpos[self.latch])
            self.actual_cam=detent(q)*self.cam
            d.qfrc_applied[self.hinge_v]=self.actual_cam+self.proof
            self.external.append((self.actual_cam,self.proof,self.pull))
            mj.mj_step(m,d)
    def move(self,name,duration,target=None,g=None,guard=False,cover=OPEN):
        m,d,r=self.m,self.d,self.r
        self.stage=name
        if target is None:q1=self.q.copy()
        else:
            target=target.copy()
            if self.drop:target[0]=self.seed_pose[0]+arr([0.,0.,.055])
            q1=r.solve(target,self.q.copy(),22)
        g1=self.g.copy() if g is None else g.copy()
        n=int(round(duration/DT));assert n%10==0
        start=d.ctrl.copy();start[-1]=self.desired_cover;end=d.ctrl.copy()
        for i,sl in enumerate(r.cmd):end[sl]=q1[i];end[sl.stop]=g1[i]
        end[-1]=cover
        x=np.arange(1,n+1,dtype=float)/n
        schedule=start+(x*x*(3.-2.*x))[:,None]*(end-start)
        for i in range(0,n,10):
            block=schedule[i:i+10]
            for k,cmd in enumerate(block):
                self.step(cmd)
                self.load_1khz.append((self.fast_load() if k else self.frames[-1]['contact_N']) if self.attempt else float('nan'))
            self.n+=10;self.controls.append(block.copy())
            mj.mj_forward(m,d)
            frame=self.frame()
            # In hardware this would require instrumenting the socket nest. Scalar load
            # does not identify the contact face. The early/late gate uses joint FK.
            projected=d.site('lead_tcp').xpos[0]+.035-MOUTH[0]
            if guard and frame['contact_N']>.018 and projected<.00265:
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

    def measure(self,why):
        visible,error=observe(self.m,self.d,self.sc)
        scale=arr([.00015,.00019,.00018]) if self.mode in ('legacy','wide') else arr([.000005,.000006,.000006])
        reading=error+self.sc.noise[self.obs_count]*scale
        reading[2]+=self.sc.stage
        reading[1:]+=self.bias
        self.obs_count+=1
        self.viewlog.append(dict(t=self.d.time,purpose=why,visible=visible.tolist(),
                                 relative_mm=(reading*1000).tolist() if visible.all() else None))
        if self.debug:print('READ',why,visible,reading*1000)
        return reading if visible.all() else None

    def align(self,goal,why):
        for i in range(3 if self.mode=='servo' else 1):
            e=self.measure(why)
            if e is None:break
            goal=goal.copy()
            goal[:,1:]+=np.clip(e[1:],-.001,.001)
            if self.mode=='servo':
                goal[:,0]+=np.clip(e[0]-.005,-.001,.001)
            self.move('align',.13,goal)
            self.move('settle',.27)
        return goal

    def prepare(self):
        self.move('open_cover',.25)
        self.move('check_cover',.1)
        if self.frames[-1]['latch_angle']<np.deg2rad(95):raise RuntimeError('opener stalled')
        pick=self.seed_pose
        self.move('approach',.40,pick);self.move('settle',.60)
        self.move('close',.28,pick,self.grip);self.move('grasp',.18)
        self.move('lift',.45,pick+[0,0,.052]);self.move('lift',.18)
        coarse=self.sc.center+self.sc.approach[[0,0,1]]*np.array([0.,1.,1.])
        goal=pick+(coarse-(X0+[LENGTH,0,END_DZ]))+arr([-.005,0.,.00015])
        self.move('transfer',.58,goal+[0,0,.017])
        self.move('approach_slot',.40,goal)
        self.move('settle',.50)
        return goal

    def insert(self,goal,name):
        self.attempt+=1
        final=goal+arr([.00854,0.,0.])
        ok=self.move(name,.55,final,guard=True)
        if ok:ok=self.move('seat',.45,guard=True)
        if ok:
            for j in range(5):
                if self.frames[-1]['contact_N']>=.020:break
                final=final+arr([.00005,0.,0.])
                self.move('press',.08,final)
        else:self.move('brake',.06)
        view,_=observe(self.m,self.d,self.sc)
        self.viewlog.append(dict(t=self.d.time,purpose='inserted_or_blocked',visible=view.tolist(),relative_mm=None))
        return ok

    def prefix(self):
        goal=self.align(self.prepare(),'before_feed')
        ok=self.insert(goal,'feed')
        if not ok:
            self.retried=True
            self.move('retreat',.38,goal)
            self.move('reobserve',.42)
            goal=self.align(goal,'after_retreat')
            self.insert(goal,'retry')
        self.move('hold',.18)
        self.hold=len(self.frames)-1
    def save(self,path):
        arrays={k:np.stack([z[k] for z in self.frames]) for k in self.frames[0]}
        arrays.update(hold_idx=np.array(self.hold),bias_um=self.bias*1e6,seed=np.array(self.seed),mode=np.array(self.mode),socket_m=self.sc.center,
            load_1khz_N=np.array([*self.load_1khz,self.frames[-1]['contact_N']]),
            applied=np.concatenate(self.controls),external=np.array(self.external),dt=np.array(self.m.opt.timestep),view_log=np.array(json.dumps(self.viewlog)),jam_s=np.array(self.jam))
        np.savez_compressed(path,**arrays)
