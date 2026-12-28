"""Export the actual tool collision primitives and rigid-body ledger, in SI and mm."""
from opening import hook_model
from rig import *
import csv
P=ROOT/'cad'
def rot(q):return Rotation.from_quat(np.roll(q,-1)).as_matrix()
def scad(a):return json.dumps(np.round(a,7).tolist())
def savecsv(name,rows):
 with (P/name).open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerows(rows)
def make():
 m=hook_model();d=mj.MjData(m);p=Planner(m)
 d.qpos[:32]=p.pose(SEAT,-.105,[4,0,9]);mj.mj_forward(m,d)
 tipnames=['ff_tip','th_tip','mf_tip','rf_tip','lead_hand']
 ledger=[['body','part','type','center_mm','radius_halfsize_mm','quat_wxyz','mu','contact_time_s','density_kg_m3','mass_g','Ixx_kgm2','Iyy_kgm2','Izz_kgm2']]
 files=[]
 for body in tipnames:
    b=m.body(body)
    lines=['// THREADLOCK | mm | distal link frame | simulation collision solid','$fn=40;','module cap(r,h){hull(){for(i=[-1,1]) translate([0,0,i*h]) sphere(r);}}']
    for i in range(m.ngeom):
        g=m.geom(i)
        if g.bodyid[0]!=b.id or not g.name:continue
        mat=np.eye(4);mat[:3,:3]=rot(g.quat);mat[:3,3]=g.pos*1000
        r,h,t=g.size*1000
        if g.type==mj.mjtGeom.mjGEOM_CAPSULE:
            s=f'cap({r},{h})';shape='capsule'
        elif g.type==mj.mjtGeom.mjGEOM_CYLINDER:
            s=f'cylinder(r={r},h={2*h},center=true)';shape='cylinder'
        else:s=f'cube({scad(g.size*2000)},center=true)';shape='box'
        rho=7800 if g.name=='rf_nail' else 1250 if g.name=='roller' else 1120 if g.name.endswith(('_liner','_lip','_cap')) else 2700
        lines.append(f'// {g.name}\ncolor({scad(g.rgba[:3])}) multmatrix({scad(mat)}) {s};')
        primitive=mj.MjModel.from_xml_string(f'<mujoco><worldbody><body><freejoint/><geom density="{rho}" type="{shape}" size="{fmt(g.size)}"/></body></worldbody></mujoco>')
        ledger.append([body,g.name,shape,scad(g.pos*1000),scad(g.size*1000),scad(g.quat),g.friction[0],g.solref[0],rho,primitive.body_mass[1]*1000,*primitive.body_inertia[1]])
    file=body+'.scad';(P/file).write_text('\n'.join(lines));files.append(file)
 savecsv('geometry.csv',ledger)
 rows=[['joint','rad_or_m_min','max','torque_force_min','max','armature','damping','at_design']]
 for i in range(32):
    jid=i if i<7 else 7 if i<9 else i-1
    rows.append([m.joint(i).name,*m.jnt_range[i],*m.actuator_forcerange[jid],m.dof_armature[i],m.dof_damping[i],d.qpos[i]])
 savecsv('limits.csv',rows)
 rows=[['body','mass_kg','CoM_local_m','principal_kgm2','principal_quat_wxyz']]
 for i in range(1,m.nbody):rows.append([m.body(i).name,m.body_mass[i],scad(m.body_ipos[i]),repr(m.body_inertia[i].tolist()),scad(m.body_iquat[i])])
 savecsv('inertia.csv',rows)
 b=d.body('lead_hand');com=b.xmat.reshape(3,3).T@(b.subtree_com-b.xpos)
 print('payload including mount kg',m.body_subtreemass[b.id],'CoM in mount mm',com*1000,'static transverse moment Nm',9.81*m.body_subtreemass[b.id]*np.linalg.norm(com[:2]))
 print('tool files',files)
 (P/'tools.scad').write_text('\n'.join(f'translate([{i*36},0,0]) {{include <{file}>}}' for i,file in enumerate(files[:4])))
 (P/'H02.xml').write_text(__import__('opening').hook_xml(),encoding='utf8')
 (P/'P1.xml').write_text(assemble('relief'),encoding='utf8')
if __name__=='__main__':make()
