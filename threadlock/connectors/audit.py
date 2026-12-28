"""Re-evaluate metrics independently from full-resolution traces and draw the comparison."""
from pathlib import Path
import os,sys,hashlib,json
for n in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[n]='1'
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import mujoco as mj
folder=Path(__file__).resolve().parent/(sys.argv[1] if len(sys.argv)>1 else 'trial_01')
s=json.loads((folder/'summary.json').read_text())
for name,h in s['sha256'].items():
    assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==h,name
Z={}
for r in s['trials']:
    k=r['case']
    with np.load(folder/(k+'.npz')) as file:
        d=Z[k]=dict(file)
    model=mj.MjModel.from_xml_string((folder/(k+'.xml')).read_text(encoding='utf8'))
    assert model.neq==0
    assert all(model.joint(i).name.startswith('axis') for i in model.actuator_trnid[:,0])
    t=d['time_s']
    assert all(np.isfinite(v).all() for v in d.values()) and np.allclose(np.diff(t),r['timestep_s'])
    assert all(max(abs(d[f'force{i}_N']))<=.40000001 for i in range(model.nu))
    assert r['warnings']==0
    post=t>=.425
    passed=not d['tool_normal_N'][post].any()
    if k.startswith('rear'):
        d['angle']=90-np.degrees(d['q_turn'])
        passed &= ((np.abs(d['angle'][post])<3)&(d['cam_normal_N'][post]>.001)).all()
    else:
        d['depth']=d['q_feed']*1000-.3
        assert abs(np.trapezoid(d['proof_N'],t)+.012*.059)<1e-9
        passed &= (d['depth'][post]>4.8).all()
        for a in ['q_lift-1','q_lift1']:
            passed &= (max(d[a])>.0001 and max(abs(d[a][post]))<.000045)
    assert bool(passed)==r['pass_gate']==('push' in k)
    assert np.isclose(max(d['tool_normal_N']),r['tool_peak_N'])
    assert np.isclose(max(d['penetration_um']),r['max_pen_um'])
print(f"{len(Z)} trials, {len(s['sha256'])} hashes and {sum(len(z['time_s']) for z in Z.values())} states verified.")
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':10.5,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'axes.labelcolor':'#183e51','xtick.color':'#486571','ytick.color':'#486571'})
fig,ax=plt.subplots(3,2,figsize=(13.5,7.8),dpi=165)
fig.subplots_adjust(left=.083,right=.98,top=.766,bottom=.113,wspace=.214,hspace=.226)
navy,green,gold,rose='#153647','#047e77','#c77913','#be3e54'
fig.text(.04,.945,'THREADLOCK    /    Mechanism coupons',fontsize=19,weight='bold',color=navy)
fig.text(.04,.905,'Simulated component tests    •    50 µs integration    •    0.40 N per stage axis    •    Illustrative parameters, uncalibrated',color='#486571',fontsize=11.5)
fig.text(.082,.846,'A    Rear actuator  /  pre-seated film',color=navy,weight='bold',fontsize=14)
fig.text(.573,.846,'B    Push-in lock  /  two sprung catches',color=navy,weight='bold',fontsize=14)
profiles=[('push',green,'-'),('short',gold,'--'),('no_spring',rose,':')]
for col in (0,1):
    for i,a in enumerate(ax[:,col]):
        a.set_xlim(0,450)
        a.set_xticks(np.arange(0,451,50))
        a.set_facecolor('#f4f7f8')
        a.grid(axis='y',color='white',lw=1.4)
        a.tick_params(length=0,pad=5,labelbottom=i==2)
        a.set_ylabel([['Opening (°)','Tool load (mN)','Film load (mN)'],['Tip depth (mm)','Left rise (µm)','Right rise (µm)']][col][i])
        if i==2: a.set_xlabel('Time (ms)')
        if col: a.axvspan(360,419,color='#e5d9c2',alpha=.6,zorder=0)
        else: a.axvspan(337,450,color='#cbe4e4',alpha=.55,zorder=0)
for k,c,ls in profiles:
    z=Z['rear_'+k]
    for i,sig in enumerate([z['angle'],z['tool_normal_N']*1000,z['cam_normal_N']*1000]):
        ax[i,0].plot(z['time_s']*1000,sig,color=c,ls=ls,lw=1.85,label=k.replace('_',' '))
for k,c,ls in [('push',green,'-'),('one_side',rose,':'),('bypass',gold,'--')]:
    z=Z['snap_'+k]
    for i,sig in enumerate([z['depth'],z['q_lift-1']*1e6,z['q_lift1']*1e6]):
        ax[i,1].plot(z['time_s']*1000,sig,color=c,ls=ls,lw=1.85,label=k.replace('_',' '))
for a in ax[0]:
    a.legend(frameon=False,loc='lower left',bbox_to_anchor=(0,1.006),ncol=3,borderaxespad=0)
ax[0,0].text(392,70,'Tool clear',ha='center',color=navy,fontsize=9)
ax[0,1].text(389,1.05,'12 mN\npull',ha='center',color=navy,fontsize=9)
ax[2,0].set_yscale('symlog',linthresh=50)
ax[2,0].set_yticks([0,50,200,800],labels=['0','50','200','800'])
ax[2,0].text(14,510,'Linear to 50 mN, then log',fontsize=9,color='#486571')
fig.text(.083,.016,'A small angle can hide lost clamp force. A seated tip can hide a missed catch. Overlapping traces are retained.',color=navy)
fig.savefig(folder/'mechanisms.png')
