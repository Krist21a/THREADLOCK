"""B. Two-axis press on a slide carriage, with explicit finite force and contact."""
import run as plant
from paired import *
orig=plant.ctrl
def press_model():
 root=ET.fromstring(assemble('relief',100,.0005))
 b=ET.SubElement(root.find('worldbody'),'body',name='press_slide',pos=fmt(MOUTH+[.015,0,.005]),gravcomp='1')
 for tag,axis in [('x','1 0 0'),('z','0 0 1')]:
    ET.SubElement(b,'joint',type='slide',axis=axis,name='guide_'+tag,range='-.018 .006',damping='8',armature='.002')
    ET.SubElement(root.find('actuator'),'position',name='stage_'+tag,joint='guide_'+tag,kp='10000',kv='10',forcerange='-3 3',ctrlrange='-.018 .006')
 def rod(name,x,y,z,X,Y,Z,r):
    ET.SubElement(b,'geom',name='press_'+name,type='capsule',fromto=fmt(np.array([x,y,z,X,Y,Z])*.001),size=str(r*.001),density='2700',
      contype='32',conaffinity='63',friction='.42 .00002 .000001',priority='3',solref='.0012 1',solimp='.98 .999 .00002')
 rod('tip',0,-6.15,0,0,6.15,0,.33)
 rod('neck',0,0,0,0,0,2.4,.25)
 rod('arm',0,0,2.4,23,0,2.4,.65)
 box(b,'press_block',[.023,0,.006],[.002,.003,.004],'.5 .4 .6 1',density='2700',contype='32',conaffinity='63')
 xml=ET.tostring(root,encoding='unicode')
 return mj.MjModel.from_xml_string(xml,assets={p.name:p.read_bytes() for folder in (A,VENDOR) for p in (folder/'assets').iterdir() if p.is_file()})
class Press(Cycle):
 def __init__(self,seed):
    self.dest=np.zeros(2);self.jig=False
    plant.ctrl=lambda q,g:np.r_[orig(q,g),np.zeros(2)]
    super().__init__(seed,'fixture',debug=False,model=press_model())
    for i in range(self.m.ngeom):
        if self.m.geom(i).name.startswith('press_'):
            self.isrobot[i]=True;self.tool.add(i)
 def move(self,name,ms,target=None,h=None,g=None,press=None,report=True):
    if self.jig and press is not None:
        tip=self.target[1]+[.0315,0,0]+np.array(press)*.001
        self.dest=(tip-MOUTH)[[0,2]]-[.015,.005]
        if name=='clear':self.dest=np.array([-.014,-.001])
        press=None
    if self.jig and name=='withdraw':self.dest=np.zeros(2)
    plant.ctrl=lambda q,g:np.r_[orig(q,g),self.dest]
    super().move(name,ms,target,h,g,press,report)
def trial(seed):
 t=Press(seed);t.prefix();ok,obs=gate(t);s=snap(t)
 for tag in ['finger','jig']:
    b=fork(t,s);b.jig=tag=='jig'
    b.close()
    print(tag,b.collisions,'angle',np.rad2deg(b.frames[-1]['latch_angle']),flush=True)
    write_record(b,f'B2_{seed}_{tag}',tag,ok,obs)
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=2) as pool:list(pool.map(trial,map(int,sys.argv[1:])))

