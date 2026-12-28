from pathlib import Path
from scipy.spatial.transform import Rotation as Rot
import mujoco as mj, numpy as np
from scipy.optimize import least_squares
ROOT=Path(__file__).resolve().parents[1]
m=mj.MjModel.from_xml_string((ROOT/'assets/wonik_allegro/right_hand.xml').read_text(),assets={p.name:p.read_bytes() for p in (ROOT/'assets/wonik_allegro/assets').glob('*.stl')})
d=mj.MjData(m)
fingers=['ff','mf','rf','th']
def eval_fk(q):
 d.qpos[:]=q
 mj.mj_forward(m,d)
 P=d.body('palm').xmat.reshape(3,3)
 xyz=[]; rotations=[]
 for f in fingers:
    b=d.body(f+'_tip')
    R=P.T@b.xmat.reshape(3,3)
    xyz.append(P.T@b.xpos+R[:,2]*(.043 if f=='th' else .029))
    rotations.append(R)
 return np.array(xyz)*1e3,np.array(rotations)
if __name__=='__main__':
 print(m.body_mass.sum(),m.body_mass)
 q=np.array([0,.6,.6,.6,0,.6,.6,.6,0,.4,.5,1.1,1.3,.4,.35,.65])
 p,a=eval_fk(q);print(p,a[:,:,2],d.ncon)
 print('ram GB')
 import ctypes as c
 buf=(c.c_uint64*8)();buf[0]=64;c.windll.kernel32.GlobalMemoryStatusEx(buf)
 print(buf[1]/2**30,buf[2]/2**30)

def solve():
 # pose maps palm x to -Z, y to -X, z to +Y
 R=np.array([[0.,-1,0],[0,0,1],[-1,0,0]])
 ref=np.array([-.08,.9,.7,.48,.02,1.,.67,.5,.0,.35,.5,1.2,1.28,.32,.51,.56])
 xyz=np.array([[-31.5,19,32],[2,0,32],[-31.5,-19,32]])
 def fun(v):
    p,a=eval_fk(v[:16]);P=p@R.T+v[16:]
    target=P[[0,1,3]]-xyz
    return np.r_[target.ravel(),(v[:16]-ref)*4,np.minimum(P[2,2]-44,0.),(R@a[1,:,2]-np.array([0,0,-1]))*5]
 v=least_squares(fun,np.r_[ref,0,-20,140],bounds=(np.r_[m.jnt_range[:,0]+.06,[-180]*3],np.r_[m.jnt_range[:,1]-.06,[230]*3]),max_nfev=180).x
 p,a=eval_fk(v[:16]);P=p@R.T+v[16:]
 print('q, offset',v,'tips',P,'axes',a[:,:,2]@R.T,'self',d.ncon)
 print('palm pos',v[16:])
 np.savez(ROOT/'hand/design.npz',q=v[:16],R=R,origin=v[16:],centers=P,rot=R@a)
if __name__=='__main__':solve()
