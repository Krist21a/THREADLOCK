"""W4 initial rear braking and support-rail approach plus W3 repair."""
from soft_regrip import *
from score_soft import assess
import csv
class Integrated(Gentle):
    def move(self,name,ms,target=None,*args,**kw):
        if name=='pinch':
            super().move('approach_pad',220,g=.01035)
            ms=350
        super().move(name,ms,target,*args,**kw)
    def close(self,*a,**kw):
        if not hasattr(self,'first_done'):
            self.first_done=True
            rework.descend(self)
        super().close(*a,**kw)
def run(seed):
    rework.Interrupted=Integrated
    tag='W4_'+str(seed)
    with (rework.ROOT/'results'/(tag+'.log')).open('x',encoding='utf8') as f:
        with redirect_stdout(f):rework.test(tag,seed)
    row=assess(tag)
    print(row,flush=True)
    return row
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(run,[51111,51112,7801,7802]))
    with (rework.ROOT/'results/W4.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
