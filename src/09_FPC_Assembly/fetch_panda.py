"""Obtain only the published Panda model, accompanying attribution and referenced meshes."""
from pathlib import Path,PurePosixPath
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree as ET
import urllib.request as net
import time,json,re
COMMIT='0b8773ab17a2472e819ac366cd9f73d4df352435'
BASE=f'https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{COMMIT}/franka_emika_panda/'
ROOT=Path(__file__).resolve().parent/'vendor'/'franka_emika_panda'
def fetch(key):
    assert re.fullmatch(r'(?:assets/)?[A-Za-z0-9_-]+(?:\.(?:stl|obj|xml|md))?',key)
    out=ROOT/key
    out.parent.mkdir(parents=True,exist_ok=True)
    for j in range(4):
        try:
            if not out.exists():
                with net.urlopen(BASE+key,timeout=25) as r:raw=r.read()
                if not raw or raw.startswith(b'<!DOCTYPE'):raise ValueError(key)
                out.write_bytes(raw)
            raw=out.read_bytes()
            return key,dict(bytes=len(raw),sha256=sha256(raw).hexdigest())
        except Exception as e:
            print('retry',key,str(e),flush=True)
            if j>=3:raise
            time.sleep(1+j)
if __name__=='__main__':
    keys=['panda.xml','README.md','LICENSE']
    for key in keys:print(fetch(key),flush=True)
    xml=ET.parse(ROOT/'panda.xml')
    keys+=['assets/'+e.attrib['file'] for e in xml.findall('.//mesh[@file]')]
    with ThreadPoolExecutor(max_workers=6) as pool:records=dict(pool.map(fetch,sorted(set(keys))))
    (ROOT/'source.json').write_text(json.dumps(dict(url=BASE,commit=COMMIT,files=records),indent=2),encoding='utf-8')
    print('Pinned files',len(records),'bytes',sum(v['bytes'] for v in records.values()))
