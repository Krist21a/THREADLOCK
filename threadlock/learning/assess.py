"""Run validation once, then evaluate fixed policies on paired fresh banks."""
from train import *

def models(folder):
    policies={}; worlds=[]
    for seed in SEEDS:
        d=folder/str(seed)
        wm=net(DIM+3,3); pi=Policy()
        wm.load_state_dict(torch.load(d/'world.pt',map_location='cpu',weights_only=True))
        pi.load_state_dict(torch.load(d/'c31.pt',map_location='cpu',weights_only=True)['model'])
        worlds.append(wm.eval()); policies[seed]=pi.eval()
    return worlds,policies

@torch.no_grad()
def forecast(obs,worlds):
    n=len(obs)
    inputs=torch.cat([ft(obs).repeat_interleave(3,0),torch.eye(3).repeat(n,1)],1)
    out=torch.stack([m(inputs).reshape(n,3,3) for m in worlds])
    prob=out[:,:,:,0].sigmoid()
    # Channels 0/1 are mean and sample SD of success probability.
    return torch.stack((prob.mean(0),prob.std(0),out[:,:,:,1].mean(0),out[:,:,:,2].mean(0)),2).numpy()

def run(name,key,n,shift,fixed,worlds=None,policies=None,path=None,sub=5):
    b=Batch(key,n,shift,sub)
    intervention=np.full(n,-1)
    masked=np.zeros(n)
    raw={k:[] for k in ('obs','act','live','reward','pullback_m','forecast','runtime_ns')}
    for t in range(H):
        live=~b.ended
        x=b.obs()
        pred=None
        t0=time.perf_counter_ns()
        if name=='fixed':
            a=np.full(n,WAIT if t<fixed else FREE)
        elif name in ('threshold','probe_rule'):
            a=rule(x,name=='probe_rule')
        elif name.startswith('ppo') or name.startswith('bc'):
            model=policies[int(name.split('_')[1])]
            with torch.no_grad():
                logits=model(ft(x))[0] if name.startswith('ppo') else model.bc(ft(x))
                a=logits.argmax(1).numpy()
        else:
            pred=forecast(x,worlds)
            # Risk penalty is model disagreement, not a calibrated bound.
            risk=pred[:,:,0]-pred[:,:,1]
            if name=='wm':
                a=np.where(risk[:,FREE]>=.88,FREE,WAIT)
            else:
                # Trigger one of three equal-duration interventions from
                # exactly the same history. Only the final decision can differ.
                ready=(risk[:,WAIT]>=.63)&(x[:,-8]>.5)
                trigger=(intervention<0)&live&(ready|(t==H-2))
                decide=(intervention==t-1)&(intervention>=0)
                intervention[trigger]=t
                probe=trigger & (name!='wait_equal')
                if name=='select':
                    probe&=(risk[:,FREE]<.96)
                a=np.where(probe,PROBE,WAIT)
                masked[trigger]=risk[trigger,PROBE]
                score=masked if name=='mask' else risk[:,FREE]
                a[decide]=np.where(score[decide]>=.88,FREE,REJECT)
        elapsed=time.perf_counter_ns()-t0
        reward,done=b.step(a)
        values=(x,a,live,reward,b.x.copy(),pred if pred is not None else np.zeros((n,0)),elapsed)
        for k,v in zip(raw,values):
            raw[k].append(v)
    z={k:np.stack(v) for k,v in raw.items()}
    assert b.ended.all() and np.all(b.when>=0)
    utility=z['reward'].sum(0)
    out=dict(passed=b.passed.astype(int),unsafe=(b.released&~b.passed).astype(int),
        rejected=(~b.released).astype(int),probes=b.probes,probe_slide_um=1e6*b.slide_probe,
        decision_ms=b.when*50,utility=utility,depth_mm=1000*(b.depth0-b.x),
        onset_ms=b.start*1e3,shallow=b.shallow.astype(int),weak=b.weak.astype(int),gap=b.gap.astype(int),
        applied_load_mN=b.pressure*1e3,trigger_slot=intervention)
    if path is not None:
        np.savez_compressed(path,**z,**out,bank=key,shift=shift,substeps=sub)
    return out,float(np.median(z['runtime_ns'])*1e-6)

def compare(a,b,seed):
    # One row per physical initial state, never one row per model seed.
    d=a.astype(float)-b.astype(float)
    rng=np.random.default_rng(seed)
    boots=np.concatenate([rng.choice(d,(500,len(d))).mean(1) for _ in range(20)])
    lo,hi=np.quantile(boots,[.025,.975])
    return dict(delta=d.mean(),lo95=lo,hi95=hi,above=int((d>0).sum()),below=int((d<0).sum()),ties=int((d==0).sum()))

def verify_triples(path):
    # Matched interventions must share observations and action histories
    # until the trigger. Masked and visible trials take the same probe.
    keep=('obs','act','live','trigger_slot')
    def read(name):
        with np.load(path/f'{name}.npz') as z:
            return {k:z[k] for k in keep}
    a=read('probe')
    for method in ['mask','wait_equal','select']:
        c=read(method)
        tr=a['trigger_slot']
        assert np.array_equal(c['trigger_slot'],tr) and (tr>=0).all()
        t=np.arange(H)[:,None]
        assert np.array_equal(a['obs'][t<=tr],c['obs'][t<=tr])
        assert np.array_equal(a['act'][t<tr],c['act'][t<tr])
        assert np.array_equal(a['live'],c['live'])
        if method=='mask':
            assert np.array_equal(a['act'][t<=tr],c['act'][t<=tr])
            assert np.array_equal(a['obs'][a['live']],c['obs'][a['live']])

def prediction_test(key,n,shift,worlds,path):
    b=Batch(key,n,shift)
    for i in range(11):
        b.step(np.full(n,WAIT))
    p=forecast(b.obs(),worlds)
    truth=[]; rows=[]
    for action in [WAIT,PROBE,FREE]:
        c=b.clone()
        if action!=FREE:c.step(np.full(n,action))
        c.step(np.full(n,FREE))
        truth.append(np.stack((c.passed,c.proof_min*1000,c.pressure*1000),1))
        rows.append(dict(action=action,n=n,mean_prediction=p[:,action,0].mean(),actual_rate=c.passed.mean(),
            brier=np.mean((p[:,action,0]-c.passed)**2),
            depth_mae_mm=np.mean(abs(p[:,action,2]*.30+3.20-c.proof_min*1000)),
            load_mae_mN=np.mean(abs(p[:,action,3]*200-c.pressure*1000))))
    np.savez_compressed(path/'prediction.npz',obs=b.obs(),forecast=p,truth=np.stack(truth,1),bank=key)
    table(path/'prediction.csv',rows)

def main(runpath,evaluation):
    check()
    evaluation.mkdir()
    worlds,policies=models(runpath)
    grid=[]
    for i in range(6,H):
        z,_=run('fixed',23126,768,False,i)
        grid.append(dict(slot=i,ms=i*50,utility=z['utility'].mean(),passed=z['passed'].mean(),unsafe=z['unsafe'].mean()))
    fixed=max(grid,key=lambda x:x['utility'])['slot']
    table(evaluation/'validation.csv',grid)
    print('fixed slot',fixed,flush=True)
    methods=['fixed','threshold','probe_rule','wm','wait_equal','probe','mask','select']+[
        f'{mode}_{s}' for s in SEEDS for mode in ['bc','ppo']]
    for key,label,shift in [(650131,'iid',False),(650137,'shift',True)]:
        n=768
        path=evaluation/label;path.mkdir()
        raw={}; counts=[]; rows=[]
        for m in methods:
            r,ms=run(m,key,n,shift,fixed,worlds,policies,path/f'{m}.npz')
            raw[m]=r
            for i in range(n):
                rows.append(dict(method=m,bank=key,case=i,**{k:v[i] for k,v in r.items()}))
            counts.append(dict(method=m,n=n,**{k:r[k].sum() for k in ('passed','unsafe','rejected')},
                **{f'mean_{k}':r[k].mean() for k in ('utility','probes','probe_slide_um','decision_ms')},median_batch_ms=ms))
            assert np.all(r['passed']+r['unsafe']+r['rejected']==1)
        table(path/'episodes.csv',rows)
        table(path/'summary.csv',counts)
        verify_triples(path)
        prediction_test(key,n,shift,worlds,path)
        for mode in ['bc','ppo']:
            raw[mode]={k:np.stack([raw[f'{mode}_{s}'][k] for s in SEEDS]).mean(0) for k in raw['fixed']}
        pairs=[]
        for a,b in [('ppo','bc'),('ppo','threshold'),('ppo','fixed'),('ppo','probe_rule'),('wm','threshold'),
                    ('select','wm'),('probe','mask'),('probe','wait_equal'),('select','probe')]:
            for k in ('utility','passed','unsafe','rejected'):
                pairs.append(dict(A=a,B=b,metric=k,**compare(raw[a][k],raw[b][k],18218)))
        table(path/'paired.csv',pairs)
        # A finer backward-Euler step changes only the plant, not decisions per second.
        stability=[]
        for method in ('threshold','probe','ppo_113','fixed'):
            rf,_=run(method,key,n,shift,fixed,worlds,policies,path/f'fine_{method}.npz',sub=10)
            rc=raw[method]
            stability.append(dict(method=method,coarse_pass=rc['passed'].sum(),fine_pass=rf['passed'].sum(),
                different_pass=int((rc['passed']!=rf['passed']).sum()),different_unsafe=int((rc['unsafe']!=rf['unsafe']).sum()),
                mean_abs_depth_shift_mm=np.abs(rc['depth_mm']-rf['depth_mm']).mean()))
        table(path/'sensitivity.csv',stability)
        print(label,[(r['method'],r['passed'],r['unsafe']) for r in counts],flush=True)
    dump(evaluation/'evaluation.json',dict(fixed_slot=fixed,lock=sha(ROOT/'lock.json'),
        files={str(p.relative_to(evaluation)):sha(p) for p in sorted(evaluation.rglob('*')) if p.is_file()}))

if __name__=='__main__':
    main(ROOT/sys.argv[1],ROOT/sys.argv[2])
