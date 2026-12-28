from rework import *
from contextlib import redirect_stdout
import traceback
def attempt(s):
 tag='W2_'+str(s)
 with (ROOT/'results'/(tag+'.log')).open('x',encoding='utf8') as f:
    with redirect_stdout(f):
        try:test(tag,s)
        except Exception:traceback.print_exc();raise
 print('complete',s,flush=True)
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=2) as p:list(p.map(attempt,[49100,49101,7650,7651]))
