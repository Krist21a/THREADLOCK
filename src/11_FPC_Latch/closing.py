"""Predeclared terminal branches. Controller reads only FK and measured finger load."""
from procedure import *
STATE=mj.mjtState.mjSTATE_INTEGRATION
MODES=('active','no_cam','late','open','no_shoe','fixed','no_lower','plain')
def close_cycle(t,mode,proof=.00020):
    assert mode in MODES
    t.mode=mode
    def part(name,duration,g=None,theta=None):
        t.move(name,duration,g=g,cover=t.desired_cover if theta is None else theta)
    # All interventions take place AFTER the shared held state.
    if mode=='no_cam':t.cam=0.
    if mode=='no_shoe':
        t.no_shoe=True
        t.m.geom_contype[t.shoe_geom]=0
        t.m.geom_conaffinity[t.shoe_geom]=0
    def latch():
        if mode=='open':
            part('wait_open',.41)
            return
        part('close_cover',.32,theta=0.)
        part('dwell',.09,theta=0.)
    def lower():
        if mode in ('no_lower','plain'):
            part('wait_high',.36)
            return
        # Compute the nominal pose from joint setpoints. Correct only the lead
        # vertical target using measured FK and the nominal, unperturbed plane.
        # Never use the simulated mouth shift, tape tip or clearance here.
        tcp=t.frames[-1]['tcp']
        d=t.r.tmp;m=t.m
        for i,sl in enumerate(t.r.sl):d.qpos[sl]=t.q[i]
        mj.mj_kinematics(m,d)
        cur=np.stack([d.xpos[hand]+d.xmat[hand].reshape(3,3)@t.r.hand_tcp for hand in t.r.hand])
        dz=MOUTH[2]-.00012-tcp[1,2]
        cur[1,2]+=np.clip(dz,-.0015,.0001)
        t.move('descend',.20,cur,cover=t.desired_cover)
        part('land',.16)
    def lead():
        if mode=='plain':
            part('release_lead',.34,arr([.021,.021]))
            return
        for i in range(19):
            if mode=='fixed':
                # Match typical travel, 11 large and 8 small increments.
                inc=.000115 if i<11 else .000040
            else:
                force=t.frames[-1]['grip_N'][2:]
                inc=.000115 if min(force)>.07 else (.000095 if max(force)>.13 else .000040)
            part('unload',.01,arr([.021,t.g[1]+inc]))
        part('release_lead',.15,arr([.021,.021]))
    part('release_tail',.23,arr([.021,t.g[1]]))
    lower()
    if mode in ('late','plain','open'):
        lead();latch()
    else:
        latch();lead()
    # These are exogenous metrology probes, NOT sensors used to pick commands.
    t.detached=True
    part('drive_off',.25)
    t.proof=proof
    part('proof_torque',.10)
    t.proof=0.
    part('proof_rest',.10)
    t.anchor=float(t.d.xipos[t.tail,0]);t.pull_start=t.d.time
    part('proof_pull',.20)
    t.pull=0.
    part('recovery',.25)
    assert len(t.frames)==t.hold+225
def snapshot(t):
    state=np.empty(mj.mj_stateSize(t.m,STATE))
    mj.mj_getState(t.m,t.d,state,STATE)
    assert t.hold==len(t.frames)-1
    return dict(state=state,n=t.n,attempt=t.attempt,g=t.g.copy(),q=t.q.copy(),desired_cover=t.desired_cover,actual_cam=t.actual_cam)
def restored(t,info,factor=2):
    m=t.m
    m.opt.timestep=DT/factor
    z=Trial(t.r,t.seed,'servo')
    mj.mj_setState(m,z.d,info['state'],STATE)
    mj.mj_forward(m,z.d)
    for k,v in info.items():
        if k!='state':setattr(z,k,v)
    for k in ('jam','viewlog','retried','hold','obs_count','frames','controls','load_1khz','external'):
        a=getattr(t,k)
        setattr(z,k,a.copy() if isinstance(a,list) else a)
    return z
