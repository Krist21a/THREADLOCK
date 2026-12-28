"""Long-time response distinct from 2 s diagnostic. Preserve both runs."""
from beam import test, table
if __name__ == "__main__":
    rows=[]
    for n in (19,38,76):
        for case in ('sag','bend','twist'):
            r=test(n,.0005,case,18. if case!='twist' else 3.)
            print(n,case,r['final'],r['rel_error'],r['final_window_change'],r['max_abs_velocity'],flush=True)
            rows.append(r)
    table('settled.csv', rows)
