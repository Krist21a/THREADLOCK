"""Physical redesign follow-up. Only changes press crosshead, shaft and contact offset."""
import opening
from servo import *
original=opening.hook_xml
def rigid_xml(dt=.0005):
 root=ET.fromstring(original(dt))
 beam=root.find(".//geom[@name='roller']")
 blade=root.find(".//geom[@name='blade']")
 beam.set('size','.00055');beam.set('density','2700');beam.set('rgba','.47 .47 .54 1')
 blade.set('size','.000475')
 p=np.fromstring(blade.get('fromto'),sep=' ').reshape(2,3)
 p[0]=p[1]+.76*(p[0]-p[1]);blade.set('fromto',fmt(p.ravel()))
 stem=root.find(".//geom[@name='stylus']")
 b=np.fromstring(stem.get('fromto'),sep=' ').reshape(2,3);b[1]=p[0];stem.set('fromto',fmt(b.ravel()))
 return ET.tostring(root,encoding='unicode')
class Strong(Guard):
 def move(self,name,ms,target=None,h=None,g=None,press=None,report=True):
    if name=='address':self.sample_index=0
    if self.adapt:
        if name=='sweep':
            a=np.deg2rad(110-self.sample_index*5);self.sample_index+=1
            press=np.array(press)+.22*np.array([np.sin(a),0,np.cos(a)])
        if name=='press':press=np.array(press)+[0,0,.22]
    super().move(name,ms,target,h,g,press,report)
def testhead(job):
 seed,flag,dt=job
 name=f'M_{seed}_{flag}_{int(1e6*dt)}'
 out=ROOT/'trajectories'/(name+'.npz');assert not out.exists()
 opening.hook_xml=rigid_xml
 t=Strong(seed,dt=dt,debug=False);t.variant='reinforced';t.adapt=flag
 r=dict(seed=seed,adjust=flag,dt=dt,passed=0)
 try:
    t.unlock();angle=angle_sensor(t,seed)
    if angle is None or not 95<=angle<=110:raise Halt('open')
    n=len(t.dense)
    t.prefix()
    if not gate(t)[0]:raise Halt('depth')
    descend(t);t.close()
    d=np.asarray(t.dense)[n:];row=score(t,'fixed',True);post=estimate(t,5)
    r.update(score=row,post=post,head_peak_N=d[:,7].max(),head_work_mJ=np.dot(d[:,9],d[:,2])*dt*1000)
    if not row['passed']:raise Halt(row['reason'])
    if post is None or min(post)<3.2 or max(post)>3.56:raise Halt('inspection')
    r.update(passed=1,reason='pass')
 except Halt as err:r.update(reason=str(err))
 t.save(out);r['sha256']=sha(out);r['peak_um']=np.array(t.dense)[:,14].max()*1000
 out.with_suffix('.json').write_text(json.dumps(r,default=lambda v:v.item(),indent=2))
 print(name,r['reason'],r.get('head_peak_N'),r['peak_um'],t.collisions,flush=True)
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=2) as pool:list(pool.map(testhead,[(1,flag,.0005) for flag in [0,1]] if len(sys.argv)==1 else [(s,flag,.0005) for s in map(int,sys.argv[1:]) for flag in [0,1]]))
