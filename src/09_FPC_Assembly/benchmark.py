"""Version-locked paired trial generator. All 1 kHz applied commands are archived."""
import os,time,csv,json,argparse,hashlib,datetime
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from cell import mj,build,Rig,ROOT,VENDOR,sample
from procedure import MODES,Trial
OUT=ROOT/'results';TR=OUT/'traces'
SETS={'regular':list(range(3300,3324)),'stress':list(range(6300,6316))}
LOCK=ROOT/'freeze.json'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path,obj):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False,default=lambda x:x.item()),encoding='utf8')
def write(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def inputs():
    files=[ROOT/x for x in ('cell.py','procedure.py','benchmark.py','protocol.md','fetch_panda.py')]+[VENDOR/'source.json']
    v=json.loads((VENDOR/'source.json').read_text())
    for name,item in v['files'].items():assert sha(VENDOR/name)==item['sha256'],name
    return {str(f.relative_to(ROOT)):sha(f) for f in files}
def lock():
    if LOCK.exists():raise RuntimeError('Already frozen; run verify')
    dump(LOCK,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=inputs(),
        groups=SETS,modes=MODES,mujoco=mj.__version__,numpy=np.__version__))
def verify():
    spec=json.loads(LOCK.read_text(encoding='utf8'))
    assert spec['files']==inputs() and spec['groups']==SETS and tuple(spec['modes'])==MODES
    assert mj.__version__==spec['mujoco'] and np.__version__==spec['numpy']
def artifact(seed,mode):return TR/f'{seed}_{mode}.npz'
RIG=None
def init():
    global RIG
    RIG=Rig(build())
def run_one(job):
    group,seed,mode=job
    record=artifact(seed,mode)
    cached=record.with_suffix('.json')
    if cached.exists():
        row=json.loads(cached.read_text(encoding='utf8'))
        assert sha(record)==row['trace_sha256'] and row['lock']==sha(LOCK)
        return row
    withdrawal=mode=='withdraw'
    trial=Trial(RIG,seed,'inspect_first' if withdrawal else mode)
    row=trial.run(withdraw=withdrawal)
    start=int(row['success'])
    if withdrawal:row=trial.summary();row['mode']=mode
    assert np.isfinite(trial.d.qpos).all() and abs(trial.d.time-trial.n*.001)<1e-7
    assert all(int(x.number)==0 for x in trial.d.warning)
    row=dict(group=group,**row,prior_seated=start if withdrawal else None,physics_steps=trial.n,lock=sha(LOCK))
    trial.save(record);row['trace_sha256']=sha(record)
    dump(cached,row)
    return row
def stats(rows):
    rng=np.random.default_rng(70095);summary=[];pairs=[]
    for group,seeds in SETS.items():
        pick=lambda mode,k:np.array([next(x[k] for x in rows if x['seed']==seed and x['mode']==mode) for seed in seeds],dtype=float)
        bs=rng.integers(len(seeds),size=(2000,len(seeds)))
        for mode in MODES:
            r=dict(group=group,mode=mode,n=len(seeds),completed=int(pick(mode,'success').sum()),
                   geometric_count=int(pick(mode,'geometric').sum()),retries=int(pick(mode,'retry').sum()))
            for k in ('success','geometric','duration_s','depth_mm','stop_N','contact_peak_N','peak_penetration_mm','bend_peak_rad',
                      'tail_min_mm','lead_slip_mm','lift_four_pad_fraction','lift_lead_fraction','tip_visible_at_feed','fine_reads'):
                r[k]=float(pick(mode,k).mean())
            r['tail_below_20mm']=int(np.sum(pick(mode,'tail_min_mm')<20.))
            r['peak_load_max_N']=float(pick(mode,'contact_peak_N').max());summary.append(r)
            if mode=='adaptive':continue
            for k in ('success','duration_s'):
                v=pick('adaptive',k)-pick(mode,k)
                lo,hi=np.percentile(v[bs].mean(1),[2.5,97.5])
                pairs.append(dict(group=group,comparison='adaptive_minus_'+mode,metric=k,difference=v.mean(),lo95=lo,hi95=hi,
                         positive=int((v>0).sum()),negative=int((v<0).sum())))
    write(OUT/'performance.csv',summary);write(OUT/'paired.csv',pairs)
    withdrawals=[x for x in rows if x['mode']=='withdraw']
    dump(OUT/'summary.json',dict(lock=sha(LOCK),trial_count=len(rows)-len(withdrawals),summary=summary,paired=pairs,
        withdrawn=len(withdrawals),initially_seated=sum(x['prior_seated'] for x in withdrawals),
        withdrawal_false_positive=sum(x['success'] for x in withdrawals)))
def go(nworker):
    verify();TR.mkdir(exist_ok=True,parents=True)
    jobs=[(group,seed,mode) for group,seeds in SETS.items() for seed in seeds
           for mode in ('adaptive','once','blind_retry','lead_only','inspect_first')]
    jobs.extend((group,seed,'withdraw') for group,seeds in SETS.items() for seed in seeds[:4])
    now=time.perf_counter();rows=[]
    with ProcessPoolExecutor(nworker,initializer=init) as pool:
        for j,r in enumerate(pool.map(run_one,jobs),1):
            rows.append(r)
            if j%5==0 or j==len(jobs):print(j,'/',len(jobs),'elapsed',round(time.perf_counter()-now,1),'s',flush=True)
    verify();write(OUT/'episodes.csv',rows);stats(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('lock','verify','run'))
    p.add_argument('--workers',type=int,default=5);a=p.parse_args()
    if a.action=='lock':lock()
    if a.action=='verify':verify();print('Verified frozen simulation source and upstream assets')
    if a.action=='run':go(a.workers)
