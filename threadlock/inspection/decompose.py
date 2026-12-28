"""Exploratory decomposition after I1: remove synthetic glare/dropouts.
Keep the same saved camera visibility, optical noise, angle and policy.
Only the observation generator has access to the physical frame.
"""
from inspect_replay import *
from collections import Counter
def read_rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def main():
    d=HERE/'replay01'
    assert digest()==load(LOCK)['files']
    assert all(sha(d/p)==v for p,v in load(d/'receipt.json')['files'].items())
    signal=read_rows(d/'reads.csv')
    outputs=read_rows(d/'episodes.csv')
    assert len(outputs)==2844
    original={(r['id'],r['window'],r['method']):r for r in outputs if r['case']=='nominal'}
    rows=[]; checks=[]
    for name in sorted({r['id'] for r in signal}):
        file=DATA/f'{name}.npz'
        q=load(file.with_suffix('.json'))['score']
        with np.load(file) as z:
            w=slice(-86,None)
            geom=(z['depth'][w]>=3.2)&(z['max_depth'][w]<=3.56)&(z['channel_mm'][w]>=-.010)&(z['penetration_mm'][w]<=.040)
            held=np.all(abs(np.rad2deg(z['latch_angle'][w]))<=2)&np.all(z['pressure_N'][w]>=.04)
            released=np.max(z['grip_N'][w])<=.0001 and np.max(z['roller_N'][w])<=.0001
            proof=z['pull_N'][z['phase']=='proof_pull'][-10:].min()>=.035
            good=bool(geom.all() and held and released and proof)
            assert good==all(q[k] for k in ('geometry','lock','released','proof'))
            seed=int(z['seed'])
            cfg=(str(z['variant']),int(z['opening']),float(z['dt']),float(z['scale']))
            if cfg not in mem:
                m=rig.build(*cfg);mem[cfg]=(m,mj.MjData(m))
            m,data=mem[cfg];m.body('socket').pos[:]=z['socket_m']
            for wi,window in enumerate(['before','after']):
                samples=[r for r in signal if r['id']==name and r['window']==window]
                assert len(samples)==3
                camera=[];times=[];blocked=0;lost=0
                for j,sample in enumerate(samples):
                    idx=int(sample['frame']);view=int(sample['view'])
                    data.qpos[:]=z['qpos'][idx];mj.mj_forward(m,data)
                    f=data.geom('film18')
                    objs=[f.xpos+f.xmat.reshape(3,3)@[-.003,y,.000151] for y in [-.0062,.0062]]
                    objs.extend(data.geom('fiducial'+str(i)).xpos+[0,0,.000025] for i in range(2))
                    gen=np.random.default_rng([39031,seed,wi,int(j>0),view])
                    angle=np.rad2deg(z['latch_angle'][idx])+gen.normal(0,.25)
                    assert abs(angle-float(sample['angle_deg']))<1e-5
                    pts=[]
                    for k,(obj,v,old) in enumerate(zip(objs,json.loads(sample['ray_clear']),json.loads(sample['observed_x_mm']))):
                        gen.random()
                        new=(obj*1000+gen.normal(0,.018,3))[0] if v else None
                        if v==0:gen.normal(0,.018,3)
                        blocked+=not v
                        lost+=bool(v and old is None)
                        if old is not None:assert abs(old-new)<1.e-9
                        pts.append(new)
                    camera.append((angle,pts));times.append(float(sample['t_s']))
                assert abs(times[1]-times[0]-.05)<1e-8 and times[1]==times[2]
                checks.append(dict(id=name,window=window,seed=seed,occluded=blocked,artificial_missing=lost,good=int(good),duration=times[1]-times[0]))
                for method in METHODS:
                    a=policy(method,*camera)
                    old=original[name,window,method]
                    assert int(old['bad'])==int(not good)
                    rows.append(dict(id=name,series=name.split('_')[0],seed=seed,window=window,case='geometric',method=method,
                        **a,bad=int(not good),false_release=int(a['accept'] and not good),false_quarantine=int(not a['accept'] and good),
                        false_full=int(a['accept'] and not q['passed']),quarantine=1-a['accept']))
    dest=HERE/sys.argv[1] if len(sys.argv)>1 else HERE
    if dest!=HERE:
        assert dest.parent==HERE
        dest.mkdir()
    table(dest/'readout_audit.csv',checks)
    table(dest/'geometric.csv',summary(rows))
    for prefix in ['P1','D_']:
        v=[row for row in checks if row['id'].startswith(prefix)]
        print(prefix,'rays',len(v)*12,'occluded',sum(x['occluded'] for x in v),'artificial',sum(x['artificial_missing'] for x in v))
if __name__=='__main__':
    mem={}; main()

