"""Read only, stdlib-only vendor audit. No CAD, drawing text or mesh export."""
import argparse, datetime, hashlib, io, json, re, urllib.parse, urllib.request, zipfile
from pathlib import Path

CL = 'CL0586-0556-5-55'
BASE = 'https://www.hirose.com/en/product/p/' + CL
REF = 'https://www.hirose.com/corporate/en/terms/'
ZIP = Path.home() / 'Downloads' / 'FH12A-30S-0.5SH(55)_CL05860556555_3dstep.zip'
def digest(data):
    return hashlib.sha256(data).hexdigest()

def step_audit(zpath):
    with zipfile.ZipFile(zpath) as packet:
        if packet.testzip():
            raise ValueError("corrupt archive")
        raw = packet.read("FH12A-30S-0.5SH.stp")
        terms = packet.read("Read me.pdf")
    stp = raw.decode("ascii")
    if "SI_UNIT(.MILLI.,.METRE.)" not in stp:
        raise ValueError("expected millimeters")
    xyz = dict(re.findall(r"#(\d+)\s*=\s*CARTESIAN_POINT\([^,]*,\(([^()]+)\)", stp))
    refs = re.findall(r"VERTEX_POINT\([^,]*,#(\d+)\)", stp)
    axes = zip(*(tuple(map(float, xyz[r].split(','))) for r in refs))
    ext = [round(max(a)-min(a), 6) for a in axes]
    return dict(filename=zpath.name, archive_sha256=digest(zpath.read_bytes()),
                part_sha256=digest(raw), readme_sha256=digest(terms),
                exported_at=re.search(r"FILE_NAME\('[^']+','([^']+)'", stp)[1],
                unit='mm', vertex_count=len(refs), vertex_extent_xyz_mm=ext,
                matches_10_part=digest(raw)=="254ea9bd5f76408893331513679b2fbd2969d84a5c688db939fb4a23a6fd0396",
                license="Read me.pdf. Simplified, personal noncommercial review only. Do not modify or redistribute.")

def href(name):
    root = "series/FH12" if name=="product_series_catalog" else "products/"+CL
    base = "https://www.hirose.com/en/product/series/FH12" if root.startswith("series") else BASE
    path = f"/api/v1/{root}/documents/{name}/content"
    if not name.startswith("model_3d"):
        path += "?lang=EN"
    return base+"/documents?path="+urllib.parse.quote(path,safe="")

def online(name):
    url=href(name)
    out={"url":url}
    try:
        request=urllib.request.Request(url,headers={"Referer":BASE})
        with urllib.request.urlopen(request,timeout=15) as r:
            data=r.read(20_000_001)
            out.update(status=r.status, mime=r.headers.get_content_type())
        if len(data)>20_000_000:
            raise ValueError("unexpected file size")
        if name.startswith("model_3d"):
            if not zipfile.is_zipfile(io.BytesIO(data)):
                raise ValueError("no ZIP delivered; use official product page")
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if sum(a.file_size for a in z.infolist())>50_000_000 or z.testzip():
                    raise ValueError("ZIP integrity/size")
                out.update(files={p.filename:digest(z.read(p)) for p in z.infolist()})
        elif not data.startswith(b"%PDF-"):
            raise ValueError("no PDF delivered")
        out.update(sha256=digest(data), length=len(data))
    except Exception as exc:
        out["error"]=str(exc)
    return out

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--zip",type=Path,default=ZIP)
    parser.add_argument("--online",action="store_true",help="Hash original public links in RAM, only for personal review")
    args=parser.parse_args()
    docs=["drawing_2d","spec_sheet","product_series_catalog","model_3d_iges","model_3d_step"]
    report=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),product=BASE,
                terms=REF, local_step=step_audit(args.zip) if args.zip.is_file() else "absent",
                documents={k:online(k) if args.online else {"url":href(k)} for k in docs})
    print(json.dumps(report,indent=2,ensure_ascii=True))
