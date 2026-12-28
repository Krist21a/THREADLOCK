"""Read-only cross-check. Run with the simulation interpreter, without -O."""
import sys,csv,json,hashlib
from pathlib import Path,PureWindowsPath
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from fullcycle import identity,HLOCK,hook_model
import numpy as np
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def verify():
    if not __debug__:raise ValueError('Use regular Python. Assertions are required.')
    assert identity()==read(HLOCK)['data']
    counts=0
    locks=read(R/'protocols/extensions.json')
    for lock in locks.values():
        for path,expected in lock['inputs'].items():
            actual=locks[path]['source_sha256'] if path in locks else digest(R/path)
            assert expected==actual,path
            counts+=1
    catalog=read(R/'trajectories/catalog.json')
    packaged=0
    for path,expected in catalog.items():
        if (R/path).is_file():
            assert digest(R/path)==expected,path
            packaged+=1
    assert packaged>=7
    m=hook_model()
    assert m.nu==31
    for name in ['cover_hinge','shoe_slide']:
        assert all(m.actuator_trnid[:,0]!=m.joint(name).id)
    sidecars=0
    for p in sorted((R/'trajectories').glob('*.json'))+sorted((R/'results').glob('W*.json')):
        record=read(p)
        if 'sha256' not in record:continue
        assert catalog[f'trajectories/{p.stem}.npz']==record['sha256'],p
        sidecars+=1
    trials=list(csv.DictReader((R/'results/P1.csv').open(encoding='utf-8-sig')))
    assert len(trials)==60 and len(set(i['seed'] for i in trials))==20
    for mode,n in [('fixed',20),('active',20),('late',0)]:
        cases=[i for i in trials if i['mode']==mode]
        assert len(cases)==20 and sum(int(i['passed']) for i in cases)==n
        assert sum(int(i['passed']) and float(i['peak_any_um'])<=40 for i in cases)==(2 if n else 0)
    for f in ['H02','W01','P1_29010_fixed','P1_29010_late','W5_51801']:
        replay=read(R/'audit'/f'{f}_replay.json')
        assert digest(R/'trajectories'/f'{f}.npz')==replay['sha256'] and max(replay['max_error'].values())<1e-8
    media=read(R/'media/validation.json')
    media['F_rework.mp4']=read(R/'media/F_validation.json')
    for f,meta in media.items():
        p=R/'media'/f
        assert digest(p)==meta['sha256'] and digest(p.with_suffix('.csv'))==meta['csv_sha256']
    for f in ['legacy_after','legacy_final']:
        r=read(R/'audit'/(f+'.json'))
        assert not r['changed'] and r['files']==15637
    for key,n,good,strict in [('W3',8,8,0),('W4',4,3,3),('W5',4,4,4)]:
        rows=list(csv.DictReader((R/'results'/(key+'.csv')).open(encoding='utf-8-sig')))
        if key=='W5':rows=[x for x in rows if x['trial']!='W5_7802']
        assert len(rows)==n and sum(int(x['passed']) for x in rows)==good
        assert sum(int(x['all40']) for x in rows)==strict
        for x in rows:
            path=R/'trajectories'/(x['trial']+'.npz')
            assert 'trajectories/'+path.name in catalog
            if not path.is_file():continue
            with np.load(path) as pack:
                assert abs(max(pack['dense'][:,14])*1000-float(x['total_peak_um']))<1e-8
    v=read(R/'cinema/checks/THREADLOCK_G-verification.json')
    for filename,expected in v['sha256'].items():
        assert digest(R/'cinema'/filename)==expected,filename
    assert read(R/'cinema/checks/replay.json')['H02_sha256']==digest(R/'trajectories/H02.npz')
    with (R/'cinema/frames.csv').open(encoding='utf-8-sig') as fp:
        rows=list(csv.DictReader(fp))
    assert len(rows)==768 and rows[0]['step']=='0' and rows[-1]['step']=='24940'
    assert all(int(r['frame'])==i+1 and (i==0 or int(r['step'])>int(rows[i-1]['step'])) for i,r in enumerate(rows))
    print('PASS: P1, H3,',counts,'extension inputs, 31 actuators,',packaged,'packaged arrays,',sidecars,'metadata rows vs catalog, 5 replay reports, A-G and silent G.')
if __name__=='__main__':verify()
