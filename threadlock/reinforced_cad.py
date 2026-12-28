from reinforced import rigid_xml
from pathlib import Path
import subprocess,numpy as np
from xml.etree import ElementTree as ET
P=Path(__file__).parent/'cad';xml=rigid_xml()
(P/'M.xml').write_text(xml,encoding='utf8')
b=ET.fromstring(xml).find(".//body[@name='mf_tip']")
lines=['// Reinforced crosshead. mm in mf_tip local coordinates.','$fn=40;']
for g in b.findall('geom'):
 if not g.get('fromto'):continue
 endpoints=np.fromstring(g.get('fromto'),sep=' ').reshape(2,3)*1000
 lines+=['// '+g.get('name'),'hull(){']
 for p in endpoints:lines.append(f'translate({p.tolist()}) sphere(r={float(g.get("size"))*1000});')
 lines.append('}')
(P/'reinforced.scad').write_text('\n'.join(lines))
r=subprocess.run([r'C:\Program Files\OpenSCAD\openscad.exe','-o','reinforced.stl','reinforced.scad'],cwd=P,capture_output=True)
(P/'reinforced.log').write_bytes(r.stderr);print(r.returncode);assert r.returncode==0
