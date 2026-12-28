"""Add a dedicated rear camera in a separate director file and render the rear grasp."""
from pathlib import Path
import bpy,json,numpy as np
from mathutils import Vector
D=Path(__file__).resolve().parent
sc=bpy.context.scene
with np.load(D/'W01'/'motion.npz') as z:
    ctr=Vector(z['p'][0,list(z['names']).index('socket')])+Vector((-173.,0.,5.))
camera=bpy.data.objects['grip'].copy()
camera.data=camera.data.copy()
camera.name='tail'
sc.collection.objects.link(camera)
camera.location=ctr+Vector((-43.,-70.,42.))
camera.rotation_mode='QUATERNION'
camera.rotation_quaternion=(ctr-camera.location).to_track_quat('-Z','Y')
camera.data.lens=56
jobs=json.loads((D/'W01'/'shots.json').read_text())
prev=''
for j in jobs:
    if j['camera']=='grip':
        j['camera']='tail'
        j['name']=j['name'].replace('grip','tail')
    if prev!=j['camera']:
        prev=j['camera']
        mk=sc.timeline_markers.new('W01  /  '+prev,frame=j['frame'])
        mk.camera=bpy.data.objects[prev]
sc.frame_set(1)
sc.camera=bpy.data.objects['cell']
(D/'W01'/'director.json').write_text(json.dumps(jobs,indent=2))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'W01_director.blend'),compress=True)
sc.render.engine='BLENDER_WORKBENCH'
sc.render.image_settings.compression=3
sc.view_settings.view_transform='Standard'
sc.view_settings.look='None'
sc.view_settings.exposure=.1
sh=sc.display.shading
sh.light='STUDIO';sh.studio_light='paint.sl'
sh.color_type='MATERIAL';sh.show_cavity=True;sh.cavity_type='BOTH'
sh.curvature_ridge_factor=1.1;sh.curvature_valley_factor=1.2
sh.cavity_ridge_factor=.42;sh.cavity_valley_factor=1.15
sh.show_shadows=True;sh.shadow_intensity=.33
sc.display.render_aa='5'
for j in jobs:
    if j['camera']=='tail':
        sc.frame_set(j['frame']);sc.camera=camera
        sc.render.filepath=str(D/'W01'/'render'/(j['name']+'.png'))
        bpy.ops.render.render(write_still=True)
