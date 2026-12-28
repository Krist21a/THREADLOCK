"""Post-P1 exploratory motion correction. Same rail height and physical model."""
from paired import *
def descend(b):
 # End-effector reference from the noisy registration and commanded FK; no tape pose feedback.
 goal=b.target.copy()
 goal[0,2]=b.registration[2]-.000315
 b.move('land_tail',340,goal);b.move('wait_tail',180)
def trial(seed):
 t=Cycle(seed,'relief',debug=False);t.prefix();accepted,obs=gate(t);state=snap(t)
 for mode in ('wait','land'):
    b=fork(t,state)
    if mode=='wait':b.move('wait_tail',520)
    else:descend(b)
    b.close()
    write_record(b,f'L_{seed}_{mode}',mode,accepted,obs)
    print(seed,mode,score(b,mode,accepted)['peak_any_um'],flush=True)
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=2) as pool:list(pool.map(trial,map(int,sys.argv[1:])))
