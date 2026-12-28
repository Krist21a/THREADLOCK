from recovery import *
HLOCK=ROOT/'protocols/H3.lock.json'
ids=[37100,37101,37102,37103,7160,7161,7162,7163]
def identity():
 check()
 return {'P1':sha(LOCK),'seeds':ids,'files':{p:sha(ROOT/p) for p in ['opening.py','recovery.py','fullcycle.py','hand/posture.py','protocols/H3.md']}}
def angle_sensor(t,seed):
 # Visible mark on the top of the rigid bar near its edge. Oblique view, noisy angle.
 g=t.d.geom('actuator_bar')
 pos=g.xpos+g.xmat.reshape(3,3)@np.array([-.00080,0,.000260])
 cam=np.array([.155,.042,.158]);vec=pos-cam
 dist=mj.mj_ray(t.m,t.d,cam,vec/np.linalg.norm(vec),np.array([1,1,1,0,1,1],np.uint8),True,-1,np.array([-1],np.int32))
 if dist>=0 and dist<np.linalg.norm(vec)-.00004:return None
 n=g.xmat.reshape(3,3)[:,2]
 return float(np.rad2deg(np.arctan2(n[0],n[2]))+np.random.default_rng(seed+351).normal(0,.4))
def test(job):
 assert identity()==json.loads(HLOCK.read_text())['data']
 seed,fault=job;name=f'H3_{seed}_'+('cut' if fault else 'clean')
 path=ROOT/'trajectories'/(name+'.npz');side=path.with_suffix('.json')
 if side.exists():
    assert sha(path)==json.loads(side.read_text())['sha256'];return
 assert not path.exists()
 t=(Interrupted if fault else Hook)(seed,debug=False);t.unlock()
 a=angle_sensor(t,seed);opening_ok=95<=np.rad2deg(t.frames[-1]['latch_angle'])<=110
 n=len(t.dense);report=dict(seed=seed,cut=fault,open_read=a,attempts=[],passed=0,reason='open_inspection')
 if a is not None and 95<=a<=110:
    t.prefix();report['reason']='depth_inspection'
    for i in (0,1):
        obs=estimate(t,i)
        report['attempts'].append(dict(t=t.d.time,obs=obs,actual_mm=t.frames[-1]['depth'],accept=looks_ok(obs)))
        if looks_ok(obs):
            t.hold=len(t.frames)-1;t.close()
            post=estimate(t,5);row=score(t,'fixed',True)
            d=np.asarray(t.dense);power=d[:,9]*d[:,2]*t.dt*1e3
            good=post is not None and min(post)>=3.20 and max(post)<=3.56
            report.update(post=post,score=row,open_mJ=power[:n].sum(),close_mJ=power[n:].sum())
            reason=next((s for s,ok in [('open_truth',opening_ok),('work',min(power[:n].sum(),power[n:].sum())>0),('concurrent',row['jaw_roller_ms']>0),(row['reason'],row['passed']),('final_inspection',good)] if not ok),'pass')
            report.update(reason=reason,passed=int(reason=='pass'))
            break
        if i:break
        # Retreat is specified from the observed command history only.
        goal=t.target.copy();goal[:,0]-=.00854
        t.move('retreat',590,goal);t.move('recheck',480);t.align()
        t.move('reinsert',650,t.target+[.00854,0,0]);t.move('seat',390)
        for _ in range(5):
            if t.frames[-2]['contact_N']+t.rng.normal(0,.002)>=.020:break
            t.move('advance',90,t.target+[.00005,0,0])
        t.move('hold',180)
 t.save(path);report['sha256']=sha(path);report['protocol']=sha(HLOCK)
 side.write_text(json.dumps(report,indent=2,default=lambda n:n.item(),allow_nan=False))
 print(name,report['reason'],len(report['attempts']),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='freeze':
    with HLOCK.open('x') as f:json.dump(dict(data=identity(),time=datetime.datetime.now(datetime.timezone.utc).isoformat()),f,indent=2)
 else:
    with ProcessPoolExecutor(max_workers=int(sys.argv[1])) as pool:list(pool.map(test,[(s,b) for s in ids for b in (False,True)]))
