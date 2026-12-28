"""W5. Keep the contact model and fault, check measured residuals before both feeds."""
from whole_repair import *
import numpy as np,json
class Checked(Integrated):
    last=None
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);Checked.last=self
    def align(self):
        super().align()
        for i in range(5):
            vis,v=rework.observe(self.m,self.d,self.sc)
            noise=self.rng.normal(0,[5e-6,6e-6,6e-6])
            v=v+noise+[0.,0.,self.sc.stage]
            self.vision.append((self.d.time,*vis,*(v if vis.all() else [np.nan]*3)))
            if not vis.all():raise rework.Halt('occluded')
            err=v-[.005,0,0]
            if np.all(abs(err)<[35e-6,25e-6,45e-6]):return
            if i==4:raise rework.Halt('pre_feed_error')
            self.move('trim',150,self.target+np.clip(err,-.00030,.00030))
            self.move('damp',330)
def guarded(seed):
    rework.Interrupted=Checked
    tag='W5_'+str(seed)
    with (rework.ROOT/'results'/(tag+'.log')).open('x',encoding='utf8') as f:
        with redirect_stdout(f):
            try:rework.test(tag,seed)
            except rework.Halt as e:
                t=Checked.last
                out=rework.ROOT/'trajectories'/(tag+'.npz')
                t.save(out)
                (rework.ROOT/'results'/(tag+'.json')).write_text(json.dumps(dict(observations=[dict(stop=str(e))],collisions=t.collisions,sha256=rework.sha(out))))
                row=dict(trial=tag,passed=0,first_mm=None,last_mm=t.frames[-1]['depth'],extra_s=None,repair_peak_um=None,repair40=0,total_peak_um=max(x[14] for x in t.dense)*1000,all40=0,reason=str(e),prefix_sha=None)
                return row
    row=assess(tag)
    print(row,flush=True)
    return row
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as p:
        rows=list(p.map(guarded,[7802,51801,51802,7871,7872]))
    with (rework.ROOT/'results/W5.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
