from pathlib import Path
import numpy as np, json,hashlib,csv
R=Path(__file__).resolve().parent
rows=[]
for seed in [1,49100,49101,7650,7651]:
 tag='W01' if seed==1 else 'W2_'+str(seed)
 js=json.loads((R/'results'/(tag+'.json')).read_text())
 p=R/'trajectories'/(tag+'.npz');assert hashlib.sha256(p.read_bytes()).hexdigest()==js['sha256']
 z=np.load(p);a=js['observations'];i=round(a[0]['t']*100);s=a[-1].get('score',{});meas=a[0]['measured']
 bad=z['depth'][i]<3.2 and abs(np.rad2deg(z['latch_angle'][i]))<2 and z['pressure_N'][i]>=.04
 reopen=next((r['reopen_deg'] for r in a if 'reopen_deg' in r),None)
 post=a[-1].get('final')
 passes=bool(bad and meas and min(meas)<3.20 and reopen and reopen>=95 and s.get('passed') and post and min(post)>=3.2 and max(post)<=3.56 and not js['collisions'])
 d=z['dense'];after=d[:,0]>=a[0]['t']
 rows.append([tag,passes,bad,z['depth'][i],np.rad2deg(z['latch_angle'][i]),z['pressure_N'][i],min(meas) if meas else None,reopen, z['depth'][-1],min(post) if post else None,z['t'][-1]-a[0]['t'],d[:,14].max()*1000,d[after,14].max()*1000,len(js['collisions']),a[-1].get('stop',s.get('reason'))])
with (R/'results/W2.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow('name passed defect depth_before_mm angle_before_deg shoe_before_N measured_min_mm reopened_deg depth_end_mm post_estimate_mm extra_s max_um repair_max_um collisions reason'.split());w.writerows(rows)

