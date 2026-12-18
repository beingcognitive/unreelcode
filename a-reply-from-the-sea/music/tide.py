"""Cyclic mix for PELAGIC. The end of every voice can sound over the first frame."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
from pathlib import Path
import re

R = 48000
N = 64*R
tau = 2*np.pi
rng = np.random.default_rng(745)
rate, stereo = wavfile.read('cache/sound.wav')
assert rate == R and stereo.shape == (60*R,2)
master = np.zeros((N,2))
master[:len(stereo)] = stereo
times = re.search(r'sendBack\[\]=\{([^}]+)', Path('optics.h').read_text())[1]
beats = [float(x.strip().rstrip('f')) for x in times.split(',')]
def clock(seconds):
    return np.arange(round(seconds*R))/R

def ease(a,b,t):
    u = np.clip((t-a)/(b-a),0,1)
    return u*u*(3-2*u)

def band(t,low,high):
    z = sosfilt(butter(2,[low,high],fs=R,btype='bandpass',output='sos'),rng.normal(size=len(t)))
    return z / z.std()

def place(at,mono,pan=0):
    start = round(at*R)%N
    y = mono[:,None]*np.sqrt([.5-.5*pan,.5+.5*pan])
    split = min(N-start,len(y))
    master[start:start+split] += y[:split]
    master[:len(y)-split] += y[split:]

# Let the new answer take the foreground over the old string cadence.
T=clock(60)
master[:len(stereo)] *= (ease(0,.52,T)*(1-.62*ease(53.8,56.49,T)))[:,None]
for side in (-1,1):
    t = clock(9)
    bed = .014*band(t,49,153)+.0043*band(t,200,590)+.0016*band(t,700,2200)
    place(54.7,bed*ease(0,2.7,t)*ease(9,6.4,t),side*.85)

def chime(at,hz,level,pan):
    t=clock(5.95)
    y=np.zeros_like(t)
    for ratio,gain,decay in [(.5,.46,1.05),(1,.86,1.24),(1.002,.18,1.15),
                             (2.005,.22,2.2),(3.011,.09,3.7),(5.03,.038,5.7)]:
        phase=tau*hz*ratio*(t+.000042*np.sin(5*t))
        y+=gain*np.sin(phase)*np.exp(-t*decay)
    y+=.063*band(t,hz*.86,hz*3)*np.exp(-62*t)
    y*=level*ease(0,.011,t)*ease(5.95,5.38,t)
    for delay,gain,x in [(0,1,pan),(.131,.23,-.63),(.308,.17,.62),(.487,.082,-pan)]:
        place(at+delay,y*gain,x)
    t=clock(2.8)
    place(at,.47*level*np.sin(tau*(hz/8*t-.63*np.exp(-18*t)))*ease(0,.039,t)*np.exp(-3.37*t)*ease(2.8,2.4,t))

for at,hz,vol,pan in zip(beats,[587.33,880,659.26],[.139,.144,.165],[-.26,.23,0]):
    chime(at,hz,vol,pan)
chime(1.03,659.26,.095,-.15)

# A low sustained fifth bridges the loop. Its fundamental decays into the opening.
t=clock(9.83)
for hz,pan in [(146.83,-.38),(220,.38),(293.66,.09)]:
    y=.017*np.sin(tau*hz*t+.36*np.sin(3*t))*ease(0,1.52,t)*ease(9.83,6.45,t)
    place(56.71,y,pan)

def current(at,width,gain,pan):
    t=clock(6*width)
    env=np.exp(-((t-3*width)/width)**2)*ease(0,width,t)*ease(6*width,5*width,t)
    y=.62*band(t,71,209)+.32*band(t,220,617)+.093*band(t,890,2350)
    place(at-3*width,env*gain*y,pan)

# Moving water and small rising, damped resonances. No recorded samples.
for at,amp in [(1.03,.021),(8,.017),(9.25,.014),(11,.021),(15.5,.033),
               (16.75,.024),(18.5,.034),(21.18,.026),(25.24,.028),(34.73,.011)]:
    current(at,.39,amp,-.33 if at<12 else .38)
for at in [44.09,46.14,48.19,50.23,52.34,*beats]:
    for side in (-1,1):
        current(at+.089*side,.23,.038 if at<54 else .027,.67*side)
        for j in range(12):
            t=clock(.19)
            hz=rng.uniform(610,2600)
            y=np.sin(tau*hz*(t+1.24*t*t))*ease(0,.002,t)*np.exp(-t*85)
            place(at+rng.uniform(.04,.54),y*rng.uniform(.006,.024),side*rng.uniform(.19,.86))
# A single close resonance underneath the eye, then silence at the nose.
t=clock(.69)
place(22.28,.051*np.sin(tau*(452*t-2.6*np.exp(-26*t)))*np.exp(-10*t)*ease(0,.007,t)*ease(.69,.59,t),-.11)
# The answering fifth rings for four extra seconds at concert pitch.
# Bring up a second water bed as the first ebbs. It continues over frame 0.
for side in (-1,1):
    t=clock(9)
    bed=.014*band(t,49,153)+.0043*band(t,200,590)+.0016*band(t,700,2200)
    place(58.7,bed*ease(.53,3.38,t)*ease(9,6.4,t),side*.85)

# Two slow, bowed overtones follow the cool and warm sweeps. A soft
# attack leaves the turtle's three-note signal distinct.
for at,hz,amp,pan in [(59.28,329.63,.027,-.34),(61.86,440,.022,.31)]:
    t=clock(4.05)
    env=ease(0,1.1,t)*ease(4.05,1.13,t)
    phase=tau*hz*t+.13*np.sin(t*4.7)
    voice=np.sin(phase)+.34*np.sin(2*phase+.25)+.12*np.sin(3*phase+.3)
    place(at,amp*env*voice,pan)
    place(at+.19,.42*amp*env*np.sin(phase*1.002),-pan)
    current(at+.79,.57,.012,pan)
# A two-second pickup for the opening D-A-E chord. Each bowed voice
# continues in phase past zero, beneath the first piano attack. The
# pitches and the relative stereo positions come from the opening score.
t=clock(2.87)
for j,(hz,gain,pan) in enumerate([(73.416,.083,0),(110,.064,-.18),
                                 (164.814,.048,.24),(220,.027,-.13),(329.628,.021,.21)]):
    for side in (-1,1):
        a=1.41*j+side*.64
        cents=side*2.3+1.35*np.sin(tau*.46*t+a)+1.6*np.sin(tau*4.7*t+a)
        phase=tau*np.cumsum(hz*2**(cents/1200))/R+a
        voice=sum(np.sin(k*phase+.24*k)/(k**1.51) for k in range(1,8))
        env=ease(.082*j,2.03,t)*ease(2.87,2.12,t)
        place(61.94,gain*.92*voice*env,pan+side*.29)
# A little water follows the last rim of the bell through the seam.
current(63.95,.64,.018,-.08)
# AAC pads the beginning and end with silence. Put the cut near a
# simultaneous zero crossing so padding cannot cause a click on repeat.
candidates=np.arange(-R//160,R//160+1)
cut=candidates[np.argmin(np.max(np.abs(master[candidates]),axis=1))]
master=np.roll(master,-cut,axis=0)
print('score advance (samples)',cut)
peak=np.max(np.abs(master))
print('pre-encode peak',peak,'loop difference',abs(master[-1]-master[0]))
master*=min(1,.878/peak)
wavfile.write('cache/tide.wav',R,master.astype('f4'))
