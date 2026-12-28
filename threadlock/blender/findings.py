"""Images for A, B and E. Paths correspond to data sheets, not illustrative values."""
from film import *

def participants():
    a,d=sheet();mark(d,'已开盖来料   /   20 个配对初态','P1    /    TRANSFER')
    put(d,76,175,'保持夹持有帮助，触觉卸力与定时卸力打平',52,INK,'b')
    put(d,76,270,'比较同一插入末态分出的三种卸力顺序。深度为最浅角，回退取各组中位数。',30,GRAY)
    r=json.loads((ROOT/'results/P1.json').read_text())
    for x,txt in [(76,'策略'),(480,'机械通过'),(852,'95% Wilson 区间'),(1370,'回退'),(1630,'附加严判')]:
        put(d,x,382,txt,30,P,'b')
    for j,(k,label) in enumerate([('late','先松再合盖'),('fixed','闭盖后定时卸力'),('active','闭盖后触觉卸力')]):
        y=504+132*j;bar(d,76,y-66,1845)
        s=r[k]; col=WARM if j==0 else TEAL
        put(d,76,y,label,35,INK,'b'); put(d,480,y,f"{s['pass_n']} / {s['n']}",42,col,'n')
        put(d,852,y,'%.1f%% – %.1f%%'%(100*s['wilson'][0],100*s['wilson'][1]),34,GRAY,'m')
        put(d,1370,y,'%.3f mm'%s['medians']['backslide_mm'],31,INK,'m')
        put(d,1630,y,f"{s['strict_all_contacts_40um']} / {s['n']}",36,P,'m')
    bar(d,76,850,1844)
    put(d,76,927,'附加严判要求全过程接触穿透不超过 40 µm。两种保持策略只各有 2 例通过这项更严格的检查。',30,INK)
    put(d,76,998,'P1 的预开盖实验与 H02 连续开盖演示分别统计。各组结果不代表实物良率。',25,GRAY)
    return a
def read(path):
    with (ROOT/path).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def world():
    a,d=sheet();mark(d,'低阶卸力模型   /   同分布测试','768    /    PARENT STATES')
    put(d,74,169,'同一段历史，换一个动作会发生什么？',55,INK,'b')
    put(d,74,263,'先等待 11 步，再从每个相同状态分出三条路径。对比预测平均概率与仿真通过率。',31,GRAY)
    rows=read('learning/test03/iid/prediction.csv')
    for x,name in [(76,'动作'),(438,'通过概率'),(1400,'Brier 分数'),(1634,'深度误差')]:put(d,x,355,name,28,P,'b')
    for j,r in enumerate(rows):
        y=462+j*154
        bar(d,74,y-69,1844)
        put(d,76,y,['等待后释放','试拉后释放','立即释放'][int(r['action'])],34,INK,'b')
        for off,k,color in [(-22,'mean_prediction',P),(24,'actual_rate',TEAL)]:
            val=float(r[k]);right=438+int(950*val)
            bar(d,438,y+off-10,right,20,color)
            put(d,right+22,y+off,'%.1f%%'%(100*val),27,color,'n')
        put(d,1400,y,'%.3f'%float(r['brier']),32,INK,'m')
        put(d,1634,y,'%.3f mm'%float(r['depth_mae_mm']),30,INK,'m')
    bar(d,76,895,116,15,P);put(d,136,903,'模型预测',27,P)
    bar(d,340,895,380,15,TEAL);put(d,400,903,'独立分支的仿真结果',27,TEAL)
    put(d,74,994,'低阶代理只研究卸力决策。深度误差为绝对误差均值，不能当作整机视觉定位精度。',26,GRAY)
    return a
def learning():
    a,d=sheet();mark(d,'低阶卸力模型   /   768 个同分布初态','CLOSED-LOOP    /    POLICY')
    put(d,74,169,'放行越多，出错也越多吗？',55,INK,'b')
    put(d,74,263,'每次决策最终归入通过、错误释放或隔离。模仿和强化学习结果先按三个种子求平均。',31,GRAY)
    rows=read('learning/test03/iid/summary.csv')
    for x,name in [(76,'策略'),(656,'机械通过'),(1030,'错误释放'),(1400,'隔离'),(1640,'平均回报')]:
        put(d,x,355,name,28,P,'b')
    for j,(key,lab) in enumerate([('fixed','定时释放'),('probe_rule','阈值试拉'),('probe','模型试拉后读新观测'),('mask','同动作屏蔽新观测'),('bc_','行为克隆'),('ppo_','残差 PPO')]):
        y=443+j*81;bar(d,74,y-41,1844)
        put(d,76,y,lab,31,INK,'b')
        vals=[r for r in rows if (r['method'].startswith(key) if key.endswith('_') else r['method']==key)]
        for x,k,col in [(656,'passed',TEAL),(1030,'unsafe',WARM),(1400,'rejected',GRAY),(1640,'mean_utility',INK)]:
            val=np.mean([float(r[k])/(float(r['n']) if k!='mean_utility' else 1.) for r in vals])
            put(d,x,y,'%.1f%%'%(100*val) if k!='mean_utility' else '%.3f'%val,32,col,'n')
    bar(d,74,899,1844);put(d,74,949,'试拉提供额外信息，也会改变排线状态。平均回报采用本实验设定的错误释放和隔离代价。',29,INK)
    put(d,74,1016,'模型训练与评估独立于 Panda 整机。未部署至 H02。',26,GRAY)
    return a
def heat():
    a,d=sheet();mark(d,'接触诊断   /   按通道排列','H02    /    10 ms')
    put(d,74,182,'闭盖时，两侧手指仍在接触排线',54,INK,'b')
    put(d,74,268,'仿真法向力随时间变化。色阶统一，0.60 N 以上饱和。每一行代表一组接触。',30,GRAY)
    z=runs['H02'];t=z['t'];m=(t>=9.6)&(t<=11.2)
    series=[('食指衬',z['grip_N'][:,2]),('拇指衬',z['grip_N'][:,3]),('推盖工具',z['roller_N']),('浮动压条',z['pressure_N'])]
    for j,(name,v) in enumerate(series):
        y=390+j*105;put(d,76,y+37,name,35,INK,'b')
        vals=v[m]
        for i,r in enumerate(vals):
            intensity=np.clip(r/.6,0,1)**.65
            line=tuple(np.rint(np.array([241,239,247])*(1-intensity)+np.array([77,37,162])*intensity).astype(int))
            d.rectangle((337+1504*i/len(vals),y,337+1504*(i+1)/len(vals),y+74),line)
    for t0 in [9.6,10.,10.4,10.8,11.2]:
        px=337+1504*(t0-9.6)/1.6
        put(d,px,824,'%.1f s'%t0,27,GRAY,'m','mm')
    put(d,76,933,'工具推盖与两指夹持重叠 310 ms，压条承载与两指夹持重叠 230 ms。',32,INK,'b')
    put(d,76,1004,'10 ms 记录计数，阈值分别为工具 1 mN、双指各 10 mN 和压条 40 mN。',26,GRAY)
    return a
