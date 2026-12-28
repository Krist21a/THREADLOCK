"""Shared Blender workbench. 1 scene unit equals 1 mm. No third-party add-ons."""
from __future__ import annotations
from pathlib import Path
import json, math, bpy, numpy as np
from mathutils import Vector,Quaternion,Matrix
HERE=Path(__file__).resolve().parent
sc=bpy.context.scene
C={}
M={}
B={}
CAM={}
GEOM={}
def rgb(h):
    a=np.array([int(h[i:i+2],16) for i in (0,2,4)]) / 255.
    return (*np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4),1.)
def mat(key,h,rough=.32,metal=0.,grain=0.,clear=.0):
    m=bpy.data.materials.new(key)
    m.diffuse_color=rgb(h)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    links=m.node_tree.links
    p=nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=rgb(h)
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=rough
    p.inputs['Coat Weight'].default_value=clear
    p.inputs['Coat Roughness'].default_value=.22
    if grain:
        inp=nodes.new('ShaderNodeTexCoord')
        tex=nodes.new('ShaderNodeTexNoise')
        bump=nodes.new('ShaderNodeBump')
        inp.location=(-840,0)
        tex.location=(-635,0)
        bump.location=(-355,0)
        links.new(inp.outputs['Object'],tex.inputs['Vector'])
        tex.inputs['Scale'].default_value=grain
        tex.inputs['Detail'].default_value=2.
        bump.inputs['Strength'].default_value=.23
        bump.inputs['Distance'].default_value=.02/grain
        links.new(tex.outputs['Fac'],bump.inputs['Height'])
        links.new(bump.outputs['Normal'],p.inputs['Normal'])
    M[key]=m
    return m

def palette():
    mat('White PPS','ebe8d9',.33,.0,16.,.14)
    mat('Natural PPS','d5d2bf',.34,0.,14.)
    mat('Tan actuator','b28766',.34,0.,13.,.12)
    mat('Tan ribs','ac815e',.34,0.,13.,.1)
    mat('Au','e7b25a',.235,.92,23.,.1)
    mat('Rolled alloy','ceb582',.27,.82,17.)
    mat('Tin','b8bec3',.28,.86,12.)
    mat('Solder','bbc1c3',.213,.88,16.)
    mat('Copper','c47132',.294,.87,13.)
    mat('PI','b6550d',.34,.08,13.,.24)
    mat('PI mask','c26815',.31,.05,12.,.25)
    mat('PI over copper','db8629',.275,.38,19.,.26)
    mat('Support film','264d62',.39,0.,8.)
    mat('FR4','857c54',.61,.025,8.)
    mat('Mask','0f5347',.34,.04,16.,.31)
    mat('Covered copper','1c6658',.34,.11,16.,.26)
    mat('Ink','e7e7d2',.48,0.)
    mat('Vacant','172827',.56,0.)
    mat('Rubber','252830',.65,0.,2.)
    mat('Clockwork','37434c',.29,.71,.83)
    mat('Brushed','bbc4ca',.36,.72,1.)
    mat('Carbon','282f34',.32,.25,3.)
    mat('Graphite','51606a',.36,.52,.9)
    mat('Bed','d6dddf',.48,.28,.81)
    mat('Backdrop','e9ebef',.73)
    for key,c in [('off_white','ced3d6'),('white','f6f7f8'),('black','242b30'),('light_blue','007fae'),('green','429587')]:
        mat(key,c,.38,.1,.45,.1)
def settings():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global sc
    sc=bpy.context.scene
    sc.name='THREADLOCK | Twin Panda • Allegro'
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=.001
    sc.unit_settings.length_unit='MILLIMETERS'
    sc.render.engine='CYCLES'
    sc.render.use_persistent_data=True
    sc.render.resolution_percentage=100
    sc.render.resolution_x=1600
    sc.render.resolution_y=900
    sc.render.fps=100
    sc.render.fps_base=1.
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.compression=14
    sc.render.threads_mode='FIXED'
    sc.render.threads=3
    sc.cycles.samples=20
    sc.cycles.max_bounces=5
    sc.cycles.diffuse_bounces=2
    sc.cycles.glossy_bounces=3
    sc.cycles.transparent_max_bounces=4
    sc.cycles.use_denoising=True
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=.06
    sc.cycles.adaptive_min_samples=4
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=.75
    sc.world=bpy.data.worlds.new('Soft grey studio')
    sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=rgb('d6dfeb')
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.56
    bpy.context.preferences.filepaths.save_version=0
    for key in ('Kinematics','Panda A','Panda B','FPC','Fixture','PCB','Housing','Contacts','Actuator','Optics','Lighting','Cross section','Cut volume','Allegro','Micro tools','Collision'):
        co=bpy.data.collections.new(key)
        sc.collection.children.link(co)
        C[key]=co
    palette()
    return sc

def obj(group,name,data=None,parent=None,p=None):
    o=bpy.data.objects.new(name,data)
    C[group].objects.link(o)
    if parent is not None:o.parent=parent
    if p is not None:o.location=tuple(p)
    if data is None:
        o.empty_display_type='PLAIN_AXES'
        o.empty_display_size=.85
    return o
def bevel(o,b,steps=3):
    if b>0:
        m=o.modifiers.new('Radius %.4g mm'%b,'BEVEL')
        m.width=b
        m.segments=steps
        m.limit_method='ANGLE'
        m.angle_limit=.45
        m.harden_normals=True
        m.use_clamp_overlap=True
        weighted=o.modifiers.new('Surface normals','WEIGHTED_NORMAL')
        weighted.keep_sharp=True
    return o
def mesh(group,name,parent,vs,fs,finish,p=None,b=0.,steps=3):
    me=bpy.data.meshes.new(name)
    me.from_pydata(vs,[],fs)
    me.update()
    me.materials.append(M[finish])
    return bevel(obj(group,name,me,parent,p),b,steps)
def prism(group,name,parent,profile,y,w,finish,b=.0,p=None):
    # Profile in local XZ, extruded along Y. Positive area faces the -Y cap.
    v=np.asarray(profile,float)
    if np.sum(v[:,0]*np.roll(v[:,1],-1)-v[:,1]*np.roll(v[:,0],-1))<0:v=v[::-1]
    n=len(v)
    vs=[(x,y+s*w*.5,z) for s in (-1,1) for x,z in v]
    fs=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
    fs.extend([(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)])
    return mesh(group,name,parent,vs,fs,finish,p,b)
def box(group,name,parent,pos,size,finish,b=.0):
    x,y,z=np.asarray(size)*.5
    return prism(group,name,parent,[(-x,-z),(x,-z),(x,z),(-x,z)],0.,2*y,finish,min(b,.88*min(x,y,z)),pos)
def many(group,name,parent,boxes,finish,b=0.):
    vs=[]
    fs=[]
    for p,size in boxes:
        n=len(vs)
        x,y,z=np.asarray(size)*.5
        vs.extend([(p[0]+i*x,p[1]+j*y,p[2]+k*z) for i,j,k in
                    ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))])
        fs.extend([tuple(n+i for i in f) for f in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))])
    return mesh(group,name,parent,vs,fs,finish,None,b,2)
def cyl(group,name,parent,pos,r,height,finish,b=.0,axis='z',n=32):
    vs=[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),s*height*.5) for s in (-1,1) for i in range(n)]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    fs.extend([(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])
    o=mesh(group,name,parent,vs,fs,finish,pos,b)
    for f in list(o.data.polygons)[2:]:f.use_smooth=True
    if axis=='y':o.rotation_euler.x=math.pi*.5
    if axis=='x':o.rotation_euler.y=math.pi*.5
    return o
def area(name,xyz,aim,w,h,power,color):
    l=bpy.data.lights.new(name,type='AREA')
    l.shape='RECTANGLE'
    l.energy=power*8.5
    l.size=w
    l.size_y=h
    l.color=rgb(color)[:3]
    a=obj('Lighting',name,l,p=xyz)
    a.rotation_euler=(Vector(aim)-a.location).to_track_quat('-Z','Y').to_euler()
    return a
def lighting(center):
    area('01   Large key',(-520,-470,910),center,836,470,515000.,'fff5e5')
    area('02   Long strip',(150,485,632),center,850,173,289000.,'e2edff')
    area('03   Card',(690,-130,320),center,218,801,218000.,'e6f1ff')
    area('04   Shallow rake',(-320,160,248),center,361,107,62000.,'fff9e9')
def camera(name,eye,look,fov,aperture=.16,ortho=None):
    data=bpy.data.cameras.new(name)
    data.clip_start=.012
    data.clip_end=20000.
    o=obj('Optics',name,data,p=eye)
    o.rotation_euler=(Vector(look)-o.location).to_track_quat('-Z','Y').to_euler()
    data.sensor_width=36.
    data.lens=18./math.tan(math.radians(fov)*.5)
    if ortho is not None:
        data.type='ORTHO'
        data.ortho_scale=ortho
    elif aperture>0.:
        data.dof.use_dof=True
        data.dof.focus_distance=float(np.linalg.norm(np.asarray(look)-eye))
        data.dof.aperture_fstop=aperture
        data.dof.aperture_blades=9
    CAM[name]=o
    return o
def keys(o,path,values):
    val=np.atleast_2d(values)
    if not o.animation_data:o.animation_data_create()
    if not o.animation_data.action:
        o.animation_data.action=bpy.data.actions.new(o.name+' | simulation')
    for i in range(val.shape[1]):
        fc=o.animation_data.action.fcurves.new(data_path=path,index=i)
        fc.keyframe_points.add(len(val))
        points=np.column_stack((np.arange(1,len(val)+1),val[:,i])).astype(np.float32)
        fc.keyframe_points.foreach_set('co',points.ravel())
        for pt in fc.keyframe_points:pt.interpolation='LINEAR'
        fc.update()
    o.animation_data.action_slot=o.animation_data.action.slots[0]
def load(path):
    geo=json.loads((path/'geometry.json').read_text(encoding='utf8'))
    with np.load(path/'motion.npz',allow_pickle=False) as f:values={k:f[k] for k in f.files}
    return geo,values
def bodies(z):
    sc.frame_start=1
    sc.frame_end=len(z['time'])
    sc.render.fps=int(round(1/np.median(np.diff(z['time']))))
    for i,k in enumerate(z['names']):
        k=str(k)
        r=obj('Kinematics',k)
        B[k]=r
        r['source_body']=k
        r.rotation_mode='QUATERNION'
        q=z['q'][:,i]
        p=z['p'][:,i]
        r.location=p[0]
        r.rotation_quaternion=q[0]
        if np.ptp(p,axis=0).max()>1.e-9:keys(r,'location',p)
        if np.ptp(q,axis=0).max()>1.e-12:keys(r,'rotation_quaternion',q)
    for i,stage in enumerate(z['phase']):
        if i==0 or stage!=z['phase'][i-1]:sc.timeline_markers.new(str(stage)+'  %04d'%i,frame=i+1)
def panda(geo,z):
    for m in geo['mesh']:
        key=m['mesh']
        if key not in GEOM:
            me=bpy.data.meshes.new(key)
            me.from_pydata(z[key+'_v'].tolist(),[],z[key+'_f'].tolist())
            me.update()
            me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
            me.normals_split_custom_set(z[key+'_n'].tolist())
            matname=next((k for k in ('off_white','white','black','light_blue','green') if m['mat'].endswith(k)),'black')
            me.materials.append(M[matname])
            GEOM[key]=me
        body=m['body']
        o=obj(('Panda A' if body.startswith('support') else 'Panda B') if not m['mat'].startswith('al_') else 'Allegro',body+' | '+key,GEOM[key],B[body],m['xyz'])
        o.rotation_mode='QUATERNION'
        o.rotation_quaternion=m['quat']
        o['mujoco_geom_id']=m['id']


