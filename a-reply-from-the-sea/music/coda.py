"""Second movement. Instruments from score.py. Cue times are absolute."""
import subprocess, json
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io.wavfile import write, read

sr=48000
N=30*sr
rng=np.random.default_rng(60163)
tau=2*np.pi
clock=lambda d:np.arange(round(d*sr))/sr
hz=lambda m:440*2**((m-69)/12)
T=clock(30)+30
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
    p=round((start-30)*sr)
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

def pressure(sec,vol):
    t=clock(2.8)
    p=tau*(36.71*t-2.2*np.exp(-13*t))
    put(sec,(np.sin(p)+.29*np.sin(2*p)+.1*np.sin(3*p))*vol*smooth(0,.045,t)*np.exp(-3.25*t),0,.09)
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


def hall():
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
    return out

# The camera crosses from one side of the nursery to the other.
for side in [-1,1]:
    water=hiss(N,32,121)*.012+hiss(N,129,436)*.004+hiss(N,880,2790)*.00064
    put(30,water*(.71+.13*np.sin(T*1.54+side)-.36*at(T,40,1.1)+.83*at(T,50.7,2.1)),side,.12)
    for sec,width,amp in [(35.1,1.62,.008),(43.65,1.7,.013),(46.45,1.08,.012),(51.35,1.44,.022),(55.1,1.3,.006)]:
        wave=.7*hiss(N,48,160)+.23*hiss(N,245,722)+.048*hiss(N,850,3680)
        put(30,wave*amp*at(T,sec+side*.19,width),side*.8,.35)
for sec,count in [(33.7,7),(36.5,6),(37.75,3),(41.5,7),(43.9,16),(46.5,21),(51.36,25),(54.9,10),(56.65,8)]:
    for j in range(count):
        t=clock(.29)
        f=10**rng.uniform(2.48,3.45)
        d=.022*(660/f)**.5
        y=np.sin(tau*f*(t+1.32*t*t))*np.exp(-t/d)*smooth(0,.003,t)
        put(sec+rng.exponential(.26),y*rng.uniform(.002,.015),rng.uniform(-.84,.84),.63)

def strings(a,b,notes,level,attack):
    for k,n in enumerate(notes):
        bow(a+k*.053,b,n,level*[.064,.044,.039,.042,.039,.026,.014][k],
            [.02,-.15,.26,-.31,.41,.14,-.47][k],attack,voices=3)
strings(32.22,37.04,[35,47,54,62,69],.64,1.82)
strings(35.56,39.58,[31,43,50,57],.48,1.35)
felt(33.53,59,.037,-.44)
felt(34.15,66,.022,-.18)
felt(34.91,69,.027,.15)
# From the right two fragile attacks and a space where E should be.
for sec,note,gain in [(36.5,74,.057),(37.75,81,.045)]:
    felt(sec,note,gain,.59,True)
    felt(sec+.017,note+12,gain*.23,.48)
    felt(sec+.64,note,gain*.136,-.45,True)
    pressure(sec,.028)
# An isolated E comes from the left. Its reflections draw in the rest of the school.
felt(41.5,76,.096,-.46,True)
felt(41.533,64,.046,-.42)
pressure(41.5,.053)
strings(40.92,44.87,[40,47,55,62,66,71],.86,1.42)
strings(43.11,47.45,[33,45,52,59,62,69],.94,1.8)
strings(45.66,50.79,[31,43,50,59,66,69,74],1.07,1.43)
strings(48.69,53.26,[30,42,50,57,62,64,69],1.01,1.44)
strings(51.3,55.77,[31,43,50,59,66,69],.78,1.49)
strings(54.16,59.65,[38,45,54,57,64,69],.79,1.31)
for i in range(31):
    sec=41.8+i*.117+rng.uniform(-.03,.03)
    note=rng.choice([64,71,74,76,81,86]) if sec<44 else rng.choice([69,71,74,76,81,83,88])
    felt(sec,int(note),rng.uniform(.003,.012),rng.uniform(-.76,.18),True)
for sec,chord in [(42,[47,55,59,62,66,71]),(44,[45,52,59,62,64,69]),(46.5,[43,50,59,62,66,69]),(49.5,[42,50,57,62,64,69]),(52.1,[43,50,59,62,66,69]),(54.9,[38,45,54,57,64,69])]:
    for k,n in enumerate(chord):
        felt(sec+[0,.159,.344,.73,1.13,1.49][k],n,.048-k*.0037,-.39+k*.158)
for sec,note,d,g,p in [(46.5,50,1.98,.092,-.36),(47.75,57,2.04,.078,-.11),(49.5,52,2.63,.086,.21)]:
    singer(sec-.075,note,d,g,p)
    pressure(sec,g*.93)
    felt(sec,note+24,g*.41,p+.13,True)
    felt(sec+.175,note+12,g*.28,p-.19)
# The two bells each take one note. The last D belongs to both.
for sec,note,g,p in [(49.83,76,.036,.49),(51.36,78,.052,-.15),(52.1,81,.049,.26),
                     (53.36,78,.038,-.14),(54.9,76,.066,.17),(56.65,74,.055,.13),(56.65,62,.065,-.14)]:
    felt(sec,note,g,p,True)
pressure(54.9,.041)
pressure(56.65,.038)
for i in range(17):
    felt(54.92+rng.exponential(.24),int(rng.choice([69,74,81,86,90])),rng.uniform(.002,.006),rng.uniform(-.45,.45),True)

def loud(path):
    p=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',path,'-af','loudnorm=I=-16:TP=-1.8:LRA=11:print_format=json','-f','null','-'],stderr=subprocess.PIPE,check=True)
    m=p.stderr.decode()
    obj=json.loads(m[m.rindex('{'):m.rindex('}')+1])
    return float(obj['input_i']),float(obj['input_tp'])

take=np.tanh(hall()*1.66)*swell(T,31.58,34.52,57.94,59.96)
write('cache/coda.wav',sr,take[:,3*sr:].T.astype('f4'))
level,tp=loud('cache/coda.wav')
gain=min(-16-level,-1.95-tp)
print('coda',level,tp,'gain',gain)
rate,original=read('cache/reply36.wav')
assert rate==sr and original.shape==(sr*36,2)
track=np.zeros((sr*60,2))
track[:36*sr]=original/2147483648.
track[30*sr:36*sr]*=smooth(35.38,32.75,T[:6*sr])[:,None]
track[30*sr:]+=take.T*10**(gain/20)
assert np.max(abs(track))<1
write('cache/mix.wav',sr,track.astype('f4'))
subprocess.run(['ffmpeg','-nostdin','-y','-v','error','-i','cache/mix.wav','-c:a','pcm_s24le','cache/reply60.wav'],check=True)
print('master LUFS and true peak',loud('cache/reply60.wav'))
