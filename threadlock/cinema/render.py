"""Blender batch renderer. Keeps rendering in a single GPU context and can skip completed PNGs."""
import bpy,sys,time
from pathlib import Path
C=Path(__file__).resolve().parent;sc=bpy.context.scene
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.refresh_devices()
for d in pref.devices:d.use=d.type=='OPTIX'
assert any(d.use for d in pref.devices)
sc.cycles.device='GPU'
sc.render.use_persistent_data=True
args=sys.argv[sys.argv.index('--')+1:]
name,percent,samples=args[:3];indices=[int(x) for x in args[3:]]
sc.cycles.samples=int(samples);sc.render.resolution_percentage=int(percent)
dest=C/name;dest.mkdir(parents=True,exist_ok=True)
if name!='frames':
    sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=96
sc.render.filepath=str(dest/'G_')
sc.render.use_overwrite=False
start=time.time()
def report(sc,*a):
    print('COMPLETE',sc.frame_current,round(time.time()-start,3),flush=True)
bpy.app.handlers.render_write.append(report)
if len(indices)>2:
    for i in indices:
        sc.frame_set(i)
        sc.render.filepath=str(dest/('G_%04d'%i));bpy.ops.render.render(write_still=True)
else:
    sc.frame_start=indices[0];sc.frame_end=indices[1]
    bpy.ops.render.render(animation=True)
