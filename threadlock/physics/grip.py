"""Guided axial slip coupon. SI. Side jaws use the main contact laws."""
from beam import base, np, mj, ET, table
import json

def experiment(mu,ratio,dt,sol=.0015,mass_scale=1):
    normal=.020
    target=ratio*2*normal*mu
    root=ET.Element('mujoco')
    ET.SubElement(root,'compiler',angle='radian',autolimits='true')
    ET.SubElement(root,'option',integrator='implicitfast',cone='elliptic',gravity='0 0 0',
                  impratio='15',iterations='40',tolerance='1e-9',timestep=str(dt))
    world=ET.SubElement(root,'worldbody')
    film=ET.SubElement(world,'body',name='ribbon')
    ET.SubElement(film,'joint',type='slide',axis='1 0 0',name='pull')
    base.box(film,'film15',[0,0,0],[.005,.00775,.00005],'1 1 1 1',
             mass=str(.00072*mass_scale),contype='2',conaffinity='1',friction='.45 .0001 .00001')
    for i,sg in enumerate([-1,1]):
        jaw=ET.SubElement(world,'body',name='side'+str(i),pos=f'0 {sg*(.00775+.00051+.00002)} 0')
        ET.SubElement(jaw,'joint',name='push'+str(i),type='slide',axis=f'0 {-sg} 0',damping='1')
        base.box(jaw,'liner'+str(i),[0,0,0],[.004,.00051,.00065],'1 1 1 1',
                 mass='.002',contype='32',conaffinity='63',priority='3',
                 friction=f'{mu} .0001 .00001',solref=f'{sol} 1',solimp='.985 .999 .000025')
    m=mj.MjModel.from_xml_string(ET.tostring(root,encoding='unicode'))
    d=mj.MjData(m)
    d.qfrc_applied[1:]=normal
    mj.mj_step(m,d,nstep=round(.08/dt))
    start=d.qpos[0]
    d.qfrc_applied[0]=target
    results=[]
    for _ in range(round(.010/dt)):
        mj.mj_step(m,d)
        fn=ft=0.
        for j in range(d.ncon):
            f=np.zeros(6)
            mj.mj_contactForce(m,d,j,f)
            fn+=f[0]
            ft+=np.linalg.norm(f[1:3])
        results.append((d.qpos[0]-start,d.qvel[0],fn,ft,max(0.,-d.contact.dist.min(initial=0)),d.ncon))
    r=np.array(results)
    theory=.5*max(0.,target-2*normal*mu)/(.00072*mass_scale)*.010**2
    return dict(mu=mu,ratio=ratio,dt=dt,solref_requested=sol,solref_effective=max(2*dt,sol),
                mass_scale=mass_scale,normal_each_N=normal,pull_N=target,
                measured_total_normal_N=r[:,2].mean(),sum_shear_N=r[:,3].mean(),
                end_um=r[-1,0]*1e6,ideal_um=theory*1e6,end_mm_s=r[-1,1]*1000,
                penetration_um=r[:,4].max()*1e6,no_contact_steps=int((r[:,5]==0).sum()),
                warnings=sum(w.number for w in d.warning))
if __name__=='__main__':
    rows=[experiment(mu,q,dt) for mu in (.45,base.sample(29010).friction,1.2)
          for q in (.5,.95,1.05,1.25) for dt in (.001,.0005,.00025,.000125)]
    rows.extend(experiment(.8,1.25,.00025,s,m) for s in (.001,.0015,.003) for m in (.5,1.,2.))
    table('grip.csv',rows)
    for row in rows[:16]:
        print(*(round(row[k],6) for k in ('mu','ratio','dt','measured_total_normal_N','end_um','ideal_um','penetration_um')))
