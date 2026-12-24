"""Mochi Pop / Christmas rehearsal. Synthesis adapted from Encore."""
import numpy as np
from bottles import prepare
from scipy import signal as s
R=48000
def start(bpm,beats,bottles,pipes):
    global beat,N,notes,bass,audio,rng,level,tuning
    tuning=prepare(bottles)
    beat=60/bpm
    N=round(beats*beat*R)
    notes,bass=bottles,pipes
    audio=np.zeros((N,2));rng=np.random.default_rng(98);level=1
def freq(m):return 440*2**((m-69)/12)
def noise(t,cut,kind='lowpass'):
    return s.sosfilt(s.butter(2,cut,kind,fs=R,output='sos'),rng.normal(size=len(t)))
def put(st,x,vol,pan=0):
    ix=(round(st*R)+np.arange(len(x)))%N
    audio[ix]+=level*vol*x[:,None]*np.sqrt([1-pan,1+pan])
def voice(st,i,v):
    t=np.arange(int(1.09*R))/R
    e=lambda a:np.exp(-t/a)
    sin=lambda ph:np.sin(2*np.pi*ph)
    if i==0:
        # The center bell gets the first, oversized pressure pulse.
        first=False
        f=freq(bass[v])*(1+.004*rng.uniform(-1,1))
        p=f*t+2.9*(1-e(.024))-.42*(1-e(.12))
        x=(sin(p)+.56*sin(2*p)+.35*sin(3*p)+.18*sin(5*p)+.1*sin(7*p))*e(.153)
        x+=1.6*noise(t,1300)*e(.025)+.32*noise(t,5200)*e(.008)
        # Short air-column echoes and an inharmonic paddle knock
        bend=f*(t+.008*(1-e(.014)))
        air=sum(sin(mult*bend)*e(l) for mult,l in [(3.03,.092),(5.05,.064),(7.10,.052),(9.12,.031)])
        pop=noise(t,[490,2650],'bandpass')*e(.006)
        train=np.zeros_like(pop)
        for j in range(10):
            lag=round(j*R/(2*f))
            train[lag:]+=pop[:len(pop)-lag]*(-.71)**j
        rubber=.32*sin(3.04*f*t+4.4*(1-e(.022)))*e(.071)
        knock=.44*train+.156*air+rubber
        put(st,knock+np.tanh(1.08*x)*np.exp(-(t/.29)**6),.424+.05*first,(v-1)*.24)
        if first:
            put(st+.031,sin(43*t+2.6*(1-e(.053)))*e(.24),.35)
    elif i==1:
        # Each bottle has a slightly detuned pair of bending modes and a liquid resonance.
        _,fill,f=tuning[v]
        hardness=rng.uniform(.955,1.045)  # same seeded gesture stream for the pipes
        x=np.zeros_like(t)
        modes=[(1,1,.237),(.115,1.003+.002*fill,.257),(.246,2.68+.081*fill,.117),
               (.15,4.35+.12*fill,.062),(.115,6.01+.15*fill,.019),(.069,8.63,.017)]
        for g,r,d in modes:
            x+=g*sin(f*r*t+.012*fill*(1-e(.014)))*e(d*(1-.17*fill))
        x+=.23*sin(f*t/2)*e(.129)+.48*hardness*noise(t,7200)*e(.004)
        x+=.142*sin(1240*t+.11*sin(94*t))*e(.021)
        gain=.267*rng.uniform(.94,1.12)
        put(st,x*(1-e(.0007)),gain,(v-2)*.146)
        put(st+beat*.75,x,.013,-(v-2)*.09)
    elif i==2:
        if v==0:
            body=sin(52*t+4.32*(1-e(.031)))*e(.103)
            shell=sum(sin(k*t)*e(d) for k,d in [(153,.047),(312,.061),(559,.025)])
            put(st,body+.14*shell+.34*noise(t,4310)*e(.005),.52,-.04)
        if v==1:
            roll=False
            # Can rim and body. Shorter, quieter ghost strokes within Pip's solo.
            p=rng.uniform(.985,1.016)*(1.13 if roll else 1)
            x=noise(t,[1120,9800],'bandpass')*(.81*e(.054)+.42*np.exp(-abs(t-.013)/.012))
            for f,a,d in [(206,.85,.066),(468,.41,.057),(806,.27,.074),(1197,.29,.065),(2371,.145,.032)]:
                x+=a*sin(p*f*t+.17*(1-e(.006)))*e(d)
            put(st,x,.241 if not roll else .165,.18)
        if v>=2:
            x=noise(t,7100,'highpass')
            for f in [1720,2311,3406,4984,6811,7352]:
                x+=.1*sin(f*t+.8*sin(t*154))
            put(st,x*e(.045 if v==2 else .274),.087 if v==2 else .132,.4)
