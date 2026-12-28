"""Axial load-transfer surrogate. Units internally are m, s, N, kg.

No wrist, cover joint or camera rendering is present. Normal preload is an
uncertain boundary condition. This program cannot demonstrate cover actuation.
"""
import numpy as np

WAIT, PROBE, FREE, REJECT = range(4)
H=18                     # decision slots, 50 ms each
HISTORY=3
NAMES=('clock','cal_load','macro_depth','visible','probe','slip','tail','remember_depth','remember_slip')
DIM=HISTORY*len(NAMES)
STEP=.05
PROOF=.20

class Batch:
    """Counter-based episode bank. Random variables are drawn before control.

    The actor receives only obs(). Neither physics labels nor generator
    parameters are included in that return value.
    """
    def __init__(self,key,n,shift=False,sub=5):
        self.n=n
        self.sub=sub
        r=np.random.default_rng(key)
        self.key=key
        self.ood=shift
        self.t=0
        self.start=r.uniform(.08,.74 if shift else .61,n)
        self.duration=r.uniform(.055,.18 if shift else .14,n)
        self.stiffness=r.uniform(2200,3600,n)
        self.compression=r.uniform(53,88,n)*1e-6
        self.gap=r.random(n)<(.15 if shift else .08)
        self.weak=r.random(n)<(.31 if shift else .19)
        self.shallow=r.random(n)<.12
        self.mu=np.where(self.weak,r.uniform(.09,.33,n),r.uniform(.38,.76,n))
        self.preload=self.stiffness*self.compression*(~self.gap)
        self.mass=r.uniform(.00055,.00095,n)
        self.drag=r.uniform(4.,9.,n)
        self.k=r.uniform(.6,5.2 if shift else 3.,n)
        self.depth0=np.where(self.shallow,r.uniform(2.87,3.195,n),r.uniform(3.31,3.51,n))*1e-3
        self.lag=r.choice([.010,.020,.030] if shift else [.010,.020],n)
        self.offset=r.normal(0,.025,n)
        self.zero=self.offset+r.normal(0,.005,n)
        self.fid_bias=r.normal(0,50e-6 if shift else 22e-6,n)
        self.noise=r.standard_normal((H+1,4,n))*(1.65 if shift else 1.)
        self.visible=r.random((H+1,n))>(.50 if shift else .22)
        self.visible[0]=True  # one noisy pre-obstruction registration
        self.drift=r.uniform(-.045,.045,n) if shift else r.uniform(-.012,.012,n)
        self.x=np.zeros(n)   # axial pull-back from initial insertion
        self.v=np.zeros(n)
        self.ended=np.zeros(n,bool)
        self.last_probe=np.zeros(n,bool)
        self.probes=np.zeros(n,int)
        self.hold_force=np.zeros(n)
        self.sensor_x=np.zeros(n)
        self.sensor_slide=np.zeros(n)
        self.slip_max=np.zeros(n)
        self.memory=np.zeros(n)
        self.passed=np.zeros(n,bool)
        self.released=np.zeros(n,bool)
        self.when=np.full(n,-1,int)
        self.pressure=np.zeros(n)
        self.proof_min=np.full(n,np.nan)
        self.slide_probe=np.zeros(n)
        self.history=np.zeros((n,HISTORY,len(NAMES)),np.float32)
        self._sense(np.ones(n,bool))
        self.history[:,:-1]=self.history[:,-1:]

    def clone(self):
        child=object.__new__(Batch)
        child.__dict__=self.__dict__.copy()
        for k in ('x v ended last_probe probes hold_force sensor_x sensor_slide slip_max memory passed released when pressure proof_min slide_probe history').split():
            setattr(child,k,getattr(self,k).copy())
        return child

    def _normal(self,time,slip):
        a=np.clip((time-self.start)/self.duration,0,1)
        return self.preload*a*a*(3-2*a)*np.clip((self.depth0-slip-.0008)/.0008,0,1)

    def _sense(self,live):
        j=self.t
        noise=self.noise[j]
        N=self._normal(j*STEP-self.lag,self.sensor_x)
        pressure=N+self.offset-self.zero+self.drift*j*STEP+noise[0]*.007
        fid=self.depth0-self.sensor_x+self.fid_bias+noise[1]*.000032
        slip=self.sensor_slide+noise[2]*.000012
        tail=np.maximum(0,self.k*(.0025-self.sensor_x))+noise[3]*.00045
        valid=self.visible[j]
        self.memory=np.where(valid & live,fid,self.memory)
        self.slip_max=np.where(live,np.maximum(self.slip_max,slip),self.slip_max)
        channels=np.stack((np.full(self.n,j/(H-1)),pressure/.20,
            np.where(valid,(fid-.0032)/.00030,0.),valid,self.last_probe,
            slip/.0001,tail/.010,(self.memory-.0032)/.00030,self.slip_max/.0001),1)
        self.history[live,:-1]=self.history[live,1:]
        self.history[live,-1]=np.clip(channels[live],-3,3)

    def obs(self):
        return self.history.reshape(self.n,-1).copy()

    def step(self,action):
        assert self.t<H
        action=np.asarray(action)
        assert action.shape==(self.n,) and ((action>=0)&(action<=3)).all()
        live=~self.ended
        free=(action==FREE)&live
        probe=(action==PROBE)&live
        reject=(action==REJECT)&live
        moving=live&~reject
        start_x=self.x.copy()
        dt=STEP/self.sub
        self.probes+=probe
        self.released|=free
        self.pressure[free]=self._normal(self.t*STEP,self.x)[free]
        # Local probe weakens grasp and adds axial tension for one slot.
        # Unload is irreversible in this abstraction. A 200 ms retention test
        # follows in the same episode, independent of subsequent decisions.
        grip=np.where(free,0.,np.where(probe,.003,.10))
        self.hold_force=grip
        loops=self.sub*(4 if free.any() else 1)
        for k in range(loops):
            eligible=moving if k<self.sub else free
            time=self.t*STEP+(k+1)*dt
            load=self._normal(time,self.x)
            capacity=self.mu*load+grip
            pull=np.maximum(0,self.k*(.0025-self.x))+.047*probe+.050*free
            momentum=self.mass*self.v+dt*pull
            vel=np.maximum(momentum-dt*capacity,0.)/(self.mass+dt*self.drag)
            self.v=np.where(eligible,vel,self.v)
            self.x+=dt*self.v*eligible
            if k<self.sub:
                sample=((k+1)==np.clip(np.rint((STEP-self.lag)/dt).astype(int),1,self.sub))&moving
                self.sensor_x[sample]=self.x[sample]
                self.sensor_slide[sample]=self.x[sample]-start_x[sample]
        self.proof_min[free]=self.depth0[free]-self.x[free]
        self.passed|=free&(self.proof_min>=.00320)&(self.pressure>=.040)
        self.slide_probe+=np.where(probe,self.x-start_x,0.)
        self.last_probe=probe
        self.ended|=free|reject|(self.t==H-1)
        self.when[live&self.ended]=self.t
        reward=live*(-.010)-probe*.04+free*np.where(self.passed,1.,-3.25)-.15*(self.ended&live&~free)
        self.t+=1
        self._sense(~self.ended)
        return reward.astype(np.float32), self.ended.copy()

def rule(o,probe=True):
    """An explicit expert with no access to latent mechanics."""
    h=o.reshape(-1,HISTORY,len(NAMES))
    t,p,d,vis,prev,slip,f,depth,peak=h[:,-1].T
    stable=np.minimum(p,h[:,-2,1])>.72
    stop=(peak>.60)|(depth<-.30)
    ready=stable&(depth>.12)
    act=np.where(ready,FREE,WAIT)
    if probe:
        act=np.where(ready&(prev==0),PROBE,act)
    return np.where(stop,REJECT,act)

if __name__=='__main__':
    b=Batch(19,512)
    while b.t<H:
        a=rule(b.obs())
        twin=b.clone()
        r,mask=b.step(a)
        rr,mm=twin.step(a)
        assert np.array_equal(b.obs(),twin.obs()) and np.array_equal(r,rr)
        assert np.allclose(b.x,twin.x)
    assert b.ended.all()
    print('development',b.passed.sum(),b.released.sum(),b.probes.sum())
