"""Two one-axis mechanism coupons. Only the stages are actuated. SI throughout XML."""
from pathlib import Path
import sys, os, csv, hashlib, json
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
import numpy as np
import mujoco as mj
from math import sin,cos,pi
ROOT=Path(__file__).resolve().parent

def mm(*coords):
    return ' '.join(f'{x*1e-3:.10g}' for x in coords)
def box(name,pos,size,rgba='.78 .51 .19 1',vis=False):
    flag='contype="0" conaffinity="0"' if vis else ''
    return f'<geom name="{name}" type="box" pos="{mm(*pos)}" size="{mm(*size)}" rgba="{rgba}" {flag}/>'
def mass(m,i=1e-8):
    return f'<inertial pos="0 0 0" mass="{m}" diaginertia="{i} {i} {i}"/>'
def slide(axis):
    return f'<joint type="slide" axis="{axis}" damping="0.08"/>'
def actuator(i):
    return f'<position name="stage{i}" joint="axis{i}" kp="3800" kv="3.5" forcerange="-.4 .4"/>'
def shell(depth,width,height):
    return box('base',(depth/2,0,.06),(depth/2,width/2,.06),'.11 .21 .26 1',True)+''.join(
        box(f'shell{i}',(depth/2,i*(width/2-.19),height/2),(depth/2,.19,height/2),'.23 .31 .32 1',True) for i in (-1,1))

def model(family,control,dt):
    body=tend=act=''
    if family=='rear':
        # Fully seated coupon, supported on a translation rail.
        body=shell(3.8,17,1)+box('seat',(3.33,0,.35),(.07,7.9,.2),'.12 .2 .23 1')
        body+=f'''<body name="coupon" pos="{mm(3.25,0,.35)}">{mass(.0003)}
        <joint name="feed" type="slide" axis="1 0 0" damping="0.4" range="-.004 .0002"/>
        {box('film',(-6,0,0),(6,7.75,.15))}</body>
        <site name="anchor" pos="{mm(1.34,0,-.26)}" size=".000055"/>
        <body name="lid" pos="{mm(2.34,0,.74)}">{mass(.00011,1.1e-9)}
        <joint name="turn" type="hinge" axis="0 1 0" range="0 1.570796327" damping="0.00000054" armature="1e-9"/>
        <site name="moving" pos="{mm(0,0,.9)}" size=".000055"/>
        {box('rear_flap',(0,0,.7),(.095,7.6,.70),'.18 .32 .36 1')}
        {box('cam',(.168,0,.48),(.082,7.35,.135),'.3 .51 .58 1')}
        </body>
        <body name="stage" pos="{mm(1.50,0,1.78)}">{mass(.001)}
        <joint name="axis0" type="slide" axis="1 0 0"/>
        <joint name="axis1" type="slide" axis="0 0 1"/>
        <geom type="capsule" name="roller" fromto="{mm(0,-4.4,0,0,4.4,0)}" size=".00023" rgba=".45 .67 .8 1"/>
        </body>'''
        k=0 if control=='no_spring' else 55
        tend=f'''<tendon><spatial name="toggle" stiffness="{k}" springlength=".0014" width=".00003">
        <site site="anchor"/><site site="moving"/></spatial></tendon>'''
        act=actuator(0)+actuator(1)
    else:
        body=shell(6.75,18.7,3.2)+box('stop',(5.29,0,.8),(.09,7.76,.25),'.12 .2 .23 1')
        body+=f'''<body name="coupon" pos="{mm(-.30,0,.80)}">{mass(.0003)}
        <joint name="feed" type="slide" axis="1 0 0" damping=".35" range="-.001 .006"/>
        {box('film',(-5,0,0),(5,7.72,.15))}'''
        for i in (-1,1):
            body+=box(f'ear{i}',(-.8,i*8,0),(.60,.28,.15))
        body+='</body>'
        for i in (-1,1):
            dy=1.0 if control=='bypass' or (control=='one_side' and i==1) else 0
            body+=f'''<body name="catch{i}" pos="{mm(3.50,i*(8+dy),1.04)}">{mass(.000045)}
            <joint name="lift{i}" type="slide" axis="0 0 1" stiffness="350" damping=".19" range="0 .0005"/>
            <geom name="tip{i}" type="sphere" size=".00023" rgba=".63 .75 .78 1"/>
            {box('spring_guide'+str(i),(0,0,.7),(.12,.14,.58),'.43 .47 .51 1',True)}</body>'''
        body+=f'''<body name="stage" pos="{mm(-10.60,0,.80)}">{mass(.001)}
        <joint name="axis0" type="slide" axis="1 0 0"/>
        {box('ram',(0,0,0),(.25,7,.5),'.45 .67 .8 1')}</body>'''
        act=actuator(0)
    return f'''<mujoco model="THREADLOCK {family} {control}">
    <compiler angle="radian" autolimits="true"/>
    <option timestep="{dt}" gravity="0 0 0" integrator="implicitfast" cone="elliptic" iterations="60" tolerance="1e-11"/>
    <visual><map znear=".005"/></visual>
    <default><geom friction=".10 .000001 .0000001" condim="3" solref=".00032 1" solimp=".97 .995 .00001"/>
    <joint solreflimit=".00032 1" solimplimit=".97 .995 .00001"/></default>
    <worldbody>{body}</worldbody>{tend}<actuator>{act}</actuator></mujoco>'''

def smooth(t,start,end):
    a=max(0,min(1,(t-start)/(end-start)))
    return a*a*(3-2*a)

def command(family,c,t):
    if family=='rear':
        q=(.62 if c=='short' else pi/2+.045)*smooth(t,.05,.258)
        ox=.84-.54*smooth(t,.0,.05)
        x=.84 + 1.04*sin(q)-ox*cos(q)
        z=1.04*(cos(q)-1)+ox*sin(q)+1.65*smooth(t,.278,.337)
        return ([0.,0.] if c=='park' else [x*.001,z*.001]),0.
    stroke=.00462 if c=='short' else .00557
    return [stroke*(smooth(t,.00,.26)-smooth(t,.288,.347))],-.012 if .36<=t<.419 else 0.

def trial(family,c,dt,folder):
    tag=family+'_'+c+('_fine' if dt<.00004 else '')
    xml=model(family,c,dt)
    (folder/(tag+'.xml')).write_text(xml,encoding='utf8')
    m=mj.MjModel.from_xml_string(xml)
    d=mj.MjData(m)
    n=round(.45/dt)
    names=[m.geom(i).name for i in range(m.ngeom)]
    by=[m.joint(i).name for i in range(m.njnt)]
    keys=['time_s']+[f'q_{j}' for j in by]+[f'v_{j}' for j in by]+[f'ctrl{i}_m' for i in range(m.nu)]+[f'force{i}_N' for i in range(m.nu)]+['proof_N','tool_normal_N','cam_normal_N','left_normal_N','right_normal_N','stop_N','penetration_um','power_W','toggle_length_m']
    hist=np.zeros((n,len(keys)))
    pairs=set()
    wrench=np.zeros(6)
    for j in range(n):
        ctrl,proof=command(family,c,j*dt)
        d.ctrl[:]=ctrl
        d.qfrc_applied[0]=proof
        mj.mj_step1(m,d)
        # Contact forces require acceleration solve. Sample states before integration.
        pose=(*d.qpos,*d.qvel)
        mj.mj_step2(m,d)
        forces=[0.]*5
        pen=0.
        for k,contact in enumerate(d.contact):
            a,b=sorted([names[contact.geom1],names[contact.geom2]])
            pairs.add((a,b))
            f=0 if ('roller' in (a,b) or 'ram' in (a,b)) else 1 if 'cam' in (a,b) else 2 if 'tip-1' in (a,b) else 3 if 'tip1' in (a,b) else 4
            mj.mj_contactForce(m,d,k,wrench)
            forces[f]+=wrench[0]
            pen=max(pen,-contact.dist*1e6)
        hist[j]=[j*dt,*pose,*ctrl,*d.actuator_force,proof,*forces,pen,d.actuator_force@d.actuator_velocity,d.ten_length[0] if m.ntendon else 0]
    np.savez_compressed(folder/(tag+'.npz'),**dict(zip(keys,hist.T)))
    a=dict(zip(keys,hist.T))
    index=a['time_s']>=.425
    stats=dict(case=tag,timestep_s=dt,tool_peak_N=max(a['tool_normal_N']),tool_work_mJ=a['power_W'].sum()*dt*1e3,
        max_pen_um=max(a['penetration_um']),contact_pairs=sorted(pairs),warnings=int(sum(w.number for w in d.warning)))
    if family=='rear':
        ang=90-np.rad2deg(a['q_turn'])
        stats.update(max_open_deg=max(ang),min_open_deg=min(ang),final_open_deg=ang[-1],
                    seated_offset_mm=1e3*a['q_feed'][-1],cam_peak_N=max(a['cam_normal_N']),tail_cam_N=a['cam_normal_N'][index].mean(),
                    pass_gate=bool(max(np.abs(ang[index]))<3 and min(a['cam_normal_N'][index])>.001 and max(a['tool_normal_N'][index])==0))
    else:
        tip=-.30+1e3*a['q_feed']
        h=[a[f'q_lift{i}']*1e3 for i in (-1,1)]
        stats.update(max_depth_mm=max(tip),final_depth_mm=tip[-1],left_lift_mm=max(h[0]),right_lift_mm=max(h[1]),
            left_peak_N=max(a['left_normal_N']),right_peak_N=max(a['right_normal_N']),
            pass_gate=bool(all(max(v)>.10 and max(abs(v[index]))<.045 for v in h) and min(tip[index])>4.8 and max(a['tool_normal_N'][index])==0))
    print(tag,stats,flush=True)
    return stats

if __name__=='__main__':
    out=ROOT/(sys.argv[1] if len(sys.argv)>1 else 'runs')
    out.mkdir(exist_ok=True)
    stats=[]
    for f in ('rear','snap'):
        for c in (['push','park','short','no_spring'] if f=='rear' else ['push','short','bypass','one_side']):
            stats.append(trial(f,c,.00005,out))
        stats.append(trial(f,'push',.000025,out))
    (out/'summary.json').write_text(json.dumps(dict(mujoco=mj.__version__,trials=stats,sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.suffix in ('.npz','.xml')}),indent=2),encoding='utf8')
