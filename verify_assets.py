"""Verify exact release inputs. Run with Python 3.11+ from an unpacked, clean tree."""
from pathlib import Path
from hashlib import sha256
from html.parser import HTMLParser
from urllib.parse import urlparse,unquote
import sys
import re
import ast
import json, math
ROOT=Path(__file__).resolve().parent
INDEX=ROOT/'SHA256SUMS'
def paths():
    for p in ROOT.rglob('*'):
        rel=p.relative_to(ROOT)
        if {'.git','.venv','__pycache__','.pytest_cache'}.intersection(rel.parts):
            continue
        if p.is_symlink():raise ValueError(rel)
        if p==INDEX or not p.is_file():continue
        yield rel.as_posix(),p

class Links(HTMLParser):
    def __init__(self, folder):
        super().__init__()
        self.folder=folder
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        loc=a.get('href') or a.get('src')
        if not loc or loc.startswith('#') or urlparse(loc).scheme=='https':return
        if a.get('id')=='local' and 'hidden' in a:return
        path=(self.folder/unquote(urlparse(loc).path)).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():raise ValueError(loc)

def scan():
    out=[]
    for name,p in sorted(paths()):
        limit=50*1024**2
        if name in ('threadlock/cinema/THREADLOCK_G.mp4','threadlock/cinema/THREADLOCK_G_silent.mp4'):
            limit=55*1024**2
        if p.stat().st_size>limit:raise ValueError(name)
        if p.suffix not in ('','.scad','.csg','.ps1','.wav','.blend','.npy','.gif','.py','.md','.csv','.txt','.xml','.json','.svg','.jpg','.png','.mp4','.npz','.cpp','.obj','.stl','.html','.js','.css','.cff','.yml'):
            raise ValueError(name)
        b=p.read_bytes()
        if p.suffix in ('.scad','.csg','.ps1','.json','.csv','.md','.py','.cpp','.html','.js','.css','.txt','.xml','.cff','.yml'):
            s=b.decode('utf-8-sig')
            if re.search(r'(?i)(?:[a-z]:[\\/](?:users|工程仿真|仿真环境)|/home/[\w.-]+/|/Users/[\w.-]+/|gh[pousr]_[\w]{28,}|github_pat_[\w]{30,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY|AKIA[A-Z0-9]{16}|\bsk-[\w-]{32,})',s):
                raise ValueError('Inspect sensitive string in '+name)
            if name=='threadlock/dashboard/motion.js':
                if not s.startswith('const lab='):raise ValueError(name)
                obj=json.loads(s[len('const lab='):].strip().removesuffix(';'))
                if len(obj['matrices'])!=16*len(obj['t'])*len(obj['names']):raise ValueError(name)
                if any(len(tris)%9 for _,rgb,tris in obj['shapes']):raise ValueError(name)
                for block in [obj['matrices']]+[x[2] for x in obj['shapes']]:
                    if not all(type(x) in (int,float) and math.isfinite(x) for x in block):raise ValueError(name)
            if p.suffix=='.py':ast.parse(s,filename=name)
            if p.suffix=='.html':Links(p.parent).feed(s)
            if p.suffix=='.md' and '/vendor/' not in name and name not in ('threadlock/assets/panda/README.md','threadlock/assets/wonik_allegro/README.md'):
                for loc in re.findall(r'\]\(([^) \n]+)\)',s):
                    if loc.startswith(('https://','http://','#')):continue
                    q=(p.parent/unquote(urlparse(loc).path)).resolve()
                    if not q.is_relative_to(ROOT) or not q.exists():raise ValueError((name,loc))
        out.append(sha256(b).hexdigest()+'  '+name)
    return out

if __name__=='__main__':
    items=scan()
    old=INDEX.read_text(encoding='utf8').splitlines()
    if old!=items:
        raise SystemExit('Manifest differs: '+repr(sorted(set(items)^set(old))[:8]))
    print('PASS:',len(items),'files with matching SHA-256, file types, syntax and local links')
