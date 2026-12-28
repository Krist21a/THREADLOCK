"""P1-A erratum before any validation/test. See errata.md."""
import train as t
import io
orig=t.fit
def clean_fit(model,x,y,epochs,kind):
    rows=orig(model,x,y,epochs,kind)
    model.zero_grad(set_to_none=True)
    return rows

def save_new(path,state):
    # Avoid rename on Windows. A partial or corrupt checkpoint never gets loaded
    # automatically. Verify its readability and length immediately after writing.
    buf=io.BytesIO()
    t.torch.save(state,buf)
    with path.open('xb') as f:
        f.write(buf.getbuffer())
    assert path.stat().st_size==buf.tell()
    t.torch.load(path,map_location='cpu',weights_only=True)
if __name__=='__main__':
    t.check()
    lock=t.ROOT/'repair_lock.json'
    refs={p:t.sha(t.ROOT/p) for p in ('lock.json','errata.md','repair.py')}
    if t.sys.argv[1]=='freeze':
        t.dump(lock,dict(files=refs,utc=t.datetime.datetime.now(t.datetime.timezone.utc).isoformat()))
    else:
        assert t.json.loads(lock.read_text())['files']==refs
        t.fit=clean_fit
        t.checkpoint=save_new
        if t.sys.argv[1]=='train':
            t.train(t.ROOT/t.sys.argv[2])
        elif t.sys.argv[1]=='resume':
            t.resume(t.ROOT/t.sys.argv[2],int(t.sys.argv[3]),int(t.sys.argv[4]),t.ROOT/t.sys.argv[5])
        else: raise ValueError(t.sys.argv)
