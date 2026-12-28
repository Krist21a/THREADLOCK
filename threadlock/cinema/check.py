"""Background Blender readback of all frame centres. Geometric checks are on display meshes only."""
from pathlib import Path
import bpy, numpy as np, json, csv, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
C=Path(__file__).resolve().parent
S=bpy.context.scene
D=dict(np.load(C/'take.npz'))
N=len(D['key'])
cam=S.camera
assert len([o for o in S.objects if o.type=='CAMERA'])==1
assert not any(m.camera for m in S.timeline_markers)
assert (not S.sequence_editor or not list(S.sequence_editor.strips_all)) and S.frame_start==1 and S.frame_end==N
assert S.render.fps==24 and S.render.fps_base==1.
assert D['key'][0]==0 and D['key'][-1]==24940 and np.all(np.diff(D['key'])>0)
assert S['sha256']==json.loads((C/'checks/replay.json').read_text())['H02_sha256']
names=list(map(str,D['names']))
bodies=[S.objects[n] for n in names]
S.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
groups={}
nmesh=0
for o in S.objects:
    if o.type!='MESH' or o.hide_render or all(c.hide_render for c in o.users_collection):continue
    p=o.parent
    while p and p.name not in names:p=p.parent
    coords,faces=groups.setdefault(p,([],[]))
    ev=o.evaluated_get(dg)
    me=ev.to_mesh()
    trans=p.matrix_world.inverted()@ev.matrix_world if p else ev.matrix_world
    offset=len(coords)
    coords.extend(trans@v.co for v in me.vertices)
    faces.extend(tuple(offset+i for i in f.vertices) for f in me.polygons)
    ev.to_mesh_clear()
    nmesh+=1
trees={o:BVHTree.FromPolygons(v,f) for o,(v,f) in groups.items() if f}
del groups
print('Check',nmesh,'meshes',len(trees),'trees',flush=True)
errors=np.zeros(6); nearest=(1e9,0,'');rays=[]
def norm(a):return np.linalg.norm(a,axis=-1).max()
def pix(M,point,f):
    xyz=M@Vector(point)
    return (.5-xyz.x*f/xyz.z,.5+xyz.y*f*16/9/xyz.z,-xyz.z)
for i in range(N):
    S.frame_set(i+1);assert S.camera==cam
    eye=cam.matrix_world.translation
    rot=cam.matrix_world.to_quaternion()
    axis=rot@Vector((0,0,-1))
    P=np.array([o.matrix_world.translation[:] for o in bodies])
    Q=np.array([o.matrix_world.to_quaternion()[:] for o in bodies])
    q=D['q'][i]
    rot_err=np.minimum(np.linalg.norm(q-Q,axis=1),np.linalg.norm(q+Q,axis=1)).max()*2.
    errors=np.maximum(errors, [norm(P-D['pos'][i]),rot_err,norm(eye[:]-D['eye'][i]),
             abs(cam.data.lens-D['lens'][i]),abs(cam.data.dof.focus_distance-D['dist'][i]),
             norm((eye+axis*cam.data.dof.focus_distance)[:]-D['target'][i])])
    near=(1.e10,'');hit=(1.e10,'')
    for p,tree in trees.items():
        name=p.name if p else 'stage'
        tm=p.matrix_world.inverted() if p else None
        e=tm@eye if p else eye
        dr=tm.to_3x3()@axis if p else axis
        d=tree.find_nearest(e,near[0])[3]
        if d is not None:near=(d,name)
        r=tree.ray_cast(e,dr,hit[0])[3]
        if r is not None:hit=(r,name)
    nearest=min(nearest,(near[0],i+1,near[1]))
    inv=cam.matrix_world.inverted()
    uv=[pix(inv,pt,cam.data.lens/cam.data.sensor_width) for pt in D['points'][i]]
    rays.append([i+1,*near,*hit,*[round(v,5) for pt in uv for v in pt]])
with (C/'checks/geometry.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow('frame eye_to_mesh_mm nearest_group axis_hit_mm hit_group'.split()+[p+'_'+c for p in 'hook roller index thumb bar tape18'.split() for c in ('x_norm','y_norm','depth_mm')])
    w.writerows(rays)
report=dict(scene=Path(bpy.data.filepath).name,engine=S.render.engine,samples=S.cycles.samples,
    denoising=S.cycles.denoiser,shutter=S.render.motion_blur_shutter,frames=N,fps=S.render.fps,
    camera=cam.name,camera_objects=1,bound_camera_cuts=0,sequencer_strips=0,
    first_last_step=[int(x) for x in D['key'][[0,-1]]],
    field_width_mm=[D['width'].min(),D['width'].max()],n_bodies=len(bodies),
    mesh_count=nmesh,body_frame_pairs=len(bodies)*N,
    max_error=dict(zip('body_mm rotation_rad_approx camera_mm lens_mm focus_mm fixation_mm'.split(),errors.tolist())),
    closest_eye_to_mesh_mm=nearest[0],closest_frame=nearest[1],closest_group=nearest[2],
    camera_near_clip_mm=cam.data.clip_start,
    note='Per-frame comparison of scene transformations with MuJoCo FK poses at shutter centre. Rigid evaluated display meshes at frame one; distance to surfaces at sample times only. Not a contact, subframe, physical lens or clearance certificate.')
(C/'checks/scene.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
assert nearest[0]>cam.data.clip_start and max(errors)<.002


