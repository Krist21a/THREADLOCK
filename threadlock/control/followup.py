"""H02 numerical follow-up. Preserve exp01 unchanged. Normalizing the secondary
objective does not change its minimizer. Try a reduced QP only if SLSQP fails.
"""
from analyze import *
import analyze
orig=analyze.solve
fallback=[]
def solver(method,J,v,l,u):
    x,ok=orig(method,J,v,l,u)
    if ok:return x,True
    assert method=='hqp'
    A=J[:6];B=J[6:];p=v[6:]
    N=np.linalg.svd(A,full_matrices=True)[2][6:].T
    assert np.max(abs(A@N))<1e-8
    F=np.vstack((B,.20*np.eye(len(x))));r=np.r_[p,np.zeros(len(x))]
    M=F@N; b=r-F@x
    s=max(1.,float(np.dot(b,b)))
    C=np.vstack((N,-N))
    slack=np.r_[u-x,x-l]
    out=minimize(lambda y:.5*np.sum((M@y-b)**2)/s,np.zeros(N.shape[1]),
        method='SLSQP',jac=lambda y:M.T@(M@y-b)/s,
        constraints=[dict(type='ineq',fun=lambda y:slack-C@y,jac=lambda y:-C)],
        options=dict(maxiter=400,ftol=1e-12))
    q=x+N@out.x
    good=bool(out.success and np.max(abs(A@(q-x)))<1e-6 and np.all(q>=l-1e-8) and np.all(q<=u+1e-8))
    fallback.append(dict(ok=int(good),msg=out.message,iterations=out.nit,old_norm=np.linalg.norm(B@x-p),
        new_norm=np.linalg.norm(B@q-p),max_primary_change_mm_s=np.max(abs(A@(q-x)))))
    return (q if good else x),good
if __name__=='__main__':
    analyze.solve=solver
    root=HERE/sys.argv[1]
    analyze.main(root)
    table(root/'retry.csv',fallback)
    with (root/'followup.json').open('x') as f:
        json.dump(dict(script=sha(Path(__file__)),base=sha(ROOT/'base.py'),rig=sha(ROOT/'rig.py'),opening=sha(ROOT/'opening.py'),
            parameters=sha(ROOT/'hand/design.npz'),numpy=np.__version__,mujoco=mj.__version__),f,indent=2)
