from run import *
import sensors
z=np.load('trajectories/dev01.npz')
m=build();d=mj.MjData(m);c=setcase(m,1)
d.qpos[:]=z['qpos'][398];mj.mj_forward(m,d)
for h in (45,70,105):
 for x in (-65,-35,-15,5,20,36,60):
    good=[]
    for y in range(-80,81,10):
        sensors.VIEW=MOUTH+np.array([x,y,h])*.001
        a,e=sensors.observe(m,d,c)
        if a.all():good.append(y)
    print(h,x,good)
for k in range(614,665,4):print(k,z['phase'][k],(z['mf'][k]-z['socket_m'])*1000,z['roller_N'][k])

