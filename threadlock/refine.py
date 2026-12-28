"""H3 sensitivity. New results never replace the 0.5 ms observations."""
from fullcycle import *
def runfine(seed):
 out=ROOT/'trajectories'/f'fineH_{seed}.npz'
 assert not out.exists()
 t=Hook(seed,dt=.00025,debug=False);t.unlock();a=angle_sensor(t,seed);t.prefix()
 ok,obs=gate(t)
 t.close()
 t.save(out)
 print(seed,a,ok,flush=True)
 out.with_suffix('.json').write_text(json.dumps(dict(score=score(t,'fixed',ok),angle_read=a,sha256=sha(out)),default=lambda v:v.item(),indent=2))
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=2) as p:list(p.map(runfine,[37100,37101,7160,7162]))
