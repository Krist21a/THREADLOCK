"""Companion film F. All kept frames are selected directly from W01, with irregular spacing."""
import film as f
from film import *
import re
folder=D/'W01'
jobs=json.loads((folder/'director.json').read_text())
runs['W01']=trace('W01')
traj=ROOT/'trajectories'/'W01.npz'
dgi=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
res=json.loads((ROOT/'results'/'W01.json').read_text())
assert dgi(traj)==res['sha256']
for job in jobs:
    table['W01/render/'+job['name']]='W01',job['frame'],job['camera']
allkeys=items('W01/render','W_')
z=runs['W01']
def view(key,title,note,tag):
    t,q,h,g,r,p=signals(key)
    a=full(key,title,note,'W01    /    '+tag)
    d=ImageDraw.Draw(a)
    d.rectangle((0,0,1920,90),DARK)
    put(d,75,45,'THREADLOCK   /   F',34,WHITE,'d')
    put(d,454,44,'仿真开发单例    ·    不等时选帧',25,PALE)
    put(d,1840,45,'最浅角   %.3f mm       盖角   %.1f°       压条   %.3f N'%(h,never_minus_zero(q,.05),p),28,WHITE,'b','rm')
    bar(d,0,87,round(t/27.56*1919),3,'#bea5fc')
    return a
def render():
    c=Cut('F_rework')
    c.still(allkeys[0],4.4,'F_W01_start','假锁之后|重新装配','人为中断进给并闭盖。|从这件浅插故障件接手，|观察能否原位返修。','DEVELOPMENT   /   W01','F    /    SINGLE SIMULATION')
    def seg(lo,hi,sec,tag,title,note):
        v=[k for k in allkeys if lo<=frame(k)-1<=hi]
        c.seq(v,sec,'FW01_'+tag,lambda k:view(k,title,note,tag))
    seg(1,1100,3.5,'01','人为中断进给，仍然执行第一次闭盖','故障构造阶段。入口处保留的是同一条排线，后续没有重置场景。')
    seg(1292,1292,3.8,'02','翻盖已合上，插入深度仍然不足','12.92 s 的两角视觉估计为 1.834 和 1.854 mm。上栏显示此刻的仿真真值。')
    seg(1293,1415,3.7,'03','后爪重新夹持尾部','根据带端视觉估计修正后爪目标，再从支承轨上抓回尾部。')
    seg(1420,1606,4.1,'04','前手转向连接器，薄钩接近盖沿','本例使用厚 0.10 mm 的无名指钩尖。前端夹持安排在重开之后。')
    seg(1610,1699,6.2,'05','中心剖面  ·  无名指再次开盖','钩尖从盖沿下方施力。翻盖由接触带动，剖面只裁剪摄影机视野。')
    seg(1707,1855,3.5,'06','钩尖撤出，确认翻盖已打开','18.55 s 的模拟角度传感器读数为 104.33°，达到重抓条件。')
    seg(1865,2009,3.8,'07','拇指与食指重新夹住前端','检查两个夹持面均有载荷，再减小排线与底面的接触。')
    seg(2032,2095,3.1,'08','带端退出入口','最浅角深度穿过零点。负值表示该角仍在入口外。')
    seg(2141,2250,2.5,'09','带端重新对准座口','双臂维持对同一工件的支撑，重新修正带端位姿。')
    seg(2251,2371,4.9,'10','中心剖面  ·  第二次插入','23.71 s 的两角视觉估计为 3.550 和 3.521 mm，允许再次闭盖。')
    seg(2409,2495,2.8,'11','放下尾端，中指接近翻盖','前端两指仍提供支撑，推盖梁逐步接近。')
    seg(2506,2562,4.2,'12','中指推盖，压条重新承载','观察盖角与压条载荷。两项数据直接取自本次仿真。')
    seg(2592,2756,4.5,'13','释放夹持，复核机械保持','撤手后依次施加开盖扰动和尾部回拉。27.56 s 最浅角深度为 3.500 mm。')
    c.still(allkeys[-1],5.2,'F_W01_end','原位返修|机械复核通过','仿真开发单例。|峰值穿透 82.73 µm。|电气导通尚未测量。','27.56 s   /   W01','F    /    LOCKED-PART REWORK')
    assert len(c.edits)==len(allkeys)+1
    c.encode(ffmpeg,2)
def verify():
    movie=M/'F_rework.mp4';csvpath=movie.with_suffix('.csv')
    a=json.loads((folder/'readback.json').read_text())
    assert a['source']['sha256']==res['sha256'] and a['source']['nail_thickness_mm']==.1
    meta=json.loads((folder/'geometry.json').read_text())
    assert np.isclose(next(v['size'][2] for v in meta['tools'] if v['name']=='rf_nail'),.1)
    with csvpath.open(encoding='utf-8-sig') as fh:rows=list(csv.DictReader(fh))
    stamp=[];clock=0.
    for r in rows:
        assert abs(float(r['pts_s'])-clock)<1e-6 and (ROOT/r['asset']).is_file()
        stamp.append(clock);clock+=float(r['duration_s'])
        k=r['source_key']
        assert k in allkeys and src(k).is_file()
        assert [r[v] for v in ['trajectory','blender_frame','sample','sim_s','phase','camera']]==list(map(str,track(k)))
    assert [r['source_key'] for r in rows]==allkeys+[allkeys[-1]]
    args=[str(ffmpeg),'-hide_banner','-nostdin','-xerror','-threads','1','-filter_threads','1','-i',str(movie),'-an','-vf','showinfo','-fps_mode','passthrough','-f','null','-']
    report=subprocess.run(args,capture_output=True,check=True).stderr.decode('utf-8',errors='replace')
    decoded=[float(a) for a in re.findall(r'\bn:\s*\d+\s+pts:\s*\d+\s+pts_time:([.0-9]+)',report)]
    assert '1920x1080' in report and 'Video: h264' in report
    stamp.append(clock-.01)
    assert len(stamp)==len(decoded)
    diff=np.max(np.abs(np.asarray(stamp)-np.asarray(decoded)))
    assert diff<.0001
    rec=dict(sha256=dgi(movie),csv_sha256=dgi(csvpath),trajectory_sha256=dgi(traj),samples=len(z['t']),nail_mm=.1,selected=len(allkeys),source_links=len(rows),decoded=len(decoded),duration_s=round(clock,2),max_pts_error_s=round(float(diff),8),content='1920x1080 H.264 VFR, silent')
    (M/'F_validation.json').write_text(json.dumps(rec,indent=2))
    print(rec)
if __name__=='__main__':
    ffmpeg=ROOT.parent/'00_环境配置'/'tools'/'ffmpeg.exe'
    if 'verify' not in sys.argv:render()
    if (folder/'readback.json').exists():verify()
