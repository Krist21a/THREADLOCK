"""THREADLOCK cantilever coupons. All calculations SI. No robot commands."""
import os,sys,math,json,csv,time
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np
import mujoco as mj
import xml.etree.ElementTree as ET
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent))
import base
K=base.sample(29010).bend
L=.18;EI=K*.01; GJ=.006*.03; M=.00002
def table(name,rows):
    path=OUT/name
    if path.exists():
        with path.open(encoding='utf-8-sig',newline='') as f:
            old=list(csv.DictReader(f))
        if len(rows)!=len(old):raise ValueError((name,len(rows),len(old)))
        for i,(a,b) in enumerate(zip(rows,old)):
            if a.keys()!=b.keys():raise ValueError('columns')
            for k,x in a.items():
                if isinstance(x,str):
                    if x!=b[k]:raise ValueError((name,i,k,x,b[k]))
                elif not math.isclose(float(x),float(b[k]),rel_tol=1e-7,abs_tol=1e-10):
                    raise ValueError((name,i,k,x,b[k]))
        print('Matched existing rows',name,len(rows))
        return
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

def build(n,dt,case):
    r=n//19
    h=.01/r
    root=ET.Element('mujoco')
    ET.SubElement(root,'compiler',angle='radian',autolimits='true')
    ET.SubElement(root,'option',integrator='implicitfast',cone='elliptic',timestep=str(dt),
                  gravity='0 0 -9.81' if case=='sag' else '0 0 0')
    parent=ET.SubElement(root,'worldbody')
    for i in range(n):
        pos=[0,0,0] if i==0 else [h,0,0]
        parent=ET.SubElement(parent,'body',name='t'+str(i),pos=base.fmt(pos))
        if i>=r: # 相同10 mm固定长度
            for a,axis,k,b in [('bend','0 1 0',K,.00012),('steer','0 0 1',.070,.0004),
                               ('twist','1 0 0',.006,.00008)]:
                if a=='twist' and (i-r)%3!=2:continue
                ET.SubElement(parent,'joint',type='hinge',name=a+str(i),axis=axis,
                    stiffness=str(k*r),damping=str(b*r),armature=str(8e-8/r),
                    range='-.5 .5' if a=='twist' else '-.65 .65')
        thick=i>=18*r
        base.box(parent,'film'+str(i),[h/2,0,base.END_DZ if thick else 0],
                 [h/2,base.WIDTH/2,(base.END_THICK if thick else base.THICK)/2],
                 '1 1 1 1',mass=str((.00009 if thick else .000035)/r),contype='2',conaffinity='1')
    ET.SubElement(parent,'site',name='end',pos=base.fmt([h,0,0]),size='.00001')
    model=mj.MjModel.from_xml_string(ET.tostring(root,encoding='unicode'))
    if n==19:
        # 审计关节位置、几何、惯量、质量、角阻尼和转子惯量，参考为主模型的自由带部件。
        check=ET.fromstring('<mujoco><compiler angle="radian" autolimits="true"/><worldbody/></mujoco>')
        base.ribbon(check.find('worldbody'))
        ref=mj.MjModel.from_xml_string(ET.tostring(check,encoding='unicode'))
        for key in ['body_mass','body_inertia','body_ipos','body_pos']:
            cut=2 if key=='body_pos' else 1
            np.testing.assert_allclose(getattr(model,key)[cut:],getattr(ref,key)[cut:],atol=1e-12)
        for k,off in [('jnt_axis',1),('jnt_range',1),('dof_damping',6),('dof_armature',6)]:
            np.testing.assert_allclose(getattr(model,k),getattr(ref,k)[off:])
    return model

def reference(case):
    if case=='twist':return M*L/GJ
    if case=='bend':return M*L/EI
    # z向下为正。微分方程 dtheta/ds=M/EI, dM/ds=-T(s)cos(theta)。
    def shoot(m):
        y=[0.,m,0.]
        for a,b,mu,tail in [(0.,.17,.0035,.00009),(.17,.18,.009,0)]:
            def f(s,u):
                return [u[1]/EI,-9.81*((b-s)*mu+tail)*math.cos(u[0]),math.sin(u[0])]
            y=solve_ivp(f,(a,b),y,atol=1e-13,rtol=1e-10).y[:,-1]
        return y
    m=brentq(lambda x:shoot(x)[1],0.,.002,xtol=1e-14)
    return shoot(m)[2]

def test(n,dt,case,duration=2.0):
    m=build(n,dt,case)
    d=mj.MjData(m)
    if case!='sag':d.xfrc_applied[-1,4 if case=='bend' else 3]=M
    ref=reference(case)
    def read():
        mj.mj_forward(m,d)
        if case=='sag':return -float(d.site('end').xpos[2])
        return sum(float(d.qpos[i]) for i in range(m.njnt) if m.joint(i).name.startswith(case))
    mj.mj_step(m,d,nstep=round(.25/dt))
    early=read()
    mj.mj_step(m,d,nstep=round((duration-.35)/dt))
    prev=read()
    mj.mj_step(m,d,nstep=round(.1/dt))
    val=read()
    return dict(case=case,n=n,dt=dt,t=d.time,unit='m' if case=='sag' else 'rad',K19=K,
                total_mass_kg=m.body_mass.sum(),at_250ms=early,final=val,reference=ref,
                rel_error=(val-ref)/ref,final_window_change=abs(val-prev),
                max_abs_velocity=np.max(abs(d.qvel)),warnings=sum(w.number for w in d.warning))
if __name__=='__main__':
    rows=[]
    for n in (19,38,76):
        for case in ('sag','bend','twist'):
            tic=time.time()
            row=test(n,.0005,case)
            print(n,case,row['final'],row['rel_error'],row['final_window_change'],time.time()-tic,flush=True)
            rows.append(row)
    for dt in (.001,.00025,.000125):
        rows.append(test(19,dt,'sag'))
    table('beam.csv',rows)
