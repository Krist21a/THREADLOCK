"""Exploratory H02 velocity and grasp-wrench reconstruction. No integration."""
from pathlib import Path
import sys,csv,json,time,hashlib
import numpy as np
from scipy.optimize import lsq_linear,minimize
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from opening import hook_model,setcase
import mujoco as mj
RAW=ROOT/'trajectories/H02.npz'
IX=np.r_[9:24,28:32] # arm, index, middle, thumb
DT=.01
TIPS=('ff_tcp','th_tcp','mf_tcp')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def table(p,r):
    with p.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
def xyz(d):return np.concatenate([d.site(s).xpos for s in TIPS])
def fk(m,tmp,q):
    tmp.qpos[:]=q
    
    mj.mj_fwdPosition(m,tmp)
    return xyz(tmp)
def jac(m,d):
    out=[]
    for s in TIPS:
        j=np.zeros((3,m.nv))
        mj.mj_jacSite(m,d,j,None,m.site(s).id)
        out.append(j[:,IX])
    return np.vstack(out)
def fd(m,tmp,q):
    J=[];eps=1.e-6
    for i in IX:
        a=q.copy();b=q.copy()
        a[i]+=eps;b[i]-=eps
        J.append((fk(m,tmp,a)-fk(m,tmp,b))/(2*eps))
    return np.stack(J,1)
def ridge(A,b):
    return np.linalg.lstsq(np.vstack((A,np.eye(A.shape[1])*.20)),np.r_[b,np.zeros(A.shape[1])],rcond=None)[0]
def bounded(A,b,l,u):
    r=lsq_linear(A,b,bounds=(l,u),method='bvls',tol=1e-10,max_iter=100)
    assert r.success,r.message
    return r.x
def solve(method,J,v,l,u):
    A,B=J[:6],J[6:]
    g,p=v[:6],v[6:]
    d=J.shape[1];diag=np.eye(d)
    if method=='fixed_wrist':
        return np.r_[np.zeros(7),np.clip(ridge(J[:,7:],v),l[7:],u[7:])],True
    if method=='equal_qp':
        return bounded(np.vstack((J,diag*.20)),np.r_[v,np.zeros(d)],l,u),True
    if method=='null_clip':
        Ai=np.linalg.pinv(A)
        N=diag-Ai@A
        u1=Ai@g
        result=u1+N@ridge(B@N,p-B@u1)
        return np.clip(result,l,u),True
    # Strictly preserve the first level's achieved velocity, even if infeasible.
    level=bounded(A,g,l,u)
    y=A@level
    def obj(x):return .5*(np.sum((B@x-p)**2)+.04*x@x)
    r=minimize(obj,level,method='SLSQP',jac=lambda x:B.T@(B@x-p)+.04*x,
        bounds=list(zip(l,u)),constraints=[dict(type='eq',fun=lambda x:A@x-y,jac=lambda x:A)],
        options=dict(maxiter=180,ftol=1.e-10))
    ok=r.success and np.max(abs(A@r.x-y))<1.e-6
    return (r.x if ok else level),bool(ok)
def cross(a):
    x,y,z=a
    return np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
def forces(m,d,origin,source,i,allocated,contacts):
    # Contact frame rows map scalar contact force to force on geom2.
    normal=np.zeros(2);G=[];t=[];caps=[];tau=np.zeros(m.nv);load=0.
    tool={'roller','blade','stylus','mf_shank'}
    for j,c in enumerate(d.contact):
        a,b=[m.geom(k).name for k in c.geom]
        f=np.zeros(6);mj.mj_contactForce(m,d,j,f)
        if f[0]<=1e-9:continue
        C=c.frame.reshape(3,3)
        if (a in tool and b=='actuator_bar') or (b in tool and a=='actuator_bar'):
            k=0 if a in tool else 1
            F=(f[:3]@C)*(1 if k==1 else -1)
            mj.mj_applyFT(m,d,F,np.zeros(3),c.pos,m.geom_bodyid[c.geom[k]],tau)
            load+=f[0]
        g=b if a.startswith('film') else a if b.startswith('film') else ''
        if not (g.startswith(('ff_','th_')) and g.endswith(('_liner','_cap','_lip'))):continue
        hand=0 if g.startswith('ff') else 1
        normal[hand]+=f[0]
        D=C.T*(1 if b.startswith('film') else -1)
        A=np.vstack([D,cross((c.pos-origin)/.01)@D])
        G.append(A[:,1:]);t.extend(f[1:3])
        caps.append(c.friction[0]*f[0])
        contacts.append(dict(frame=i,geom=g,px=c.pos[0],py=c.pos[1],pz=c.pos[2],N=f[0],t1=f[1],t2=f[2],
            mu=c.friction[0],use_fraction=np.linalg.norm(f[1:3])/caps[-1]))
    assert G
    G=np.column_stack(G);t=np.array(t)
    y=G@t
    caps=np.array(caps)
    for scale in [1.,.5,.25]:
        # A square with half width mu*N/sqrt(2) lies inside the friction disk.
        limits=np.repeat(caps*scale/np.sqrt(2),2)
        x=bounded(np.vstack((G,np.eye(len(t))*1.e-5)),np.r_[y,np.zeros(len(t))],-limits,limits)
        e=G@x-y
        allocated.append(dict(frame=i,scale=scale,n_contacts=len(caps),rank=np.linalg.matrix_rank(G),
            original_tangent_norm=np.linalg.norm(t),allocated_norm=np.linalg.norm(x),
            fx=y[0],fy=y[1],fz=y[2],target_moment_mNm=10*np.linalg.norm(y[3:]),
            err_mN=1000*np.linalg.norm(e[:3]),err_mNm=10*np.linalg.norm(e[3:]),
            cone_use_max=np.max(np.linalg.norm(x.reshape(-1,2),axis=1)/(caps*scale)),
            original_use_max=np.max(np.linalg.norm(t.reshape(-1,2),axis=1)/(caps*scale))))
    return dict(rebuilt_roller_N=load,roller_error_N=abs(load-source['roller_N'][i]),
        finger_force_error_N=np.max(abs(normal-source['grip_N'][i,2:])),arm_reaction_Nm=np.max(abs(tau[9:16])),
        mf_reaction_Nm=np.max(abs(tau[20:24])),index_thumb_direct_Nm=np.max(abs(tau[np.r_[16:20,28:32]])),
        actuator_mf_Nm=np.max(abs(d.actuator_force[19:23])))
def main(folder):
    folder.mkdir()
    with np.load(RAW,allow_pickle=False) as f:
        z={k:f[k] for k in ['phase','t','grip_N','qpos','qvel','ctrl','dense','roller_N','mf','grip_center','seed','dt']}
    m=hook_model(float(z['dt']));setcase(m,int(z['seed']))
    d=mj.MjData(m);tmp=mj.MjData(m)
    frame=np.flatnonzero(np.isin(z['phase'],['address','sweep','press','dwell']))
    assert len(frame)==82 and np.all(np.diff(frame)==1)
    base=fk(m,tmp,z['qpos'][frame[0]-1])[:6].copy()
    allocations=[];contacts=[];actual=[];vel=[];allJ=[];solutions=[];targets=[]
    for i in frame:
        q=z['qpos'][i]
        d.qpos[:]=q;d.qvel[:]=z['qvel'][i];d.ctrl[:]=z['ctrl'][i];d.time=z['t'][i]
        ext=z['dense'][round(d.time/float(z['dt']))-1]
        d.xfrc_applied[m.body('tape01').id,0]=-ext[5]
        d.qfrc_applied[m.joint('cover_hinge').dofadr[0]]=ext[3]+ext[6]
        mj.mj_forward(m,d)
        x=xyz(d)
        origin=.5*(x[:3]+x[3:6])
        assert np.max(abs(origin-z['grip_center'][i]))<1.e-9 and np.max(abs(x[6:]-z['mf'][i]))<1.e-9
        J=jac(m,d);allJ.append(J)
        # Reference was prescribed by the source position servo, not the realized next state.
        cmd=q.copy();cmd[9:32]=z['ctrl'][i,8:31]
        ref=fk(m,tmp,cmd)
        target=np.r_[base,ref[6:]]
        targets.append(target)
        check=np.max(abs(J-fd(m,tmp,q))) if (i-frame[0])%10==0 else None
        actual.append(dict(frame=i,time=d.time,phase=z['phase'][i],roller_N=z['roller_N'][i],
            grip_max_um=1.e6*np.max(np.linalg.norm((x[:6]-base).reshape(2,3),axis=1)),
            servo_mf_error_um=1.e6*np.linalg.norm(x[6:]-ref[6:]),
            kin_rank=np.linalg.matrix_rank(J),fd_error_m_rad=check,**forces(m,d,origin,z,i,allocations,contacts)))
        # A causal 10 ms Cartesian correction at the measured parent posture.
        v=(target-x)*1000/DT
        for regime,arm,hand in [('nominal',.15,.8),('slow',.025,.075)]:
            vmax=np.r_[np.full(7,arm),np.full(len(IX)-7,hand)]
            lo=np.maximum(-vmax,(m.jnt_range[IX,0]-q[IX])/DT)
            hi=np.minimum(vmax,(m.jnt_range[IX,1]-q[IX])/DT)
            for method in ('fixed_wrist','null_clip','equal_qp','hqp'):
                t0=time.perf_counter_ns()
                dq,ok=solve(method,J*1000,v,lo,hi)
                elapsed=(time.perf_counter_ns()-t0)/1.e6
                assert np.all(dq<=hi+1e-8) and np.all(dq>=lo-1.e-8)
                q2=q.copy();q2[IX]+=DT*dq
                err=1.e6*(fk(m,tmp,q2)-target)
                solutions.append(dq)
                vel.append(dict(frame=i,phase=z['phase'][i],regime=regime,method=method,
                    loaded=int(z['roller_N'][i]>.001),grip_max_um=np.max(np.linalg.norm(err[:6].reshape(2,3),axis=1)),
                    roller_um=np.linalg.norm(err[6:]),max_arm_rad_s=np.max(abs(dq[:7])),
                    max_digit_rad_s=np.max(abs(dq[7:])),solver_ms=elapsed,converged=int(ok),
                    saturated=int(np.any(abs(dq)>=vmax-1.e-7))))
    table(folder/'kinematics.csv',vel);table(folder/'reactions.csv',actual)
    table(folder/'allocations.csv',allocations);table(folder/'contacts.csv',contacts)
    np.savez_compressed(folder/'operators.npz',q_index=IX,frame=frame,reference_m=targets,J=allJ,qdot=solutions)
    summary=[]
    for reg in ['nominal','slow']:
        for method in ('fixed_wrist','null_clip','equal_qp','hqp'):
            for contact in (False,True):
                rows=[r for r in vel if r['regime']==reg and r['method']==method and (not contact or r['loaded'])]
                summary.append(dict(regime=reg,method=method,contact_only=int(contact),n=len(rows),fallbacks=sum(1-r['converged'] for r in rows),
                    saturated=sum(r['saturated'] for r in rows),
                    **{f'{k}_p{p}':np.percentile([r[k] for r in rows],p) for k in ('grip_max_um','roller_um','solver_ms') for p in (50,95)}))
    table(folder/'comparison.csv',summary)
    a={k:max(r[k] for r in actual if r[k] is not None) for k in actual[0] if k not in ('phase','frame','time')}
    a['jac_min_rank']=min(r['kin_rank'] for r in actual)
    a['loaded_frames']=sum(r['roller_N']>.001 for r in actual)
    a['dense_close_peak_N']=z['dense'][(z['dense'][:,0]>=actual[0]['time'])&(z['dense'][:,0]<=actual[-1]['time']),7].max()
    a['peak_force_ratio_actual']=max(r['use_fraction'] for r in contacts)
    a['source']=sha(RAW);a['code']=sha(Path(__file__))
    a['forces']=[]
    for scale in [1,.5,.25]:
        b=[v for v in allocations if v['scale']==scale]
        a['forces'].append(dict(scale=scale,peak_err_mN=max(r['err_mN'] for r in b),peak_err_mNm=max(r['err_mNm'] for r in b),
            max_cone_use=max(r['cone_use_max'] for r in b),
            exceeds_tol=sum(bool(r['err_mN']>1 or r['err_mNm']>.01) for r in b)))
    print(a)
    with (folder/'summary.json').open('x') as f:json.dump(a,f,indent=2,default=lambda x:x.item())
if __name__=='__main__':main(HERE/sys.argv[1])

