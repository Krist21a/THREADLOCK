"""I1 retrospective, held trajectories only. No step or actuation."""
from pathlib import Path
import sys,datetime,csv,hashlib,json
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
import rig
import mujoco as mj
DATA=ROOT/'trajectories'
LOCK=HERE/'lock.json'
CAM=np.array([[.148,-.035,.210],[.14,.035,.210]])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def put(p,o):
    with p.open('x',encoding='utf8') as f:
        json.dump(o,f,ensure_ascii=False,indent=2,allow_nan=False,default=lambda x:x.item())
def table(p,r):
    with p.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
def digest():
    files=sorted([*DATA.glob('P1_*.npz'),*DATA.glob('D_*.npz')])
    assert len(files)==79
    for f in files:assert sha(f)==load(f.with_suffix('.json'))['sha256']
    inputs=files+[f.with_suffix('.json') for f in files]+[ROOT/'rig.py',ROOT/'base.py',ROOT/'hand/design.npz',HERE/'inspect_replay.py',HERE/'protocol.md']
    return {p.relative_to(ROOT).as_posix():sha(p) for p in inputs}
def observe(m,d,view,seed,win,index):
    # Synthetic sensor boundary. The decision functions below never see d.
    gen=np.random.default_rng([39031,seed,win,index,view])
    reflection=np.random.default_rng([39031,seed,win,view,313]).random()<.25
    f=d.geom('film18')
    loc=[f.xpos+f.xmat.reshape(3,3)@[-.003,y,.000151] for y in [-.0062,.0062]]
    loc.extend(d.geom('fiducial'+str(i)).xpos+[0,0,.000025] for i in range(2))
    angle=np.rad2deg(np.arctan2(-d.geom('actuator_bar').xmat[6],d.geom('actuator_bar').xmat[0]))+gen.normal(0,.25)
    points=[]; vis=[]
    for k,p in enumerate(loc):
        ray=p-CAM[view];length=np.linalg.norm(ray)
        hit=np.zeros(1,np.int32)
        dist=mj.mj_ray(m,d,CAM[view],ray/length,np.array([1,1,1,0,1,1],np.uint8),True,-1,hit)
        clear=(dist<0 or dist>=length-.00004) and abs(p[1])<.026 and abs(p[0]-.092)<.023
        vis.append(int(clear))
        visible=gen.random()>=.03 and clear and not (reflection and k==view)
        measure=1000*p+gen.normal(0,.018,3)
        points.append(float(measure[0]) if visible else None)
    return angle,points,vis
def inject(frame,case):
    a,v,_=frame
    bias={'nominal':0.,'bias':.045,'false_high':1.75}[case]
    return (a if case!='false_high' else 0.),[None if x is None else x+(bias if i<2 else 0) for i,x in enumerate(v)]
def read(frames):
    angle=np.mean([p[0] for p in frames])
    points=[]
    for idx in range(4):
        s=[p[1][idx] for p in frames if p[1][idx] is not None]
        if not s:return angle,None,None
        points.append(np.mean(s))
    l,r,a,b=points
    mid=23+(l+r-a-b)/2
    off=.625*abs(l-r)
    return angle,mid-off,mid+off
def policy(kind,first,second,other):
    # API deliberately restricted to instrument outputs and commanded method.
    ang,lo,hi=read([first])
    switch=lo is None or min(abs(lo-3.20),abs(hi-3.56))<.070 or abs(abs(ang)-2.)<.5
    new=kind in ('dual','reread') or (kind=='active' and switch)
    if new:ang,lo,hi=read([first,second if kind=='reread' else other])
    angle=abs(ang)<=2.
    valid=lo is not None
    take=angle and (kind=='angle' or (valid and lo>=3.2 and hi<=3.56))
    return dict(accept=int(take),used_second=int(new),missing=int(not valid and kind!='angle'),deg=ang,
        shallow_read_mm=lo,deep_read_mm=hi,delay_ms=0 if kind in ('angle','single') or (kind=='active' and not new) else 50)
def summary(r):
    items=[]
    for field in ('series','window','case','method'):pass
    fields=('series','window','case','method')
    for key in sorted({tuple(x[k] for k in fields) for x in r}):
        rows=[x for x in r if tuple(x[k] for k in fields)==key]
        items.append(dict(zip(fields,key),branches=len(rows),parents=len({x['seed'] for x in rows}),
            **{k:sum(x[k] for x in rows) for k in ['bad','false_release','false_quarantine','quarantine','missing','used_second','false_full']},
            mean_extra_ms=np.mean([x['delay_ms'] for x in rows])))
    return items
def paired(r):
    cells={}
    for x in r:
        if x['series']=='P1':
            cells.setdefault((x['window'],x['case'],x['method'],x['seed']),[]).append(x)
    result=[];seeds=sorted({key[-1] for key in cells})
    assert len(seeds)==20
    rng=np.random.default_rng(8011)
    draw=np.column_stack([rng.integers(0,10,(10000,10)),rng.integers(10,20,(10000,10))])
    for window in ['before','after']:
        for case in CASES:
            for baseline in METHODS:
                if baseline=='active':continue
                for metric in ['false_release','false_quarantine','quarantine']:
                    def vals(m):return np.array([np.mean([x[metric] for x in cells[window,case,m,s]]) for s in seeds])
                    d=vals('active')-vals(baseline)
                    lo,hi=np.quantile(d[draw].mean(1),[.025,.975])
                    result.append(dict(window=window,case=case,A='active',B=baseline,metric=metric,parents=20,
                       mean_delta=d.mean(),lo95=lo,hi95=hi,lower=(d<0).sum(),equal=(d==0).sum(),higher=(d>0).sum()))
    return result
METHODS=['angle','single','wait','reread','dual','active']
CASES=['nominal','bias','false_high']
def run(out):
    hashes=digest()
    assert hashes==load(LOCK)['files']
    out.mkdir();cache={};rows=[];sensor=[]
    for p in sorted([*DATA.glob('P1_*.npz'),*DATA.glob('D_*.npz')]):
        with np.load(p,allow_pickle=False) as z:
            cfg=(str(z['variant']),int(z['opening']),float(z['dt']),float(z['scale']))
            if cfg not in cache:
                m=rig.build(*cfg)
                cache[cfg]=m,mj.MjData(m)
            m,d=cache[cfg]
            seed=int(z['seed'])
            m.body('socket').pos[:]=z['socket_m']
            q=z['qpos'];phase=z['phase'];t=z['t']
            stop=np.flatnonzero(phase=='proof_open')[0]-1
            for win,(window,last) in enumerate([('before',stop),('after',len(q)-1)]):
                frames=[]
                for k,idx in enumerate([last-5,last]):
                    # Read-only playback into a dedicated MjData, never integrate.
                    d.qpos[:]=q[idx]
                    mj.mj_forward(m,d)
                    for view in ([0] if k==0 else [0,1]):
                        obs=observe(m,d,view,seed,win,k)
                        frames.append(obs)
                        sensor.append(dict(id=p.stem,window=window,frame=int(idx),t_s=t[idx],view=view,angle_deg=obs[0],
                            observed_x_mm=json.dumps(obs[1]),ray_clear=json.dumps(obs[2])))
                for case in CASES:
                    measured=[inject(frame,case) for frame in frames]
                    for method in METHODS:
                        decision=policy(method,*measured)
                        # Truth is joined only after inference.
                        score=load(p.with_suffix('.json'))['score']
                        good=all(score[k] for k in ['geometry','lock','released','proof'])
                        accept=decision['accept']
                        rows.append(dict(id=p.stem,seed=seed,series=p.stem.split('_')[0],window=window,case=case,method=method,
                            **decision,bad=int(not good),false_release=int(accept and not good),
                            false_quarantine=int(not accept and good),quarantine=1-accept,
                            false_full=int(accept and not score['passed']),true_final_mm=score['end_mm']))
    assert len(rows)==79*2*3*6
    table(out/'reads.csv',sensor);table(out/'episodes.csv',rows)
    table(out/'summary.csv',summary(rows));table(out/'pairs.csv',paired(rows))
    put(out/'receipt.json',dict(lock=sha(LOCK),files={p.name:sha(p) for p in out.glob('*.csv')}))
if __name__=='__main__':
    assert __debug__
    if sys.argv[1]=='freeze':
        put(LOCK,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=digest(),numpy=np.__version__,mujoco=mj.__version__))
    else:
        run(HERE/sys.argv[1])
