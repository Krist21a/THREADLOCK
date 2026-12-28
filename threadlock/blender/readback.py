"""Re-open the saved scene and audit transforms, then bind the C-replay cameras."""
from pathlib import Path
import bpy, json, numpy as np, sys
from mathutils import Quaternion
D=Path(__file__).resolve().parent
p=Path(bpy.data.filepath).stem
sc=bpy.context.scene
meta=json.loads((D/p/'geometry.json').read_text())
with np.load(D/p/'motion.npz') as z:
    names=z['names']; time=z['time'];expected=z['check'];pos=z['p'];quat=z['q']
ob=bpy.data.objects
assert sc.frame_end==len(time)
assert len(bpy.data.collections['Allegro'].objects)>10
assert sc['sha256']==meta['source']['sha256']
allmeshes=[o for o in ob if o.get('mujoco_geom_id')!=None and not o.hide_render]
ids={o['mujoco_geom_id']:o for o in allmeshes}
proxies={o['mujoco_geom_id']:o for o in bpy.data.collections['Collision'].objects}
assert all(d['id'] in ids for d in meta['mesh']+meta['tools'])
assert set(proxies)=={d['id'] for d in meta['collision']}
err={};kin={str(o['source_body']):o for o in bpy.data.collections['Kinematics'].objects if 'source_body' in o}
assert set(names.tolist())==set(kin)
for part in meta['tools']:
    o=ids[part['id']];r,h,a=part['half']
    target=[2*r,2*h,2*a] if part['kind']=='BOX' else [2*r,2*r,2*h+(2*r if part['kind']=='CAPSULE' else 0)]
    dev=np.max(np.abs(np.ptp(np.array(o.bound_box),axis=0)-target))
    assert dev<.0001,(o.name,dev)
    err[part['name']]=dev
caps=meta['source']['centers_and_frames']
chosen=[]
for n in caps:
    i=next(d['id'] for d in meta['collision'] if d['name']==n)
    chosen.append(ids.get(i,proxies[i]))
bpy.data.collections['Collision'].hide_viewport=False
ek=np.zeros(4)
# Each body is a world transform; signed quaternion equivalence checked via dot products.
for f in range(len(time)):
    sc.frame_set(f+1)
    pmax=max(np.linalg.norm(np.array(kin[n].matrix_world.translation)-pos[f,i]) for i,n in enumerate(names))
    qmax=max(1-abs(np.dot(np.array(kin[n].matrix_world.to_quaternion().normalized()),quat[f,i])) for i,n in enumerate(names))
    centers=np.array([o.matrix_world.translation[:] for o in chosen])
    mats=np.array([np.array(o.matrix_world)[:3,:3].ravel() for o in chosen])
    ek=np.maximum(ek,[pmax,qmax,np.abs(centers-expected[f,:,:3]).max(),np.abs(mats-expected[f,:,3:]).max()])
assert np.all(ek < [.00025,1e-5,.0002,1e-5]),ek
bpy.data.collections['Collision'].hide_viewport=True
sc.frame_set(1)
report=dict(source=meta['source'],number_of_samples=len(time),body_count=len(names),proxy_count=len(proxies),
            tool_envelope_error_mm=err,max_body_pos_mm=ek[0],max_1_abs_quaternion_dot=ek[1],
            max_center_axis_error_mm=ek[2],max_rotation_element_error=ek[3])
(D/p/'readback.json').write_text(json.dumps(report,indent=2))
if p=='H02':
    active=''
    for item in json.loads((D/'complete.json').read_text()):
        if not item['name'].startswith('h') or item['camera']==active:continue
        active=item['camera']
        marker=sc.timeline_markers.new('CUT  /  '+active,frame=item['frame'])
        marker.camera=ob[active]
    sc.camera=ob['front']
    sc.frame_set(1)
    music=bpy.data.texts.new('THREADLOCK - Scene notes')
    music.write('Playback: 100 Hz MuJoCo logs, 1248 samples. Camera cuts follow C_replay. Units: 1 mm. Select the camera named section to see a central near-plane cut. Toggle Collision for wire proxies. Sensor data are simulation diagnostics. This is not a hardware qualification. See blender/H02/readback.json and media/C_replay.csv.')
    for k in ('panda','wonik_allegro'):
        text=bpy.data.texts.new('LICENSE - '+k)
        text.write((D.parent/'assets'/k/'LICENSE').read_text(encoding='utf8'))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(D/'H02_director.blend'),compress=True)
print('READBACK OK',p,ek,flush=True)
