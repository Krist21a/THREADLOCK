"""Assembled cycle, with separate sensor, controller and evaluator."""
from sensors import *
import argparse,math
from types import SimpleNamespace
from functools import lru_cache
def setcase(m,seed):
 sc=sample(seed)
 m.body('socket').pos[:]=sc.center
 for i in range(1,N):
    j=m.joint(f'bend{i:02}')
    j.stiffness[0]=sc.bend
    m.qpos_spring[j.qposadr[0]]=sc.pitch if i>=16 else 0.
 for i in range(m.ngeom):
    n=m.geom(i).name
    if n.endswith(('_liner','_lip','_cap')):m.geom_friction[i,0]=sc.friction
 return sc
def ctrl(q,g):return np.r_[q[:7],g,q[9:32]]
DENSE='t angle_rad velocity_rad_s detent_Nm damping_Nm pull_N proof_Nm roller_N tangent_N torque_Nm contact_x contact_y contact_z shoe_N peak_pen_mm other_contacts limit_violation_rad left_N right_N kinetic_J spring_J actuator_W'.split()
class Cycle:
    def __init__(self,seed=1,variant='tool',opening=100,dt=.0005,scale=1.,debug=True,model=None):
        self.variant=variant;self.opening=opening;self.dt=dt;self.seed=seed;self.debug=debug;self.scale=scale
        m=self.m=build(variant,opening,dt,scale) if model is None else model
        self.sc=setcase(m,seed); self.gy=GAP_Y;self.gz=GAP_Z
        self.p=Planner(m);self.d=d=mj.MjData(m)
        self.frames=[];self.dense=[];self.commands=[];self.vision=[];self.registration=MOUTH.copy();self.collisions={};self.phase='ready';self.rng=np.random.default_rng(seed+82116)
        self.g=.021;self.h=2.6;self.press=np.array([4.,0.,9.]);self.target=PICK+[0,0,.044]
        self.q=self.p.pose(self.target,self.h,self.press)
        # Initial arm and finger posture only. No qpos write in the dynamic loop.
        d.qpos[:32]=self.q;d.ctrl[:]=ctrl(self.q,self.g)
        self.hj=m.joint('cover_hinge');self.hv=int(self.hj.dofadr[0]);self.hq=int(self.hj.qposadr[0]);self.offset=np.deg2rad(opening)
        self.sw=m.joint('shoe_slide').qposadr[0];self.tail=m.body('tape01').id
        self.shoe_geom=m.geom('pressure_pad').id;self.bar=m.geom('actuator_bar').id;self.stop=m.geom('stop').id
        self.tipid=m.body('tape18').id
        self.tapes=[m.body(f'tape{i:02}').id for i in range(N)]
        self.isfilm=np.isin(m.geom_bodyid,self.tapes)
        self.issock=np.isin(m.geom_bodyid,[m.body(s).id for s in ('socket','cover','shoe')]);self.issock[m.geom('rest_rail').id]=False
        self.fingers={i:v for i in range(m.ngeom) for v,tag in enumerate(['support_left','support_right','ff','th']) if m.geom(i).name.startswith(tag+'_') and m.geom(i).name.endswith(('_liner','_lip','_cap'))}
        self.mm={m.geom(i).name:i for i in range(m.ngeom) if m.geom(i).name in ('roller','blade','stylus','mf_shank')}
        self.tool=set(self.mm.values());self.force=np.empty(6);self.limit=m.jnt_range[:32].copy();self.inertia=m.dof_armature[self.hv]+m.body('cover').inertia.max()
        self.aid=m.body('socket').id;self.isrobot=(m.geom_bodyid>0)&(m.geom_bodyid<self.aid)
        self.proof=0;self.k=0.;self.load=False;self.cam=float(variant!='nocam')
        self.n=0;self.period=round(.001/dt);self.hot=0
        mj.mj_forward(m,d);self.frame()
    def frame(self):
        m,d=self.m,self.d
        mj.mj_forward(m,d)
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


        a=d.qpos[self.hq]+self.offset
        roller=0.;gap=0.
        for j,c in enumerate(d.contact):
            if self.bar in c.geom and any(x in self.tool for x in c.geom):
                mj.mj_contactForce(m,d,j,self.force);roller+=self.force[0]
                gap=max(gap,-1e3*c.dist)
        record=dict(t=d.time,qpos=d.qpos.copy(),qvel=d.qvel.copy(),ctrl=d.ctrl.copy(),phase=self.phase,depth=depth,max_depth=rel[:,0].max(),
         corner_mm=rel,channel_mm=channel,grip_N=grip,pressure_N=pressure,contact_N=force,stop_N=stop_force,penetration_mm=clash,
         roller_N=roller,roller_pen_mm=gap,latch_angle=a,tip=tip,tape_xyz=d.xpos[self.tapes].copy(),mf=d.site('mf_tcp').xpos.copy(),pull_N=-d.xfrc_applied[self.tail,0],
         grip_center=(d.site('ff_tcp').xpos+d.site('th_tcp').xpos)/2)
        self.frames.append(record)
    def step(self,cmd):
        d,m=self.d,self.m
        d.ctrl[:]=cmd;self.commands.append(cmd.copy())
        for sub in range(self.period):
            q=d.qpos[self.hq]+self.offset;v=d.qvel[self.hv];cam=self.cam*detent(q)
            pull=0.
            if self.load:
                t=d.time-self.time0;u=np.clip(min(t,self.window-t)/.1,0.,1.) if self.window else min(t/.1,1.)
                pull=np.clip(self.k*(d.xipos[self.tail,0]-self.anchor+.0025*u*u*(3-2*u)),0,.065 if not self.window else .011)
            d.xfrc_applied[self.tail,0]=-pull
            d.qfrc_applied[self.hv]=cam+self.proof
            mj.mj_step(m,d)
            fn=ft=tau=shoe=pen=other=left=right=0.
            x=y=z=0.
            for j,(a,b) in enumerate(d.contact.geom):
                if self.isfilm[a]:a,b=b,a
                if self.isfilm[b] and self.issock[a]:
                    if a==self.shoe_geom:
                        mj.mj_contactForce(m,d,j,self.force);shoe+=self.force[0]
                elif a in self.tool and b==self.bar or b in self.tool and a==self.bar:
                    c=d.contact[j];mj.mj_contactForce(m,d,j,self.force)
                    load=self.force[0];fn+=load;ft+=np.linalg.norm(self.force[1:3])
                    x+=load*c.pos[0];y+=load*c.pos[1];z+=load*c.pos[2]
                    if c.pos[1]<self.sc.center[1]:left+=load
                    else:right+=load
                    force=(self.force[:3]@c.frame.reshape(3,3))*(1 if c.geom2==self.bar else -1)
                    r=c.pos-d.xanchor[self.hj.id]
                    tau+=r[2]*force[0]-r[0]*force[2]
                elif (self.isrobot[a] or self.isrobot[b]) and not (self.isfilm[b] and a in self.fingers):
                    other+=1
                    pair=str([(m.body(m.geom_bodyid[g]).name,m.geom(g).name) for g in (a,b)])
                    self.collisions[pair]=max(self.collisions.get(pair,0),-d.contact[j].dist*1e3)
            if fn>0:x/=fn;y/=fn;z/=fn
            pen=max(0,-d.contact.dist.min()*1e3) if d.ncon else 0
            ke=.5*self.inertia*v*v
            spring=.5*3000*d.qpos[self.sw]**2
            viol=max((self.limit[:,0]-d.qpos[:32]).max(),(d.qpos[:32]-self.limit[:,1]).max(),0)
            self.dense.append((d.time-self.dt,q,v,cam,-.00004*v,pull,self.proof,fn,ft,tau,x,y,z,shoe,pen,other,viol,left,right,ke,spring,np.dot(d.actuator_force,d.actuator_velocity)))
        self.n+=1
        if self.n%10==0:self.frame()
    def move(self,name,ms,target=None,h=None,g=None,press=None,report=True):
        self.phase=name
        start=self.d.ctrl.copy()
        if target is not None:self.target=np.array(target)
        if h is not None:self.h=h
        if g is not None:self.g=g
        if press is not None:self.press=np.array(press)
        if any(x is not None for x in (target,h,press)):
            self.q=self.p.pose(self.target,self.h,self.press)
        end=ctrl(self.q,self.g)
        x=np.arange(1,ms+1)/ms
        for c in start+(x*x*(3.-2.*x))[:,None]*(end-start):self.step(c)
        if self.debug and report:
            f=self.frames[-1]
            print(f"{f['t']:.3f} {name:13} mm",((f['tip']-self.sc.center)*1e3).round(4),'grip',f['grip_N'].round(3),'stop/press/mf',np.round([f['stop_N'],f['pressure_N'],f['roller_N']],4),'deg',round(np.rad2deg(f['latch_angle']),3),'cl',round(f['channel_mm'],5),'hits',len(self.collisions),flush=True)
    def align(self):
        for i in range(3):
            ok,err=observe(self.m,self.d,self.sc)
            reading=err+self.sc.noise[i]*[5e-6,6e-6,6e-6]+[0,0,self.sc.stage]
            self.vision.append((self.d.time,*ok,*(reading if ok.all() else [np.nan]*3)))
            if self.debug:print('stereo',ok,reading*1000)
            if not ok.all():break
            fids=np.mean([self.d.geom('fiducial'+str(j)).xpos for j in range(2)],axis=0)
            self.registration=fids-[.015,0,BOARD+.000025]+self.sc.noise[i+4]*[6e-6,6e-6,6e-6]
            self.move('align',140,self.target+np.clip(reading-[.005,0,0],-.001,.001))
            self.move('settle',240)
    def prefix(self):
        self.move('approach',500,PICK);self.move('settle',500)
        self.move('pinch',320,h=-.105,g=.0083);self.move('grasp',220)
        self.move('lift',550,PICK+[0,0,.053]);self.move('stabilize',220)
        coarse=self.sc.center-MOUTH+np.r_[0.,self.sc.approach]
        goal=SEAT+coarse+[-.0085,0,.00025]
        self.move('transport',770,goal+[0,0,.016]);self.move('lower',480,goal);self.move('settle',420)
        self.align()
        self.move('insert',640,self.target+[.00854,0,0]);self.move('seat',390)
        for _ in range(5):
            if self.frames[-2]['contact_N']+self.rng.normal(0,.002)>=.020:break
            self.move('advance',90,self.target+[.00005,0,0])
        self.move('hold',180)
        self.hold=len(self.frames)-1
    def tension(self,k,duration):
        self.load=True;self.time0=self.d.time;self.anchor=self.d.xipos[self.tail,0];self.k=k;self.window=duration
    def close(self,mode='fixed',k=3.,push=-.035):
        M=self.move
        M('release_tail',240,g=.021)
        target=self.target.copy()
        target[1,2]+=np.clip(MOUTH[2]-.00012-self.frames[-1]['grip_center'][2],-.0015,.0001)
        M('land',220,target);M('preload',150)
        def press():
            if mode=='absent':M('no_finger',820);return
            delta=1e3*(self.registration-self.target[1])-[31.5,0,0]
            side=4.2 if mode=='wrong' else 0.
            if mode=='hover':M('hover',300,press=[3,0,4]);M('hover',520);return
            M('address',220,press=delta+[4.10,side,2.05])
            for angle in np.linspace(110,0,23):
                a=np.deg2rad(angle)
                x=2.4-1.70*np.cos(a)+.66*np.sin(a)
                z=.43+1.70*np.sin(a)+.66*np.cos(a)
                M('sweep',20,press=delta+[x,side,z],report=angle%20==0)
            M('press',80,press=delta+[.7,side,1.07-push]);M('dwell',60)
        def release():
            if mode=='active':
                h=self.h
                for j in range(20):
                    f=min(self.frames[-2]['grip_N'][2:]+self.rng.normal(0,.006,2))
                    h+=.015 if f>.06 else .045
                    M('unload',10,h=h,report=False)
            else:M('unload',200,h=.70)
            M('spread',180,h=2.6)
        self.tension(k,1.2)
        if mode=='late':release();press()
        else:press();release()
        self.load=False
        if mode not in ('absent','hover'):M('clear',180,press=[1,0,8])
        else:M('clear',180)
        M('withdraw',440,self.target+[0,0,.035]);M('free',250)
        self.proof=.0002;M('proof_open',100);self.proof=0;M('rest',100)
        self.tension(20.,0.);M('proof_pull',200);self.load=False;M('recover',250)
        if self.debug:print('other',self.collisions,'dense max',np.max(self.dense,axis=0))
    def save(self,path):
        out={k:np.stack([f[k] for f in self.frames]) for k in self.frames[0]}
        np.savez_compressed(path,**out,dense=np.array(self.dense),columns=DENSE,commands=self.commands,hold_idx=getattr(self,'hold',-1),seed=self.seed,variant=self.variant,opening=self.opening,dt=self.dt,scale=self.scale,socket_m=self.sc.center,vision=self.vision,collisions=json.dumps(self.collisions))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k,v in dict(seed=1,variant='tool',opening=100,dt=.0005,scale=1.,mode='fixed',push=-.035,out='dev01',k=3.).items():p.add_argument('--'+k,type=type(v),default=v)
 a=p.parse_args();path=ROOT/'trajectories'/(a.out+'.npz');assert not path.exists()
 t=Cycle(a.seed,a.variant,a.opening,a.dt,a.scale)
 t.prefix();t.close(a.mode,a.k,a.push);t.save(path)



