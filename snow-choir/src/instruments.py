"""Shared audio buffer, stereo placement and hand-tuned glass resonators."""
import numpy as np
from bottles import prepare
from scipy import signal as s
R=48000
def start(bpm,beats,bottles):
    global beat,N,audio,rng,tuning,sources
    sources={}
    tuning=prepare(bottles)
    beat=60/bpm
    N=round(beats*beat*R)
    audio=np.zeros((N,2));rng=np.random.default_rng(98)
def freq(m):return 440*2**((m-69)/12)
def noise(t,cut,kind='lowpass'):
    return s.sosfilt(s.butter(2,cut,kind,fs=R,output='sos'),rng.normal(size=len(t)))
def put(st,x,vol,pan=0):
    ix=(round(st*R)+np.arange(len(x)))%N
    audio[ix]+=vol*x[:,None]*np.sqrt([1-pan,1+pan])
def emit(who,st,x,level,pan=0):
    """Keep an independent mono track for each moving source."""
    start=round(st*R)
    if start<0:
        x=x[-start:]
        start=0
    if not len(x):return
    sources.setdefault(who,[]).append((start,(x*level).astype(np.float32),pan))

def crystal(st,v,level,cut=None):
    t=np.arange(int(1.09*R))/R
    e=lambda a:np.exp(-t/a)
    sin=lambda ph:np.sin(2*np.pi*ph)
    # Each bottle has a slightly detuned pair of bending modes and a liquid resonance.
    _,fill,f=tuning[v]
    hardness=rng.uniform(.955,1.045)
    x=np.zeros_like(t)
    modes=[(1,1,.237),(.115,1.003+.002*fill,.257),(.246,2.68+.081*fill,.117),
           (.15,4.35+.12*fill,.062),(.115,6.01+.15*fill,.019),(.069,8.63,.017)]
    for g,r,d in modes:
        x+=g*sin(f*r*t+.012*fill*(1-e(.014)))*e(d*(1-.17*fill))
    x+=.23*sin(f*t/2)*e(.129)+.48*hardness*noise(t,7200)*e(.004)
    x+=.142*sin(1240*t+.11*sin(94*t))*e(.021)
    gain=.267*rng.uniform(.94,1.12)
    def ring(offset):
        if cut is None:return x
        # Both the glass note and its little return stop at the new harmony.
        fade=np.clip((cut*beat-st-offset-.005-t)/.074,0,1)
        return x*fade*fade*(3-2*fade)
    put(st,ring(0)*(1-e(.0007)),level*gain,(v-2)*.146)
    put(st+beat*.75,ring(beat*.75),level*.013,-(v-2)*.09)
