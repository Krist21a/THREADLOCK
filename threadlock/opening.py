"""Independent development cell H. Ring nail lifts the passive hinge from closed."""
from paired import *
from hand.posture import eval_fk
qrf=np.array([0,1.1,.75,.22])
qr=Q.copy();qr[8:12]=qrf
pp,rr=eval_fk(qr)
center=O+R@pp[2];ori=R@rr[2]
nail=np.r_[center[:2],-13.]
def hook_xml(dt=.0005):
 root=ET.fromstring(assemble('relief',0,dt))
 tip=root.find(".//body[@name='rf_tip']")
 p=center-29*ori[:,2]
 def loc(a):return fmt(ori.T@(a-p)*.001)
 def rod(n,a,b,r):
    ET.SubElement(tip,'geom',name=n,type='capsule',size=str(r*.001),fromto=loc(a)+' '+loc(b),
        density='2700',contype='32',conaffinity='63',rgba='.53 .5 .56 1',solref='.0014 1',solimp='.98 .999 .00002')
 rod('rf_stem',center+[0,0,-9],nail+[-1.7,0,6],1.45)
 rod('rf_taper',nail+[-1.7,0,6],nail+[-1.7,0,2.0],.63)
 rod('rf_pin',nail+[-1.7,0,2.],nail+[-1.7,0,.21],.25)
 x=box(tip,'rf_nail',[0,0,0],[.00098,.00485,.000085],'.61 .58 .65 1',density='7800',quat=quat(ori.T),
      contype='32',conaffinity='63',friction='.28 .00001 .000001',priority='3',solref='.0012 1',solimp='.987 .999 .000015')
 x.set('pos',loc(nail+[-.88,0,0]))
 ET.SubElement(tip,'site',name='rf_tcp',pos=loc(nail),size='.0001',rgba='0 0 0 0')
 return ET.tostring(root,encoding='unicode')
def hook_model(dt=.0005):
 return mj.MjModel.from_xml_string(hook_xml(dt),assets={p.name:p.read_bytes() for folder in (A,VENDOR) for p in (folder/'assets').iterdir() if p.is_file()})
def rfsolve(planner,armq,target):
 m,d=planner.m,planner.d
 d.qpos[:32]=armq;d.qpos[24:28]=qrf
 site=m.site('rf_tcp');sid=m.body('rf_tip').id
 for _ in range(40):
    mj.mj_kinematics(m,d);mj.mj_comPos(m,d)
    rr=d.xmat[sid].reshape(3,3)
    x=d.xpos[sid]+rr@site.pos;ax=rr@ori.T[:,1]
    mj.mj_jac(m,d,planner.jp,planner.jr,x,sid)
    J=np.vstack((planner.jp[:,24:28],.04*np.cross(ax,[0,0,1])@planner.jr[:,24:28]))
    err=np.r_[target-x,-.04*ax[2]]
    if abs(err).max()<1.e-9:break
    d.qpos[24:28]+=J.T@np.linalg.solve(J@J.T+np.eye(4)*1e-9,err)
 assert abs(err).max()<1e-7 and np.all(d.qpos[24:28]>m.jnt_range[24:28,0]) and np.all(d.qpos[24:28]<m.jnt_range[24:28,1]),d.qpos[24:28]
 return d.qpos[:32].copy()
class Hook(Cycle):
 def __init__(self,seed=1,dt=.0005,debug=True):
    super().__init__(seed,'ring',0,dt,1.,debug,model=hook_model(dt))
    self.tool.update([self.m.geom(s).id for s in ('rf_nail','rf_pin','rf_taper','rf_stem')])
    self.home=self.target.copy();self.stand=self.target.copy()
    # calibrated nest, static optical registration uncertainty
    self.origin=np.mean([self.d.geom('fiducial'+str(i)).xpos for i in range(2)],0)-[.015,0,BOARD+.000025]+self.sc.noise[9]*.000006
    self.stand[1]=self.origin-(nail+[31.5,0,0])*.001
    self.standq=self.p.pose(self.stand,self.h,self.press)
    self.target=self.stand.copy()
    self.q=rfsolve(self.p,self.standq,self.origin+[-.001,0,.005])
    self.d.qpos[:32]=self.q;self.d.ctrl[:]=ctrl(self.q,self.g)
    self.frames.clear();mj.mj_forward(self.m,self.d);self.frame()
 def frame(self):
    super().frame()
    self.frames[-1]['rf']=self.d.site('rf_tcp').xpos.copy()
 def hookmove(self,phase,dur,x,z,show=True):
    self.q=rfsolve(self.p,self.standq,self.origin+[x*.001,0,z*.001])
    self.move(phase,dur,report=False)
    if show and self.debug:
        f=self.frames[-1];print(phase,round(f['t'],3),((f['rf']-self.sc.center)*1000).round(3),round(np.rad2deg(f['latch_angle']),2),round(f['roller_N'],3),self.collisions,flush=True)
 def unlock(self):
    self.hookmove('position',250,-.9,-.018)
    self.hookmove('engage',180,.35,-.018)
    for i in range(0,104,4):
        a=np.deg2rad(i)
        x=2.4-2.06*np.cos(a)-.26*np.sin(a)
        z=.43+2.06*np.sin(a)-.26*np.cos(a)
        self.hookmove('open',30,x,z,i%12==0)
    self.hookmove('back',180,-.8,2.5)
    self.hookmove('lift_hook',150,-.8,6.5)
    self.move('retract',370,self.stand+[0,0,.040])
    self.move('to_pick',660,self.home)
    self.move('verify',240)
    print('other',self.collisions, 'angle',np.rad2deg(self.frames[-1]['latch_angle']),'peak',np.max(self.dense,0)[7],flush=True)
if __name__=='__main__':
 print(center,nail,ori)
 name=sys.argv[1];out=ROOT/'trajectories'/(name+'.npz');assert not out.exists()
 t=Hook(int(sys.argv[2]) if len(sys.argv)>2 else 1);t.unlock()
 if 'cycle' in sys.argv:
    t.prefix();passed,ob=gate(t);print('gate',passed,ob)
    if passed:t.close();print(score(t,'fixed',passed))
 t.save(out)

