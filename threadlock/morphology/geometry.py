"""Kinematic interference audit only, with the same archived poses for all candidates."""
from screen import *
import xml.etree.ElementTree as ET
sys.path.insert(0,str(P.parent))
import rig,run,mujoco as mj
def build(x):
    l,d,r,E,b,mu,q=x
    doc=ET.fromstring(rig.assemble('relief'))
    def part(tag):return doc.find(".//geom[@name='"+tag+"']")
    def ends(tag):return np.fromstring(part(tag).get('fromto'),sep=' ').reshape(2,3)
    top,bottom=ends('stylus')[0],ends('blade')[1]
    split=bottom+(top-bottom)*l/7.
    part('stylus').set('fromto',rig.fmt(np.r_[top,split]))
    part('blade').set('fromto',rig.fmt(np.r_[split,bottom]))
    part('blade').set('size',str(d*.0005))
    part('roller').set('size',str(r*.001))
    for digit in ('ff','th'):
        p=part(digit+'_liner')
        size=np.fromstring(p.get('size'),sep=' ');size[0]=b*.0005;p.set('size',rig.fmt(size))
    assets={p.name:p.read_bytes() for folder in (rig.A,rig.VENDOR) for p in (folder/'assets').iterdir() if p.is_file()}
    return mj.MjModel.from_xml_string(ET.tostring(doc,encoding='unicode'),assets=assets)
def replay(label,x,z):
    m=build(x);run.setcase(m,29010)
    data=mj.MjData(m)
    modified={m.geom(t).id for t in ('blade','roller','stylus','ff_liner','th_liner')}
    rows=[]
    for i,t in enumerate(z['t']):
        data.qpos[:]=z['qpos'][i]
        mj.mj_fwdPosition(m,data)
        maxcover=maxfilm=maxother=0.;worst=''
        for c in data.contact:
            a,b=map(int,c.geom)
            if b in modified:a,b=b,a
            if a not in modified:continue
            name=m.geom(a).name;other=m.geom(b).name
            pen=max(0.,-c.dist*1e6)
            if other=='actuator_bar' and name in ('stylus','blade','roller'):maxcover=max(maxcover,pen)
            elif other.startswith('film') and name.endswith('_liner'):maxfilm=max(maxfilm,pen)
            elif pen>maxother:
                maxother=pen
                worst=name+'/'+(other or m.body(m.geom_bodyid[b]).name)
        rows.append(dict(label=label,frame=i,time_s=t,phase=z['phase'][i],bar_overlap_um=maxcover,
                         liner_overlap_um=maxfilm,unexpected_um=maxother,unexpected_pair=worst))
    return rows
if __name__=='__main__':
    lock=json.loads((P/'selection.json').read_text())
    assert sha(files[2])==lock['hashes'][files[2].relative_to(P.parent).as_posix()]
    rows=[]
    with np.load(files[2]) as z:z={k:z[k] for k in ('phase','qpos','t')}
    for name,x in lock['chosen'].items():
        a=replay(name,x,z)
        rows.extend(a)
        print(name,len(a),*[max(v[k] for v in a) for k in ('bar_overlap_um','liner_overlap_um','unexpected_um')],
              max(a,key=lambda y:y['unexpected_um'])['unexpected_pair'])
    write('poses.csv',rows)
