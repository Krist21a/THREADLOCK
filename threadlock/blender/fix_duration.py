"""Encode D/E/F from their original stills with presentation order equal to decode order."""
from pathlib import Path
import subprocess,sys,re,json,hashlib,shutil
R=Path(__file__).resolve().parents[1]
ff=sys.argv[1] if len(sys.argv)>1 else str(R.parent/'00_环境配置/tools/ffmpeg.exe')
def seconds(p):
    q=subprocess.run([ff,'-hide_banner','-i',str(p)],capture_output=True)
    h,m,s=re.search(r'Duration: (\d+):(\d+):([\d.]+)',q.stderr.decode('utf8','ignore')).groups()
    return int(h)*3600+int(m)*60+float(s)
out=R/'tmp'/('mux_v1')
out.mkdir(exist_ok=True,parents=True)
audit={}
for name,want in [('F_rework',60.20),('E_audit',39.),('D_compare',34.)]:
    src=R/'media'/(name+'.mp4')
    before=seconds(src)
    if abs(before-want)<.005:continue
    dest=out/(name+'.mp4')
    archive=out/(name+'_before.mp4')
    if not archive.exists():shutil.copyfile(src,archive)
    cmd=[ff,'-hide_banner','-loglevel','error','-n','-threads','1','-f','concat','-safe','0','-i',str(R/'blender'/(name+'.ffconcat')),'-an','-filter_threads','1','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-fps_mode','vfr','-c:v','libx264','-bf','0','-preset','veryfast','-crf','16','-threads','2','-video_track_timescale','10000','-movflags','+faststart','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',str(dest)]
    subprocess.run(cmd,check=True)
    actual=seconds(dest)
    print(name,before,actual,flush=True)
    assert abs(actual-want)<.005
    audit[name]=dict(before_s=before,corrected_s=actual,prior_sha=hashlib.sha256(archive.read_bytes()).hexdigest(),final_sha=hashlib.sha256(dest.read_bytes()).hexdigest())
    dest.replace(src)
if audit:(R/'audit/container_duration.json').write_text(json.dumps(audit,indent=2))

