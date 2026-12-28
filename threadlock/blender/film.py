"""Compose logged Blender frames without interpolation. Run from the project root.
Python 3, Pillow, NumPy, ffmpeg 7. Open the per-cut CSVs to recover all source samples.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from functools import lru_cache
import numpy as np
import argparse,csv,json,sys,hashlib,subprocess,os,time

D=Path(__file__).resolve().parent
ROOT=D.parent
M=ROOT/'media'
CACHE=D/'plates'
CACHE.mkdir(exist_ok=True)
M.mkdir(exist_ok=True)
fontdir=Path(os.getenv('WINDIR','C:/Windows'))/'Fonts'
WHITE='#fcfcff'; BG='#f6f5fa'; INK='#1e1c2e'; DARK='#27194a'; P='#603eba'; LAV='#a78ee7'; VIO='#7a51d6'; TEAL='#087a78'; WARM='#ab5324'; GRAY='#626276'; PALE='#e7e2f6'
@lru_cache(None)
def font(size,kind='r'):
    return ImageFont.truetype(str(fontdir/{'r':'msyh.ttc','b':'msyhbd.ttc','m':'consola.ttf','n':'consolab.ttf','d':'bahnschrift.ttf'}[kind]),size)
def put(draw,x,y,label,size,col=INK,style='r',anchor='lm'):
    draw.text((x,y),str(label),font=font(size,style),fill=col,anchor=anchor)
def bar(draw,x0,y,x1,height=2,color=PALE):
    draw.rectangle((x0,y,x1,y+height-1),color)
def sheet():
    a=Image.new('RGB',(1920,1080),WHITE)
    return a,ImageDraw.Draw(a)
def mark(d,label,sub,accent=P):
    d.rounded_rectangle((74,52,94,89),radius=5,fill=accent)
    d.rounded_rectangle((100,38,120,75),radius=5,fill=accent)
    put(d,143,64,'THREADLOCK',34,INK,'d')
    put(d,409,63,'/',28,LAV,'n')
    put(d,457,65,label,25,GRAY,'r')
    put(d,1846,65,sub,25,accent,'n','rm')
def save(img,path):
    if img.mode!='RGB':img=img.convert('RGB')
    img.save(path,quality=94,subsampling=0,optimize=False)
def image(path,size=None):
    with Image.open(path) as im:
        if size and im.size!=size:
            return im.convert('RGB').resize(size,Image.Resampling.LANCZOS)
        return im.convert('RGB')
def trace(k):
    with np.load(ROOT/'trajectories'/(k+'.npz'),allow_pickle=False) as f:
        return {a:f[a] for a in f.files if a in ('t','latch_angle','grip_N','roller_N','pressure_N','depth','pull_N','phase','dense','columns','hold_idx')}
runs={k:trace(k) for k in ['dev01','dev02','H02','R01']}
table={}
for job,folder,k in [('main','main','dev02'),('complete','continuous','H02'),('misfit','shallow','dev01'),('rework','recovery','R01'),('hero','hero','dev02')]:
    for x in json.loads((D/(job+'.json')).read_text(encoding='utf-8-sig')):
        table[folder+'/'+x['name']]=k,x['frame'],x['camera']
def src(key):return D/(key+'.png')
def track(key):
    k,f,c=table[key]
    return [k+'.npz',f,f-1,round(float(runs[k]['t'][f-1]),6),str(runs[k]['phase'][f-1]),c]
def frame(key):return table[key][1]
def signals(key):
    k,f,c=table[key];z=runs[k];i=f-1
    return z['t'][i],np.rad2deg(z['latch_angle'][i]),z['depth'][i],min(z['grip_N'][i,2:]),z['roller_N'][i],z['pressure_N'][i]
def items(folder,prefix,low=-1,high=9999):
    return sorted(k for k in table if k.startswith(folder+'/'+prefix) and low<=frame(k)<=high)
def never_minus_zero(x,scale=.005):return 0 if abs(x)<scale else x
def art(a,d,key,headline,caption,label,counter):
    im=image(src(key),(1328,747));a.paste(im,(536,145))
    mark(d,'双臂灵巧操作  /  柔性电子装配',counter)
    bar(d,74,145,477,3,P)
    put(d,74,201,label,25,P,'n')
    for j,t in enumerate(headline.split('|')):put(d,71,363+91*j,t,64,INK,'b')
    for j,t in enumerate(caption.split('|')):put(d,75,648+52*j,t,31,GRAY)
    k,f,c=table[key]
    put(d,75,950,'MUJOCO   /   BLENDER',24,P,'n')
    put(d,1848,950,'%s   ·   %.2f s   /   %s'%(k,signals(key)[0],c),25,GRAY,'m','rm')
def slide(key,title,sub,overtitle,code):
    a,d=sheet();art(a,d,key,title,sub,overtitle,code);return a
def full(key,title,note,tag):
    a=image(src(key),(1920,1080))
    # Quiet high-contrast caption band; no overpainting of the central contact area.
    d=ImageDraw.Draw(a);d.rectangle((0,910,1920,1080),WHITE)
    bar(d,75,954,83,80,P)
    put(d,113,968,title,39,INK,'b'); put(d,114,1030,note,27,GRAY)
    put(d,1842,962,tag,27,P,'n','rm')
    k,f,c=table[key];put(d,1842,1028,'%s    %05.2f s'%(k,signals(key)[0]),25,GRAY,'m','rm')
    return a
def match(key,other):
    a,d=sheet();mark(d,'同初态开发对照   /   按推盖阶段对齐','01  /  FALSE LOCK')
    put(d,74,169,'翻盖都已闭合，排线插入深度却相差两毫米以上',49,INK,'b')
    for x,v,color,label in [(74,key,WARM,'初始视角'),(983,other,TEAL,'校准后插接')]:
        a.paste(image(src(v),(860,484)),(x,258))
        t,q,h,g,r,s=signals(v)
        put(d,x,795,label,36,color,'b');put(d,x+858,795,'%s   %05.2f s'%(track(v)[0].split('.')[0],t),25,GRAY,'m','rm')
        put(d,x,873,'最浅角  %.3f mm       盖角  %.1f°       压条  %.3f N'%(h,never_minus_zero(q,.05),s),29,INK,'r')
    bar(d,74,944,1842,2)
    put(d,74,1009,'两次独立开发试验。画面数值来自各自当前采样点；标题比较的是最终状态。'.replace('；','，'),29,GRAY)
    return a
def audit(key,summary=False):
    t,angle,h,g,r,shoe=signals(key)
    a,d=sheet();mark(d,'接触载荷  /  求解器记录','H02   ·   %05.2f  s'%t)
    put(d,73,166,'压条何时接过载荷？',54,INK,'b')
    a.paste(image(src(key),(1096,617)),(74,244))
    k,f,c=table[key];z=runs[k]
    check='中心剖面' if c=='section' else '外部视角'
    put(d,74,920,check+'    /    最浅角深度  %.3f mm'%h,33,INK,'b')
    put(d,74,996,'读取 10 ms 日志。仿真接触力未经实物标定。',27,GRAY)
    series=[('翻盖角度',np.rad2deg(z['latch_angle']),110,'°',P),('两指法向合力中较小值',np.min(z['grip_N'][:,2:],axis=1),.75,'N',TEAL),('推盖工具法向力',z['roller_N'],max(.42,z['roller_N'][973:1112].max()*1.04),'N',WARM),('压条法向力',z['pressure_N'],.29,'N',VIO)]
    start,end=9.6,11.2
    for j,(label,y,top,unit,color) in enumerate(series):
        l=1220;rt=1842;y0=249+j*187
        val=never_minus_zero(y[f-1],.05 if j==0 else .0005)
        put(d,l,y0,label,25,GRAY,'r')
        put(d,rt,y0,(('%.1f' if j==0 else '%.3f')%val)+' '+unit,31,color,'b','rm')
        coords=[(l+(rt-l)*(u-start)/(end-start),y0+132-90*float(np.clip(v/top,0,1))) for u,v in zip(z['t'][955:1123],y[955:1123]) if start<=u<=end]
        bar(d,l,y0+132,rt,2)
        d.line(coords,fill='#dcdbe6',width=3)
        xx=l+int((rt-l)*np.clip((t-start)/(end-start),0.,1.))
        visible=[p for p in coords if p[0]<=xx+1.]
        if len(visible)>1:d.line(visible,fill=color,width=4,joint='curve')
        d.line([(xx,y0+40),(xx,y0+135)],fill=color,width=2)
        yy=y0+132-90*float(np.clip(val/top,0,1))
        d.ellipse((xx-6,yy-6,xx+6,yy+6),fill=color)
    put(d,1220,994,'9.60 s',23,GRAY,'m');put(d,1842,994,'11.20 s',23,GRAY,'m','rm')
    return a

def count_card():
    a,d=sheet();mark(d,'同初态对照   /   开发集','03    /    ABLATION')
    put(d,73,183,'拿掉接触，翻盖还能关上吗？',56,INK,'b')
    put(d,74,276,'每行一次试验。最浅角深度和压条力取自评分记录，不能据此估计可靠性。',31,GRAY)
    for x,name in [(76,'实验条件'),(564,'撤离后最浅角'),(1004,'压条最小力'),(1340,'复核最大盖角'),(1717,'通过')]:put(d,x,373,name,29,P,'b')
    for j,(k,name) in enumerate([('normal_1_fixed','保持后定时卸力'),('normal_1_late','先松再推盖'),('normal_1_absent','推盖指不接近'),('normal_1_hover','悬停'),('nocontact_1_fixed','去除手盖接触'),('noshoe_1_fixed','去除压条接触')]):
        record=json.loads((ROOT/'trajectories'/('D_'+k+'.json')).read_text())['score']
        y=456+82*j; bar(d,74,y-41,1840)
        for x,v in [(76,name),(564,'%7.3f mm'%record['end_mm']),(1004,'%.3f N'%record['pressure_N']),(1340,'%.3f°'%record['max_angle_deg']),(1717,'是' if record['passed'] else '否')]:
            put(d,x,y,v,31,TEAL if x==1717 and record['passed'] else INK,'r')
    put(d,76,992,'D 系列  /  seed 1    ·    预开盖基线    ·    机械保持与电气导通分别评估',27,GRAY)
    return a
class Cut:
    def __init__(self,tag):
        self.tag=tag;self.edits=[]
    def add(self,key,duration,code,fn=None,k2=None):
        plate=CACHE/('_'.join(code.replace('/',' ').split())+'.jpg')
        if fn and not plate.exists():save(fn(),plate)
        if not fn:plate=src(key)
        if not plate.is_file():raise FileNotFoundError(plate)
        self.edits.append((duration,plate,key,k2))
    def seq(self,keys,seconds,code,renderer):
        assert keys
        for j,key in enumerate(keys):
            duration=round((j+1)*seconds*100/len(keys))-round(j*seconds*100/len(keys))
            self.add(key,duration,code+'_'+key.replace('/','_'),lambda:renderer(key))
    def still(self,key,seconds,code,title,body,en,index):
        self.add(key,round(seconds*100),code,lambda:slide(key,title,body,en,index))
    def encode(self,ffmpeg,threads=2):
        out=M/(self.tag+'.mp4')
        clock=0;lines=['ffconcat version 1.0']
        with (M/(self.tag+'.csv')).open('w',newline='',encoding='utf-8-sig') as fp:
            w=csv.writer(fp);cols=['trajectory','blender_frame','sample','sim_s','phase','camera']
            w.writerow(['pts_s','duration_s','asset','source_key',*cols,'right_key',*['right_'+v for v in cols]])
            for dt,plate,key,k2 in self.edits:
                assert dt>=1
                lines+=["file '"+plate.relative_to(D).as_posix()+"'",'option framerate 100','duration %.2f'%(dt/100)]
                w.writerow([clock/100,dt/100,plate.relative_to(ROOT).as_posix(),key,*(track(key) if key else ['']*6),k2 or '',*(track(k2) if k2 else ['']*6)])
                clock+=dt
        # Use a final 10 ms reference to preserve the duration of the last static plate.
        if self.edits[-1][0]>1:
            lines[-1]='duration %.2f'%((self.edits[-1][0]-1)/100)
            lines+=lines[-3:-1]+['duration 0.01']
        p=D/(self.tag+'.ffconcat')
        p.write_text('\n'.join(lines)+'\n',encoding='utf8')
        cmd=[str(ffmpeg),'-hide_banner','-loglevel','error','-y','-threads','1','-f','concat','-safe','0','-i',str(p),'-an','-filter_threads','1','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-fps_mode','vfr','-c:v','libx264',*(['-bf','0'] if self.tag.startswith(('D_','E_','F_')) else []),'-preset','veryfast','-crf','16','-threads',str(threads),'-video_track_timescale','10000','-movflags','+faststart','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',str(out)]
        subprocess.run(cmd,check=True)
        print(self.tag,len(self.edits),clock/100,out.stat().st_size,flush=True)
