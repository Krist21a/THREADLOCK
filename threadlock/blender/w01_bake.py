from bake import bake,HERE,ROOT,digest,rig,json
import opening,rework
opening.hook_xml=rework.slim
m=opening.hook_model()
assert abs(m.geom('rf_nail').size[2]*2000-.1)<1e-7
def hook(variant,angle,dt,scale):
    assert (variant,angle,dt,scale)==('rework',0.,.0005,1.)
    return m
rig.build=hook
out=HERE/'W01'
bake(ROOT/'trajectories'/'W01.npz',out,'rework',0.,.0005)
g=json.loads((out/'geometry.json').read_text())
g['source'].update(opening_sha256=digest(ROOT/'opening.py'),rework_sha256=digest(ROOT/'rework.py'),nail_thickness_mm=.1)
(out/'geometry.json').write_text(json.dumps(g,indent=2))
jobs=[]
def shot(camera,*ids):
    for i in ids:
        jobs.append(dict(camera=camera,frame=i+1,name=f'W_{i:04}_{camera}'))
shot('cell',0)
shot('approach',570,820)
shot('section',960,1064,1100,1292)
shot('grip',1293,1335,1378,1399,1415)
shot('pair',1420,1465,1500)
shot('turn',1545,1580,1606)
shot('section',1610,1622,1629,1636,1643,1650,1657,1664,1671,1678,1685,1692,1699)
shot('turn',1707,1724,1755,1790,1855)
shot('grasp',1865,1900,1941,1960,1972,1982,2009)
shot('entry',2032,2047,2062,2077,2095)
shot('approach',2141,2200,2250)
shot('section',2251,2261,2271,2281,2291,2301,2311,2330,2371)
shot('exit',2409,2450,2495)
shot('press',2506,2515,2522,2529,2536,2543,2550,2562)
shot('section',2592,2630,2690,2721,2756)
assert len(jobs)<=80
(out/'shots.json').write_text(json.dumps(jobs,indent=2))
print(len(jobs))
