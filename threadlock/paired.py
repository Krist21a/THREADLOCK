"""Frozen paired full-plant experiment. Separate seeds are the unit of analysis."""
import copy,hashlib,csv,datetime,sys,platform,os
from concurrent.futures import ProcessPoolExecutor
from run import *
from perception import read_tags
SEEDS=[s for i in range(10) for s in (29010+i,6820+i)]
METHODS=['fixed','late','active']
FILES=['rig.py','base.py','sensors.py','perception.py','run.py','paired.py','hand/design.npz','protocols/P1.md','research/research_gap.md','research/hypotheses.md','research/industrial_solutions.md','research/patents.csv']
LOCK=ROOT/'protocols/P1.lock.json'
STATE=mj.mjtState.mjSTATE_INTEGRATION
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest():
 files=FILES+[p.relative_to(ROOT).as_posix() for path in (A,VENDOR) for p in path.rglob('*') if p.is_file()]
 return dict(seeds=SEEDS,methods=METHODS,mujoco=mj.__version__,numpy=np.__version__,sha256={f:sha(ROOT/f) for f in sorted(files)})
def freeze():
 with open(LOCK,'x',encoding='utf8') as f:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),inputs=manifest()),f,indent=2)
def check():assert manifest()==json.loads(LOCK.read_text(encoding='utf8'))['inputs']
def snap(t):
 s=np.empty(mj.mj_stateSize(t.m,STATE));mj.mj_getState(t.m,t.d,s,STATE)
 return s
def fork(t,s):
 b=copy.copy(t);b.d=mj.MjData(t.m);mj.mj_setState(t.m,b.d,s,STATE);mj.mj_forward(t.m,b.d)
 for name in ('frames','dense','commands','vision','collisions','press','q','target','registration'):
    setattr(b,name,getattr(t,name).copy())
 b.rng=copy.deepcopy(t.rng);assert np.array_equal(s,snap(b))
 return b
def gate(t):
 obs=[read_tags(t.m,t.d,np.random.default_rng(710009+t.seed+j),j) for j in [0,3]]
 # Calibrated views share a world frame. Fuse only actually visible tags.
 coords=[]
 for i in range(4):
    samples=[o['observed_m'][i] for o in obs if o['visible'][i]]
    if not samples:return False,obs
    coords.append(np.mean(samples,axis=0))
 x=[c[0]*1000 for c in coords]
 mean=(x[0]+x[1]-x[2]-x[3])/2+23
 half=.625*(x[1]-x[0])
 obs.append(dict(fused_mm=[mean-half,mean+half]))
 return bool(mean-abs(half)>=3.30 and mean+abs(half)<=3.56),obs
def score(t,mode,accepted):
 F=t.frames;H=t.hold;d=np.array(t.dense)
 h=F[H-10:H+1];free=F[-86:];pull=[r['pull_N'] for r in F if r['phase']=='proof_pull'][-10:]
 def ok(r,depth):
    return r['depth']>=depth and r['max_depth']<=3.56 and r['channel_mm']>=-.01 and r['penetration_mm']<=.04
 held=all(ok(r,3.30) and 95<=np.rad2deg(r['latch_angle'])<=110 for r in h) and sum(r['stop_N']>=.01 for r in h)>=8
 geom=all(ok(r,3.20) for r in free);angle=max(abs(np.rad2deg(r['latch_angle'])) for r in free)
 pressure=min(r['pressure_N'] for r in free);jaw=max(r['grip_N'].max() for r in free)
 proof=min(pull)>=.035;released=jaw<=.0001 and max(r['roller_N'] for r in free)<=.0001
 phys=not t.collisions and d[:,16].max()<=.0001 and not any(w.number for w in t.d.warning)
 close=d[:,0]<F[-86]['t'];contact=d[:,7]>1.e-5
 work=np.sum(d[:,9]*d[:,2])*t.dt
 latched=angle<=2 and pressure>=.04
 check=dict(gate=bool(accepted),held=bool(held),geometry=bool(geom),lock=bool(latched),released=bool(released),proof=bool(proof),physical=bool(phys),driven=bool(contact.any() and work>0))
 first=next((k for k,v in check.items() if not v),'pass')
 sweep=[r for r in F[H:] if r['roller_N']>.001]
 dual=sum(min(r['grip_N'][2:])>.01 for r in sweep)
 overlap=sum(min(r['grip_N'][2:])>.01 and r['pressure_N']>.04 for r in F[H:])*10
 td=d[:,0];dense_free=td>=free[0]['t']-1e-8
 return dict(seed=t.seed,family='stress' if 5000<=t.seed<8000 else 'base',mode=mode,variant=t.variant,opening=t.opening,dt=t.dt,scale=t.scale,
   passed=int(first=='pass'),reason=first,**{k:int(v) for k,v in check.items()},
   held_mm=h[-1]['depth'],end_mm=F[-1]['depth'],deep_mm=F[-1]['max_depth'],min_mm=min(r['depth'] for r in free),min_clearance_um=1000*min(r['channel_mm'] for r in free),
   backslide_mm=max(0,h[-1]['depth']-min(r['depth'] for r in F[H:])),max_angle_deg=angle,pressure_N=pressure,min_pull_N=min(pull),max_jaw_N=jaw,
   peak_tool_N=d[:,7].max(),peak_grip_N=max(r['grip_N'].max() for r in F),cover_work_mJ=work*1000,spring_work_mJ=np.dot(d[:,3],d[:,2])*t.dt*1e3,
   damping_work_mJ=np.dot(d[:,4],d[:,2])*t.dt*1e3,peak_torque_mNm=-d[:,9].min()*1e3,arm_work_J=np.sum(d[:,21])*t.dt,
   jaw_roller_ms=dual*10,shoe_jaw_ms=overlap,peak_asymmetry_N=np.abs(d[:,17]-d[:,18]).max(),peak_any_um=d[:,14].max()*1000,
   peak_socket_um=max(r['penetration_mm'] for r in F)*1000,max_free_socket_um=max(r['penetration_mm'] for r in free)*1000,
   min_dense_pressure_N=d[dense_free,13].min(),robot_contacts=int(d[:,15].sum()),max_limit=d[:,16].max(),seconds=F[-1]['t'],electric='unmeasured')
def write_record(t,stem,mode,accepted,view):
 path=ROOT/'trajectories'/f'{stem}.npz';side=path.with_suffix('.json')
 assert not path.exists() and not side.exists()
 t.save(path)
 metrics=score(t,mode,accepted)
 def clean(v):
    if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
    if isinstance(v,list):return [clean(x) for x in v]
    if isinstance(v,np.bool_):return bool(v)
    if isinstance(v,float) and not math.isfinite(v):return None
    if isinstance(v,np.generic):return v.item()
    return v
 side.write_text(json.dumps(clean(dict(score=metrics,view=view,sha256=sha(path),protocol=sha(LOCK) if LOCK.exists() else None)),allow_nan=False,indent=2),encoding='utf8')
 print(stem,metrics['reason'],round(metrics['end_mm'],3),flush=True)
def one(spec):
 seed,modes,variant,opening,dt,scale,tag,k=spec
 if tag=='P1':check()
 prefix=ROOT/'trajectories'/f'{tag}_{seed}'
 if all(Path(f'{prefix}_{mode}.json').exists() for mode in modes):
    for mode in modes:
        e=json.loads(Path(f'{prefix}_{mode}.json').read_text());assert sha(Path(f'{prefix}_{mode}.npz'))==e['sha256']
    return
 t=Cycle(seed,variant,opening,dt,scale,debug=False)
 t.prefix();accepted,obs=gate(t)
 state=snap(t);p=Path(f'{prefix}_state.npy')
 if p.exists():assert np.array_equal(np.load(p),state)
 else:np.save(p,state)
 for mode in modes:
    stem=f'{tag}_{seed}_{mode}'
    if (ROOT/'trajectories'/f'{stem}.json').exists():continue
    b=fork(t,state);b.close(mode,k)
    write_record(b,stem,mode,accepted,obs)
def specs(group):
 if group=='P1':return [(s,METHODS,'relief',100,.0005,1.,group,3.) for s in SEEDS]
 jobs=[('normal','tool',100,.0005,1.,['fixed','late','active','absent','hover','wrong']),('nocontact','nocontact',100,.0005,1.,['fixed']),
       ('nocam','nocam',100,.0005,1.,['fixed']),('noshoe','noshoe',100,.0005,1.,['fixed']),('one','one',100,.0005,1.,['fixed']),
       ('ajar','tool',55,.0005,1.,['fixed']),('stock','stock',100,.0005,1.,['fixed']),
       ('fine','tool',100,.00025,1.,['fixed','late']),('coarse','tool',100,.001,1.,['fixed','late']),
       ('rawmass','tool',100,.0005,.644495548/1.2,['fixed']),('light','tool',100,.0005,1.,['fixed','late'])]
 return [(1,ms,v,o,dt,sc,'D_'+tag,.6 if tag=='light' else 3.) for tag,v,o,dt,sc,ms in jobs]
if __name__=='__main__':
 group=sys.argv[1]
 if group=='freeze':freeze();check()
 elif group in ('P1','dev'):
    with ProcessPoolExecutor(max_workers=int(sys.argv[2])) as pool:list(pool.map(one,specs(group)))
 else:check()

