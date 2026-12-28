"""Independent checks for archived returns, clipped optimization and outcomes."""
from train import *

def verify_fit(folder):
    out=[]
    for seed in SEEDS:
        sf=folder/str(seed)
        def read(k):
            return torch.load(sf/k,weights_only=True,map_location='cpu')['model']
        prev=read('init.pt')
        gae_err=0.; log_err=0.; changes=[]; samples=0; clipping=0
        for j in range(32):
            model=Policy();model.load_state_dict(prev)
            with np.load(sf/f'u{j:02}.npz') as z:
                live=z['live']
                assert np.array_equal(live[1:],~z['done'][:-1])
                assert np.isfinite(z['optimization']).all()
                clipping+=int((z['optimization'][:,5]>0).sum())
                samples+=live.sum()
                with torch.no_grad():
                    actual=model(ft(z['obs'][live]))[0].log_softmax(-1)
                    idx=torch.as_tensor(z['action'][live],dtype=torch.long)
                    lp=actual.gather(1,idx[:,None]).squeeze(1).numpy()
                log_err=max(log_err,np.max(np.abs(z['logp'][live]-lp)))
                v=z['value'].astype(float)
                td=z['reward']+.995*np.vstack((v[1:],np.zeros(len(v.T))))*(~z['done'])-v
                # Explicit discounted sum, not the recursive training calculation.
                td[~live]=0.
                discount=.995*.95
                full=np.stack([(discount**np.arange(H-i))@td[i:] for i in range(H)])
                gae_err=max(gae_err,abs(full-z['gae']).max())
            new=read(f'c{j:02}.pt')
            assert all(torch.equal(new[k],prev[k]) for k in prev if k.startswith('bc.'))
            changes.append(np.sqrt(sum((new[k]-prev[k]).square().sum().item() for k in prev if k.startswith('delta.'))))
            prev=new
        assert log_err<1e-5 and gae_err<1e-5 and min(changes)>0.
        out.append(dict(seed=seed,episodes=32*192,used_steps=samples,max_gae_error=gae_err,
                        max_logp_error=log_err,smallest_actor_update_L2=min(changes),
                        mb_with_clipping=clipping,frozen_bc=True))
    return out

def verify_eval(folder):
    doc=json.loads((folder/'evaluation.json').read_text())
    assert all(sha(folder/p)==ref for p,ref in doc['files'].items())
    out=[]
    for label,bank in [('iid',650131),('shift',650137)]:
        b=Batch(bank,768,label=='shift')
        for p in sorted((folder/label).glob('*.npz')):
            if p.stem=='prediction':continue
            with np.load(p) as z:
                a=z['act'];mask=z['live']
                releases=((a==2)&mask).sum(0)
                probes=((a==1)&mask).sum(0)
                assert np.array_equal(probes,z['probes']) and (releases<=1).all()
                assert np.array_equal(z['rejected'],1-releases)
                passed=releases*(z['depth_mm']>=3.2)*(z['applied_load_mN']>=40)
                assert np.array_equal(passed,z['passed'])
                assert np.array_equal(releases-passed,z['unsafe'])
                utility=passed-3.25*(releases-passed)-.15*(1-releases)-.01*mask.sum(0)-.04*probes
                err=abs(utility-z['utility']).max()
                assert err<1e-5
                # Use the same generated physical parameters and independent
                # per-case scalar integrator, never the vectorized step().
                depth_error=[]
                for i in (0,31,67,101,243,512,760):
                    x=v=0.
                    h=.05/int(z['substeps'])
                    for t,u in enumerate(a[:,i]):
                        if not mask[t,i] or u==REJECT:
                            break
                        for j in range(int(z['substeps'])*(4 if u==FREE else 1)):
                            s=max(0.,min(1.,(.05*t+(j+1)*h-b.start[i])/b.duration[i]))
                            N=b.preload[i]*s*s*(3-2*s)*max(0.,min(1.,(b.depth0[i]-x-.0008)/.0008))
                            dry=N*b.mu[i]+[.1,.003,0.][u]
                            pull=max(0.,(.0025-x)*b.k[i])+[0.,.047,.05][u]
                            v=max(0.,b.mass[i]/h*v+pull-dry)/(b.mass[i]/h+b.drag[i])
                            x+=h*v
                    depth_error.append(abs(z['depth_mm'][i]-1000*(b.depth0[i]-x)))
                assert max(depth_error)<1e-9
                out.append(dict(label=label,method=p.stem,n=len(utility),max_reward_error=err,
                                scalar_cases=len(depth_error),max_scalar_depth_error_mm=max(depth_error)))
    return out

if __name__=='__main__':
    check()
    fit=verify_fit(ROOT/sys.argv[1])
    ev=verify_eval(ROOT/sys.argv[2])
    dump(ROOT/sys.argv[3],dict(fit=fit,evaluation=ev))
    print(fit,len(ev),'tested banks',sum(r['scalar_cases'] for r in ev),'scalar traces')
