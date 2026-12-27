"""Fresh paired L3 validation. Apply a finite-travel tensile disturbance at the tail."""
from benchmark import *
from closing import STATE
HERE=OUT/'routing'
SPEC=ROOT/'routing_lock.json'
NEW=[s for j in range(6) for s in (4600+j,7400+j)]
LEVELS={'heavy':3.,'light':.6}
METHODS=['active','late','fixed']
def setup():
    return dict(original=sha(LOCK),source=sha(Path(__file__)),protocol=sha(ROOT/'routed.md'),
        seeds=NEW,levels=LEVELS,methods=METHODS)
class RoutedTrial(Trial):
    def step(self,cmd):
        if self.stage in ('close_cover','unload','release_lead','dwell'):
            if not hasattr(self,'reference'):
                self.reference=float(self.d.xipos[self.tail,0])
                self.start_time=float(self.d.time)
                assert abs(self.start_time-.01*self.hold-.59)<1.e-8
            tau=self.d.time-self.start_time
            u=max(0.,min(1.,tau/.10,(.75-tau)/.10))
            stroke=.00250*u*u*(3.-2.*u)
            self.pull=min(.011,max(0.,self.k*(float(self.d.xipos[self.tail,0])-self.reference+stroke)))
        elif self.stage=='drive_off':self.pull=0.
        super().step(cmd)
def new_trial(t,info,k):
    m=t.m;m.opt.timestep=DT/2
    z=RoutedTrial(t.r,t.seed,'servo');z.k=k
    mj.mj_setState(m,z.d,info['state'],STATE);mj.mj_forward(m,z.d)
    for key,value in info.items():
        if key!='state':setattr(z,key,value)
    for name in ('jam','viewlog','retried','hold','obs_count','frames','controls','load_1khz','external'):
        x=getattr(t,name);setattr(z,name,x.copy() if isinstance(x,list) else x)
    return z
def filepath(seed,level,mode):return HERE/f'{seed}_{level}_{mode}.npz'
def one(seed):
    assert seed in NEW
    pre=HERE/f'{seed}_prefix.npz'
    if all(filepath(seed,l,m).with_suffix('.json').exists() for l in LEVELS for m in METHODS):return seed
    t=Trial(rig(),seed,'servo');t.prefix();info=snapshot(t)
    if pre.exists():
        with np.load(pre) as z:assert np.array_equal(z['state'],info['state'])
    else:np.savez_compressed(pre,**info)
    for lvl,k in LEVELS.items():
        for m in METHODS:
            p=filepath(seed,lvl,m)
            if p.with_suffix('.json').exists():continue
            z=new_trial(t,info,k);close_cycle(z,m)
            assert not any(w.number for w in z.d.warning)
            assert len(z.external)==z.hold*10+4480 and np.isfinite(z.d.qpos).all()
            route=z.frames[z.hold+60:z.hold+135]
            assert len(route)==75
            ext=np.asarray(z.external)[z.hold*10+1180:z.hold*10+2680,2]
            assert len(ext)==1500 and max(ext)<=.011
            row=dict(seed=seed,group=group(seed),mode=m,level=lvl,factor=2,dt_ms=.5,**score(z),
                route_peak_mN=1000*max(ext),route_mean_mN=1000*np.mean(ext),min_route_mm=min(v['depth'] for v in route),
                last_route_mm=route[-1]['depth'],max_route_open_deg=np.rad2deg(max(v['latch_angle'] for v in route)),
                min_route_contact_N=min(v['pressure_N'] for v in route),file=p.name)
            z.save(p)
            row.update(sha256=sha(p),prefix_sha256=sha(pre),lock=sha(SPEC),L1_lock=sha(LOCK))
            dump(p.with_suffix('.json'),row)
    return seed
def summarize():
    rows=[];summary=[];pairs=[]
    for lvl in LEVELS:
        for m in METHODS:
            for s in NEW:
                p=filepath(s,lvl,m);r=read(p.with_suffix('.json'))
                assert r['prefix_sha256']==sha(HERE/f'{s}_prefix.npz') and r['sha256']==sha(p)
                assert r['lock']==sha(SPEC) and r['L1_lock']==sha(LOCK)
                assert (r['mode'],r['seed'],r['level'])==(m,s,lvl)
                rows.append(r)
        for g in ['all','regular','stress']:
            get=lambda m:[r for r in rows if (r['group']==g or g=='all') and r['level']==lvl and r['mode']==m]
            a=get('active')
            for m in METHODS:
                b=get(m);assert [r['seed'] for r in a]==[r['seed'] for r in b]
                numbers={k:sum(r[k] for r in b) for k in ['held','free','latched','retained','continuous','passed']}
                medians={'median_'+k:np.median([r[k] for r in b]) for k in ['route_peak_mN','route_mean_mN','end_loss_um','min_route_mm','end_mm','peak_post_N']}
                summary.append(dict(group=g,mode=m,level=lvl,n=len(b),**numbers,**medians,
                    failures=json.dumps(dict(Counter(r['failure'] for r in b if not r['passed'])))))
                if m!='active':
                    for key in ('passed','free','retained','end_loss_um'):
                        pairs.append(dict(group=g,level=lvl,baseline=m,metric=key,**pct([r[key] for r in a],[r[key] for r in b])))
    write(OUT/'routed_episodes.csv',rows);write(OUT/'routed_performance.csv',summary);write(OUT/'routed_pairs.csv',pairs)
    dump(OUT/'routed.json',dict(lock=sha(SPEC),n=len(rows),performance=summary,pairs=pairs))
    for r in summary:
        if r['group']=='all':print(r['level'],r['mode'],r['held'],r['free'],r['latched'],r['passed'],r['failures'])
def go(n):
    HERE.mkdir(exist_ok=True)
    start=time.perf_counter()
    with ProcessPoolExecutor(n) as p:
        for i,s in enumerate(p.map(one,NEW),1):print(i,s,round(time.perf_counter()-start,2),flush=True)
    summarize()
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('action',choices=('lock','verify','run','report'))
    args.add_argument('--workers',type=int,default=3)
    a=args.parse_args();verify()
    if a.action=='lock':
        assert not HERE.exists() and not SPEC.exists() and not set(NEW)&set(SEEDS)
        dump(SPEC,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),spec=setup()))
    else:
        assert setup()==read(SPEC)['spec']
        if a.action=='run':go(a.workers)
        elif a.action=='report':summarize()
    print('Routing lock',sha(SPEC))
