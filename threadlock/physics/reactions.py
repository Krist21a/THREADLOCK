"""Frame-wise inverse audit. Offline forward contacts only, no integration or control."""
from beam import *
import rig, run, hashlib

def read(mode,seed,model):
    stem=OUT.parent/'trajectories'/f'P1_{seed}_{mode}.npz'
    info=json.loads(stem.with_suffix('.json').read_text())
    assert info['sha256']==hashlib.sha256(stem.read_bytes()).hexdigest()
    with np.load(stem,allow_pickle=False) as z:
        Z={k:z[k] for k in ('qpos','qvel','ctrl','phase','t','dense','columns','contact_N','depth',
                            'stop_N','pressure_N','pull_N','grip_N','socket_m','dt','tape_xyz')}
    m=model
    case=run.setcase(m,seed)
    np.testing.assert_allclose(Z['socket_m'],case.center)
    d=mj.MjData(m)
    tape={m.body(f'tape{i:02}').id for i in range(19)}
    socket={m.body(tag).id for tag in ('socket','cover','shoe')}
    phase=Z['phase']
    selected=['insert','advance','seat','hold','proof_pull','recover']
    samples=[]
    log=dict(zip(Z['columns'],Z['dense'].T))
    for i in np.flatnonzero(np.isin(phase,selected)):
        d.qpos[:]=Z['qpos'][i];d.qvel[:]=Z['qvel'][i];d.ctrl[:]=Z['ctrl'][i]
        j=round(Z['t'][i]/Z['dt'])-1
        d.qfrc_applied[m.joint('cover_hinge').dofadr[0]]=log['detent_Nm'][j]+log['proof_Nm'][j]
        d.xfrc_applied[m.body('tape01').id,0]=-Z['pull_N'][i]
        mj.mj_forward(m,d)
        fx=nx=stop=0.
        for k,c in enumerate(d.contact):
            g,h=c.geom
            if m.geom_bodyid[g] in tape:g,h=h,g
            if m.geom_bodyid[h] not in tape or m.geom_bodyid[g] not in socket:continue
            if m.geom(g).name=='rest_rail':continue
            wrench=np.zeros(6)
            mj.mj_contactForce(m,d,k,wrench)
            force=(wrench[:3]@c.frame.reshape(3,3))*(1 if c.geom2==h else -1)
            nx+=wrench[0]
            fx+=force[0]
            if m.geom(g).name=='stop':stop+=force[0]
        samples.append(dict(seed=seed,mode=mode,t=Z['t'][i],phase=phase[i],depth_mm=Z['depth'][i],
             resistance_N=-fx,backstop_resistance_N=-stop,normal_N=nx,
             normal_replay_error_N=abs(nx-Z['contact_N'][i]),pull_N=Z['pull_N'][i],
             pressure_N=Z['pressure_N'][i],grip_N=Z['grip_N'][i].max()))
    return samples

if __name__=='__main__':
    model=rig.build('relief',100,.0005,1.)
    data=[]
    for s in [29010,6820]:
        for mode in ['fixed','late','active']:
            samples=read(mode,s,model)
            data.extend(samples)
            pressing=[r for r in samples if r['phase'] in ('insert','advance','seat','hold')]
            proof=[r for r in samples if r['phase']=='proof_pull'][-10:]
            print(s,mode,'peak insertion',max(r['resistance_N'] for r in pressing),
                'last pull min depth/pressure/pull',*[min(r[k] for r in proof) for k in ('depth_mm','pressure_N','pull_N')],
                'peak normal reconstruction error',max(r['normal_replay_error_N'] for r in samples))
    table('reactions.csv',data)
