"""Build a single-camera, continuous, editable Blender Cycles take. Run on blender/H02.blend."""
import bpy,math,sys,time,json,os,hashlib
from pathlib import Path
from mathutils import Vector,Quaternion
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'blender'))
import studio as s
sc=bpy.context.scene
assert sc['sha256']==json.loads((here/'checks/replay.json').read_text())['H02_sha256']
s.C.update({x.name:x for x in bpy.data.collections})
s.M.update({x.name:x for x in bpy.data.materials})
s.B.update({x.name:x for x in sc.objects if x.type=='EMPTY'})
def finish(key,rgb,rough,metal,coat=0):
    m=s.M[key];v=s.rgb(rgb)
    m.diffuse_color=v
    p=m.node_tree.nodes.get('Principled BSDF')
    for n,x in [('Base Color',v),('Roughness',rough),('Metallic',metal),('Coat Weight',coat)]:
        p.inputs[n].default_value=x
    return m
def decorate():
    for name in ['01   Large key','02   Long strip','03   Card','04   Shallow rake']:
        bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
    for o in list(sc.objects):
        if o.type=='CAMERA':bpy.data.objects.remove(o,do_unlink=True)
    sc.timeline_markers.clear()
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=s.rgb('9fb4de')
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.295
    # Large soft key, narrow reflection cards, and a low gold rake on the cable.
    s.area('A | China silk',(-712,-485,1060),(10,0,190),930,540,431000,'ffefe3')
    s.area('B | Cool edge',(154,740,810),(10,0,160),870,128,524000,'b4dbff')
    s.area('C | White strip',(674,-208,396),(10,0,155),182,772,173000,'eef5ff')
    s.area('D | Amber graze',(-368,290,251),(65,0,104),413,63,73900,'ffda9f')
    s.area('E | Softbox',(-30,-720,250),(20,0,170),610,180,63500,'b0ccff')
    s.area('F | Top strip',(145,20,1310),(0,0,500),210,1200,230000,'f7eeff')
    s.area('G | Violet return',(-1060,440,486),(26,0,320),155,795,181000,'b6a4ff')
    finish('Bed','4b5369',.49,.6,.14)
    finish('Backdrop','3f476c',.55,.03)
    finish('Clockwork','20293b',.28,.62,.12)
    finish('Graphite','515e6e',.32,.5,.11)
    finish('Rubber','151827',.54,0)
    finish('Brushed','b6c2d1',.235,.77,.14)
    finish('Micro steel','c2cad3',.25,.72,.12)
    finish('Pad silicone','654196',.39,.04,.08)
    finish('white','edf0f5',.29,.08,.26)
    finish('black','303846',.32,.17,.13)
    finish('Mask','074b40',.285,.14,.26)
    finish('Covered copper','136355',.31,.23,.2)
    finish('Au','ffd372',.234,.74,.13)
    finish('PI over copper','f69b34',.26,.29,.29)
    finish('PI mask','ac4805',.3,.1,.24)
    finish('Lid PPS','593026',.285,.12,.19)
    finish('Fine ribs','80563c',.36,.09)
    finish('White PPS','f1e8d5',.32,.03,.12)
    s.mat('Satin black','131823',.28,.56)
    s.mat('Etched grey','99aabe',.45,.34)
    s.mat('Chamfer','8493ad',.22,.82)
    s.area('H | Upstage wall wash',(-1050,580,960),(-2250,1620,400),1500,1250,1910000,'bebaff')
    s.area('I | Front return',(-484,-368,226),(56,-25,146),300,320,79500,'f8f5ff')
    s.area('J | Task lighting',(197,267,395),(66,0,103),291,72,63300,'fff0dc')
    s.area('K | Macro ribbon',(69,-274,177),(85,0,116),188,43,20300,'fff6e9')
    # Nonfunctional dressing stays off moving mechanisms.
    def text(name,caption,target,parent,loc,height,ang=0.,mat='Ink'):
        f=bpy.data.curves.new(name,'FONT');f.body=caption;f.size=height;f.space_character=1.11
        f.align_x='CENTER';f.align_y='CENTER';f.extrude=.003
        o=s.obj(target,name,f,parent,loc);o.rotation_euler[2]=ang
        o.data.materials.append(s.M[mat]);return o
    b=s.B['socket']
    text('Board marking','THREADLOCK','PCB',b,[40,0,-.804],3.25,-math.pi/2)
    text('Marking | batch','TL   /   FPC   -   030','PCB',b,[43.6,0,-.802],1.08,-math.pi/2,'Au')
    # Routed traces fan out from the existing vias.
    for i in range(30):
        y=(i-14.5)*.5; sign=1 if y>0 else -1
        n=14-i if i<15 else i-15
        x=10.2+(i%3)*.75;xt=33.4-n*.83
        def lane(x1,y1,x2,y2):
            o=s.box('PCB','Soldermask | conductor',b,[(x1+x2)/2,(y1+y2)/2,-.799],[math.hypot(x2-x1,y2-y1)+.05,.138,.023],'Covered copper',.006)
            o.rotation_euler[2]=math.atan2(y2-y1,x2-x1)
        lane(x+.22,y,xt,y);lane(xt,y,xt+3.5,y+3.5*sign)
        lane(xt+3.5,y+3.5*sign,xt+3.5,sign*16.)
        s.cyl('PCB','Test via',b,[xt+3.5,sign*16.,-.779],.229,.026,'Au',.007,n=18)
        s.cyl('PCB','Test bore',b,[xt+3.5,sign*16.,-.761],.121,.01,'Vacant',0,n=16)
    for i in range(2):
        xx=-310 if i==0 else 210;yy=-470 if i==0 else 460
        for r in (-1,1):
            for v in (-1,1):
                x=xx+78*r;y=yy+78*v
                s.cyl('Fixture','M8 collar',None,(x,y,.55),6.5,1.6,'Chamfer',.3,n=32)
                s.cyl('Fixture','M8 head',None,(x,y,1.77),5,1.5,'Clockwork',.31,n=32)
                s.cyl('Fixture','M8 socket',None,(x,y,2.55),2.2,.12,'Satin black',.03,n=6)
    for j in range(2):
        s.box('Fixture','Ground rail',None,[0,(-1)**j*586,-.92],[1210,1.6,.05],'Graphite',.014)
    # Curved dark stage, no visible seam against the background.
    floor=bpy.data.objects['Studio sweep'];floor.hide_render=True
    prof=[(0,-72),(1600,-72)]+[(1600+1300*math.sin(a),-72+1300*(1-math.cos(a))) for a in np.linspace(.018,math.pi/2,48)]+[(2900,8000)]
    sides=120;vs=[(r*math.cos(i*math.tau/sides),r*math.sin(i*math.tau/sides),z) for r,z in prof for i in range(sides)]
    fs=[(k*sides+i,k*sides+(i+1)%sides,(k+1)*sides+(i+1)%sides,(k+1)*sides+i) for k in range(len(prof)-1) for i in range(sides)]
    bg=s.mesh('Fixture','Seamless cyclorama',None,vs,fs,'Backdrop')
    for p in bg.data.polygons:p.use_smooth=True
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.72
    sc.render.use_persistent_data=True;sc.render.threads_mode='FIXED';sc.render.threads=3
    sc.render.engine='CYCLES';sc.cycles.device='GPU';sc.cycles.samples=14
    sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=3
    sc.cycles.use_adaptive_sampling=False;sc.cycles.use_denoising=True;sc.cycles.denoiser='OPTIX'
    sc.cycles.use_animated_seed=False;sc.cycles.sample_clamp_indirect=3.5
    sc.render.resolution_x=1920;sc.render.resolution_y=1080;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.compression=12
    sc.render.filepath='//frames/G_'
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.30
def keymat(o,attr,vals):
    a=np.asarray(vals)
    if a.ndim==1:a=a[:,None]
    s.keys(o,attr,a)
def animation():
    dat=dict(np.load(here/'take.npz'))
    count=len(dat['t'])
    sc.render.fps=int(dat['fps']);sc.render.fps_base=1.
    sc.frame_start=1;sc.frame_end=count
    for j,n in enumerate(dat['names']):
        o=s.B[str(n)];o.animation_data_clear()
        for path,arr in [('location',dat['pos'][:,j]),('rotation_quaternion',dat['q'][:,j])]:
            setattr(o,path,arr[0])
            if np.ptp(arr,axis=0).max()>1.e-10:keymat(o,path,arr)
    for act in list(bpy.data.actions):
        if act.users==0:bpy.data.actions.remove(act)
    cam=s.camera('G  /  Single take',dat['eye'][0],dat['target'][0],35)
    cam.data.type='PERSP';cam.rotation_mode='QUATERNION'
    cam.data.clip_start=.08;cam.data.clip_end=18000.;cam.data.sensor_fit='HORIZONTAL'
    cam.data.dof.use_dof=True;cam.data.dof.aperture_blades=9
    sc.camera=cam;sc['optical_setup']='one animated perspective camera / full H02 re-integration / no cuts'
    quats=[]
    for i,r in enumerate(dat['roll']):
        q=Vector(dat['target'][i]-dat['eye'][i]).to_track_quat('-Z','Y') @ Quaternion((0,0,1),math.radians(r))
        if i and q.dot(quats[-1])<0:q.negate()
        quats.append(q)
    keymat(cam,'location',dat['eye']);keymat(cam,'rotation_quaternion',np.array(quats))
    keymat(cam.data,'lens',dat['lens'])
    keymat(cam.data,'dof.focus_distance',dat['dist'])
    keymat(cam.data,'dof.aperture_fstop',dat['lens']*.001/dat['iris'])
    for sec,title in [(0,'Cell'),(4.78,'Contact'),(6.85,'Open'),(11.57,'Acquire'),(13,'Lift'),(15,'Carry'),(18.75,'Align'),(20.65,'Seat'),(22,'Hold'),(23.7,'Close'),(26.35,'Release'),(28.55,'Withdraw'),(30.25,'Verify')]:
        sc.timeline_markers.new(title,frame=1+round(sec*sc.render.fps))
    sc.frame_set(1)
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                v=a.spaces.active;v.overlay.show_overlays=False;v.clip_end=20000;v.clip_start=.08;v.region_3d.view_perspective='CAMERA'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(here/'THREADLOCK_G.blend'),compress=True)
    print('CAM',cam.data.dof.aperture_fstop,cam.data.dof.focus_distance,sc.frame_end)
decorate();animation()
