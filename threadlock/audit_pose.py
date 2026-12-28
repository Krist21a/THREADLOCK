from run import *
import sys,csv
def audit(name):
 z=dict(np.load(ROOT/'trajectories'/f'{name}.npz'))
 m=build(str(z['variant']),int(z['opening']),float(z['dt']),float(z['scale']))
 d=mj.MjData(m);setcase(m,int(z['seed']))
 rec={}
 for k,q in enumerate(z['qpos']):
    d.qpos[:]=q;d.qvel[:]=z['qvel'][k];d.ctrl[:]=z['ctrl'][k];mj.mj_forward(m,d)
    for j,c in enumerate(d.contact):
        a,b=(m.geom(i).name or m.body(m.geom_bodyid[i]).name for i in c.geom)
        key=(a,b);f=np.empty(6);mj.mj_contactForce(m,d,j,f)
        if key not in rec or -c.dist*1e6>rec[key][0]:rec[key]=(-c.dist*1e6,z['t'][k],z['phase'][k],f[0])
 path=ROOT/'audit'/f'{name}_penetrations.csv'
 with open(path,'w',newline='') as f:
    w=csv.writer(f);w.writerow(['a','b','um','s','phase','normal_N'])
    for k,v in sorted(rec.items(),key=lambda item:-item[1][0]):w.writerow([*k,*v])
 print(name,z['grip_N'].max(),z['t'][z['grip_N'].max(1).argmax()])
if __name__=='__main__':
 for n in sys.argv[1:]:audit(n)

