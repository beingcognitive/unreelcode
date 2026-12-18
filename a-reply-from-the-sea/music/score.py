"""REPLY · The three-note call, and the same intervals two octaves down."""
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io.wavfile import write

sr=48000
N=36*sr
rng=np.random.default_rng(163)
tau=2*np.pi
clock=lambda d:np.arange(round(d*sr))/sr
hz=lambda m:440*2**((m-69)/12)
T=clock(36)
dry=np.zeros((2,N))
send=np.zeros_like(dry)
def smooth(a,b,x):
    k=np.clip((x-a)/(b-a),0,1)
    return k*k*(3-2*k)
def filter_(x,lo,hi):
    return sosfilt(butter(2,(lo,hi),btype='bandpass',fs=sr,output='sos'),x)
def hiss(n,lo,hi):
    x=filter_(rng.normal(size=n),lo,hi)
    return x/np.std(x)
def put(start,x,pan=0,wet=.5):
    p=round(start*sr)
    left=max(0,-p)
    end=min(N-p,len(x))
    if end<=left:return
    for i in range(2):
        z=x[left:end]*np.sqrt(.5+pan*(i-.5))
        dry[i,p+left:p+end]+=z
        send[i,p+left:p+end]+=wet*z
def swell(t,a,b,c,d):
    return smooth(a,b,t)*smooth(d,c,t)
def at(t,center,width):
    return np.exp(-((t-center)/width)**2)

# The hydrophone. Slow pressure, bands of filtered turbulence and entrained bubbles.
for k in [-1,1]:
    floor=hiss(N,29,96)*.013+hiss(N,125,410)*.0049+hiss(N,910,3150)*.00095
    put(0,floor*(.71+.13*np.sin(1.54*T+k)+.5*at(T,1,2)+1.4*at(T,24.42,2.4)),k,.12)
    for sec,span,level in [(0,1.25,.019),(4.6,1.5,.006),(15.38,1.29,.009),(19.17,.93,.012),(24.6,1.67,.028),(30.1,2.4,.008)]:
        wave=hiss(N,44,132)*.83+hiss(N,244,730)*.28+hiss(N,1020,4010)*.032
        put(0,wave*level*at(T,sec+.12*k,span),k*.72,.25)
for sec,count in [(.13,24),(2.4,13),(5.8,10),(8,4),(9.25,6),(11,5),(18.5,13),(24.3,31),(27,11),(31.5,12)]:
    for i in range(count):
        t=clock(.31)
        f=10**rng.uniform(2.4,3.48)
        d=.022*(660/f)**.5
        y=np.sin(tau*f*(t+1.32*t*t))*np.exp(-t/d)*smooth(0,.003,t)
        put(sec+rng.exponential(.39),y*rng.uniform(.003,.018),rng.uniform(-.86,.86),.62)
def pressure(sec,vol):
    t=clock(2.8)
    p=tau*(36.71*t-2.2*np.exp(-13*t))
    put(sec,(np.sin(p)+.29*np.sin(2*p)+.1*np.sin(3*p))*vol*smooth(0,.045,t)*np.exp(-3.25*t),0,.09)
for sec,vol in [(.13,.064),(2.45,.034),(4.93,.033),(8,.048),(9.25,.044),(11,.061),(15.5,.079),(16.75,.068),(18.5,.125),(24.4,.068),(31.5,.035)]:
    pressure(sec,vol)
    if sec<6:pressure(sec+.19,vol*.36)

def felt(time,note,vol,pan=0,glass=False):
    """Detuned bridge, short high partials and a separate wooden hammer transient."""
    f=hz(note)
    t=clock(5.2)
    y=np.zeros_like(t)
    for detune,gain in [(-.00082,.29),(.00061,.71)]:
        for k,a in enumerate([1,.45,.24,.13,.089,.048,.032,.011],1):
            freq=f*k*(1+detune)*np.sqrt(1+(.00021+.00022*glass)*k*k)
            fall=(.79+.46*k**1.3)*(f/460)**.26
            y+=np.sin(tau*freq*t+rng.uniform(-.35,.35))*(a*gain*np.exp(-fall*t))
    if glass:
        for r,a,d in [(2.708,.18,2.8),(4.17,.068,4.1),(1.0002,.28,.76)]:
            y+=a*np.sin(tau*f*r*t)*np.exp(-d*t)
    y+=.058*hiss(len(t),f*.43,3*f)*np.exp(-79*t)
    y*=smooth(0,.009 if glass else .005,t)*smooth(5.2,4.6,t)
    put(time,y*vol,pan,.77 if glass else .5)

# Sustained bowed lines. Independent cents, bow pressure, vibrato and placement.
def bow(start,end,note,amp,pan=0,attack=1.15,voices=4):
    length=end-start
    t=clock(length)
    f=hz(note)
    for j in range(voices):
        b=rng.random()*tau
        cents=(j-.5*(voices-1))*3.6+1.3*np.sin(tau*.47*t+b)
        cents+=smooth(0,1.6,t)*3.9*np.sin(tau*rng.uniform(4.1,5.36)*t+b)
        phase=tau*(np.cumsum(f*2**(cents/1200))/sr)+b
        y=np.zeros_like(t)
        for k in range(1,10):
            color=(.61+.39*np.exp(-((k*f-600)/380)**2))
            y+=np.sin(k*phase+.24*k)*color/(k**1.38)
        y+=.019*hiss(len(t),450,2450)
        y*=swell(t,0,attack,length*.63,length)*(.81+.17*np.cos(tau*.45*t+b))
        put(start+rng.uniform(-.055,.055),y*amp/np.sqrt(voices),np.clip(pan+.82*j/(voices-1)-.41,-.98,.98),.54)

# The opening avoids a major or minor third.
for note,amp,p in [(38,.054,0),(45,.037,-.18),(52,.028,.24),(57,.019,-.13),(64,.014,.21)]:
    bow(-2,8.08,note,amp,p,3.6)
for a in [(.45,57,.055,-.28),(1.03,64,.034,.21),(2.44,71,.037,.03),(3.77,69,.043,-.15),(5.19,62,.037,-.37),(5.88,64,.025,.18)]:
    felt(*a)
for sec,note,v in [(8,74,.089),(9.25,81,.071),(11,76,.086)]:
    felt(sec,note,v,-.37,True)
    felt(sec+.035,note-12,v*.47,-.25)
    # A reflection arriving from out of view.
    felt(sec+.592,note,v*.123,.65,True)

def singer(start,note,duration,amp,p):
    """Breath and a portamento with a moving resonant band."""
    t=clock(duration)
    x=t/duration
    f=hz(note)
    drift=-1.52*np.exp(-t*13)+.17*np.sin(8*t)-1.67*smooth(.54,1,x)+.11*np.sin(29*t)
    phase=tau*np.cumsum(f*2**(drift/12))/sr
    color=2.4+2.25*np.sin(x*np.pi)
    y=sum(np.sin(k*phase+.15*k)*((1.12/k**1.65)+.21*at(color,k,.92)) for k in range(1,8))
    y+=hiss(len(t),220,710)*.049
    env=swell(t,0,.19,duration*.33,duration)
    put(start,y*env*amp,p,.79)
    put(start+.025,.38*np.sin(phase*.5)*env*amp,p*.4,.38)

bow(12.45,19.75,35,.066,.12,3)
bow(13,19.9,42,.044,.04,2.35)
for t,n,d,a,p in [(15.5,50,1.9,.104,.41),(16.75,57,2.17,.085,.22),(18.5,52,2.62,.097,.04)]:
    singer(t-.075,n,d,a,p)
    felt(t,n,.035,p)
# The harmony opens from B minor into G major, then returns home.
for begin,end,notes,gain in [
    (14.76,19.88,[47,54,62,66,69],.59),
    (17.59,22.9,[31,43,50,59,66,69],1.12),
    (20.79,25.66,[30,42,50,57,62,64],1.0),
    (23.58,28.8,[40,47,55,62,66,71],1.1),
    (26.68,31.66,[33,45,52,59,62,69],.83),
    (29.53,35.62,[38,45,54,57,64,69],.86)]:
    for j,n in enumerate(notes):
        bow(begin+j*.08,end,n,gain*[.069,.046,.04,.043,.038,.031][j],
            [0,-.15,.24,-.42,.39,.11][j],1.34)
for line in [
    (18.5,[43,50,59,64,69,74,78]),
    (21.5,[42,50,57,62,69,73,76]),
    (24.5,[40,47,55,62,66,71,74]),
    (27.5,[45,52,59,62,64,69,76]),
    (30.5,[38,45,54,57,64,69,76])]:
    sec,notes=line
    for j,n in enumerate(notes):
        felt(sec+[0,.12,.34,.74,1,1.49,2][j]+rng.uniform(-.018,.018),n,.061*(1-j*.086),-.46+j*.137)
for sec,n,amp in [(19.24,74,.047),(20.5,81,.047),(22.25,76,.058),(23.45,74,.039),(24.5,71,.048),(26,69,.033),(27.5,64,.045),(28.99,69,.041),(30,73,.032),(31.5,74,.077)]:
    felt(sec,n,amp,.16,True)
for i in range(27):
    felt(31.63+rng.random()*1.15,int(rng.choice([69,74,76,81,86,90])),rng.uniform(.002,.007),rng.uniform(-.93,.93),True)

# Crossfeed early reflections and a diffuse tail with frequency-dependent damping.
out=dry.copy()
for c in range(2):
    src=send[c]*.76+send[1-c]*.24
    t=clock(5.5)
    room=np.zeros_like(t)
    for low,hi,decay,amount in [(110,960,4.9,.85),(960,3080,3.28,.53),(3080,9000,1.56,.22)]:
        ir=hiss(len(t),low,hi)*np.exp(-6.9*t/decay)*smooth(.045,.175,t)
        # Calibrate gain within each band, not against white noise.
        room+=ir*amount*np.sqrt((hi-low)*2/sr)/np.linalg.norm(ir)
    for delay,a in [(.083,.31),(.156,.22),(.273,.18),(.451,.12),(.723,.07)]:
        room[round((delay+rng.uniform(-.015,.015))*sr)]+=a
    out[c]+=fftconvolve(src,room)[:N]
    out[c]=filter_(out[c],27,14200)
out*=swell(T,0,.23,34.03,35.98)
out=np.tanh(out*1.66)
out*=.89/np.max(np.abs(out))
Path('cache').mkdir(exist_ok=True)
write('cache/take.wav',sr,out.T.astype(np.float32))
