"""Independent plant replay. No Cycle.step, controller or stored force input."""
from opening import hook_model
from run import setcase
from rig import *
import math,sys,hashlib
def replay(stem):
 p=ROOT/'trajectories'/(stem+'.npz')
 z=dict(np.load(p))
 import opening,rework
 opening.hook_xml=rework.slim
 ring=str(z['variant'])=='rework'
 dt=float(z['dt']);n=round(.001/dt)
 m=hook_model(dt) if ring else build(str(z['variant']),float(z['opening']),dt,float(z['scale']))
 setcase(m,int(z['seed']));d=mj.MjData(m)
 h=m.joint('cover_hinge');j=int(h.qposadr[0]);v=int(h.dofadr[0]);tail=m.body('tape01').id
 assert not np.any(m.actuator_trnid[:,0]==h.id)
 d.qpos[:32]=z['qpos'][0,:32];d.ctrl[:]=z['ctrl'][0]
 assert np.array_equal(d.qpos,z['qpos'][0]) and np.array_equal(d.qvel,z['qvel'][0])
 mj.mj_forward(m,d)
 # Derive the times of the two interventions from controller event names.
 def onset(label):
    ii=np.flatnonzero(z['phase']==label)
    return [int(k-1)*10 for k in ii if z['phase'][k-1]!=label]
 trials=list(zip(onset('address'),onset('proof_open'),onset('proof_pull')))
 assert len(trials)==2
 maxima=np.zeros(5);fn=np.empty(6);peaks={};wrenches={};errors=[];body=m.body('cover').id
 for k,cmd in enumerate(z['commands']):
    r0,op0,pl0=trials[int(k>trials[0][2]+200)]
    if k in (r0,pl0):anchor=float(d.xipos[tail,0]);start=d.time
    d.ctrl[:]=cmd
    for b in range(n):
        q=float(d.qpos[j])+np.deg2rad(z['opening'])
        tau=.00083*math.tanh((q-.300)/.09)*math.exp(-(q/.75)**2)
        d.qfrc_applied[v]=tau+(.0002 if op0<=k<op0+100 else 0.)
        pull=0.
        if r0<=k<r0+1200 or pl0<=k<pl0+200:
            t=d.time-start
            proof=k>=pl0;u=min(1.,t/.1) if proof else max(0.,min(1.,min(t,1.2-t)/.1))
            pull=max(0.,min(.065 if proof else .011,(20. if proof else 3.)*(d.xipos[tail,0]-anchor+.0025*u*u*(3.-2.*u))))
        d.xfrc_applied[tail,0]=-pull;mj.mj_step(m,d)
        i=n*k+b;meas=z['dense'][i]
        maxima[2]=max(maxima[2],abs(meas[5]-pull));maxima[3]=max(maxima[3],abs(meas[1]-q))
        tor=0.
        for l,c in enumerate(d.contact):
            geom=c.geom;aa,bb=m.geom_bodyid[geom]
            a,bn=tuple(m.geom(g).name or m.body(m.geom_bodyid[g]).name for g in geom)
            key=a+' / '+bn
            if key not in peaks or -c.dist*1e6>peaks[key][0]:peaks[key]=[-c.dist*1e6,d.time]
            if body in (aa,bb):
                mj.mj_contactForce(m,d,l,fn)
                sign=1 if bb==body else -1
                f=c.frame.reshape(3,3).T@fn[:3]*sign
                tq=np.cross(c.pos-d.xanchor[h.id],f)[1]
                tor+=tq
                if key not in wrenches:wrenches[key]=[0.,0.,0]
                a0=wrenches[key]
                a0[0]=max(a0[0],fn[0]);a0[1]+=tq*meas[2]*dt*1000;a0[2]+=1
        maxima[4]=max(maxima[4],abs(tor-meas[9]))
    if (k+1)%10==0:
        f=(k+1)//10;mj.mj_forward(m,d)
        err=[np.max(abs(d.qpos-z['qpos'][f])),np.max(abs(d.qvel-z['qvel'][f]))]
        if max(err)>1e-8 and not errors:errors.append([f,*err])
        maxima[:2]=np.maximum(maxima[:2],err)
 row=dict(file=stem,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),steps=n*len(z['commands']),max_error=dict(zip(['qpos','qvel','pull_N','angle_rad','cover_torque_Nm'],maxima.tolist())),first_divergence=errors,
          contact_peak_N_work_mJ_steps=wrenches,penetration_um_at_s=dict(sorted(peaks.items(),key=lambda z:-z[1][0])),actuators=[m.actuator(i).name for i in range(m.nu)])
 print(stem,maxima,errors,wrenches,flush=True)
 (ROOT/'audit'/(stem+'_replay.json')).write_text(json.dumps(row,indent=2),encoding='utf8')
if __name__=='__main__':
 for p in sys.argv[1:]:replay(p)
