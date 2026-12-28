"""Offline engineering screen, N mm MPa. Run search first. Holdout reads frozen choices."""
import os
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[k]='1'
from pathlib import Path
import numpy as np
import csv,json,hashlib,sys,itertools
P=Path(__file__).resolve().parent
files=[Path(__file__),P.parent/'cad/geometry.csv',P.parent/'trajectories/P1_29010_fixed.npz',
       P.parent/'physics/reactions.csv']
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def write(file,items):
    with (P/file).open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=items[0]);w.writeheader();w.writerows(items)
def load():
    with files[1].open(encoding='utf-8-sig') as f:
        dims={r['part']:json.loads(r['radius_halfsize_mm']) for r in csv.DictReader(f)}
    with files[3].open(encoding='utf-8-sig') as f:
        resistance=max(float(r['resistance_N']) for r in csv.DictReader(f)
                       if r['seed']=='29010' and r['mode']=='fixed' and r['phase']=='hold')
    with np.load(files[2]) as z:
        d=dict(zip(z['columns'],z['dense'].T))
        force=np.hypot(d['roller_N'],d['tangent_N'])
        i=int(force.argmax())
        F=force[i]
        arm=abs(d['contact_y'][i]-z['socket_m'][1])*1000
        N=z['grip_N'][z['phase']=='sweep',2:].min()
    return dict(F_N=F,arm_mm=arm,grip_N=N,axial_N=resistance,blade_mm=dims['blade'][1]*2,
                diameter_mm=dims['blade'][0]*2,radius_mm=dims['roller'][0],pad_mm=dims['ff_liner'][0]*2,
                rod_mm=dims['stylus'][1]*2,span_mm=dims['roller'][1]*2)
anchor=load()
assert np.allclose(list(anchor.values())[4:],[2.5,.5,.33,8.,4.5,12.3])
# nominal, lower and upper ranges are engineering scenarios, not measured distributions
def sample(seed,n,shift=False):
    rng=np.random.default_rng(seed)
    intervals=[(.75,1.15),(.65,1.),(.85,1.5),(.70,1.05),(.92,1.08),(.65,1.),(.90,1.1)]
    if shift:intervals=[(1.,1.35),(.88,1.),(1.2,2.),(.45,.85),(.78,1.1),(.5,.9),(.80,1.05)]
    return np.array([rng.uniform(a,b,n) for a,b in intervals])
params=['length_mm','diameter_mm','radius_mm','core_GPa','pad_length_mm','mu','command_N']
conditions=['force_factor','eccentricity_fraction','axial_factor','mu_factor','grip_factor','patch_fraction','E_factor']
materials={2.5:(1.25,35.),70.:(2.7,145.),200.:(7.85,260.)}
def assess(x,z):
    l,d,r,E,b,mu,q=x
    rho,sigma=materials[E]
    F=anchor['F_N']*z[0];e=6.15*z[1];pull=anchor['axial_N']*z[2]
    N=q*z[4];area=b*.1*z[5];scale=z[6]
    # stepped shank compliance, full offset conservative bending approximation.
    # s=0 at roller, 7 mm reduced section height, 12.744 mm upper shank
    comp=0.;stress=0.;mass=0.
    for a,h,D in [(0,l,d),(l,7,1.26),(7,19.7436434,3.3)]:
        I=np.pi*D**4/64
        comp+=((h**3-a**3)/3+e**2*(h-a))/(70000*scale*I)
        stress=np.maximum(stress,32*F*np.hypot(h,e)/(np.pi*D**3))
        mass+=2.7*np.pi*(D/2)**2*(h-a)
    core=r if E==2.5 else r-.05
    Ic=np.pi*core**4/4
    deflection=F*(comp+e**3/(3*E*1000*scale*Ic))
    bending=4*F*e/(np.pi*core**3)
    mass+=np.pi*12.3*(core**2*rho+(r**2-core**2)*1.25)+2*1.12*b*1.02*1.3
    pressure=N/area
    reserve=2*mu*z[3]*N-pull
    fab=(l/d<=6) and (d/2<=r+.10) and (core>=.20) and (b<=8.) and (r<=.55)
    reasons=np.stack([np.full(len(F),not fab),deflection>.20,stress>145.,bending>sigma,
                      pressure>1.5,reserve<0],axis=1)
    return dict(F_N=F,e_mm=e,axial_N=pull,area_mm2=area,mass_mg=float(mass),delta_mm=deflection,
                blade_MPa=stress,roller_MPa=bending,pressure_MPa=pressure,reserve_N=reserve),reasons
labels=['fab','delta','blade','roller','pressure','slip']
def stats(x,z):
    a,b=assess(x,z)
    return dict(zip(params,x))|dict(mass_mg=a['mass_mg'],fails=int(b.any(axis=1).sum()),
               worst_delta_mm=a['delta_mm'].max(),peak_pressure_MPa=a['pressure_MPa'].max(),
               min_margin_N=a['reserve_N'].min())|{f'viol_{v}':int(w.sum()) for v,w in zip(labels,b.T)}
def objectives(y):
    return [y[k] for k in ['fails','worst_delta_mm','peak_pressure_MPa','mass_mg']]
def search():
    z=sample(790321,64)
    values=[[1.9,2.5,3.1],[.5,.65,.8,.95],[.33,.40,.48,.55],[2.5,70.,200.],[4.,6.,8.],[.45,.8,1.2],[.30,.45,.55,.7]]
    X=list(itertools.product(*values))
    data=[stats(x,z) for x in X]
    A=np.array([objectives(y) for y in data])
    frontier=[]
    for i in np.lexsort(A.T[::-1]):
        if not frontier or not np.any(np.all(A[frontier]<=A[i],axis=1)):
            frontier.append(i)
    # Strictly prioritize fewer failures, then nearest normalized ideal in the surviving front.
    sub=np.array([i for i in frontier if A[i,0]==A[:,0].min()])
    cost=A[sub,1:]
    dist=np.linalg.norm((cost-cost.min(0))/np.maximum(np.ptp(cost,axis=0),1e-15),axis=1)
    pick=sub[dist.argmin()]
    choices={'P1_assumed':[2.5,.5,.33,2.5,8.,.9669163483429243,float(anchor['grip_N'])],
             'balanced':X[pick],'light':X[sub[cost[:,2].argmin()]],'stiff':X[sub[cost[:,0].argmin()]]}
    write('grid.csv',data)
    write('pareto.csv',[data[j] for j in frontier])
    write('development.csv',[dict(label=k,**stats(x,z)) for k,x in choices.items()])
    lock=dict(anchor=anchor,grid_count=len(X),front_count=len(frontier),best_count=len(sub),chosen=choices,
              test=[['nominal',2908763,128,False],['shift',1740953,128,True]],
              hashes={p.relative_to(P.parent).as_posix():sha(p) for p in files+[P/'grid.csv',P/'pareto.csv']})
    with (P/'selection.json').open('x') as f:json.dump(lock,f,indent=2)
    print(lock)
def test():
    lock=json.loads((P/'selection.json').read_text())
    for name,h in lock['hashes'].items():assert sha(P.parent/name)==h
    summary=[];rows=[]
    for domain,seed,n,shift in lock['test']:
        z=sample(seed,n,shift)
        for label,x in lock['chosen'].items():
            a,b=assess(x,z)
            summary.append(dict(domain=domain,label=label,n=n,**stats(x,z)))
            for i in range(n):
                row=dict(domain=domain,seed=seed,case=i,label=label,passed=int(not b[i].any()))
                row.update(dict(zip(conditions,z[:,i])))
                row.update({k:float(v[i]) for k,v in a.items() if k!='mass_mg'})
                row.update({v:int(w) for v,w in zip(labels,b[i])})
                rows.append(row)
    write('holdout.csv',rows);write('summary.csv',summary)
if __name__=='__main__':
    {'search':search,'test':test}[sys.argv[1]]()
