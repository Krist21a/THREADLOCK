"""Local, offline viewer buffers: actual Menagerie meshes, fitted tools and sampled SE(3)."""
from opening import *
from scipy.spatial import ConvexHull
P=ROOT/'dashboard'
def numbers(arr):
 a=np.asarray(arr,dtype=np.float32).reshape(-1)
 if not np.isfinite(a).all():raise ValueError('Non-finite viewer coordinate')
 return a.tolist()
def faces(m,i):
 g=m.geom(i);k=g.type[0];s=g.size
 if k==mj.mjtGeom.mjGEOM_MESH:
    j=g.dataid[0];v=m.mesh_vert[m.mesh_vertadr[j]:m.mesh_vertadr[j]+m.mesh_vertnum[j]]
    f=m.mesh_face[m.mesh_faceadr[j]:m.mesh_faceadr[j]+m.mesh_facenum[j]]
 elif k==mj.mjtGeom.mjGEOM_BOX:
    from itertools import product
    v=np.array(list(product((-1,1),repeat=3)))*s;f=ConvexHull(v).simplices
 elif k in (mj.mjtGeom.mjGEOM_CAPSULE,mj.mjtGeom.mjGEOM_CYLINDER):
    lat=np.linspace(0,np.pi/2,6) if k==mj.mjtGeom.mjGEOM_CAPSULE else [0]
    v=np.array([[s[0]*np.cos(u)*np.cos(a),s[0]*np.sin(u)*np.cos(a),sg*(s[1]+s[0]*np.sin(a))] for a in lat for sg in (1,-1) for u in np.arange(16)*np.pi/8]);f=ConvexHull(v).simplices
 else:return
 r=Rotation.from_quat(np.roll(g.quat,-1)).as_matrix()
 return ((v@r.T+g.pos)[f].reshape(-1,3)*1000)
def pack():
 m=hook_model();d=mj.MjData(m);z=dict(np.load(ROOT/'trajectories/H02.npz'))
 m.body('socket').pos[:]=z['socket_m']
 shapes=[];bodies=[]
 for i in range(m.ngeom):
    g=m.geom(i);b=g.bodyid[0];name=m.body(b).name
    if b<m.body('lead_hand').id or g.group[0]==3 or g.name in ('pcb_fixture','rest_rail'):continue
    points=faces(m,i)
    if points is None:continue
    if b not in bodies:bodies.append(b)
    color=g.rgba[:3] if g.matid[0]<0 else m.mat_rgba[g.matid[0],:3]
    if g.name=='actuator_bar':color=np.array([.28,.2,.3])
    if g.name.startswith('film'):color=np.array([.91,.47,.07])
    shapes.append([bodies.index(b),color.tolist(),numbers(points)])
 mats=[]
 for q in z['qpos']:
    d.qpos[:]=q;mj.mj_kinematics(m,d)
    a=np.repeat(np.eye(4)[None,:,:],len(bodies),0)
    a[:,:3,:3]=d.xmat[bodies].reshape(-1,3,3);a[:,:3,3]=(d.xpos[bodies]-z['socket_m'])*1000
    mats.append(a.transpose(0,2,1))
 obj=dict(names=[m.body(b).name for b in bodies],shapes=shapes,matrices=numbers(mats),labels=z['phase'].tolist(),t=z['t'].round(3).tolist())
 obj['read']=np.column_stack((z['depth'],z['max_depth'],np.rad2deg(z['latch_angle']),z['grip_N'][:,2:].min(axis=1),z['roller_N'],z['pressure_N'],z['pull_N'])).round(6).tolist()
 cases={}
 for mode in METHODS:
    v=dict(np.load(ROOT/'trajectories'/f'P1_29010_{mode}.npz'));h=int(v['hold_idx'])
    cases[mode]=np.column_stack((v['depth'],v['pressure_N'],v['grip_N'][:,2:].min(1),v['roller_N']))[h:].round(5).tolist()
 obj['cases']=cases;obj['stats']=json.loads((ROOT/'results/P1.json').read_text())
 obj['controls']=[[v['id'],round(float(v['end_mm']),3),round(float(v['max_angle_deg']),3),round(float(v['cover_work_mJ']),3),v['reason']] for v in csv.DictReader((ROOT/'results/controls.csv').open(encoding='utf-8-sig'))]
 (P/'motion.js').write_text('const lab='+json.dumps(obj,allow_nan=False,ensure_ascii=False,separators=(',',':'))+';',encoding='utf8')
 print(obj['names'],len(shapes),(P/'motion.js').stat().st_size)
if __name__=='__main__':pack()
