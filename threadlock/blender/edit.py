"""Author all cuts and source maps. No use of interpolated robot poses."""
from film import *
from findings import participants,heat,learning,world
h=items('continuous','h')
x=items('continuous','x')
v=items('recovery','v')
def segment(c,lo,hi,seconds,code,title,note,section=False):
    keys=[k for k in (x if section else h) if lo<=frame(k)<=hi]
    c.seq(keys,seconds,'clip'+code,lambda k:full(k,title,note,code))
def intro(c):
    c.still('hero/wide',4.6,'title','双臂协作|精密装配','Franka Panda × 2|Allegro Hand|柔性电子装配仿真','PROJECT  /  THREADLOCK','01    /    ROBOT CELL')
    c.still('hero/palm',4.2,'hand','一只手|两项任务','拇指与食指稳住排线。|中指绕过夹持区，|单独操作翻盖。','16  JOINTS','02    /    DEXTERITY')
    c.still('hero/foil',3.8,'foil','30 路导体','0.50 mm 节距|15.50 mm 排线宽度|0.30 mm 补强端厚度','FLEXIBLE CIRCUIT','03    /    SCALE')
    c.still('hero/front',4.1,'latch','被动前翻盖','FH12A 规格重建|上接点，水平插入。|盖轴无主动执行器。','19.5 × 7 × 2  mm','04    /    CONNECTOR')
def process(c):
    segment(c,1,155,6.8,'01    /    OPEN','无名指从前缘下方抬起翻盖','开盖指甲与连接器直接接触。抬起后退出，让出插接路径。')
    segment(c,156,282,3.4,'02    /    RETURN','手掌转移到供料区','双臂从各自的安装基座接近同一条排线。')
    segment(c,283,436,5.0,'03    /    PINCH','两端夹持，准备抬升','平行夹爪托住尾部，前手两指从侧面夹持。')
    segment(c,437,590,5.4,'04    /    CARRY','双臂共同运输','19 段离散排线在重力、惯性和接触力下变形。')
    segment(c,591,794,4.6,'05    /    REGISTER','调整端部位置','检测基准与带端的相对偏差，用带遮挡的模拟读数微调。')
    segment(c,795,915,6.1,'06    /    INSERT','露金面向上，沿板面水平插入','检查最浅角，防止倾斜的另一端留在入口。')
    segment(c,916,998,4.9,'07    /    HOLD','后爪释放，前手继续夹紧','拇指与食指保持支撑，中指接近翻盖。')
    segment(c,999,1058,4.2,'08    /    CLOSE','中指驱动压梁','盖轴由外部接触推动，越过被动卡止点后继续闭合。')
    segment(c,1059,1158,4.4,'09    /    UNLOAD','减小夹持力，撤离工具','复核原来的夹持是否已解除。')
    segment(c,1159,1248,4.1,'10    /    PROOF','扰动后复核机械保持','施加已声明的开盖扰动与尾部回拉，末态最浅角 3.500 mm。')
def section(c):
    segment(c,20,142,5.2,'11    /    SECTION','剖面慢放  ·  指甲抬起翻盖','镜头沿中心面剖切，保留原始仿真位姿。',True)
    segment(c,994,1058,6.1,'12    /    SECTION','剖面慢放  ·  载荷转移','压条贴合排线时，原夹持仍在持续。',True)
def paired(c,seconds=6):
    left=items('shallow','s')
    right=items('main','s')
    for i,k in enumerate(left):
        v2=right[round(i*(len(right)-1)/(len(left)-1))]
        dt=round((i+1)*seconds*100/len(left))-round(i*seconds*100/len(left))
        c.add(k,dt,'pair_%d'%i,lambda:match(k,v2),v2)
    c.add(left[-1],300,'pair_%d'%(len(left)-1),lambda:match(left[-1],right[-1]),right[-1])
def recovery(c):
    def part(lo,hi,sec,num,headline,text):
        keys=[key for key in v if lo<=frame(key)<=hi]
        c.seq(keys,sec,'rep'+num,lambda k:full(k,headline,text,'R01    /    '+num))
    part(880,960,3.7,'01','进给中断，拒绝闭盖','9.59 s 的两角观测值为 1.840 与 1.857 mm，未达到预设深度。')
    part(961,1181,4.6,'02','保持夹持，退出并重新对准','翻盖仍然打开。原排线退出入口后再次定位。')
    part(1182,1303,5.5,'03','第二次插接通过深度检查','13.02 s 的两角观测值为 3.538 与 3.513 mm，允许开始推盖。')
    part(1304,1485,3.3,'04','确认到位后再闭盖','这是受控进给中断后的闭盖前修复。')
    part(1486,1636,3.4,'05','撤手后复核','16.35 s 的两角观测值为 3.492 与 3.481 mm。电气导通未测。')
def forces(c):
    c.still('hero/entry',4.6,'forcestart','谁在承载？','夹持、推盖和压条|属于不同的受力路径。|下页紫色曲线为盖角。','LOAD TRANSFER','H02    /    DIAGNOSTICS')
    for keys,sec in [([k for k in h if 961<=frame(k)<=993],3.4),([k for k in x if 994<=frame(k)<=1058],11.5),([k for k in h if 1059<=frame(k)<=1121],5.8)]:
        c.seq(keys,sec,'force',audit)
    c.still('continuous/x1248',5.8,'forceend','0.216 N','扰动后压条法向力|来自接触求解。|不代表实物额定保持力。','MECHANICAL HOLD','H02    /    FINAL STATE')
def end(c):
    c.still('continuous/h1248',5.1,'conclusion','闭合之后|再看深度','开盖到复核用时 12.47 s。|一次机械保持通过，|电气导通仍待实测。','H02  /  SIMULATION','THREADLOCK    /    22')
def script(tag):
    c=Cut(dict(A='A_technical',B='B_highlights',C='C_replay',D='D_compare',E='E_audit')[tag])
    if tag=='C':
        for i,k in enumerate(h):
            dt=(frame(h[i+1])-frame(k)) if i+1<len(h) else 1
            c.add(k,dt,'raw')
    if tag in 'AB':
        intro(c);process(c);section(c)
        if tag=='B':
            c.seq([k for k in x if 998<=frame(k)<=1058],5.6,'force',audit)
            end(c)
        else:
            c.still('main/r0745',6.4,'op1','如何判断|何时能放手','记录夹持与推盖接触|同步存在的时间，|再检查卸力后的保持。','RESEARCH QUESTION','02    /    CONTACT')
    if tag in 'AE':
        forces(c)
        c.add(None,790,'heat',heat)
    if tag=='A':
        c.add(None,880,'counts',count_card)
        c.add(None,1020,'p1',participants)
        c.still('main/e0744',5.4,'op2','浅插也能|合上翻盖','两组同初态开发记录|最终盖角都接近零。|对比排线与后挡的距离。','INSPECTION','03    /    DEPTH')
    if tag in 'AD':
        paired(c)
        c.still('recovery/v0960',4.5,'rework','闭盖前|发现浅插','独立修复试验 R01|保留原工件，|再次执行退出和插入。','REWORK','04    /    RETRY')
        recovery(c)
    if tag=='A':
        c.add(None,1030,'world',world)
        c.add(None,1090,'learning',learning)
        c.still('continuous/h0001',5.1,'replay','全流程回放','H02 由闭合状态开始。|切换机位，连续保留|同一条轨迹的物理时间。','12.47  SECONDS','05    /    REAL TIME')
        # Use constant dimensions and the same pixel format for the concat demuxer.
        for i,k in enumerate(h):
            dt=frame(h[i+1])-frame(k) if i+1<len(h) else 1
            c.add(k,dt,'real_'+str(i),lambda:image(src(k)))
        end(c)
    return c
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tags',nargs='?',default='CBEDA')
    p.add_argument('--ffmpeg',type=Path,default=ROOT.parent/'00_环境配置/tools/ffmpeg.exe')
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--preview',action='store_true')
    a=p.parse_args()
    if a.preview:
        tests=[slide('hero/wide','双臂协作|精密装配','Franka Panda × 2|Allegro Hand|柔性电子装配仿真','PROJECT  /  THREADLOCK','01    /    ROBOT CELL'),count_card(),audit('continuous/h1026'),full('continuous/h0086','从前缘下方抬起翻盖','指甲与翻盖接触，独立打开翻盖。','01    /    OPEN')]
        b=Image.new('RGB',(1600,900))
        for i,im in enumerate(tests):b.paste(im.resize((800,450)),((i%2)*800,(i//2)*450))
        save(b,D/'design.jpg')
    else:
        for tag in a.tags:script(tag).encode(a.ffmpeg,a.threads)

