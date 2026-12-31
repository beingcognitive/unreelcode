"""Close foley for two little waves, takeoff, then the soft double landing."""
from pathlib import Path
import numpy as np
from scipy.io.wavfile import write
from scipy import signal
from instruments import R
from timeline import B, BEATS, FINALE_BEAT, NAME
from credit import wave_credit

def finish(sound):
    assert sound.shape==(round(B*BEATS*R),2)
    rng=np.random.default_rng(6449)
    def swish(sec,length,band,vol,pan,attack=.26):
        t=np.arange(round(length*R))/R
        a=signal.sosfilt(signal.butter(2,band,fs=R,btype="bandpass",output="sos"),rng.normal(size=len(t)))
        a/=np.std(a)
        u=t/length
        phase=np.where(u<attack,.5*u/attack,.5+.5*(u-attack)/(1-attack))
        puff=vol*a*np.sin(phase*np.pi)**2
        for offset,gain,side in [(0,1.,pan),(.028,.172,-pan),(.073,.057,-pan)]:
            index=round((B*FINALE_BEAT+sec+offset)*R)
            sound[index:index+len(t)]+=puff[:,None]*gain*np.sqrt([1-side,1+side])
    swish(1.280,.216,(652,3400),.0061,.119)
    swish(1.731,.174,(790,3920),.0046,.107)
    swish(2.225,.184,(379,2293),.0077,.046)
    swish(2.741,.201,(142,909),.0153,.062)
    swish(2.752,.147,(1732,6270),.0047,.121)
    path=Path('build')/(NAME+'.wav')
    assert np.isfinite(sound).all() and np.max(np.abs(sound))<.898
    write(path,R,np.rint(32767*sound).astype('int16'))
    wave_credit(path)
