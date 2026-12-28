"""Decode each MP4, validate all frame mappings, report numerical endpoints and hashes."""
from pathlib import Path
from hashlib import sha256
import subprocess, sys, json, csv, re, numpy as np
D=Path(__file__).resolve().parent; root=D.parent; media=root/'media'
ff=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root.parent/'00_环境配置/tools/ffmpeg.exe'
def digest(p):return sha256(p.read_bytes()).hexdigest()
source={};reports={}
for tag in ['H02','R01','contrast','baked']:
    d=json.loads((D/tag/'readback.json').read_text())
    k=d['source']['trajectory'].replace('\\','/').split('/')[-1]
    p=root/'trajectories'/k
    assert digest(p)==d['source']['sha256']
    with np.load(p,allow_pickle=False) as z:source[k]=(z['t'],z['phase'])
    assert len(source[k][0])==d['number_of_samples']
for f in sorted(media.glob('[ABCDE]_*.mp4')):
    p=f.with_suffix('.csv')
    with p.open(encoding='utf-8-sig') as fp:rows=list(csv.DictReader(fp))
    expected=[];total=0.;guided=0
    for r in rows:
        assert abs(float(r['pts_s'])-total)<.0001 and (root/r['asset']).is_file()
        expected.append(total);total+=float(r['duration_s'])
        for side in ('','right_'):
            k=r[side+'trajectory']
            if not k:continue
            t,phase=source[k];i=int(r[side+'sample'])
            assert i+1==int(r[side+'blender_frame'])
            assert abs(float(r[side+'sim_s'])-t[i])<.0001 and phase[i]==r[side+'phase']
            if f.stem=='C_replay':assert k=='H02.npz' and abs(expected[-1]-t[i])<.0001
            guided+=1
    if float(rows[-1]['duration_s'])>.01:expected.append(total-.01)
    args=[str(ff),'-hide_banner','-nostdin','-xerror','-threads','1','-filter_threads','1','-i',str(f),'-an','-vf','showinfo','-fps_mode','passthrough','-f','null','-']
    q=subprocess.run(args,capture_output=True,check=True)
    msg=q.stderr.decode('utf-8',errors='replace')
    decoded=[float(a) for a in re.findall(r'\bn:\s*\d+\s+pts:\s*\d+\s+pts_time:([.0-9]+)',msg)]
    assert '1920x1080' in msg and 'Video: h264' in msg
    assert len(expected)==len(decoded),(f.name,len(decoded),len(expected))
    max_error=max(abs(a-b) for a,b in zip(decoded,expected))
    assert max_error<.001
    reports[f.name]=dict(sha256=digest(f),csv_sha256=digest(p),decoded_frames=len(decoded),
                         duration_s=round(total,4),max_pts_error_s=round(max_error,8),trace_links=guided,
                         resolution='1920x1080',content='H.264, no audio')
    print(f.name,reports[f.name],flush=True)
assert len(reports)==5
(media/'validation.json').write_text(json.dumps(reports,indent=2))
