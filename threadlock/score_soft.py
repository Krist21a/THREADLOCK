"""Paired W3. Fail closed even if the robot stopped before reaching the tool."""
from pathlib import Path
import numpy as np,json,csv,hashlib
R=Path(__file__).resolve().parent
def assess(tag):
    log=json.loads((R/'results'/(tag+'.json')).read_text())
    p=R/'trajectories'/(tag+'.npz')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==log['sha256']
    z=np.load(p)
    a=log['observations']
    start=a[0]['t']
    i=round(start*100)
    defect=z['depth'][i]<3.2 and abs(np.rad2deg(z['latch_angle'][i]))<2 and z['pressure_N'][i]>=.04
    seen=a[0]['measured']
    angle=next((r['reopen_deg'] for r in a if 'reopen_deg' in r),None)
    last=a[-1].get('final')
    s=a[-1].get('score',{})
    good=bool(defect and seen and min(seen)<3.2 and angle and angle>=95 and s.get('passed') and last and min(last)>=3.2 and max(last)<=3.56 and not log['collisions'])
    d=z['dense']
    post=d[d[:,0]>=start,14]
    peak=max(post,default=float('inf'))*1000
    whole=max(d[:,14])*1000
    h=hashlib.sha256()
    k=np.where(z['phase']=='rear_settle')[0]
    if len(k):
        for arr in [z['qpos'][:k[-1]+1],z['qvel'][:k[-1]+1],d[:k[-1]*20],z['commands'][:k[-1]*10]]:
            h.update(arr.tobytes())
    return dict(trial=tag,passed=int(good),first_mm=z['depth'][i],last_mm=z['depth'][-1],extra_s=z['t'][-1]-start,repair_peak_um=peak,repair40=int(good and peak<=40),total_peak_um=whole,all40=int(good and whole<=40),reason=a[-1].get('stop',s.get('reason','unknown')),prefix_sha=h.hexdigest() if len(k) else None)
if __name__=='__main__':
    rows=[]
    for seed in [49501,49502,7731,7732]:
        pair=[assess(f'W3_{seed}_{mode}') for mode in ['base','slow']]
        assert pair[0]['prefix_sha'] and pair[0]['prefix_sha']==pair[1]['prefix_sha']
        rows.extend(pair)
    with (R/'results/W3.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    for x in rows: print(x['trial'],x['reason'],x['repair_peak_um'],x['total_peak_um'],x['extra_s'])
