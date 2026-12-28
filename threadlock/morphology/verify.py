"""Recompute selected held-out cases and geometry without changing the original tables."""
import screen as s
import json,csv,math
def verify(name,rows):
    with (s.P/name).open(encoding='utf-8-sig') as f: old=list(csv.DictReader(f))
    assert len(old)==len(rows)
    for a,b in zip(rows,old):
        assert a.keys()==b.keys()
        for k,v in a.items():
            if isinstance(v,str):assert v==b[k],(name,k)
            else:assert math.isclose(float(v),float(b[k]),abs_tol=1e-7,rel_tol=1e-7),(name,k)
    print(name,len(rows),'MATCH')
if __name__=='__main__':
    s.write=verify
    s.test()
    import followup,geometry
    followup.evaluate()
    sel=json.loads((s.P/'selection.json').read_text())
    with s.np.load(s.files[2]) as z:z={k:z[k] for k in ('phase','qpos','t')}
    verify('poses.csv',[row for k,x in sel['chosen'].items() for row in geometry.replay(k,x,z)])
