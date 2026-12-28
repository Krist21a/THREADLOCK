"""Physical station. All lengths in m except tooling drawings in mm."""
from base import *
from scipy.spatial.transform import Rotation
import json
A=ROOT/'assets'/'wonik_allegro'
with np.load(ROOT/'hand/design.npz') as z:
 Q,R,O,C,T=[z[k] for k in ('q','R','origin','centers','rot')]
F=np.diag([1.,-1.,-1.]) # mounting frame at previous TCP flange
FLANGE=O+np.array([0,-48,50])
ARM=np.array([[0.,-.45,0.,-2.32,0.,1.87,2.3562],[0.,-.45,0.,-2.32,0.,1.87,-.7854]])
def quat(R):return fmt(np.roll(Rotation.from_matrix(R).as_quat(),1))
def drawing(palm,i,tag,sgn,variant):
 # Coordinates in nominal socket-frame mm. Retain full finger mesh AND collision capsule.
 tip=palm.find(f".//body[@name='{tag}_tip']")
 p=C[i]-T[i,:,2]*(43 if i==3 else 29)
 def local(a):return fmt(T[i].T@(np.array(a)-p)*.001)
 def rod(name,a,b,r,metal=True):
    ET.SubElement(tip,'geom',name=name,type='capsule',fromto=local(a)+' '+local(b),size=str(r*.001),
     density='2700' if metal else '1250',contype='32',conaffinity='63',friction='.42 .00002 .000001',
     rgba='.52 .51 .57 1' if metal else '.37 .21 .61 1',solref='.0012 1',solimp='.98 .999 .00002',priority='3')
 def block(name,a,size,soft=False):
    box(tip,name,[0,0,0],np.array(size)*.0005,'.21 .15 .32 1' if soft else '.59 .59 .65 1',
      **{'quat':quat(T[i].T),'density':'1120' if soft else '2700','contype':'32','conaffinity':'63',
       'priority':'3','solref':'.0015 1','solimp':'.985 .999 .000025','friction':'1.2 .0001 .00001' if soft else '.46 .0001 .00001'}).set('pos',local(a))
 if sgn:
    u=np.array([-31.5,sgn*9.25,0.])
    if variant!='stock':
        rod(tag+'_shank',C[i]+(u-C[i])*.31,u+[0,sgn*1.25,6],1.85)
        rod(tag+'_neck',u+[0,sgn*1.25,6],u+[0,sgn*.4,1.2],1.05)
        block(tag+'_jaw',u+[0,sgn*.48,1.1],[8,1.9,3.6])
        block(tag+'_liner',u-[0,sgn*.99,0],[8,1.02,1.3],True)
        for n,v in [('lip',-1),('cap',1)]:
            block(tag+'_'+n,u+[0,-sgn*2.05,v*.34],[8,1.28,.34],True)
 else:
    u=np.array([2.,0.,3.])
    if variant!='stock':
        rod(tag+'_shank',C[i]+[0,0,-9],[2,0,10],1.65)
        rod('stylus',[2,0,10],[2,0,5.5],.63)
        rod('blade',[2,0,5.5],u,.25)
        a,b=(-6.15,6.15) if variant!='one' else (0.,6.15)
        rod('roller',u+[0,a,0],u+[0,b,0],.33,False)
 ET.SubElement(tip,'site',name=tag+'_tcp',pos=local(u),size='.0001',rgba='0 0 0 0')
def assemble(variant='tool',opening=100,dt=.0005,scale=1):
 root,w=arm_doc()
 root.set('model','THREADLOCK / contact transfer')
 root.find('option').set('timestep',str(dt))
 lead=w.find(".//body[@name='lead_hand']")
 for family in ('tendon','equality','actuator'):
    node=root.find(family)
    for e in list(node):
        if any(v.startswith('lead_') for v in e.attrib.values()) and (family!='actuator' or e.get('tendon')):node.remove(e)
 for ch in list(lead):lead.remove(ch)
 ET.SubElement(lead,'geom',name='flange',type='cylinder',size='.031 .009',pos='0 0 .009',density='2700',rgba='.37 .36 .43 1')
 box(lead,'dorsal_plate',[0,0,.019],[.044,.033,.002],'.4 .4 .44 1',density='2700')
 a=ET.parse(A/'right_hand.xml').getroot()
 for e in a.iter():
    for k in ('class','childclass','material'):
        if k in e.attrib:e.set(k,'al_'+e.get(k))
    if e.tag=='material':e.set('name','al_'+e.get('name'))
    if e.tag=='geom' and e.get('density'):e.set('density',str(800*1.2/.6444955481334458*scale))
    if e.tag=='geom' and e.get('group')=='3':e.attrib.update(contype='32',conaffinity='63')
    if e.tag=='body':e.set('gravcomp','1')
    if e.tag=='joint' and e.get('damping'):e.attrib.update(damping='.30',armature='.00016')
    if e.tag=='position' and e.get('kp'):e.attrib.update(kp='125',forcerange='-.7 .7')
 for k in ('asset','actuator','default','contact'):
    root.find(k).extend(list(a.find(k)))
 palm=a.find('worldbody/body')
 palm.attrib.update(pos=fmt(F.T@(O-FLANGE)*.001),quat=quat(F.T@R))
 lead.append(palm)
 for i,tag,sgn in [(0,'ff',1),(1,'mf',0),(3,'th',-1)]:drawing(palm,i,tag,sgn,variant)
 fixtures(w);ribbon(w)
 if variant.startswith('relief'):
    rail=w.find(".//geom[@name='pick_rail']")
    rail.attrib.update(pos=fmt([-.0665,-.065,(.038+X0[2]-THICK/2)/2]),size=fmt([.0885,.0028,(X0[2]-THICK/2-.038)/2]))
 cover=w.find(".//body[@name='cover']")
 # Initial opening is specified by the assembled rest geometry, never commanded.
 cover.set('quat',quat(Rotation.from_euler('y',opening,degrees=True).as_matrix()))
 j=cover.find('joint')
 j.set('frictionloss','.000009')
 j.set('range',fmt(np.deg2rad([-opening,110-opening])))
 bar=cover.find('geom')
 bar.set('conaffinity','34')
 if variant=='nocontact':
    bar.set('conaffinity','2')
    for e in root.iter('geom'):
        if e.get('contype')=='32':e.set('conaffinity','47')
 if variant=='noshoe':
    w.find(".//geom[@name='pressure_pad']").attrib.update(contype='0',conaffinity='0')
 # Every moving link can hit the cover, rails, tape, fixture and the other arm.
 for e in root.iter('geom'):
    if e.get('type')=='mesh' and e.get('group')=='3':e.set('conaffinity','63' if variant!='nocontact' else '47')
 # old clamp decorations on rear arm must collide with fingers too
 ET.SubElement(w,'camera',name='inspection',pos='.090 -.020 .222',xyaxes='1 0 0 0 1 -.17',fovy='21')
 return ET.tostring(root,encoding='unicode')
def build(variant='tool',opening=100,dt=.0005,scale=1):
 assets={p.name:p.read_bytes() for folder in (A,VENDOR) for p in (folder/'assets').iterdir() if p.is_file()}
 xml=assemble(variant,opening,dt,scale)
 m=mj.MjModel.from_xml_string(xml,assets=assets)
 assert m.nu==31 and not np.any(m.actuator_trnid[:,0]==m.joint('cover_hinge').id)
 return m
pairs=[('support_tcp',slice(0,7)),('lead_hand',slice(9,16)),('ff_tcp',slice(16,20)),('mf_tcp',slice(20,24)),('th_tcp',slice(28,32))]
class Planner:
 def __init__(self,m):
    self.m=m;self.d=mj.MjData(m)
    self.jp=np.zeros((3,m.nv));self.jr=self.jp.copy()
    self.seed=np.r_[ARM[0],.021,.021,ARM[1],Q]
 def pose(self,xyzt,grip=2.,press=(4.,0.,9.),start=None):
    m,d=self.m,self.d
    q=self.seed.copy() if start is None else start.copy()
    d.qpos[:32]=q
    o=xyzt[1]+[.0315,0,0]
    goals=[xyzt[0],o+.001*FLANGE,xyzt[1]+[0,(9.25+grip)*.001,0],o+np.array(press)*.001,xyzt[1]-[0,(9.25+grip)*.001,0]]
    for (name,s),target in zip(pairs,goals):
        arm=s.start<16
        for it in range(60):
            mj.mj_kinematics(m,d);mj.mj_comPos(m,d)
            if arm:
                b=d.body('lead_hand' if s.start else 'support_hand')
                rot=b.xmat.reshape(3,3)
                x=b.xpos.copy() if s.start else b.xpos+rot[:,2]*TCP_Z
                e=F@rot.T
                er=.5*np.array([e[2,1]-e[1,2],e[0,2]-e[2,0],e[1,0]-e[0,1]])
            else:
                b=d.body(name[:2]+'_tip')
                site=m.site(name)
                x=b.xpos+b.xmat.reshape(3,3)@site.pos
            mj.mj_jac(m,d,self.jp,self.jr,x,b.id)
            J=self.jp[:,s];err=target-x
            if arm:
                J=np.vstack((J,.25*self.jr[:,s]));err=np.r_[err,.25*er]
            if name=='mf_tcp':
                ax=b.xmat.reshape(3,3)@T[1].T[:,1]
                err=np.r_[err,-.03*ax[2]];J=np.vstack((J,.03*np.cross(ax,[0,0,1])@self.jr[:,s]))
            if np.max(abs(err))<1e-9:break
            delta=J.T@np.linalg.solve(J@J.T+1e-7*np.eye(len(err)),err)
            limits=m.jnt_range[s]
            d.qpos[s]=np.clip(d.qpos[s]+delta/max(1.,abs(delta).max()/.16),limits[:,0]+.012,limits[:,1]-.012)
        if np.max(abs(err))>1e-6:raise ValueError((name,err,d.qpos[s]))
    return d.qpos[:32].copy()
PICK=np.stack([X0+np.array([STEP*(i+.5),0,0]) for i in TABS])
SEAT=PICK+(MOUTH-X0)+[.0035-LENGTH,0,0]
if __name__=='__main__':
 m=build();p=Planner(m);d=p.d
 print(m.nu,m.nq,m.nv,m.body_subtreemass[m.body('lead_hand').id])
 for target in (PICK+[0,0,.04],PICK,SEAT):
    q=p.pose(target);mj.mj_forward(m,d)
    print(q.round(3),d.site('ff_tcp').xpos,d.site('mf_tcp').xpos)
    for c in d.contact:
        print([(m.geom(g).name,m.body(m.geom_bodyid[g]).name) for g in c.geom],c.dist)


