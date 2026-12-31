"""Twenty-five little singers. One throat and one mouth cue per character.
Pitch, vibrato, onset, vowels and stereo position all belong to the singer."""
import numpy as np
from scipy import signal
import instruments as kit
from instruments import R,freq

def voice(time,person,row,midi,seconds,accent,syllable,pan,changes=()):
    # Keep the mouth open over a group of pitches. Each new pitch uses its own
    # formants, including the upward sixth into the tied anacrusis.
    if changes:
        group=[(0.,midi),*changes,(seconds,None)]
        for (s,pitch),(e,_) in zip(group,group[1:]):
            if e-s<.055:continue
            overlap=.017 if e<seconds else 0
            voice(time+s,person,row,pitch,e-s+overlap,
                  accent*(.98 if s else 1.),syllable,pan)
        return
    rng=np.random.default_rng(209+person*367)
    warmth=rng.uniform(.916,1.064)
    vib=rng.uniform(4.7,6.1)
    phase=rng.uniform(0,1)
    angle=rng.uniform(-.129,.129)
    jitter=np.random.default_rng(47*person+int(round(time*18031)))
    f=freq(midi+angle+jitter.uniform(-.035,.035))
    t=np.arange(round(seconds*R),dtype=np.float32)/R
    d=t/seconds
    sin=lambda p:np.sin(2*np.pi*p)
    # A little glide from each consonant and a delayed vibrato.
    y=f*(t-(.0048+.0012*phase)*(1-np.exp(-t/.031)))
    y+=f*.000347*sin(t*vib+phase)*np.clip((t-.056)/.222,0,1)
    y+=phase+jitter.random()
    y+=.011*f*(np.maximum(d-.792,0)**2)*(-1 if person%2 else .16)
    a,b,c,breath=[
        (449,1036,2350,.15), (762,1630,2870,.196),
        (592,1119,2840,.14), (902,1679,2935,.19)][syllable]
    a*=warmth
    b*=warmth
    c*=warmth
    attack=np.clip((t-.013)/(.051 if syllable else .042),0,1)
    vowel=attack**2*(3-2*attack)
    # Harmonic spectra transition through the lips. Keep the high voices
    # soft at the top while leaving room for a bright consonant.
    x=np.zeros_like(t)
    for j in range(1,min(22,1+int(7100/f))):
        hz=j*f
        start=.72*(j==1)+.63*np.exp(-((hz-402)/201)**2)+.15*np.exp(-((hz-1780)/293)**2)
        end=.65*(j==1)+1.21*np.exp(-((hz-a)/221)**2)+.83*np.exp(-((hz-b)/273)**2)+.526*np.exp(-((hz-c)/396)**2)+.314*np.exp(-((hz-4360)/539)**2)
        x+=sin(j*y+.076*j)*(start+vowel*(end-start))/(j**.686)
    air=signal.sosfilt(signal.butter(2,[1450,8250],fs=R,btype='bandpass',output='sos'),jitter.standard_normal(len(t)))
    x+=air*breath*(.112+1.38*np.exp(-t/.024))
    x+=.055*air*np.exp(-((t-.023)/.014)**2)
    x*=.788+.212*vowel
    x+=.37*sin(.5*y+.081)*np.exp(-((t-.031)/.015)**2)
    w=np.clip(t/.012,0,1)*np.clip((seconds-t)/min(.097,.23*seconds),0,1)
    env=(.996-.366*d+.082*sin(.84*d))*w*w*(3-2*w)
    x=x*env
    x/=np.sqrt(np.mean(x*x)+1.e-6)
    kit.emit(person,time,x,accent,pan)
