"""Decode from disk with FFmpeg, verify timing, stream identity, source and output hashes."""
import csv,json,hashlib,re,sys,subprocess,argparse
from pathlib import Path
import numpy as np
C=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('ffmpeg',nargs='?',default='ffmpeg')
parser.add_argument('--stem',default='THREADLOCK_G')
parser.add_argument('--pngs',action='store_true')
args=parser.parse_args()
silent=C/(args.stem+'_silent.mp4');film=C/(args.stem+'.mp4')
def decode(p,*options):
    result=subprocess.run([args.ffmpeg,'-nostdin','-hide_banner','-xerror','-threads','2','-i',
                           str(p),'-filter_threads','1',*options],check=True,capture_output=True)
    return result.stdout,result.stderr.decode('utf8',errors='replace').replace('\r','\n')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def payload(p):
    b,log=decode(p,'-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-')
    assert 'Duration: 00:00:32.00, start: 0.000000' in log
    assert '1920x1080' in log and 'Video: h264' in log and 'yuv420p(tv, bt709' in log
    assert '24 fps' in log
    assert ('Audio: aac' in log)==(p==film)
    return b.decode().strip().split('=')[-1]
h=payload(film)
assert h==payload(silent),'Different video track'
buf,log=decode(film,'-map','0:v:0','-an','-vf','showinfo,scale=160:90:flags=area,format=gray','-fps_mode','passthrough','-threads','1','-f','rawvideo','-')
assert 'time_base: 1/24000, frame_rate: 24/1' in log
points=re.findall(r' n:\s*(\d+) pts:\s*(\d+) pts_time:\S+\s+duration:\s*(\d+).+? checksum:([A-F0-9]+)',log)
assert len(points)==768,len(points)
for i,(idx,pts,duration,checksum) in enumerate(points):
    assert (int(idx),int(pts),int(duration))==(i,i*1000,1000)
small=np.frombuffer(buf,dtype=np.uint8).reshape(768,90,160).astype('float32')
means=small.mean(axis=(1,2));std=small.std(axis=(1,2))
changes=np.abs(np.diff(small,axis=0)).mean(axis=(1,2))
assert means.min()>5 and std.min()>4 and len(set(x[-1] for x in points))==768
sound,stat=decode(film,'-map','0:a:0','-af','ebur128=peak=true','-ac','2','-ar','48000','-c:a','pcm_f32le','-f','f32le','-')
x=np.frombuffer(sound,dtype='<f4').reshape(-1,2)
assert len(x)==48000*32 and np.isfinite(x).all()
loud=float(re.findall(r'I:\s*(-?[.\d]+) LUFS',stat)[-1])
peak=float(re.findall(r'Peak:\s*(-?[.\d]+) dBFS',stat)[-1])
assert peak<=0 and -35<loud<-12
rows=list(csv.DictReader((C/'checks'/(args.stem+'-frames.csv')).open()))
assert len(rows)==len(set(x['sha256_png'] for x in rows))==768
if args.pngs:
    for i,row in enumerate(rows,1):
        assert int(row['frame'])==i and row['sha256_png']==sha(C/'frames'/('G_%04d.png'%i))
with (C/'checks'/(args.stem+'-decoded.csv')).open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['frame','pts_24000','duration_24000','checksum_yuv','gray_mean_160x90','mean_abs_change_160x90'])
    for i,pt in enumerate(points):
        w.writerow([i+1,*pt[1:],round(float(means[i]),5),round(float(changes[i-1]),5) if i else ''])
report=dict(frames=768,decoded_unique_checksums=768,width=1920,height=1080,seconds=32,fps=24,
    constant_pts_step='1000 / 24000 s',codec='H.264 High, yuv420p, BT.709',matching_video_stream_sha256=h,
    source_unique_images=768,original_png_rechecked=args.pngs,
    decoded_audio=dict(codec='AAC stereo',rate=48000,samples_per_channel=len(x),integrated_LUFS=loud,true_peak_dBTP=peak),
    minimum_gray_mean=float(means.min()),minimum_gray_std=float(std.min()),
    max_gray_MAD=float(changes.max()),max_change_at_frame=int(changes.argmax()+2),
    bytes={p.name:p.stat().st_size for p in (film,silent)},
    sha256={p.name:sha(p) for p in (film,silent,C/'THREADLOCK_G.blend',C/'frames.csv',C/'mechanics.wav')})
(C/'checks'/(args.stem+'-verification.json')).write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))

