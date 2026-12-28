"""H4: pre-feed stereo guard + supported tail landing. Does not override P1 or H3."""
from fullcycle import *
from landing import descend
class Halt(Exception):pass
class Guard(Hook):
 def align(self):
    super().align()
    for i in range(5):
        vis,raw=observe(self.m,self.d,self.sc)
        e=raw+self.sc.noise[10+i]*[5e-6,6e-6,6e-6]+[0,0,self.sc.stage]
        self.vision.append((self.d.time,*vis,*(e if vis.all() else [np.nan]*3)))
        if not vis.all():raise Halt('occluded')
        r=e-[.005,0,0]
        if np.all(abs(r)<[.000035,.000025,.000045]):return
        if i==4:raise Halt('unaligned')
        self.move('fine_align',150,self.target+np.clip(r,-.00030,.00030))
        self.move('settle',330)
def task(job):
 seed,dt=job
 prefix='H4_'+str(seed)+'_'+str(round(1e6*dt))
 out=ROOT/'trajectories'/(prefix+'.npz')
 assert not out.exists()
 t=Guard(seed,dt=dt,debug=False)
 r=dict(seed=seed,dt=dt,passed=0)
 try:
    t.unlock();a=angle_sensor(t,seed);r.update(angle=a)
    if a is None or not 95<=a<=110:raise Halt('open')
    n=len(t.dense);t.prefix()
    if not gate(t)[0]:raise Halt('depth')
    descend(t);t.close()
    post=estimate(t,5);row=score(t,'fixed',True)
    arr=np.asarray(t.dense);w=arr[:,9]*arr[:,2]*dt*1000
    ok=post is not None and min(post)>=3.2 and max(post)<=3.56
    r.update(post=post,row=row,open_mJ=w[:n].sum(),close_mJ=w[n:].sum())
    if not row['passed']:raise Halt(row['reason'])
    if not ok or min(w[:n].sum(),w[n:].sum())<=0 or row['jaw_roller_ms']==0:raise Halt('post')
    r.update(passed=1,reason='pass')
 except Halt as err:r['reason']=str(err)
 t.save(out)
 r['extra_reads']=len(t.vision)-3;r['peak_um']=max(x[14] for x in t.dense)*1e3;r['sha256']=sha(out)
 out.with_suffix('.json').write_text(json.dumps(r,indent=2,default=lambda v:v.item()))
 print(prefix,r['reason'],r['extra_reads'],r['peak_um'],flush=True)
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=2) as pool:list(pool.map(task,[(37101,.00025)]+[(s,h) for s in [48211,48212,7034,7035] for h in [.0005,.00025]]))
