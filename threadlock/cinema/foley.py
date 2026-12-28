"""Designed mechanical foley for G. Offline DSP driven by H02 signals, not recorded sound or an acoustic simulation."""
from pathlib import Path
import json, math, wave
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.ndimage import gaussian_filter1d
C=Path(__file__).resolve().parent
z=dict(np.load(C.parent/'trajectories/H02.npz'))
take=dict(np.load(C/'take.npz')); t=take['t']; T=take['key']*.0005
rate=48000;duration=len(t)/24;N=round(duration*rate);sample=np.arange(N)/rate
rng=np.random.default_rng(3551)
stereo=np.zeros((2,N))
def band(x,low,high):
    return sosfilt(butter(2,[low,high],btype='bandpass',fs=rate,output='sos'),x)
def air(lo,hi,n=N):
    w=band(rng.standard_normal(n),lo,hi)
    return w/np.sqrt(np.mean(w*w))
def pan(x,p=0,i=0):
    n=min(len(x),N-i)
    stereo[0,i:i+n]+=x[:n]*np.sqrt(.5-.45*p)
    stereo[1,i:i+n]+=x[:n]*np.sqrt(.5+.45*p)
def sample_curve(x,source=t,sigma=0):
    return np.interp(sample,source,gaussian_filter1d(x,sigma) if sigma else x)
def slow(n,hz):
    return np.interp(np.arange(n),np.arange(0,n+rate//hz,rate//hz),rng.normal(size=len(np.arange(0,n+rate//hz,rate//hz))))
def oscillator(hz):
    return np.sin(np.cumsum(hz)*(math.tau/rate))
# The sound stage is kept quiet. No music, library samples or speech.
for p in (-.94,.94):
    pan((.015*air(40,138)+.006*air(180,850)+.0027*air(1460,6000))*(1+.064*slow(N,2)),p)
pan(.019*air(38,77)+.005*oscillator(98.7+.15*slow(N,3))+.003*air(460,920))
# Dynamic distance cue from the virtual dolly. Sustained air rather than a cut.
d=np.log(take['dist'])
sweep=np.abs(np.gradient(d)*24)
wind=sample_curve(np.clip(sweep/1.65,0,1.18)**1.5,sigma=4.3)
pan(.58*wind*(.065*air(35,90)+.026*air(109,325)+.009*air(620,1390)),-.12)
# Gear and fan components follow actual joint speeds, softly smoothed at the shutter centres.
speed=abs(z['qvel'])
for a,b,p,ref,vol,base,change in [
    (0,7,-.52,.57,.061,135,194),(9,16,.36,.57,.063,152,189),
    (7,9,-.45,.113,.044,428,426),(16,20,.08,.11,.022,571,502),
    (20,24,.18,1.91,.033,395,657),(24,28,.33,2.1,.034,414,646),(28,32,-.25,.81,.032,460,578)]:
    drive=np.interp(T,z['t'],np.linalg.norm(speed[:,a:b],axis=1))/ref
    # A small floor suppresses inaudible servo corrections.
    u=sample_curve(np.clip(drive-.008,0,1.1),sigma=1.55)
    power=u**.68 * (.63 if a>=16 or a==7 else 1.)
    gear=base+change*u**.75*(.57 if a>=16 or a==7 else 1.)
    rotation=oscillator(gear*(1+.0048*slow(N,34))+.9*slow(N,81))
    hiss=air(base*.81,base*3.6)
    rotor=((.37 if a>=16 or a==7 else .65)*rotation+.162*oscillator(gear*2.037+4.5*slow(N,18))+.18*oscillator(.493*gear+slow(N,8))
           +.39*hiss+.105*air(2360,4780)+.29*air(78,228))
    pan(1.26*vol*power*rotor*(1+.12*slow(N,47)),p)
# Polyimide sliding at the mouth of the socket, and hinge friction while in motion.
motion=np.abs(np.gradient(z['depth'],z['t']))
slide=np.where((z['depth']>-1.33)&(z['t']<8.9),np.clip(motion/18.,0,1),0)
pan(sample_curve(np.interp(T,z['t'],slide),sigma=1.55)*(.013*air(1560,2900)+.005*air(4030,8100))*(1+.23*slow(N,68)),.15)
dense=z['dense'];angle=dense[:,1]
hinge=np.interp(T,dense[:,0],np.abs(dense[:,2]))
pan(sample_curve(np.clip(hinge/5,0,1)**.8,sigma=1.)*(.009*air(920,2700)+.009*air(290,640))*(1+.25*slow(N,45)))
# Short nonperiodic, damped contact transients derived from the timestamps.
cues=[]
def first(x,times=z['t']):return float(times[np.flatnonzero(x)[0]])
def contact(label,source,level,p,stiffness,body=1.0):
    when=float(np.interp(source,T,t))
    cues.append(dict(cue=label,physics_s=round(source,6),movie_s=round(when,6),frame=1+round(when*24)))
    n=int(.38*rate);q=np.arange(n)/rate
    sharp=air(1950*stiffness,9700*stiffness,n)*np.exp(-q*740)
    core=air(460*stiffness,2360*stiffness,n)*np.exp(-q*184)
    shell=air(147*stiffness,380*stiffness,n)*np.exp(-q*87)
    signal=.38*sharp+.42*core+.3*shell
    for hz,weight,decay in [(803,.28,116),(1477,.37,134),(2712,.35,168),(5270,.17,246),(165,.25,64)]:
        signal+=weight*np.sin(math.tau*hz*stiffness*(.97+.06*rng.random())*q)*np.exp(-q*decay)
    signal+=body*.26*air(52,105,n)*np.exp(-q*29)
    signal*=1-np.exp(-q*19000)
    pan(.72*level*signal,p,round(when*rate))
contact('hook engagement',first(dense[:,7]>.05,dense[:,0]),.54,-.08,1.07,.57)
contact('opening over centre',first(angle>.3,dense[:,0]),.78,-.06,.89,1.05)
contact('rear grip',first(z['grip_N'][:,0]>.02),.47,-.56,.59)
contact('finger grip',first(z['grip_N'][:,2]>.02),.41,.36,.85,.6)
contact('insertion stop',first(z['stop_N']>.01),.38,.12,1.04,.5)
contact('middle finger',first((dense[:,0]>9.6)&(dense[:,7]>.02),dense[:,0]),.42,.08,.94,.49)
contact('cover loading',first(dense[:,13]>.025,dense[:,0]),.44,.03,.78,.65)
contact('latch seated',first((dense[:,0]>10.3)&(angle<=0),dense[:,0]),1.12,0,1.03,1.12)
# Short stereo early reflections and diffuse absorption. Deterministic seed.
mid=stereo.mean(axis=0)
for i in range(2):
    refl=np.zeros(int(.63*rate))
    for ms,level in [(7,.121),(17,-.094),(28,.054),(42,-.039),(71,.024)]:
        refl[int(rate*(ms+rng.uniform(-2.,2.))*.001)]=level
    a=np.arange(len(refl))/rate
    refl+=air(172,4700,len(a))*.0032*np.exp(-a*12.5)*(1-np.exp(-a*40))
    stereo[i]+=fftconvolve(mid,refl)[:N]
    stereo[i]=band(stereo[i],32,15900)
stereo*=np.sin(.5*np.pi*np.clip(np.minimum(sample/.25,(duration-sample)/.8),0,1))**2
stereo=np.tanh(stereo*2.65)
stereo*=.855/np.abs(stereo).max()
with wave.open(str(C/'mechanics.wav'),'wb') as f:
    f.setparams((2,2,rate,N,'NONE','NONE'))
    f.writeframes(np.rint(stereo.T*32767).astype('<i2').tobytes())
report=dict(kind='Synthesized mechanical sound design. No recordings or music. Motion and timing derived from H02.',sample_rate=rate,channels=2,samples_per_channel=N,cues=cues,peak_dBFS=round(float(20*np.log10(abs(stereo).max())),3),rms_dBFS=round(float(20*np.log10(np.sqrt(np.mean(stereo**2)))),3))
(C/'checks/sound.json').write_text(json.dumps(report,indent=2))
print(report)



