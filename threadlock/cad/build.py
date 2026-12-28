from pathlib import Path
import subprocess
root=Path(__file__).resolve().parent
for p in root.glob('*.scad'):
 if p.stem=='tools':continue
 r=subprocess.run([r'C:\Program Files\OpenSCAD\openscad.exe','-o',p.stem+'.stl',p.name],capture_output=True,cwd=root)
 print(p.name,r.returncode,r.stderr.decode('utf8','replace'),flush=True)
 assert r.returncode==0 and p.with_suffix('.stl').stat().st_size>1000

