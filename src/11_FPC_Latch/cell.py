"""Dual Franka Emika Panda cell with a freely moving, articulated flexible ribbon.
Units: SI throughout. Visual and collision meshes are upstream Apache-2.0 assets.
"""
from __future__ import annotations
from pathlib import Path
from copy import deepcopy
from dataclasses import dataclass
from xml.etree import ElementTree as ET
import numpy as np
import mujoco as mj
ROOT=Path(__file__).resolve().parent
VENDOR=ROOT.parent/'09_FPC_Assembly'/'vendor'/'franka_emika_panda'
DT=.001
N=19
STEP=.010
WIDTH=.0155
THICK=.00010
END_THICK=.00030
END_DZ=-.0001
LENGTH=N*STEP
TABS=(1,15)
ARMS=('support','lead')
TAB_Z=0.
TCP_Z=.103
X0=np.array([-.155,-.065,.077])
MOUTH=np.array([.090,0,.105])
GAP_Y=.01560
GAP_Z=.00052
DEPTH=.00350
PIVOT=np.array([.0024,0,.00043])
OPEN=np.deg2rad(100.)
BOARD=-.00082
GRIP=.0083
VIOLET='.41 .20 .75 1'
INK='.09 .08 .15 1'
GOLD='.98 .61 .125 1'
@dataclass(frozen=True)
class Case:
    seed:int
    center:np.ndarray
    pitch:float
    bend:float
    friction:float
    approach:np.ndarray
    noise:np.ndarray
    stage:float

def sample(seed):
    r=np.random.default_rng(int(seed)+99137)
    severe=5000<=seed<8000
    center=MOUTH+np.array([0.,*r.uniform([-.32,-.12],[.32,.12])])*.001
    return Case(int(seed),center,r.uniform(-.002,.002)*(2. if severe else 1.),
        r.uniform(.004,.007)*(.7 if severe else 1.),r.uniform(.7,1.25)*(.7 if severe else 1.),
        r.uniform([-.32,-.25],[.32,.25])*.001,
        r.normal(size=(20,3))*(2.0 if severe else 1.),float(r.uniform(-.000009,.000009)))
def fmt(a):return ' '.join(f'{v:.12g}' for v in a)
def box(root,name,pos,half,rgba,static=False,**kw):
    opts=dict(name=name,type='box',size=fmt(half),pos=fmt(pos),rgba=rgba,
              friction='.55 .002 .0001',solref='.0022 1',solimp='.990 .999 .000020')
    if static:opts.update(contype='0',conaffinity='0',mass='0',group='2')
    opts.update(kw)
    return ET.SubElement(root,'geom',**opts)

def arm_doc():
    src=ET.parse(VENDOR/'panda.xml').getroot()
    root=ET.Element('mujoco',model='Dual Panda | FH12A-30S-0.5SH(55) | dimensioned surrogate')
    ET.SubElement(root,'compiler',angle='radian',autolimits='true',inertiafromgeom='auto')
    ET.SubElement(root,'option',timestep=str(DT),integrator='implicitfast',cone='elliptic',impratio='15',
                  iterations='40',tolerance='1e-9',gravity='0 0 -9.81')
    visual=ET.SubElement(root,'visual')
    ET.SubElement(visual,'global',offwidth='1920',offheight='1080')
    ET.SubElement(visual,'map',znear='.002',zfar='20',shadowscale='1.5')
    ET.SubElement(visual,'headlight',ambient='.45 .45 .48',diffuse='.55 .54 .55',specular='.18 .18 .18')
    root.append(deepcopy(src.find('default')));root.append(deepcopy(src.find('asset')))
    w=ET.SubElement(root,'worldbody')
    ET.SubElement(w,'light',pos='-.4 -.1 1.7',dir='.15 .1 -1',directional='true',diffuse='.55 .53 .55',castshadow='true')
    ET.SubElement(w,'light',pos='.5 .8 .8',dir='-.4 -.8 -.7',directional='true',diffuse='.24 .22 .31',castshadow='false')
    for family in ('tendon','equality','actuator','contact'):ET.SubElement(root,family)
    for side,(name,base,yaw) in enumerate([('support',[-.31,-.47,0.],np.pi/2),('lead',[.21,.46,0.],-np.pi/2)]):
        for family in ('worldbody','tendon','equality','actuator','contact'):
            for original in src.find(family):
                node=deepcopy(original)
                for child in node.iter():
                    for key in ('name','joint','joint1','joint2','body1','body2','tendon'):
                        if key in child.attrib:child.set(key,name+'_'+child.get(key))
                    if child.tag=='body':child.set('gravcomp','1')
                    if child.tag=='general' and child.get('tendon'):
                        child.attrib.update(ctrlrange='0 .04',gainprm='1100',biasprm='0 -1100 -21',forcerange='-23 23')
                if family=='worldbody':
                    node.attrib.update(pos=fmt(base),quat=fmt([np.cos(yaw/2),0,0,np.sin(yaw/2)]))
                    hand=node.find(f".//body[@name='{name}_hand']")
                    ET.SubElement(hand,'site',name=name+'_tcp',size='.001',rgba='0 0 0 0',pos=fmt([0,0,TCP_Z]))
                    for digit in ('left','right'):
                        finger=hand.find(f"body[@name='{name}_{digit}_finger']")
                        for j,g in enumerate(finger.findall('geom')):
                            if g.get('class')!='visual':
                                g.attrib.update(name=f'{name}_{digit}_pad{j}',friction='1.8 .001 .0001',
                                      solref='.003 1',solimp='.96 .997 .0002',priority='2',contype='4',conaffinity='1')
                        # Machined C-channel side gripper. At contact the left
                        # and right sliders are about 9.55 mm from the midline.
                        for tag,cy,cz,dy,dz in [('liner',-.00065,0.,.00115,.00120),
                                ('lip',-.00234,.000475,.00064,.00030),
                                ('cap',-.00234,-.000475,.00064,.00030)]:
                            box(finger,f'{name}_{digit}_{tag}',[0,cy,.0446+cz],[.0047,dy,dz],
                                '.32 .20 .53 1',mass='0',contype='8',conaffinity='3',priority='2',
                                friction='1. .0001 .00001',solref='.0021 1',solimp='.985 .999 .000030')
                root.find(family).append(node)
    ET.SubElement(root.find('actuator'),'motor',joint='cover_hinge',name='jig_motor',ctrlrange='-.004 .004')
    return root,w

def fixtures(w,wide=False):
    box(w,'bench',[0,0,-.036],[.65,.62,.035],'.79 .77 .84 1')
    for i,(x,y) in enumerate([(-.31,-.47),(.21,.46)]):
        box(w,f'base_{i}',[x,y,-.0014],[.117,.119,.0013],'.23 .2 .33 1',True)
    box(w,'pick_base',[-.060,-.065,.0185],[.108,.036,.0195],'.23 .22 .33 1')
    box(w,'pick_rail',[-.060,-.065,(.038+X0[2]-THICK/2)/2],[LENGTH/2,.004,(X0[2]-THICK/2-.038)/2],'.60 .51 .81 1')
    for x in (-.145,.025):
        box(w,'pick_stripe'+str(x),[x,-.091,.0381],[.005,.004,.0001],VIOLET,True)
    # Last 10 mm has a backing layer, so its picking rail is lower.
    rail=w.find("geom[@name='pick_rail']")
    rail.set('pos',fmt([-.065,-.065,(.038+X0[2]-THICK/2)/2]))
    rail.set('size',fmt([.090,.0028,(X0[2]-THICK/2-.038)/2]))
    box(w,'pick_recess',[.030,-.065,(.038+X0[2]-.00025)/2],[.005,.0028,(X0[2]-.00025-.038)/2],'.47 .42 .68 1')
    s=ET.SubElement(w,'body',name='socket',pos=fmt(MOUTH))
    box(s,'pcb_fixture',[.054,0,-.0542],[.055,.057,.05178],'.19 .17 .26 1')
    box(s,'pcb',[.054,0,BOARD-.0008],[.055,.054,.0008],'.055 .30 .27 1')
    # A passive narrow support rail carries the tail after the jaws open.
    # Its upper surface is 0.42 mm below the nominal socket plane.
    box(s,'rest_rail',[-.110,0,-.0532],[.102,.0026,.05278],'.46 .40 .63 1')
    gy=.01650 if wide else GAP_Y
    gz=.00090 if wide else GAP_Z
    for sign in (-1,1):
        box(s,'side'+str(sign),[.00295,sign*(.00975+gy/2)/2,.00018],
            [.00295,(.00975-gy/2)/2,.001],'.81 .8 .8 1')
        box(s,'ear'+str(sign),[.00225,sign*.00955,-.00074],[.00115,.00060,.00008],'.59 .58 .55 1',True)
    box(s,'bed',[.00175,0,(BOARD-gz/2)/2],[.00175,gy/2,(-BOARD-gz/2)/2],'.83 .82 .8 1',priority='2',solref='.0030 1',solimp='.9997 .9999 .000015')
    # Rear overhead entry guide beneath the contacts. Width is full across.
    box(s,'guide',[.0031,0,gz/2+.000125],[.0004,gy/2,.000125],'.71 .66 .61 1')
    box(s,'stop',[.0047,0,.00018],[.0012,gy/2,.001],'.87 .85 .86 1')
    cover=ET.SubElement(s,'body',name='cover',pos=fmt(PIVOT))
    ET.SubElement(cover,'joint',name='cover_hinge',type='hinge',axis='0 1 0',range='0 1.91986',armature='0.0000003',damping='.00004',solreflimit='.0021 1',solimplimit='.998 .999 .00005')
    box(cover,'actuator_bar',[-.00112,0,.00005],[.00112,.00774,.00026],'.15 .13 .15 1',
        mass='.00008',contype='16',conaffinity='2')
    # Spring-loaded shoe attached to the front actuator. 0.075 mm projected
    # compression against a fully seated, flat 0.30 mm tip at nominal closure.
    shoe=ET.SubElement(cover,'body',name='shoe',pos='-.00120 0 -.000315')
    ET.SubElement(shoe,'joint',name='shoe_slide',type='slide',axis='0 0 1',range='-.00015 .00032',
                  armature='.0025',damping='5.2',stiffness='3000')
    box(shoe,'pressure_pad',[0,0,0],[.00040,.00740,.00015],'.33 .24 .19 1',
        mass='.00005',contype='16',conaffinity='2',friction='.65 .0001 .00001',priority='2',
        solref='.0030 1',solimp='.9996 .9999 .000015')
    for i in range(30):
        y=(i-14.5)*.0005
        box(s,f'pad{i:02}',[.00655,y,BOARD+.000018],[.00065,.00015,.000018],GOLD,True)
        box(s,f'terminal{i:02}',[.00583,y,BOARD+.000105],[.00087,.000095,.000062],'.71 .66 .61 1',True)
        box(s,f'trace_{i:02}',[.008,y,BOARD+.000019],[.0008,.00011,.000019],'.045 .40 .38 1',True)
    for sign in (-1,1):
        for i in range(4):
            box(s,f'chip{sign}_{i}',[.023+i*.012,sign*.025,BOARD+.001],[.004,.006,.001],INK,True)
        box(s,f'silk{sign}',[.052,sign*.042,BOARD+.000025],[.039,.0004,.000025],'.91 .93 .94 1',True)
    for i,pt in enumerate([[.015,.019,BOARD+.00005],[.015,-.019,BOARD+.00005]]):
        box(s,'fiducial'+str(i),pt,[.0017,.0017,.00005],VIOLET,True)
    ET.SubElement(s,'site',name='mouth',size='.0002',pos='0 0 0',rgba='0 0 0 0')

def ribbon(w):
    parent=w
    for i in range(N):
        name=f'tape{i:02}'
        body=ET.SubElement(parent,'body',name=name,pos=fmt(X0 if i==0 else [STEP,0,0]))
        if not i:ET.SubElement(body,'freejoint',name='free_tape')
        else:
            for ax,axis,k,damp in [('bend','0 1 0',.012,.00012),('steer','0 0 1',.070,.0004)]:
                ET.SubElement(body,'joint',name=f'{ax}{i:02}',type='hinge',axis=axis,
                    damping=str(damp),stiffness=str(k),armature='0.00000008',range='-.65 .65')
            if i%3==0:
                ET.SubElement(body,'joint',name=f'twist{i:02}',type='hinge',axis='1 0 0',
                    damping='.00008',stiffness='.006',armature='0.00000008',range='-.50 .50')
        z=END_DZ if i==18 else 0.
        th=END_THICK if i==18 else THICK
        box(body,f'film{i:02}',[.005,0,z],[.005,WIDTH/2,th/2],'.80 .36 .055 1',
            mass='.00009' if i==18 else '.000035',contype='2',conaffinity='1',friction='.45 .0001 .00001')
        if i==18:
            for j in range(30):
                box(body,f'gold{j:02}',[.00775,(j-14.5)*.0005,THICK/2+.000003],[.00225,.00015,.000003],GOLD,True)
            box(body,'backing',[.005,0,-.000251],[.005,WIDTH/2,.000001],'.19 .31 .6 1',True)
        if i in TABS:
            side=ARMS[TABS.index(i)]
            ET.SubElement(body,'site',name=side+'_target',size='.0003',pos=fmt([.005,0,TAB_Z]),rgba='0 0 0 0')
        if i==N-1:
            for j,offset in enumerate([0.,-WIDTH/2,WIDTH/2]):
                ET.SubElement(body,'site',name=['tip','tip_left','tip_right'][j],
                             pos=fmt([STEP,offset,END_DZ]),size='.00015',rgba='0 0 0 0')
        parent=body

def xml(wide=False):
    root,w=arm_doc()
    fixtures(w,wide);ribbon(w)
    return ET.tostring(root,encoding='unicode')

def configure(m,seed):
    sc=sample(seed)
    m.body('socket').pos[:]=sc.center
    top=BOARD-.0016
    low=-.001-sc.center[2]
    g=m.geom('pcb_fixture')
    g.pos[2]=(top+low)/2
    g.size[2]=(top-low)/2
    g=m.geom('rest_rail');g.pos[2]=(-.00042+low)/2;g.size[2]=(-.00042-low)/2
    for i in range(1,N):
        j=m.joint(f'bend{i:02}')
        j.stiffness[0]=sc.bend
        m.qpos_spring[j.qposadr[0]]=sc.pitch if i>=16 else 0.
    for arm in ARMS:
        for finger in ('left','right'):
            for seg in ('liner','lip','cap'):m.geom(f'{arm}_{finger}_{seg}').friction[0]=sc.friction
    return sc

def build(seed=0,wide=False):
    m=mj.MjModel.from_xml_string(xml(wide),assets={p.name:p.read_bytes() for p in (VENDOR/'assets').iterdir() if p.is_file()})
    configure(m,seed)
    return m

def restore(m,d,trace,j):
    d.qpos[:]=trace['qpos'][j];d.qvel[:]=trace['qvel'][j];d.ctrl[:]=trace['ctrl'][j]
    d.time=float(trace['t'][j])
    mj.mj_forward(m,d)
    return d

def array(x):
    return np.array(x,dtype=np.float64)

class Rig:
    def __init__(self,m):
        self.m=m
        self.d=mj.MjData(m)
        self.tmp=mj.MjData(m)
        self.hand=[m.body(a+'_hand').id for a in ARMS]
        self.jp=np.empty((3,m.nv));self.jr=np.empty_like(self.jp)
        self.Q=np.array([[0.,-.45,0.,-2.32,0.,1.87,2.3562],[0.,-.45,0.,-2.32,0.,1.87,-.7854]])
        self.rotation=np.diag([1.,-1.,-1.])
        self.sl=[slice(0,7),slice(9,16)]
        self.cmd=[slice(0,7),slice(8,15)]
        self.hand_tcp=np.array([0,0,TCP_Z])
        self.pick=np.stack([X0+np.array([STEP*(i+.5),0,TAB_Z]) for i in TABS])
        self.seed_q=self.solve(self.pick+np.array([0,0,.055]),self.Q.copy(),60)
    def solve(self,targets,q,niter=8):
        m,d=self.m,self.tmp
        for side,joint in enumerate(self.sl):
            d.qpos[joint]=q[side]
            limits=m.jnt_range[joint]
            for it in range(niter):
                mj.mj_kinematics(m,d);mj.mj_comPos(m,d)
                hand=self.hand[side]
                rot=d.xmat[hand].reshape(3,3)
                x=d.xpos[hand]+rot@self.hand_tcp
                e=self.rotation@rot.T
                er=.5*np.array([e[2,1]-e[1,2],e[0,2]-e[2,0],e[1,0]-e[0,1]])
                ep=targets[side]-x
                if np.max(np.abs(ep))<1.e-7 and np.max(np.abs(er))<1.e-6:break
                mj.mj_jac(m,d,self.jp,self.jr,x,hand)
                jac=np.vstack((self.jp[:,joint],.25*self.jr[:,joint]))
                rhs=np.concatenate([ep,.25*er])
                delta=jac.T@np.linalg.solve(jac@jac.T+.000002*np.eye(6),rhs)
                q[side]+=delta/max(1.,np.abs(delta).max()/.18)
                q[side]=np.clip(q[side],limits[:,0]+.02,limits[:,1]-.02)
                d.qpos[joint]=q[side]
        return q
    def reset(self,seed):
        m,d=self.m,self.d
        self.case=configure(m,seed)
        mj.mj_resetData(m,d)
        for side,joint in enumerate(self.sl):
            d.qpos[joint]=self.seed_q[side]
            d.ctrl[self.cmd[side]]=self.seed_q[side]
            d.qpos[joint.stop:joint.stop+2]=.021
            d.ctrl[self.cmd[side].stop]=.021
        mj.mj_forward(m,d)
        return d

if __name__=='__main__':
    m=build()
    rig=Rig(m);d=rig.reset(0)
    print('nq/nv, nu',m.nq,m.nv,m.nu,'q',rig.seed_q,'contacts',d.ncon)
    print('tcp',[d.site(a+'_tcp').xpos for a in ARMS],'target',rig.pick+[0,0,.055])
    print('tip',d.site('tip').xpos)
    print('rot',[d.xmat[i].reshape(3,3) for i in rig.hand])
    print([(m.geom(c.geom1).name,m.geom(c.geom2).name,c.dist) for c in d.contact][:8])
