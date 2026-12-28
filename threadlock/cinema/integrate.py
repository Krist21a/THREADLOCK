"""Derive precise film poses by re-integrating H02 at 2 kHz using only the saved robot commands."""
from pathlib import Path
import numpy as np, hashlib, sys, json, math
C=Path(__file__).resolve().parent
root=C.parent
sys.path.insert(0,str(root))
from opening import hook_model
from run import setcase
import mujoco as mj
p=root/'trajectories'/'H02.npz'
digest=hashlib.sha256(p.read_bytes()).hexdigest()
assert digest=='73e05963b7169cd95c3989fc8107cb87d6024614fdb990a3c535b0c66ef666df'
z=dict(np.load(p))
dt=float(z['dt']);n=round(.001/dt)
m=hook_model(dt);setcase(m,int(z['seed']));d=mj.MjData(m)
h=m.joint('cover_hinge');j=int(h.qposadr[0]);v=int(h.dofadr[0]);tail=m.body('tape01').id
assert not np.any(m.actuator_trnid[:,0]==h.id)
d.qpos[:32]=z['qpos'][0,:32];d.ctrl[:]=z['ctrl'][0]
mj.mj_forward(m,d)
base=int(z['hold_idx'])*10;r0=base+610;op0=base+2680;pl0=op0+200
count=n*len(z['commands'])
qstate=np.empty((count+1,m.nq));qstate[0]=d.qpos
err=np.zeros(4)
for k,cmd in enumerate(z['commands']):
    if k in (r0,pl0):anchor=float(d.xipos[tail,0]);start=d.time
    d.ctrl[:]=cmd
    for b in range(n):
        q=float(d.qpos[j])
        d.qfrc_applied[v]=.00083*math.tanh((q-.3)/.09)*math.exp(-(q/.75)**2)+(.0002 if op0<=k<op0+100 else 0.)
        pull=0.
        if r0<=k<r0+1200 or pl0<=k<pl0+200:
            t=d.time-start
            proof=k>=pl0;u=min(1.,t/.1) if proof else max(0.,min(1.,min(t,1.2-t)/.1))
            pull=max(0.,min(.065 if proof else .011,(20. if proof else 3.)*(d.xipos[tail,0]-anchor+.0025*u*u*(3.-2.*u))))
        d.xfrc_applied[tail,0]=-pull
        mj.mj_step(m,d)
        i=n*k+b
        qstate[i+1]=d.qpos
        err[2:]=np.maximum(err[2:],np.abs([q-z['dense'][i,1],pull-z['dense'][i,5]]))
    if (k+1)%10==0:
        f=(k+1)//10;mj.mj_forward(m,d)
        err[:2]=np.maximum(err[:2],[np.max(abs(d.qpos-z['qpos'][f])),np.max(abs(d.qvel-z['qvel'][f]))])
assert err.max()<1e-10
report=dict(H02_sha256=digest,source_steps=count,dt_s=dt,checks=['qpos','qvel','angle_rad','tail_pull_N'],max_error=err.tolist(),source_diagnostics=len(z['t']),mujoco=mj.__version__)
(C/'checks/replay.json').write_text(json.dumps(report,indent=2))
np.save(C/'qstate.npy',qstate)
print(report)
