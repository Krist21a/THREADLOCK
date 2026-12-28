"""One CPU. Run from this directory. All raw rows belong to an episode bank."""
from pathlib import Path
import os
for var in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[var]='1'
os.environ['CUDA_VISIBLE_DEVICES']='-1'
import csv, hashlib, json, sys, time, datetime
import torch
import torch.nn as nn
import torch.nn.functional as F
from transfer import *
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.use_deterministic_algorithms(True)
ROOT=Path(__file__).resolve().parent
SEEDS=(113,317,719)
FROZEN=('transfer.py','train.py','assess.py','protocol.md')
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path,o):
    with path.open('x',encoding='utf-8') as f:
        json.dump(o,f,indent=2,allow_nan=False,default=lambda x:x.item())
def table(path,rows):
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def digest():
    return {f:sha(ROOT/f) for f in FROZEN}
def check():
    assert __debug__
    assert json.loads((ROOT/'lock.json').read_text(encoding='utf-8'))['files']==digest(),'frozen code changed'
def net(n,d):
    return nn.Sequential(nn.Linear(n,48),nn.Tanh(),nn.Linear(48,48),nn.Tanh(),nn.Linear(48,d))
def ft(x):
    return torch.as_tensor(x,dtype=torch.float32)

def trainset(path,n):
    # Use the same noisy histories to compare a counterfactual immediate
    # release, a release after one probe, and a release after a matched wait.
    b=Batch(12041,n)
    rng=np.random.default_rng(12042)
    obs=[]; acts=[]; target=[]; ids=[]; primary=[]
    for j in range(H-1):
        keep=~b.ended
        o=b.obs()
        for a in (FREE,WAIT,PROBE):
            c=b.clone()
            if a!=FREE:
                c.step(np.full(n,a))
            c.step(np.full(n,FREE))
            obs.append(o[keep])
            ids.append(np.stack((np.flatnonzero(keep),np.full(keep.sum(),j)),1))
            acts.append(np.full(keep.sum(),a))
            target.append(np.stack((c.passed[keep],np.clip((c.proof_min[keep]-.00320)/.0003,-4,2),
                                     c.pressure[keep]/.20),1).astype(np.float32))
        # 40% of parent scenes never probe prior to the sampled action.
        now=np.where((rng.random(n)<.16)&(np.arange(n)%5>=2)&(o[:,-8]>.36),PROBE,WAIT)
        primary.append(now)
        b.step(now)
    X=np.concatenate(obs); A=np.concatenate(acts); Y=np.concatenate(target)
    np.savez_compressed(path/'counterfactuals.npz',obs=X,actions=A,targets=Y,case_slot=np.concatenate(ids),parent_actions=primary)
    demo=Batch(12043,n)
    ds=[]; ys=[]; sid=[]
    for j in range(H):
        x=demo.obs()
        a=rule(x)
        live=~demo.ended
        ds.append(x[live]);ys.append(a[live])
        sid.append(np.stack((np.flatnonzero(live),np.full(live.sum(),j)),1))
        demo.step(a)
    U=np.concatenate(ds); V=np.concatenate(ys)
    np.savez_compressed(path/'expert.npz',obs=U,commands=V,case_slot=np.concatenate(sid),
                        passed=demo.passed,released=demo.released)
    return torch.cat([ft(X),F.one_hot(torch.as_tensor(A,dtype=torch.long),3).float()],1),ft(Y),ft(U),torch.as_tensor(V,dtype=torch.long)

def fit(model,x,y,epochs,kind):
    opt=torch.optim.Adam(model.parameters(),lr=.003)
    curve=[]
    for epoch in range(epochs):
        losses=[]
        for block in torch.randperm(len(x)).split(512):
            z=model(x[block]);t=y[block]
            if kind=='bc':
                loss=F.cross_entropy(z,t)
            else:
                loss=F.binary_cross_entropy_with_logits(z[:,0],t[:,0])+.2*F.smooth_l1_loss(z[:,1:],t[:,1:])
            opt.zero_grad();loss.backward();opt.step()
            losses.append(loss.item())
        curve.append(dict(kind=kind,epoch=epoch+1,mean_minibatch_loss=np.mean(losses)))
    return curve

class Policy(nn.Module):
    def __init__(self):
        super().__init__()
        self.bc=net(DIM,4)
        self.delta=net(DIM,4)
        self.value=net(DIM,1)
        nn.init.zeros_(self.delta[-1].weight)
        nn.init.zeros_(self.delta[-1].bias)
    def forward(self,x):
        # BC prior is frozen for every policy-gradient update.
        return .55*self.bc(x).detach()+self.delta(x),self.value(x).squeeze(-1)

def rollout(policy,bank,n):
    b=Batch(bank,n)
    log={k:[] for k in ('obs','live','action','logp','value','reward','done','x_m','load_N','passed')}
    with torch.no_grad():
        for j in range(H):
            x=ft(b.obs())
            alive=~b.ended
            logits,val=policy(x)
            dist=torch.distributions.Categorical(logits=logits)
            a=dist.sample()
            r,done=b.step(a.numpy())
            values=(x.numpy(),alive,a.numpy(),dist.log_prob(a).numpy(),val.numpy(),r,done,b.x.copy(),b.pressure.copy(),b.passed.copy())
            for k,v in zip(log,values):
                log[k].append(v)
    log={k:np.stack(v) for k,v in log.items()}
    adv=np.zeros((H,n),np.float32)
    last=np.zeros(n,np.float32); next_v=np.zeros(n,np.float32)
    for t in reversed(range(H)):
        discount=.995*(~log['done'][t])
        td=log['reward'][t]+discount*next_v-log['value'][t]
        last=adv[t]=(td+.95*discount*last)*log['live'][t]
        next_v=log['value'][t]
    log['gae']=adv;log['returns']=adv+log['value']
    return log,dict(mean_reward=np.mean(log['reward'].sum(0)),episodes=n,live_steps=log['live'].sum(),
                    pass_rate=b.passed.mean(),unsafe_rate=(b.released&~b.passed).mean(),rejection_rate=(~b.released).mean())

def update(model,optim,trace):
    x,a,old,returns,adv=[ft(trace[k][trace['live']]) for k in ('obs','action','logp','returns','gae')]
    adv=(adv-adv.mean())/(adv.std()+1e-8)
    stats=[]
    for epoch in range(4):
        for idx in torch.randperm(len(x)).split(256):
            logits,val=model(x[idx])
            dist=torch.distributions.Categorical(logits=logits)
            ratio=(dist.log_prob(a[idx].long())-old[idx]).exp()
            actor=-torch.minimum(ratio*adv[idx],ratio.clamp(.8,1.2)*adv[idx]).mean()
            critic=(val-returns[idx]).square().mean()
            entropy=dist.entropy().mean()
            loss=actor+.5*critic-.006*entropy
            optim.zero_grad();loss.backward()
            norm=nn.utils.clip_grad_norm_(model.parameters(),.75)
            optim.step()
            stats.append([epoch,actor.item(),critic.item(),entropy.item(),float(norm),
                          ((ratio-1).abs()>.2).float().mean().item(),(ratio-1-ratio.log()).mean().item()])
    return np.asarray(stats)

def checkpoint(path,obj):
    tmp=path.with_suffix('.partial')
    torch.save(obj,tmp)
    tmp.replace(path)

def train(path,small=False):
    path.mkdir()
    start=time.perf_counter()
    X,Y,U,V=trainset(path,80 if small else 1536)
    for rep,seed in enumerate(SEEDS[:1] if small else SEEDS):
        torch.manual_seed(seed)
        folder=path/str(seed);folder.mkdir()
        policy=Policy()
        wm=net(DIM+3,3)
        fitlog=fit(wm,X,Y,2 if small else 10,'wm')
        fitlog+=fit(policy.bc,U,V,2 if small else 16,'bc')
        table(folder/'fit.csv',fitlog)
        checkpoint(folder/'world.pt',wm.state_dict())
        policy.bc.requires_grad_(False)
        opt=torch.optim.Adam([p for p in policy.parameters() if p.requires_grad],lr=.001)
        checkpoint(folder/'init.pt',dict(model=policy.state_dict(),optimizer=opt.state_dict(),rng=torch.get_rng_state()))
        print('fit',seed,len(X),len(U),round(time.perf_counter()-start,2),flush=True)
        continue_ppo(folder,policy,opt,rep,0,small)
    print('elapsed',round(time.perf_counter()-start,2),flush=True)

def continue_ppo(folder,policy,opt,rep,start,small):
    count=2 if small else 32
    n=48 if small else 192
    for u in range(start,count):
        key=14000+100*rep+u
        log,report=rollout(policy,key,n)
        stats=update(policy,opt,log)
        np.savez_compressed(folder/f'u{u:02}.npz',**log,optimization=stats,bank=key)
        dump(folder/f'u{u:02}.json',dict(update=u,bank=key,**report,actor=stats[:,1].mean(),critic=stats[:,2].mean(),
             entropy=stats[:,3].mean(),grad_norm=stats[:,4].mean(),clip_fraction=stats[:,5].mean(),approx_kl=stats[:,6].mean()))
        checkpoint(folder/f'c{u:02}.pt',dict(model=policy.state_dict(),optimizer=opt.state_dict(),
             update=u,rng=torch.get_rng_state()))
        if u%8==7:
            print(folder.name,u,round(report['mean_reward'],4),flush=True)
    table(folder/'ppo.csv',[json.loads((folder/f'u{u:02}.json').read_text()) for u in range(count)])

def resume(path,seed,k,dest):
    rep=SEEDS.index(seed)
    model=Policy()
    state=torch.load(path/str(seed)/f'c{k:02}.pt',weights_only=True,map_location='cpu')
    model.load_state_dict(state['model']);model.bc.requires_grad_(False)
    opt=torch.optim.Adam([p for p in model.parameters() if p.requires_grad],lr=.001)
    opt.load_state_dict(state['optimizer']);torch.set_rng_state(state['rng'])
    dest.mkdir()
    for i in range(k+1):
        (dest/f'u{i:02}.json').write_bytes((path/str(seed)/f'u{i:02}.json').read_bytes())
    continue_ppo(dest,model,opt,rep,k+1,False)

if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='freeze':
        assert all((ROOT/'../research'/p).exists() for p in ('research_gap.md','hypotheses.md','patents.csv','studies.csv'))
        dump(ROOT/'lock.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=digest(),
             prior_gap=sha(ROOT/'../research/research_gap.md'),torch=torch.__version__,numpy=np.__version__,python=sys.version))
    elif cmd=='dev':
        train(ROOT/sys.argv[2],True)
    elif cmd=='train':
        check()
        train(ROOT/sys.argv[2])
    elif cmd=='resume':
        check()
        resume(ROOT/sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),ROOT/sys.argv[5])
    else:
        raise ValueError(cmd)
