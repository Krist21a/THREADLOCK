"""Predeclared paired physical experiments. Run from this directory."""
from pathlib import Path
import csv,json,hashlib,datetime,math,time,argparse
from concurrent.futures import ProcessPoolExecutor
import numpy as np,mujoco as mj
from cell import ROOT,VENDOR,Rig,build
from procedure import Trial,MODES
OUT=ROOT/'results'
TR=OUT/'traces'
LOCK=ROOT/'freeze.json'
SETS={'regular':list(range(2100,2112)),'stress':list(range(6100,6112))}
BIASES=[(0,0),(-70,0),(-30,0),(30,0),(70,0),(0,-140),(0,-70),(0,70),(0,140)]
JOBS=[(group,seed,m,0,0) for group,seeds in SETS.items() for seed in seeds for m in ('servo','legacy','single','wide')]
JOBS.extend(('scan',seed,'servo',y,z) for seed in range(8100,8103) for y,z in BIASES)
RIGS={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        c=csv.DictWriter(f,fieldnames=list(rows[0]));c.writeheader();c.writerows(rows)
def dump(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False,default=lambda x:x.item()),encoding='utf8')
def spec():
    base=json.loads((VENDOR/'source.json').read_text(encoding='utf8'))
    for name,value in base['files'].items():assert sha(VENDOR/name)==value['sha256']
    return dict(files={n:sha(ROOT/n) for n in ('cell.py','procedure.py','benchmark.py','protocol.md')},
        assets=sha(VENDOR/'source.json'),mujoco=mj.__version__,numpy=np.__version__,groups=SETS,
        tasks=[list(j) for j in JOBS])
def verify():assert spec()==json.loads(LOCK.read_text(encoding='utf8'))['spec']
def path(job):
    group,seed,m,y,z=job
    return TR/(f'{seed}_{m}.npz' if group!='scan' else f'{seed}_y{y:+d}_z{z:+d}.npz')
def rig(mode):
    wide=mode=='wide'
    if wide not in RIGS:RIGS[wide]=Rig(build(wide=wide))
    return RIGS[wide]
def score(t):
    f=t.frames
    end=f[t.hold-10:t.hold+1];release=f[-21:]
    def check(frames,depth,nominal=False):
        for w in frames:
            if not (depth<=w['depth'] and w['max_depth']<=3.56 and w['penetration_mm']<=.040 and
                    w['channel_mm']>=-.010 and 95<=np.rad2deg(w['latch_angle'])<=110):return False
            if nominal:
                pts=w['corner_mm']
                x=np.cross(pts[1]-pts[0],pts[2]-pts[0]);x/=x[0]
                a=pts-pts[:,:1]*x
                b=pts-(pts[:,:1]-2.7)*x
                if (np.max(np.abs(pts[:,1]))>7.81 or np.max(np.abs(pts[:,2]))>.27 or
                    np.max(np.abs(a[:,1]))>7.81 or min(a[:,2])<-.27 or max(b[:,2])>.27):return False
        return True
    geo=check(end,3.30)
    nstop=sum(w['stop_N']>=.010 for w in end)
    held=geo and nstop>=8
    free=max(w['grip_N'].max() for w in release)<=.0001
    retained=free and check(release,3.20)
    hs=end[-1];rs=release[-1]
    lift=[w for w in f if w['phase']=='lift']
    guard=lambda w:abs(w['channel_mm']) if w['depth']>3.3 else None
    def problem(frames,depth):
        if min(w['depth'] for w in frames)<depth:return 'shallow'
        if max(w['max_depth'] for w in frames)>3.56:return 'overtravel'
        if min(w['channel_mm'] for w in frames)<-.010:return 'channel'
        if max(w['penetration_mm'] for w in frames)>.040:return 'penetration'
        if not all(95<=np.rad2deg(w['latch_angle'])<=110 for w in frames):return 'cover'
        return 'ok'
    h=problem(end,3.30)
    if geo and not held:h='no_backstop'
    r=problem(release,3.20) if free else 'finger_contact'
    assert (h=='ok')==held and (r=='ok')==retained
    return dict(held=int(held),retained=int(retained),both=int(held and retained),geometry=int(geo),
        nominal_held=int(nstop>=8 and check(end,3.30,True)),nominal_retained=int(free and check(release,3.20,True)),
        hold_reason=h,release_reason=r,retry=int(t.retried),jam_count=len(t.jam),duration_s=round(t.d.time,3),
        first_jam_s=round(t.jam[0],3) if t.jam else None,read_calls=t.obs_count,
        reads=sum(w['relative_mm'] is not None for w in t.viewlog),
        three_visible_at_feed=int(all(next(w for w in t.viewlog if w['purpose']=='inserted_or_blocked')['visible'])),
        held_depth_mm=hs['depth'],held_max_depth_mm=hs['max_depth'],released_depth_mm=rs['depth'],
        mouth_clearance_mm=hs['channel_mm'],released_clearance_mm=rs['channel_mm'],
        stop_samples=nstop,stop_N=hs['stop_N'],grip_free=int(free),cover_deg=float(np.rad2deg(hs['latch_angle'])),
        lift_four_fraction=float(np.mean([np.all(w['grip_N']>.05) for w in lift])),
        max_bend_rad=max(w['bend_rad'] for w in f),peak_pen_mm=max(w['penetration_mm'] for w in f),
        held_pen_mm=max(w['penetration_mm'] for w in end),
        peak100_N=max(w['contact_N'] for w in f if w['attempt']>0),
        peak1000_N=float(np.nanmax([*t.load_1khz,rs['contact_N']])),steps=t.n)
def run(job):
    group,seed,mode,y,z=job
    p=path(job)
    if p.with_suffix('.json').exists():
        row=json.loads(p.with_suffix('.json').read_text(encoding='utf8'))
        assert row['sha256']==sha(p) and row['lock']==sha(LOCK)
        return row
    t=Trial(rig(mode),seed,mode,bias_um=(y,z))
    t.run()
    assert not any(w.number for w in t.d.warning) and abs(t.d.time-t.n*.001)<1.e-8 and np.all(np.isfinite(t.d.qpos))
    row=dict(group=group,seed=seed,mode=mode,y_um=y,z_um=z,**score(t))
    t.save(p)
    row.update(file=p.name,sha256=sha(p),lock=sha(LOCK))
    dump(p.with_suffix('.json'),row)
    return row
def paired_p(d):
    pos=int(sum(d>0));neg=int(sum(d<0));n=pos+neg
    return min(1.,2*sum(math.comb(n,i) for i in range(min(pos,neg)+1))/2**n)
def report(rows):
    table=[];pairs=[];scans=[]
    rng=np.random.default_rng(109450)
    def summary(x):
        total=lambda k:sum(int(r[k]) for r in x)
        series=lambda k:np.array([r[k] for r in x])
        return dict(n=len(x),held=total('held'),retained=total('retained'),both=total('both'),geometry=total('geometry'),
            nominal_held=total('nominal_held'),nominal_retained=total('nominal_retained'),retries=total('retry'),
            held_rate=total('held')/len(x),retained_rate=total('retained')/len(x),three_visible_at_feed=total('three_visible_at_feed'),
            mean_duration_s=series('duration_s').mean(),mean_reads=series('reads').mean(),
            mean_peak100_N=series('peak100_N').mean(),mean_peak1000_N=series('peak1000_N').mean(),
            max_peak1000_N=series('peak1000_N').max(),max_pen_mm=series('peak_pen_mm').max(),
            min_lift_four_fraction=series('lift_four_fraction').min(),grip_free=total('grip_free'))
    for group in [*SETS,'all']:
        pick=lambda mode:[r for r in rows if r['mode']==mode and (group==r['group'] or (group=='all' and r['group']!='scan'))]
        n=len(pick('servo'));sample=rng.integers(n,size=(10000,n))
        for mode in MODES:table.append(dict(group=group,mode=mode,**summary(pick(mode))))
        for a,b in [('servo','legacy'),('servo','single'),('wide','legacy')]:
            for k in ('held','retained','both','duration_s','peak1000_N','reads'):
                assert [r['seed'] for r in pick(a)]==[r['seed'] for r in pick(b)]
                d=np.array([s[k]-r[k] for s,r in zip(pick(a),pick(b))])
                lo,hi=np.percentile(d[sample].mean(1),[2.5,97.5])
                pairs.append(dict(group=group,a=a,b=b,metric=k,delta=d.mean(),lo95=lo,hi95=hi,
                    positive=int(sum(d>0)),negative=int(sum(d<0)),p=paired_p(d) if k in ('held','retained','both') else None))
    for y,z in BIASES:
        scans.append(dict(y_um=y,z_um=z,**summary([r for r in rows if r['group']=='scan' and r['y_um']==y and r['z_um']==z])))
    write(OUT/'episodes.csv',rows);write(OUT/'performance.csv',table);write(OUT/'paired.csv',pairs);write(OUT/'scan.csv',scans)
    dump(OUT/'summary.json',dict(lock=sha(LOCK),total=len(rows),main=table,paired=pairs,scan=scans))
def go(workers):
    verify();TR.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter();rows=[]
    with ProcessPoolExecutor(workers) as pool:
        for i,r in enumerate(pool.map(run,JOBS),1):
            rows.append(r)
            if i%4==0 or i==len(JOBS):print(i,'/',len(JOBS),round(time.perf_counter()-start,2),r['file'],flush=True)
    verify();report(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['lock','verify','run'])
    p.add_argument('--workers',type=int,default=5)
    a=p.parse_args()
    if a.action=='lock':
        assert not LOCK.exists() and not TR.exists()
        dump(LOCK,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),spec=spec()))
    elif a.action=='verify':verify()
    else:go(a.workers)
    print('Lock',sha(LOCK))
