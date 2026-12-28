"""Blender 4.5 --background --factory-startup -t 3 --python blender/scene.py -- ..."
No transform edits: saved animation is indexed by actual logged sample.
"""
import sys,json,math,time,argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import studio as s
import parts
from studio import bpy,np
from mathutils import Vector
ap=argparse.ArgumentParser()
ap.add_argument('--bake',default='baked')
ap.add_argument('--save',action='store_true')
ap.add_argument('--job',type=Path)
ap.add_argument('--width',type=int,default=960)
ap.add_argument('--samples',type=int,default=0)
ap.add_argument('--threads',type=int,default=3)
ap.add_argument('--dest',default='proof')
ap.add_argument('--overwrite',action='store_true')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
geo,z=s.load(HERE/args.bake)
sc=s.settings()
sc.render.threads=max(1,min(3,args.threads))
sc.render.resolution_x=args.width
sc.render.resolution_y=args.width*9//16
sc.cycles.device='CPU'
sc.view_settings.exposure=.44
sc['trace']=geo['source']['trajectory']
sc['sha256']=geo['source']['sha256']
sc['units']='1 scene unit = 1 mm; frames follow saved samples. See frames.csv for physical time.'
s.mat('Micro steel','a6b5bf',.23,.85,2.)
s.mat('Pad silicone','573483',.46,.12,4.)
s.mat('PEEK shoe','ba9a64',.32,.28,9.)
s.mat('Lid PPS','613d2c',.35,.12,6.)
s.mat('Fine ribs','755341',.31,.18,6.)
s.mat('Motion proxy','a851e8',.3,.3)
s.bodies(z)
s.panda(geo,z)
parts.fixtures(geo)
parts.board()
parts.film()
parts.connector()
for name in ('Panda A','Panda B','Allegro'):
    for ob in s.C[name].objects:
        if ob.name.startswith(('mf_tip','th_tip','ff_tip','rf_tip')):
            ob.data.materials[0]=s.M['Graphite']

def capsule(group,name,parent,p,r,h,finish):
    # Round-ended MuJoCo capsule, local major axis Z.
    ring=[]
    for side in (-1,1):
        for theta in np.linspace(-math.pi/2,0.,9) if side<0 else np.linspace(0.,math.pi/2,9):
            ring.append((r*max(.00001,math.cos(theta)),side*h+r*math.sin(theta)))
    vs=[]; fs=[]; n=32
    for rho,w in ring:
        vs.extend([(rho*math.cos(u*math.tau/n),rho*math.sin(u*math.tau/n),w) for u in range(n)])
    for b in range(0,len(vs)-n,n):
        fs.extend([(b+u,b+(u+1)%n,b+(u+1)%n+n,b+u+n) for u in range(n)])
    fs.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
    ob=s.mesh(group,name,parent,vs,fs,finish,p)
    ob.data.polygons.foreach_set('use_smooth',np.ones(len(fs),dtype=bool))
    return ob

def make(d,proxy=False):
    parent=s.B[d['body']]
    name=d['name'] or f"G{d['id']:03}"
    target='Collision' if proxy else 'Actuator' if name in ('actuator_bar','pressure_pad') else 'Micro tools'
    color='Pad silicone' if name.endswith(('_cap','_lip','_liner')) or name=='roller' else 'Micro steel'
    if name=='actuator_bar':color='Lid PPS'
    if name=='pressure_pad':color='PEEK shoe'
    if proxy:color='Motion proxy';name='C · '+name
    t=d['kind'];h=d['half'];p=d['xyz']
    if t=='BOX':
        ob=s.box(target,name,parent,p,d['size'],color,0 if proxy else min(.075,min(h)*.2))
    elif t in ('CAPSULE','SPHERE'):
        ob=capsule(target,name,parent,p,h[0],h[1] if t=='CAPSULE' else 0.,color)
    elif t=='CYLINDER':
        ob=s.cyl(target,name,parent,p,h[0],h[1]*2,color,0 if proxy else .38,n=64)
    elif t=='MESH':
        ob=s.mesh(target,name,parent,z[d['mesh']+'_v'].tolist(),z[d['mesh']+'_f'].tolist(),color,p)
    else: raise ValueError(t)
    ob.rotation_mode='QUATERNION';ob.rotation_quaternion=d['quat']
    ob['mujoco_geom_id']=d['id'];ob['source_body']=d['body']
    if proxy:
        ob.display_type='WIRE';ob.hide_render=True
    return ob
# The simulated contact bar and pressure shoe replace the prior sculpted actuator.
tools={d['name']:make(d) for d in geo['tools']}
coll={d['name']:make(d,True) for d in geo['collision']}
s.C['Collision'].hide_render=True
s.C['Collision'].hide_viewport=True
if 'actuator_bar' in tools:
    s.many('Actuator','Molded register',s.B['cover'],[([-.65,y,.309],[.9,.15,.004]) for y in parts.LANES],'Fine ribs')
    s.cyl('Actuator','Pivot land',s.B['cover'],[0,0,0],.145,15.72,'Lid PPS',.013,'y',48)
s.lighting((0,0,100))
socket=z['p'][0,list(z['names']).index('socket')]
cams={}
def cam(key,look,off,span):
    look=np.array(look)
    eye=look+np.array(off)
    cams[key]=s.camera(key,eye,look,math.degrees(2*math.atan2(.5*span,np.linalg.norm(off))),aperture=0.)
    cams[key].data.clip_start=max(.1,float(np.linalg.norm(off))*.085)
cam('cell',[-27,0,292],[-1650,-1000,870],1660)
cam('wide',[-10,-5,325],[1700,-730,755],1830)
cam('pair',[-40,-30,190],[-260,-760,303],580)
cam('hand',[45,-22,181],[-170,-393,144],354)
cam('palm',[62,-16,206],[270,-460,112],380)
cam('pick',[-62,-65,108],[-64,-384,119],316)
cam('feed',[3,-65,85],[-47,-134,55],97)
cam('foil',[27,-65,77],[33,-42,30],31)
cam('travel',[-36,-27,137],[-57,-405,135],350)
cam('approach',socket+[-22,0,3],[-56,-101,56],97)
cam('grasp',socket+[-31,0,2],[-37,-54,40],47)
cam('grip',socket+[-24,0,2],[7,-66,29],69)
cam('front',socket+[1.,0,1],[-43,-19,20],33)
cam('entry',socket+[-1.6,0,.95],[-35,-26,17],28)
cam('turn',socket+[1.9,0,1],[-12,-43,19],22)
cam('press',socket+[1.5,0,1.2],[-27,-23,20],23)
cam('board',socket+[8.,0,1.2],[-52,-52,57],62)
cam('exit',socket+[-5.,0,1.2],[-49,-40,31],47)
cam('inspection',socket+[2.,0,1.2],[15,-33,52],29)
cam('back',socket+[4.,0,1.2],[34,-16,22],29)
cam('section',socket+[.4,0,.4],[0,-28,0],9)
# Section view is a near-plane cut at y=0. All transforms unchanged.
cams['section'].data.clip_start=28.0
sc.camera=cams['cell']
folder=HERE/args.dest
folder.mkdir(parents=True,exist_ok=True)
if args.save:
    import csv
    with (HERE/args.bake/'frames.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f)
        w.writerow(['trace','blender_frame','sample','seconds','phase'])
        w.writerows((sc['trace'],i+1,i,t,z['phase'][i]) for i,t in enumerate(z['time']))
    errors={}
    for k,key in enumerate(geo['source']['centers_and_frames']):
        errors[key]=[0.,0.]
    # Include each stage transition and regular samples as a readback check.
    indices=set(np.linspace(0,len(z['time'])-1,43).astype(int))
    indices.update(np.where(z['phase'][1:]!=z['phase'][:-1])[0]+1)
    s.C['Collision'].hide_viewport=False
    for i in sorted(indices):
        sc.frame_set(int(i+1))
        for k,key in enumerate(geo['source']['centers_and_frames']):
            ob=tools.get(key,coll.get(key))
            A=np.array(ob.matrix_world)
            expected=z['check'][i,k]
            err=(np.linalg.norm(A[:3,3]-expected[:3]),np.abs(A[:3,:3].ravel()-expected[3:]).max())
            errors[key]=np.maximum(errors[key],err).tolist()
    s.C['Collision'].hide_viewport=True
    (HERE/args.bake/'alignment.json').write_text(json.dumps(dict(source=geo['source'],sampled_frames=len(indices),
        keys=['max_center_error_mm','max_rotation_element_error'],geoms=errors),indent=2))
    assert max(map(max,errors.values()))<.0002,errors
    sc.frame_set(1)
    sc.render.resolution_x=1920;sc.render.resolution_y=1080
    sc.cycles.samples=24
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                v=area.spaces.active; v.clip_end=30000;v.clip_start=.1
                v.region_3d.view_perspective='CAMERA';v.overlay.show_overlays=False
                v.shading.color_type='MATERIAL';v.shading.show_cavity=True
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/(args.bake+'.blend')),compress=True)
    sc.render.resolution_x=args.width;sc.render.resolution_y=args.width*9//16
if args.samples:
    sc.cycles.samples=args.samples
    sc.cycles.adaptive_min_samples=min(args.samples,3)
    sc.cycles.max_bounces=4
    sc.cycles.use_denoising=True
else:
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
if args.job:
    jobs=json.loads(args.job.read_text(encoding='utf-8-sig'))
else:
    i=np.argmin(abs(z['latch_angle']-.85))
    jobs=[dict(camera=k,frame=int(i+1) if k not in ('cell','wide','pick','feed','foil','pair','board','back','front') else 1,name=k) for k in cams]
for job in jobs:
    path=folder/(job['name']+'.png')
    if not args.overwrite and path.exists() and path.stat().st_size>1000:continue
    t0=time.time()
    sc.camera=cams[job['camera']]
    sc.frame_set(job['frame']); sc.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    print('FRAME',job['name'],job['camera'],job['frame'],time.time()-t0,flush=True)
