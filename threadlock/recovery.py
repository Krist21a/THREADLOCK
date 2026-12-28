"""R1. Closed initial socket. Interrupted feed, independent optical check, physical retry."""
from opening import *
class Interrupted(Hook):
    def move(self,name,ms,target=None,*args,**kw):
        if name=='insert' and not hasattr(self,'jam'):
            # Drive-side cutout. The observation gate receives no fault flag.
            self.jam=True;self.back=self.target.copy()
            target=self.target+[.0066,0,0]
        return super().move(name,ms,target,*args,**kw)
def estimate(t,pass_id):
    tags=[read_tags(t.m,t.d,np.random.default_rng(2011+43*t.seed+j+pass_id*300),j) for j in [0,3]]
    pts=[]
    for k in range(4):
        v=[e['observed_m'][k] for e in tags if e['visible'][k]]
        if not v:return None
        pts.append(np.mean(v,axis=0))
    x=np.array(pts)[:,0]*1000
    return (.5*(x[0]+x[1]-x[2]-x[3])+23+np.array([1,-1])*.625*(x[1]-x[0])).tolist()
def looks_ok(xs):return xs is not None and min(xs)>=3.30 and max(xs)<=3.56
def run_repair(name,seed):
    out=ROOT/'trajectories'/(name+'.npz');assert not out.exists()
    t=Interrupted(seed);t.unlock();t.prefix()
    attempts=[];status='quarantine'
    for i in range(2):
        obs=estimate(t,i)
        attempts.append(dict(t=t.d.time,two_corners_mm=obs,accept=looks_ok(obs)))
        print('observation',attempts[-1])
        if looks_ok(obs):
            t.hold=len(t.frames)-1;t.close()
            post=estimate(t,5)
            status='depth_ok' if post is not None and min(post)>=3.2 and max(post)<=3.56 else 'quarantine'
            attempts.append(dict(t=t.d.time,post_mm=post,score=score(t,'repaired',True)))
            break
        if i:break
        t.move('retreat',590,t.back);t.move('recheck',480);t.align()
        t.move('reinsert',650,t.target+[.00854,0,0]);t.move('seat',390)
        for _ in range(5):
            if t.frames[-2]['contact_N']+t.rng.normal(0,.002)>=.020:break
            t.move('advance',90,t.target+[.00005,0,0])
        t.move('hold',180)
    t.save(out)
    (ROOT/'results'/(name+'.json')).write_text(json.dumps(dict(attempts=attempts,status=status),indent=2,default=lambda n:n.item()),encoding='utf8')
if __name__=='__main__':run_repair(sys.argv[1],int(sys.argv[2]))
