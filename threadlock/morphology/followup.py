"""Explicit follow-up after inspecting initial shift group. Fresh synthetic draws."""
from screen import *
def lock_now():
    source=json.loads((P/'selection.json').read_text())
    old=source['chosen']['balanced']
    # Require 2*mu*(.45)*command*(.78) >= 2*axial, and
    # command*1.1 / (8*.1*.5) <= 1.5. No stress / geometry relaxation.
    choices={'balanced':old,'force_only':old[:6]+[.50],
             'coating_only':old[:5]+[1.2,.30],'joint':old[:5]+[1.2,.50]}
    record=dict(choices=choices,test=[['shift_new',680511,256],['beyond',680533,256]],
                prior=sha(P/'summary.csv'),source=sha(P/'selection.json'),code=sha(Path(__file__)))
    with (P/'followup_lock.json').open('x') as f:json.dump(record,f,indent=2)
def evaluate():
    lock=json.loads((P/'followup_lock.json').read_text())
    assert sha(Path(__file__))==lock['code'] and sha(P/'summary.csv')==lock['prior']
    assert sha(P/'selection.json')==lock['source']
    rows=[];summary=[]
    for domain,seed,n in lock['test']:
        z=sample(seed,n,True)
        if domain=='beyond':
            z[3]*=.70
            z[5]*=.8
        for label,x in lock['choices'].items():
            a,b=assess(x,z)
            s=dict(domain=domain,label=label,n=n,**stats(x,z));summary.append(s)
            print(domain,label,'met',n-s['fails'],'slip/pressure',s['viol_slip'],s['viol_pressure'])
            for i in range(n):
                row=dict(domain=domain,seed=seed,case=i,label=label,passed=int(not b[i].any()))
                row.update(dict(zip(conditions,z[:,i])))
                row.update({k:float(v[i]) for k,v in a.items() if k!='mass_mg'})
                row.update({v:int(w) for v,w in zip(labels,b[i])})
                rows.append(row)
    write('followup_cases.csv',rows);write('followup.csv',summary)
if __name__=='__main__':{'seal':lock_now,'evaluate':evaluate}[sys.argv[1]]()
