"""One smooth optical axis in mm. Path is expressed as a dolly about a moving fixation point."""
from pathlib import Path
import numpy as np,csv,sys
from scipy.interpolate import PchipInterpolator,CubicSpline
C=Path(__file__).resolve().parent
R=C.parent
sys.path.insert(0,str(R))
from opening import hook_model
from run import setcase
import mujoco as mj
z=np.load(R/'trajectories/H02.npz')
qstate=np.load(C/'qstate.npy')
fps=24
# Screen seconds, then physical seconds. Inverse speed is increased through tool contact.
tempo=[[0,0],[1.8,.056],[3.75,.215],[4.75,.416],[5.65,.641],[6.84,1.17],[7.5,1.49],
    [9.42,2.64],[10.55,3.245],[11.57,3.93],[12.42,4.347],[13.97,5.08],[15.95,5.94],[17.1,6.48],
    [18.74,7.91],[20.65,8.58],[21.55,9.08],[22.6,9.665],[23.63,9.986],[25.63,10.42],[26.4,10.64],
    [27.63,11.14],[28.89,11.69],[30.25,12.06],[31.96,12.47]]
# time, look X/Y/Z, object-plane window width, azimuth, elevation, focal length, roll, entrance pupil diameter (scene mm)
stops=[
 [0,-35,-10,318,1800,-12,21,48,-1.0,18],
 [1.25,-12,-18,301,1580,-33,23.5,49,-1.8,15],
 [2.35,57,-14,180,462,-64,24,51,-3.4,5.5],
 [3.4,90.6,0,115.8,93,-102,23,56,-2.3,1.5],
 [4.54,91.15,.18,106,25.0,-132,13.9,65,-.7,.48],
 [5.62,91.5,.19,106.45,21.3,-142,14.5,68,.5,.39],
 [6.65,91.6,.19,106.67,24.6,-148,19,71,1.6,.44],
 [7.36,91,.19,108.8,39.5,-132,21,70,2.1,.78],
 [8.28,64,-11,162,225,-88,16,59,1.9,4.5],
 [9.26,4,-41,193,442,-62,15,50,.4,5.8],
 [10.03,-11,-65,153,374,-49,16,52,-1.1,5.2],
 [10.9,1,-65,94,137,-54,16,58,-2.1,1.9],
 [11.85,2,-65,79,69,-57,21,66,-1.6,.94],
 [12.36,2,-65,79,79,-60,19,66,-.4,1],
 [13.2,-28,-65,119,184,-72,15,58,1.7,2.9],
 [14.12,-63,-65,151,359,-88,14,52,3.3,3.2],
 [15.2,-32,-34,155,375,-96,17,53,2.3,3.7],
 [16.13,14,-3,143,259,-96,21,55,.2,3.3],
 [17.1,69,.15,111,93,-95,18,63,-1.5,1.6],
 [18.7,88.3,.2,105.85,31.6,-127,16,70,-2.5,.45],
 [19.95,89.98,.2,105.83,24.6,-144,14.6,70,-.8,.38],
 [20.8,90.2,.2,105.85,25.6,-147,16.2,72,.5,.38],
 [21.95,77.8,0,107.3,60,-104,16.5,63,2,1.0],
 [22.55,79.8,0,107.85,56,-99,18,63,2,1.05],
 [23.72,91,.2,106.54,25,-119,19,69,-.6,.39],
 [24.58,91.6,.2,106.37,20.5,-131,19,72,-1.2,.34],
 [25.61,91.6,.2,105.97,21.75,-145,15.8,70,-.6,.38],
 [26.45,90.75,.2,106.1,26.4,-146,18.4,70,.1,.57],
 [27.46,81,0,106.85,55,-105,15,63,1.3,.81],
 [28.52,76.4,0,112,97,-84,20,55,1.4,1.7],
 [29.45,86.8,0,106.1,77,-71,35,61,.6,1.4],
 [30.75,91,.2,105.58,40.1,-48,46,70,-.2,.78],
 [31.96,91.92,.2,105.67,32,-36,37,73,-.6,.59]]
t=np.arange(768)/fps
tempo[-1][0]=stops[-1][0]=t[-1]
def interp(points):
    a=np.array(points,float)
    return PchipInterpolator(a[:,0],a[:,1:],axis=0)(t)
k=np.rint(PchipInterpolator(*np.array([[a,b*2000-a*fps] for a,b in tempo]).T)(t)+t*fps).astype(int);assert k[0]==0 and k[-1]==24940 and np.all(np.diff(k)>0)
a=np.array(stops,float)
# Smooth log-scale dolly with C2 velocity and acceleration. No stepped keyframes.
a[:,[4,9]]=np.log(a[:,[4,9]])
def path():
    tck=CubicSpline(a[:,0],a[:,1:],axis=0,bc_type='clamped')(t)
    # Avoid overshoot while slewing from cell scale to macro.
    b=interp(a)
    tck[:,0:3]=b[:,0:3]
    tck[:,[3,8]]=np.exp(tck[:,[3,8]])
    return tck
pd=path()
tar=pd[:,:3];width,az,el,lens,roll,iris=pd[:,3:].T
u,e=np.radians(az),np.radians(el)
dist=width*lens/36
eye=tar+dist[:,None]*np.c_[np.cos(u)*np.cos(e),np.sin(u)*np.cos(e),np.sin(e)]
m=hook_model(.0005);setcase(m,int(z['seed']));d=mj.MjData(m)
names=[m.body(i).name for i in range(m.nbody)]
pos=[];quat=[];points=[]
for step in k:
    d.qpos[:]=qstate[step]
    mj.mj_kinematics(m,d);mj.mj_camlight(m,d)
    mj.mj_fwdPosition(m,d)
    pos.append(d.xpos.copy()*1000);quat.append(d.xquat.copy())
    points.append([d.geom(j).xpos.copy()*1000 for j in ('rf_nail','roller','ff_jaw','th_jaw','actuator_bar','film18')])
quat=np.array(quat);points=np.array(points);pos=np.array(pos)
for j in range(1,len(k)):quat[j,np.einsum('ij,ij->i',quat[j],quat[j-1])<0]*=-1
np.savez_compressed(C/'take.npz',names=names,pos=pos,q=quat,key=k,eye=eye,target=tar,lens=lens,roll=roll,iris=iris,width=width,dist=dist,points=points,t=t,fps=fps)
with (C/'frames.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f);w.writerow('frame movie_s trajectory step dt_s physics_s phase nearest_100Hz_sample camera_x_mm camera_y_mm camera_z_mm target_x_mm target_y_mm target_z_mm field_mm focal_mm roll_deg physical_pupil_mm'.split())
    for i,s in enumerate(k):
        w.writerow([i+1,round(t[i],7),'H02.npz',s,.0005,s/2000,z['phase'][int(np.ceil(s/20))],round(s/20),*np.round([*eye[i],*tar[i],width[i],lens[i],roll[i],iris[i]],6)])
print('Frames',len(t),'minimum field',min(width),'max shift',max(np.linalg.norm(np.diff(tar,axis=0),axis=1)/width[1:]),'dt range',np.diff(k).min(),np.diff(k).max())

