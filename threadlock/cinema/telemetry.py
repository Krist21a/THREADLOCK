"""Extract display values separately from the film. Sample time for forces is rounded to 10 ms."""
from pathlib import Path
import json,numpy as np,hashlib
C=Path(__file__).resolve().parent
p=C.parent/'trajectories/H02.npz'
assert hashlib.sha256(p.read_bytes()).hexdigest()==json.loads((C/'checks/replay.json').read_text())['H02_sha256']
z=dict(np.load(p));d=dict(np.load(C/'take.npz'));data=[]
for i,k in enumerate(d['key']):
    r=int(round(k/20))
    a=z['dense'][k,1] if k<len(z['dense']) else z['latch_angle'][-1]
    data.append([int(k),round(float(np.rad2deg(a)),2),round(float(z['depth'][r]),3),round(float(z['grip_N'][r,2:].min()),3),round(float(z['roller_N'][r]),3),r,round(float(d['width'][i]),2)])
(C/'samples.js').write_text('const samples='+json.dumps(data,separators=(',',':'))+';\n',encoding='utf8')
print(len(data),'frames',data[0],data[613],data[-1])
