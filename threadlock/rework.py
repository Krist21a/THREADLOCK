"""W. Can a robot reopen a shallow locked part? Regrasp, hook and reseat without resets."""
from servo import *
import opening
hook_v1=opening.hook_xml
def slim(dt=.0005):
 root=ET.fromstring(hook_v1(dt))
 g=root.find(".//geom[@name='rf_nail']")
 g.set('size','.00098 .00485 .000050')
 return ET.tostring(root,encoding='unicode')
def test(name,seed):
 out=ROOT/'trajectories'/(name+'.npz')
 assert not out.exists()
 opening.hook_xml=slim
 t=Interrupted(seed,debug=False);t.variant='rework'
 t.unlock();t.prefix()
 orig=t.target.copy()
 # Negative-control supply chain. Force a shallow feed, close under angle-only acceptance.
 t.close();obs=estimate(t,3)
 diary=[dict(trigger='post_depth',t=t.d.time,measured=obs)]
 print('first cycle',t.d.time,obs,t.collisions,t.frames[-1]['depth'],flush=True)
 t.debug=True;M=t.move
 try:
    if obs is None:raise Halt('blind')
    if min(obs)>=3.20:raise Halt('no_failure_seen')
    # Reacquire rear tab using the calibrated nest and support-rail height.
    grasp=SEAT+t.registration-MOUTH
    grasp[:,0]+=(np.mean(obs)-3.5)*.001
    grasp[:,2]=t.registration[2]-.00037
    tail=t.target.copy();tail[0]=grasp[0]
    M('rear_approach',540,tail);M('rear_settle',310)
    M('regrip_rear',230,g=.0083);M('check_rear',150)
    if min(t.frames[-2]['grip_N'][:2])<.04:raise Halt('rear_not_loaded')
    t.stand[0]=tail[0]
    high=t.stand.copy();high[1,2]+=.040
    M('overhead',580,high,press=[4,0,9])
    t.standq=t.p.pose(t.stand,t.h,t.press)
    t.q=rfsolve(t.p,t.standq,t.origin+[-.001,0,.005])
    t.target=t.stand.copy()
    M('approach_hook',620);M('steady',360)
    t.hookmove('insert_hook',320,-.9,.117)
    t.hookmove('engage',180,.35,.117)
    for i in range(0,104,4):
        a=np.deg2rad(i)
        t.hookmove('reopen',30,2.4-2.06*np.cos(a)-.215*np.sin(a),.43+2.06*np.sin(a)-.215*np.cos(a),i%16==0)
    t.hookmove('back',180,-.8,2.5);t.hookmove('lift_hook',150,-.8,6.5)
    M('retract',410,high)
    pre=grasp.copy();pre[1,2]+=.036
    M('return_front',580,pre);M('verify_open',240)
    angle=angle_sensor(t,seed);diary.append(dict(reopen_deg=angle,t=t.d.time))
    if angle is None or angle<95:raise Halt('open_fail')
    M('front_approach',600,grasp);M('settle',390)
    M('regrip',280,h=-.105);M('stabilize',180)
    if min(t.frames[-2]['grip_N'][2:])<.04:raise Halt('front_not_loaded')
    M('unweight',320,t.target+[0,0,.00028])
    M('extract',620,t.target+[-.00684,0,0]);M('settle',420)
    t.align()
    M('refeed',640,t.target+[.00854,0,0]);M('seat',390)
    for _ in range(5):
        if t.frames[-2]['contact_N']+t.rng.normal(0,.002)>=.020:break
        M('advance',90,t.target+[.00005,0,0])
    M('hold',180);t.hold=len(t.frames)-1;second=estimate(t,4)
    diary.append(dict(reseat=second,t=t.d.time))
    if not looks_ok(second):raise Halt('depth')
    descend(t);t.close()
    diary.append(dict(final=estimate(t,5),score=score(t,'repair',True)))
 except Halt as e:diary.append(dict(stop=str(e)))
 t.save(out);print(diary,t.collisions,flush=True)
 (ROOT/'results'/(name+'.json')).write_text(json.dumps(dict(observations=diary,collisions=t.collisions,sha256=sha(out)),default=lambda v:v.item(),indent=2))
if __name__=='__main__':test(sys.argv[1],int(sys.argv[2]))
