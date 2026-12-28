"""Lossless frame ordering, one H.264 encode. Python 3.10+, FFmpeg with libx264."""
from pathlib import Path
import argparse,csv,hashlib,subprocess,time,struct,json,wave
C=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('ffmpeg',nargs='?',default='ffmpeg')
ap.add_argument('--wait',action='store_true',help='wait for complete trailing PNGs as Blender finishes')
ap.add_argument('--stem',default='THREADLOCK_G')
args=ap.parse_args()
ff=[args.ffmpeg,'-xerror','-hide_banner','-nostdin','-loglevel','error','-n']
silent=C/(args.stem+'_silent.mp4')
sound=C/(args.stem+'.mp4')
tmp=C/(args.stem+'.encoding.mp4')
tmp2=C/(args.stem+'.mux.mp4')
assert not any(x.exists() for x in (silent,sound,tmp,tmp2)), 'Choose a fresh --stem to keep existing outputs.'
count=768;fps=24
with wave.open(str(C/'mechanics.wav'),'rb') as f:
    assert f.getnframes()==48000*32 and f.getnchannels()==2 and f.getframerate()==48000
rows=list(csv.DictReader((C/'frames.csv').open()))
assert len(rows)==count and all(int(r['frame'])==i+1 for i,r in enumerate(rows))
color='scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
title=['-metadata','title=THREADLOCK  /  G','-metadata','comment=Single Blender Cycles camera. MuJoCo H02 simulation, variable speed.']
opts=['-movflags','+faststart','-video_track_timescale','24000']
params=['-threads','2','-f','image2pipe','-framerate',str(fps),'-vcodec','png','-i','pipe:0',
    '-map','0:v:0','-frames:v',str(count),'-an','-filter_threads','1','-vf',color,'-c:v','libx264',
    '-preset','fast','-threads','3','-crf','14','-profile:v','high','-level','4.2','-g','48',
    '-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
    '-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709']
if not args.wait:
    assert all((C/'frames'/('G_%04d.png'%i)).exists() for i in range(1,count+1))
def read_frame(i):
    p=C/'frames'/('G_%04d.png'%i)
    start=time.monotonic()
    while True:
        try:
            buf=p.read_bytes()
            if buf.endswith(b'\0\0\0\0IEND\xaeB\x60\x82'):
                assert buf[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',buf[16:24])==(1920,1080)
                return buf
        except (FileNotFoundError,PermissionError):pass
        if not args.wait or time.monotonic()-start>175:raise IOError(f'Frame missing or incomplete: {p}')
        time.sleep(.75)
p=subprocess.Popen(ff+params+title+opts+[str(tmp)],stdin=subprocess.PIPE,creationflags=getattr(subprocess,"BELOW_NORMAL_PRIORITY_CLASS",0))
seen=set()
with (C/'checks'/(args.stem+'-frames.csv')).open('w',newline='') as f:
    writer=csv.writer(f);writer.writerow(['frame','movie_s','H02_step','bytes','sha256_png'])
    try:
        for i,row in enumerate(rows,1):
            buf=read_frame(i);h=hashlib.sha256(buf).hexdigest()
            assert h not in seen,'Duplicate source frame'
            seen.add(h)
            writer.writerow([i,row['movie_s'],row['step'],len(buf),h])
            p.stdin.write(buf)
            if i%48==0:print(f'Encoded input {i:04d} / {count}',flush=True);f.flush()
    finally:
        p.stdin.close();result=p.wait()
assert result==0 and len(seen)==count
subprocess.run(ff+['-i',str(tmp),'-i',str(C/'mechanics.wav'),'-map','0:v:0','-map','1:a:0',
    '-c:v','copy','-c:a','aac','-b:a','256k','-ar','48000','-t','32','-threads','2',
    '-metadata','title=THREADLOCK  /  G','-metadata','comment=Single Blender Cycles camera. MuJoCo H02 simulation, variable speed. Synthesized mechanical sound effects.']+opts+[str(tmp2)],check=True)
tmp.rename(silent);tmp2.rename(sound)
print('OK',silent,sound,flush=True)

