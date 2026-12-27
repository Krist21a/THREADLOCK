"""Read-only replication checks. Run from any directory with Python 3.12."""
from pathlib import Path
import sys, os, csv, json, math, hashlib, statistics
BASE = Path(__file__).resolve().parent
DATA = BASE / 'evidence'
sys.dont_write_bytecode = True
if not __debug__:
    raise RuntimeError('Run without -O to enable validation.')

def read(name, **filters):
    with (DATA / (name+'.csv')).open(encoding='utf-8-sig', newline='') as fd:
        return [r for r in csv.DictReader(fd) if all(r[k] == v for k,v in filters.items())]

def flag(x):
    assert x in ('True','False','1','0'), x
    return int(x in ('True','1'))

def paired(rows, group, key, field, expected, n):
    outcomes = {}
    for arm, count in expected.items():
        group_rows = [x for x in rows if x[group]==arm]
        by_id = {r[key]:flag(r[field]) for r in group_rows}
        assert len(group_rows)==len(by_id)==n, arm
        if outcomes:
            assert by_id.keys()==next(iter(outcomes.values())).keys()
        assert sum(by_id.values())==count, (arm, sum(by_id.values()), count)
        outcomes[arm] = by_id
    names=list(expected)
    a,b=[outcomes[k] for k in names[:2]]
    w=sum(a[k]>b[k] for k in a)
    l=sum(a[k]<b[k] for k in a)
    print(f'{field} / {n}: {expected} | {names[0]} vs {names[1]} +{w} -{l} ={n-w-l}')
    return outcomes

def audit():
    paired(read('open_slot'),'mode','seed','success',dict(inspect_retry=23,inspect_first=17,adaptive=18),24)
    servo=[r for r in read('release',mode='servo') if r['group']!='scan']
    assert len(servo)==24 and sum(flag(r['held']) for r in servo)==24 and sum(flag(r['both']) for r in servo)==9
    for level,counts in [('heavy',[10,0,11]),('light',[10,11,10])]:
        rows=read('handoff',level=level)
        paired(rows,'mode','seed','passed',dict(zip(['active','late','fixed'],counts)),12)
        for seed in {r['seed'] for r in rows}:
            assert len({r['prefix_sha256'] for r in rows if r['seed']==seed})==1
    vendor=BASE/'src/09_FPC_Assembly/vendor/franka_emika_panda'
    for name,row in json.loads((vendor/'source.json').read_text())['files'].items():
        assert hashlib.sha256((vendor/name).read_bytes()).hexdigest()==row['sha256'], name

def deep():
    sys.path.insert(0,str(BASE/'src/11_FPC_Latch'))
    import routed as sim
    rows=read('handoff')
    seeds=sim.NEW if '--all' in sys.argv else [4600]
    for seed in seeds:
        t=sim.Trial(sim.rig(),seed,'servo')
        t.prefix()
        state=sim.snapshot(t)
        for row in (r for r in rows if int(r['seed'])==seed):
            z=sim.new_trial(t,state,sim.LEVELS[row['level']])
            sim.close_cycle(z,row['mode'])
            assert not any(w.number for w in z.d.warning)
            result=sim.score(z)
            assert int(row['passed'])==result['passed'] and row['failure']==result['failure']
            for field in ['held_mm','free_mm','end_mm']:
                assert abs(float(row[field])-result[field])<1e-5, (seed,field,result[field],row[field])
        print('MuJoCo pickup, insertion and six closure branches:', seed,flush=True)

if __name__=='__main__':
    audit()
    if '--deep' in sys.argv:
        deep()
    print('PASS')
