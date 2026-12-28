"""Rebuild the extension records and verify each linked binary before use."""
from pathlib import Path
import numpy as np,json,csv,hashlib
R=Path(__file__).resolve().parent
def collect(key,pattern,count):
 rows=[];seen=[]
 for f in sorted((R/'trajectories').glob(pattern)):
    t=json.loads(f.read_text());p=f.with_suffix('.npz')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==t['sha256'],f
    r=t.get('score',t.get('row',{}))
    z=np.load(p);d=z['dense'];a=z['t'];n=len(a);hold=int(z['hold_idx'])
    grip=z['grip_N'];mask=d[:,0]>a[hold]
    peak=max(d[mask,7]) if mask.any() else 0.
    info=dict(id=f.stem,seed=int(z['seed']),dt_ms=1000*float(z['dt']),passed=t.get('passed',r.get('passed',0)),reason=t.get('reason',r.get('reason')),
         attempts=len(t.get('attempts',[])),first_depth=t.get('attempts',[{}])[0].get('actual_mm'),duration_s=a[-1],
         contact_peak_after_hold_N=peak,contact_work_after_hold_mJ=np.dot(d[mask,9],d[mask,2])*float(z['dt'])*1e3,peak_um=max(d[:,14])*1000,strict40=int(max(d[:,14])<=.040),
         worst_finger_sample_N=grip.max(),depth_hold=z['depth'][hold],end_mm=z['depth'][-1],jaw_roller_ms=r.get('jaw_roller_ms'),post_min_pressure_N=r.get('pressure_N'),armed=r.get('held'),max_angle_deg=r.get('max_angle_deg'),clashes=r.get('robot_contacts'),steps=len(d))
    rows.append(info)
 assert len(rows)==count,(key,len(rows))
 with (R/'results'/(key+'.csv')).open('w',newline='',encoding='utf-8-sig') as g:
    w=csv.DictWriter(g,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 return rows
def summary(rows):
 return {'n':len(rows),'pass':sum(x['passed'] for x in rows),'all40':sum(x['strict40']*x['passed'] for x in rows),
         **{k:[round(float(f([x[k] for x in rows])),6) for f in (min,np.median,max)] for k in ['contact_peak_after_hold_N','peak_um','end_mm','duration_s']}}
if __name__=='__main__':
 out={}
 for key,pat,n,groups in [('H3','H3_*.json',16,['clean','cut']),('fineH','fineH_*.json',4,['all']),('L','L_????*_*.json',12,['land','wait']),('H4','H4_*.json',9,['_500','_250']),('B2','B2_*.json',8,['finger','jig']),('M','M_????*_*.json',8,['_0_500','_1_500'])]:
    rows=collect(key,pat,n)
    for group in groups:
        s=[r for r in rows if (group=='all' or group in r['id']) and not(key=='H4' and r['seed']==37101)]
        out[key+' '+group]=summary(s)
 (R/'results/extensions.json').write_text(json.dumps(out,indent=2))
 for k,v in out.items():print(k,v['pass'],v['n'],v['all40'],v['contact_peak_after_hold_N'],v['peak_um'],v['end_mm'])
