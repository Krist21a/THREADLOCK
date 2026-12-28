"""Film plan for the logged dev02 and dev01 runs. Frames are indexed from one."""
from pathlib import Path
import json,csv
import numpy as np
D=Path(__file__).resolve().parent
def save(key,rows,source):
    j=[dict(camera=c,frame=int(f),name=n) for c,f,n in rows]
    with np.load(D.parent/'trajectories'/(source+'.npz')) as a:
        t=a['t'];stage=a['phase']
    (D/(key+'.json')).write_text(json.dumps(j,indent=1),encoding='utf8')
    with (D/(key+'.csv')).open('w',newline='',encoding='utf8') as out:
        w=csv.writer(out);w.writerow(['shot','trajectory','blender_frame','sample','simulation_s','stage','camera'])
        w.writerows((n,source+'.npz',f,f-1,t[f-1],stage[f-1],c) for c,f,n in rows)
def shot(i):
    for end,key in [(41,'palm'),(101,'pick'),(157,'feed'),(221,'pick'),(309,'travel'),(360,'hand'),(509,'approach'),(619,'entry'),(675,'grip'),(717,'approach'),(777,'turn'),(820,'grasp'),(877,'palm'),(904,'exit'),(967,'entry')]:
        if i<=end:return key
def hook(i):
    for end,key in [(26,'front'),(120,'entry'),(155,'front'),(193,'hand'),(278,'palm'),(340,'pick'),(381,'hand'),(438,'feed'),(510,'pick'),(590,'travel'),(654,'hand'),(794,'approach'),(898,'entry'),(962,'grip'),(998,'approach'),(1058,'turn'),(1096,'grasp'),(1130,'grip'),(1158,'palm'),(1248,'entry')]:
        if i<=end:return key
H=[(hook(i),i,'h%04d'%i) for i in [*range(1,1248,5),1248]]
H.extend(('section',i,'x%04d'%i) for i in [*range(20,143,4),*range(994,1059,2),1248])
save('complete',H,'H02')
rep=[*range(880,960,10),*range(960,1020,4),1020,*range(1050,1182,22),*range(1182,1290,5),1303,*range(1387,1434,4),1505,1636]
save('rework',[('entry' if i<1387 or i>1450 else 'turn',i,'v%04d'%i) for i in rep],'R01')
main=[(shot(i),i,'r%04d'%i) for i in [*range(1,967,4),967]]
main.extend(('section',i,'s%04d'%i) for i in list(range(716,771,2))+[967])
main.extend(('entry',i,'e%04d'%i) for i in range(715,772))
main.extend(('grip',i,'g%04d'%i) for i in range(710,778,3))
save('main',main,'dev02')
save('misfit',[(k,i,p+'%04d'%i) for p,k in (('s','section'),('e','entry')) for i in [*range(604,658,3),853]],'dev01')
save('keyart',[(k,i,k) for k,i in [('wide',1),('palm',278),('front',1),('foil',1),('entry',744),('grasp',744),('travel',238),('back',1),('section',744),('grip',753),('turn',781),('hand',318)]],'dev02')
save('preview',[(k,i,k) for k,i in [('wide',1),('palm',278),('entry',744),('section',744),('feed',140),('travel',283),('approach',480)]],'dev02')
