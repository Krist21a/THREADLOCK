"""Freeze MuJoCo world transforms, canonical meshes and sensor samples for Blender."""
from pathlib import Path
from hashlib import sha256
import sys, argparse, json
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
import rig
from rig import mj

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def bake(path,output,variant,opening,dt):
    with np.load(path,allow_pickle=False) as f:
        z={k:f[k] for k in f.files}
    variant=str(z.get('variant',variant)); opening=float(z.get('opening',opening));dt=float(z.get('dt',dt))
    if variant=='ring':
        from opening import hook_model
        m=hook_model(dt)
    else:
        m=rig.build(variant,opening,dt,float(z.get('scale',1.0)))
    d=mj.MjData(m)
    if 'socket_m' in z:
        m.body('socket').pos[:]=z['socket_m']
    names=[m.body(i).name for i in range(m.nbody)]
    t=z['t']
    assert np.all(np.diff(t)>0)
    n=len(t)
    p=np.empty((n,m.nbody,3))
    q=np.empty((n,m.nbody,4))
    tip=np.empty((n,3)); hinge=np.empty(n)
    audited=[g for g in range(m.ngeom) if m.geom(g).name in {'actuator_bar','pressure_pad','roller','blade','ff_jaw','th_jaw','film18','flange','rf_nail'}]
    check=np.empty((n,len(audited),12))
    for j in range(n):
        # Readback only. No dynamics, force, actuator or state changes to the input trace.
        d.qpos[:]=z['qpos'][j];d.qvel[:]=z['qvel'][j]
        mj.mj_forward(m,d)
        p[j]=d.xpos
        q[j]=d.xquat
        tip[j]=d.site('tip').xpos
        R=d.body('cover').xmat.reshape(3,3)
        hinge[j]=np.arctan2(R[0,2],R[0,0])
        check[j,:,:3]=1000*d.geom_xpos[audited]
        check[j,:,3:]=d.geom_xmat[audited]
    flip=np.where(np.einsum('tbi,tbi->tb',q[1:],q[:-1])<0,-1.,1.)
    q[1:]*=np.cumprod(flip,axis=0)[...,None]
    meshes=[]; boxes=[]; tools=[]; collision=[]; arrays={}
    for i in range(m.ngeom):
        g=m.geom(i); body=names[int(m.geom_bodyid[i])]
        part=dict(body=body,name=g.name,id=i,xyz=(m.geom_pos[i]*1000.).tolist(),quat=m.geom_quat[i].tolist())
        key=mj.mjtGeom(m.geom_type[i]).name.removeprefix("mjGEOM_")
        part.update(kind=key,half=(g.size*1000).tolist())
        proxy=int(m.geom_group[i])==3
        if key=='MESH':
            k=int(m.geom_dataid[i]); key='Geometry %03d'%k
            if key+'_v' not in arrays:
                vi=int(m.mesh_vertadr[k]);fi=int(m.mesh_faceadr[k]);ni=int(m.mesh_normaladr[k])
                faces=slice(fi,fi+int(m.mesh_facenum[k]))
                arrays[key+'_v']=m.mesh_vert[vi:vi+int(m.mesh_vertnum[k])]*1000.
                arrays[key+'_f']=m.mesh_face[faces]
                arrays[key+'_n']=m.mesh_normal[ni+m.mesh_facenormal[faces].reshape(-1)]
            mat=m.mat(int(m.geom_matid[i])).name if m.geom_matid[i]>=0 else 'black'
            part.update(mesh=key,mat=mat)
            if not proxy:meshes.append(part)
        elif key=='BOX':
            part.update(size=(m.geom_size[i]*2000).tolist())
            if not proxy:boxes.append(part)
        elif key not in ('CYLINDER','CAPSULE','SPHERE'):
            raise RuntimeError((g.name,key))
        if not proxy and (body=='lead_hand' or body.endswith('_tip') or g.name in ['actuator_bar','pressure_pad']) and part['kind']!='MESH':
            tools.append(part)
        if m.geom_contype[i] or m.geom_conaffinity[i]:
            collision.append(part)
    checks={'orientation_unit_error':float(abs(np.linalg.norm(q,axis=2)-1).max())}
    if 'tip' in z:checks['tip_mm_error']=float(1000*abs(tip-z['tip']).max())
    if 'latch_angle' in z:checks['cover_rad_error']=float(abs(hinge-z['latch_angle']).max())
    assert max(checks.values())<1e-4
    source=dict(trajectory=str(path.relative_to(ROOT)),sha256=digest(path),
        rig_sha256=digest(ROOT/'rig.py'),base_sha256=digest(ROOT/'base.py'),
        variant=variant,opening_deg=opening,dt=dt,
        samples=n,bodies=m.nbody,visual_meshes=len(meshes),first_s=t[0],last_s=t[-1],
        centers_and_frames=[m.geom(g).name for g in audited],checks=checks)
    if variant=='ring':source['opening_sha256']=digest(ROOT/'opening.py')
    output.mkdir(parents=True,exist_ok=True)
    for k in ('latch_angle','depth','grip_N','pressure_N','roller_N'):
        if k in z:arrays[k]=z[k]
    np.savez_compressed(output/'motion.npz',**arrays,names=np.array(names),time=t,phase=z['phase'],
                        p=p*1000,q=q,tip=tip*1000,check=check)
    (output/'geometry.json').write_text(json.dumps(dict(source=source,mesh=meshes,box=boxes,tools=tools,collision=collision),indent=2),encoding='utf8')
    print(json.dumps(source,indent=2))

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('input',type=Path)
    a.add_argument('--out',default='baked')
    a.add_argument('--variant',default='tool')
    a.add_argument('--opening',type=float,default=100)
    a.add_argument('--dt',type=float,default=.0005)
    args=a.parse_args()
    bake(args.input.resolve(),HERE/args.out,args.variant,args.opening,args.dt)
