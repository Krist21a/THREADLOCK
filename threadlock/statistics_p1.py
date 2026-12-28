"""Report locked observations and complementary full-cycle audits."""
from paired import *
from scipy.stats import binomtest
def groups(l):return {v:sum(x==v for x in l) for v in sorted(set(l))}
def dump(path,rows):
 with (ROOT/'results'/path).open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def result():
 check()
 rows=[];checks=[]
 for s in SEEDS:
    base=None
    for mode in METHODS:
        f=ROOT/'trajectories'/f'P1_{s}_{mode}.json'
        j=json.loads(f.read_text())
        assert j['protocol']==sha(LOCK) and j['sha256']==sha(f.with_suffix('.npz'))
        z=np.load(f.with_suffix('.npz'));h=int(z['hold_idx'])
        q=z['qpos'][:h+1];v=z['qvel'][:h+1]
        if base is None:base=(q,v)
        assert np.array_equal(q,base[0]) and np.array_equal(v,base[1])
        r=j['score'];d=z['dense'];mask=(d[:,7]>.001);id0=np.flatnonzero(mask)
        grip=z['grip_N'][:,2:].min(axis=1)
        times=z['t'];ii=np.logical_and(times>=d[id0[0],0],times<=d[id0[-1],0])
        n=len(z['t']);assert len(d)==(n-1)*20
        checks.append(dict(seed=s,mode=mode,contact_start=d[id0[0],0],contact_end=d[id0[-1],0],
            min_pinch_during_contact_100Hz_N=grip[ii].min(),work_mJ=np.dot(d[:,2],d[:,9])*.5,
            any_pen_lt40um=int(r['peak_any_um']<=40),peak_contact_N=d[:,7].max(),post_shoe_ok=int(r['min_dense_pressure_N']>=.04),steps=len(d)))
        corner=z['corner_mm'][:,:,0];err=abs(corner.min(1)-z['depth']).max()
        assert err<1e-10 and abs(r['cover_work_mJ']-checks[-1]['work_mJ'])<1e-10
        rows.append(r)
 dump('P1.csv',rows);dump('P1_audit.csv',checks)
 dev=[]
 for f in sorted((ROOT/'trajectories').glob('D_*.json')):
    j=json.loads(f.read_text())
    # D controls are reported separately. Their NPZ files belong to the full local archive.
    package=f.with_suffix('.npz')
    checksum=sha(package) if package.is_file() else json.loads((ROOT/'trajectories/catalog.json').read_text())['trajectories/'+package.name]
    assert checksum==j['sha256']
    dev.append(dict(id=f.stem,**j['score']))
 dump('controls.csv',dev)
 out={};y={};rng=np.random.default_rng(53317)
 idx=np.hstack([rng.integers(0,10,(20000,10))*2,rng.integers(0,10,(20000,10))*2+1])
 for mode in METHODS:
    group=[r for r in rows if r['mode']==mode];z=[r for r in checks if r['mode']==mode]
    assert len(group)==20
    x=y[mode]=np.array([r['passed'] for r in group]);ci=binomtest(x.sum(),len(x)).proportion_ci(method='wilson')
    out[mode]=dict(pass_n=int(x.sum()),n=len(x),wilson=[ci.low,ci.high],reasons=groups([r['reason'] for r in group]),
      family_success=[int(x[::2].sum()),int(x[1::2].sum())],strict_all_contacts_40um=sum(int(t['any_pen_lt40um'] and g['passed']) for t,g in zip(z,group)),
      min_dual_force_samples=min(t['min_pinch_during_contact_100Hz_N'] for t in z),
      medians={k:np.median([r[k] for r in group]) for k in ('held_mm','end_mm','backslide_mm','pressure_N','peak_grip_N','peak_tool_N','cover_work_mJ','jaw_roller_ms','shoe_jaw_ms','arm_work_J','peak_any_um','seconds')},
      worst={k:max(r[k] for r in group) for k in ('peak_grip_N','peak_tool_N','peak_any_um','peak_socket_um','max_free_socket_um','robot_contacts')})
 for a,b in [('fixed','late'),('active','fixed')]:
    delta=y[a]-y[b];w=int(sum(delta>0));l=int(sum(delta<0))
    dx=np.array([r['backslide_mm'] for r in rows if r['mode']==a])-np.array([r['backslide_mm'] for r in rows if r['mode']==b])
    out[a+'-'+b]=dict(wins=w,losses=l,ties=20-w-l,p=binomtest(w,w+l).pvalue if w+l else 1.,difference=delta.mean(),paired95=np.quantile(delta[idx].mean(1),[.025,.975]).tolist(),mean_backslide_difference=dx.mean(),paired95_mm=np.quantile(dx[idx].mean(1),[.025,.975]).tolist())
 (ROOT/'results/P1.json').write_text(json.dumps(out,indent=2,default=lambda v:v.item()))
 print(json.dumps(out,indent=1,default=lambda v:v.item()))
if __name__=='__main__':result()
