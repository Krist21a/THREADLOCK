"""Paired end-to-end MuJoCo experiments, forked at the command before first release."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from collections import Counter
import csv,json,hashlib,time,datetime,argparse,math
import numpy as np, mujoco as mj
from closing import Rig,build,Trial,ROOT,MODES,DT,snapshot,restored,close_cycle,VENDOR
OUT=ROOT/'results';TR=OUT/'traces';LOCK=ROOT/'freeze.json'
SEEDS=[s for j in range(12) for s in (3500+j,7100+j)]
FINE=SEEDS[:8]
def jobs(seed):
    return [(k,2) for k in MODES]+([('active',1),('active',4),('late',4)] if seed in FINE else [])
def group(seed):return 'regular' if seed<5000 else 'stress'
def stem(seed,mode,factor):return f'{seed}_{mode}'+('' if factor==2 else f'_f{factor}')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,obj):
    Path(p).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False,default=lambda x:x.item()),encoding='utf8')
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(path,rows):
    with Path(path).open('w',encoding='utf-8-sig',newline='') as f:
        c=csv.DictWriter(f,fieldnames=list(rows[0]));c.writeheader();c.writerows(rows)
def spec():
    for name,val in read(VENDOR/'source.json')['files'].items():assert sha(VENDOR/name)==val['sha256']
    return dict(files={s:sha(ROOT/s) for s in ['cell.py','procedure.py','closing.py','benchmark.py','protocol.md']},
        vendor=sha(VENDOR/'source.json'),numpy=np.__version__,mujoco=mj.__version__,
        branches=[[seed,*job] for seed in SEEDS for job in jobs(seed)])
def verify():assert spec()==read(LOCK)['spec']
def score(t):
    frame=t.frames
    def window(phase):return [r for r in frame if r['phase']==phase]
    h=frame[t.hold-10:t.hold+1];pre=window('drive_off')[-21:]
    torque=window('proof_torque');tail=window('proof_pull')[-10:];end=frame[-21:]
    handsfree=pre+torque+window('proof_rest')+window('proof_pull')+window('recovery')
    assert len(h)==11 and len(pre)==len(end)==21 and len(torque)==len(tail)==10
    assert all(i['detached'] and i['drive_Nm']==0 for i in handsfree)
    def lo(w,k):return float(min(v[k] for v in w))
    def hi(w,k):return float(max(v[k] for v in w))
    def reason(w,depth):
        if lo(w,'depth')<depth:return 'shallow'
        if hi(w,'max_depth')>3.56:return 'overtravel'
        if lo(w,'channel_mm')<-.010:return 'clearance'
        if hi(w,'penetration_mm')>.040:return 'penetration'
        if depth==3.20 and max(i['grip_N'].max() for i in w)>.0001:return 'jaw'
        return 'ok'
    angle=lambda w:float(np.rad2deg(max(abs(i['latch_angle']) for i in w)))
    hr=reason(h,3.30)
    if hr=='ok' and not (95<=np.rad2deg(lo(h,'latch_angle')) and angle(h)<=110):hr='open_angle'
    if hr=='ok' and sum(r['stop_N']>=.010 for r in h)<8:hr='backstop'
    pr=reason(pre,3.20);er=reason(end,3.20);wr=reason(handsfree,3.20)
    press=lo(handsfree,'pressure_N');deg=angle(handsfree);traction=lo(tail,'pull_N')
    locked=deg<=2. and press>=.04
    fail=next((x for x in [f'held_{hr}' if hr!='ok' else '',
        f'free_{pr}' if pr!='ok' else '', 'angle' if deg>2. else '',
        'contact' if press<.04 else '',f'proof_{wr}' if wr!='ok' else '',
        'traction' if traction<.035 else ''] if x),'ok')
    drops=np.array([h[-1]['depth']-i['depth'] for i in end])
    z=frame[t.hold:];pos=np.array([i['depth'] for i in z])
    r=dict(held=int(hr=='ok'),free=int(pr=='ok'),latched=int(locked),
        retained=int(er=='ok'),continuous=int(wr=='ok'),passed=int(fail=='ok'),
        failure=fail,held_cause=hr,free_cause=pr,proof_cause=wr,end_cause=er,
        held_mm=h[-1]['depth'],free_mm=pre[-1]['depth'],loaded_mm=tail[-1]['depth'],
        end_mm=end[-1]['depth'],min_depth_mm=lo(handsfree,'depth'),end_loss_um=drops[-1]*1000,
        min_clearance_um=lo(handsfree,'channel_mm')*1000,max_pen_um=hi(handsfree,'penetration_mm')*1000,
        transition_pen_um=hi(z,'penetration_mm')*1000,peak_post_N=np.max(t.load_1khz[t.hold*10:]),
        max_open_deg=deg,drive_off_deg=angle(pre),torque_deg=angle(torque),end_deg=angle(end),
        min_pressure_N=press,max_pressure_N=hi(handsfree,'pressure_N'),end_pressure_N=end[-1]['pressure_N'],
        min_loaded_N=traction,peak_loaded_N=hi(tail,'pull_N'),max_jaw_N=max(i['grip_N'].max() for i in handsfree),
        max_pull_slip_um=1000*(window('proof_rest')[-1]['depth']-lo(window('proof_pull'),'depth')),
        transition_max_loss_um=1000*np.max(-np.diff(pos)),worst_phase=z[1+int(np.argmax(-np.diff(pos)))]['phase'],
        avg_pressure_N=np.mean([u['pressure_N'] for u in handsfree]),
        release_impulse_Ns=.01*sum(sum(i['grip_N'][2:]) for i in z if i['phase'] in ('unload','release_lead')),
        retries=int(t.retried),hold_sample=t.hold,seconds=round(t.d.time,3),steps=len(t.external))
    assert bool(r['passed'])==bool(r['held'] and r['continuous'] and locked and traction>=.035)
    return r
R=None
def rig():
    global R
    if R is None:R=Rig(build())
    R.m.opt.timestep=DT
    return R
def simulate(seed):
    lock=sha(LOCK);prefix=TR/f'{seed}_prefix.npz'
    def target(mode,f):return TR/(stem(seed,mode,f)+'.npz')
    def cached(mode,f):return target(mode,f).with_suffix('.json').exists()
    if all(cached(m,f) for m,f in jobs(seed)):return seed
    r=rig();t=Trial(r,seed,'servo');t.prefix()
    info=snapshot(t)
    if prefix.exists():
        with np.load(prefix) as z:assert np.array_equal(z['state'],info['state'])
    else:np.savez_compressed(prefix,**info)
    prefix_digest=sha(prefix)
    for mode,f in jobs(seed):
        if cached(mode,f):continue
        z=restored(t,info,f);close_cycle(z,mode)
        assert not any(w.number for w in z.d.warning)
        assert abs(z.d.time-z.n*DT)<1e-8 and np.isfinite(z.d.qpos).all()
        assert len(z.external)==t.hold*10+2240*f
        p=target(mode,f)
        row=dict(seed=seed,group=group(seed),mode=mode,factor=f,dt_ms=1./f,**score(z))
        z.save(p)
        row.update(file=p.name,sha256=sha(p),prefix_sha256=prefix_digest,lock=lock)
        dump(p.with_suffix('.json'),row)
    return seed
def pct(a,b):
    d=np.array(a)-np.array(b);n=len(d)
    positive=int(sum(d>0));negative=int(sum(d<0));m=positive+negative
    p=min(1.,2*sum(math.comb(m,i) for i in range(min(positive,negative)+1))/2**m)
    draws=np.random.default_rng(235).integers(0,n,(20000,n))
    ci=np.percentile(d[draws].mean(1),[2.5,97.5])
    return dict(n=n,delta=d.mean(),positive=positive,negative=negative,tie=n-m,p=p,lo95=ci[0],hi95=ci[1])
def report():
    verify();rows=[];lock=sha(LOCK)
    for seed in SEEDS:
        h=sha(TR/f'{seed}_prefix.npz')
        for m,f in jobs(seed):
            p=TR/(stem(seed,m,f)+'.npz');r=read(p.with_suffix('.json'))
            assert r['lock']==lock and r['sha256']==sha(p) and r['prefix_sha256']==h
            assert [seed,m,f]==[r['seed'],r['mode'],r['factor']]
            rows.append(r)
    perf=[];pair=[];sense=[]
    def totals(x):
        keys=['held','free','latched','retained','continuous','passed']
        q=dict(n=len(x),**{k:sum(r[k] for r in x) for k in keys})
        for key in ['end_loss_um','min_clearance_um','transition_pen_um','max_open_deg','avg_pressure_N','min_loaded_N','peak_post_N']:
            a=[r[key] for r in x]
            q['median_'+key]=np.median(a);q['mean_'+key]=np.mean(a)
        q['failures']=json.dumps(dict(Counter(r['failure'] for r in x if not r['passed'])),sort_keys=True)
        return q
    for g in ('all','regular','stress'):
        get=lambda m:[r for r in rows if r['mode']==m and r['factor']==2 and (g=='all' or r['group']==g)]
        a=get('active')
        for m in MODES:
            b=get(m);assert [r['seed'] for r in a]==[r['seed'] for r in b]
            perf.append(dict(group=g,mode=m,**totals(b)))
            if m!='active':
                for key in ['passed','free','continuous','latched','retained','end_loss_um']:
                    pair.append(dict(group=g,baseline=m,metric=key,**pct([r[key] for r in a],[r[key] for r in b])))
    for mode,factor in (('active',1),('active',2),('active',4),('late',2),('late',4)):
        cases=[r for r in rows if r['mode']==mode and r['factor']==factor and r['seed'] in FINE]
        sense.append(dict(mode=mode,dt_ms=1./factor,**totals(cases),success_ids=' '.join(str(r['seed']) for r in cases if r['passed'])))
    write(OUT/'episodes.csv',rows);write(OUT/'performance.csv',perf);write(OUT/'paired.csv',pair);write(OUT/'sensitivity.csv',sense)
    dump(OUT/'summary.json',dict(n=len(rows),lock=lock,steps=sum(x['steps'] for x in rows),performance=perf,paired=pair,sensitivity=sense))
    for r in perf[:len(MODES)]:print(r['mode'],r['held'],r['free'],r['latched'],r['retained'],r['passed'],r['failures'])
def go(workers):
    verify();TR.mkdir(parents=True,exist_ok=True);st=time.perf_counter()
    with ProcessPoolExecutor(workers) as pool:
        for i,seed in enumerate(pool.map(simulate,SEEDS)):print(i+1,seed,round(time.perf_counter()-st,2),flush=True)
    report()
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('action',choices=('lock','verify','run','report'))
    ap.add_argument('--workers',type=int,default=3)
    a=ap.parse_args()
    if a.action=='lock':
        assert not LOCK.exists() and not TR.exists()
        dump(LOCK,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),spec=spec()))
    elif a.action=='verify':verify()
    elif a.action=='run':go(a.workers)
    else:report()
    print('Lock',sha(LOCK))
