"""W3 lowers the rear close speed during the last fraction of travel. The faulty first cycle is unchanged."""
import rework
from contextlib import redirect_stdout
from concurrent.futures import ProcessPoolExecutor
import sys, traceback
class Gentle(rework.Interrupted):
    def move(self,name,ms,target=None,*args,**kw):
        if name=='regrip_rear':
            super().move('approach_rear_pad',220,g=.01035)
            ms=350
            kw['g']=.00843
        super().move(name,ms,target,*args,**kw)
def job(x):
    seed,method=x
    rework.Interrupted=Gentle if method=='slow' else Original
    name=f'W3_{seed}_{method}'
    with (rework.ROOT/'results'/(name+'.log')).open('x',encoding='utf8') as f:
        with redirect_stdout(f):
            try: rework.test(name,seed)
            except Exception:traceback.print_exc();raise
    print(name,flush=True)
Original=rework.Interrupted
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as p:
        list(p.map(job,[(int(s),m) for s in sys.argv[1:] for m in (['slow'] if s=='1' else ['base','slow'])]))

