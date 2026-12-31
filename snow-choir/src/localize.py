"""Check the direction cues surviving the final two-channel encode.

Compare short-time cross-ear spectra with raw MIT KEMAR measurements.
This is an engineering check of the signal, not a perceptual listening test.
"""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import re,sys,subprocess as sp
import numpy as np
from scipy import signal,fft
from scipy.io.wavfile import read

def decode(filename):
    if str(filename).endswith('.wav'):
        rate,pcm=read(filename)
        assert rate==48000 and pcm.ndim==2 and pcm.shape[1]==2
        return pcm/32768.
    data=sp.check_output(["ffmpeg","-v","error","-nostdin","-xerror","-i",str(filename),
                          "-map","0:a","-t","3.2","-ac","2","-ar","48000","-f","f32le","-"])
    return np.frombuffer(data,"<f4").reshape(-1,2).astype(float)

def raw():
    coords=[]
    impulse=[]
    with ZipFile(Path(__file__).resolve().parents[1]/"ears/MIT-KEMAR-diffuse.zip") as z:
        for f in sorted(z.namelist()):
            m=re.search(r"/H(-?[0-9]+)e([0-9]+)a[.]wav$",f)
            if not m: continue
            el,az=map(int,m.groups())
            if az>87 or abs(el)>40:continue
            sr,p=read(BytesIO(z.read(f)))
            assert sr==44100
            for side in (1,-1) if az!=0 else (1,):
                coords.append((side*az,el))
                impulse.append(p[:,::side]/32768.)
    return np.array(coords),signal.resample_poly(np.array(impulse),160,147,axis=1)

def check(pcm):
    # Estimate the best match without reading any pose, pan or cue logs.
    # Compare directions while cancelling the unknown steam source spectrum.
    coords,ir=raw()
    size=1024
    f=fft.rfftfreq(size,1/48000)
    region=(f>510)&(f<11200)
    rawpair=fft.rfft(ir,size,axis=1)[:,region]
    a,b=np.moveaxis(rawpair,-1,0)
    power_ir=abs(a)**2+abs(b)**2
    result=[]
    for i in range(8):
        # Focus on the early direct sound before the pair of wheel clacks.
        x=pcm[i*19200+672:i*19200+5808]
        waves=np.lib.stride_tricks.sliding_window_view(x,size,axis=0)[::384]
        pair=fft.rfft(waves*np.hanning(size),axis=2)[:,:,region]
        l,r=pair[:,0,:],pair[:,1,:]
        e1=(abs(l)**2).sum(0)
        e2=(abs(r)**2).sum(0)
        coherence=(l*r.conj()).sum(0)
        # Zero error if both recorded ears are the same unknown input
        # filtered by this pair, regardless of the spectral envelope.
        residual=e1*abs(b)**2+e2*abs(a)**2-2*np.real(coherence*b*a.conj())
        normal=residual/(power_ir*(e1+e2)+1.e-15)
        # The very lowest-energy bins may be dominated by the codec.
        w=(e1+e2)**.32
        score=(normal*w).sum(1)/w.sum()
        idx=score.argmin()
        az,el=coords[idx]
        horizon=score[coords[:,1]>=0].min()
        print(f"{i*.4:4.1f} s  {az:+3} azimuth  {el:+3} elevation   residual {score[idx]:.4f} vs {horizon:.4f} at or above horizon")
        result.append((az,el,score[idx],horizon))
    data=np.array(result)
    return data

if __name__=="__main__":
    for file in sys.argv[1:] or ['build/Mochi-Pop-2027-Hop.wav']:
        print(file)
        result=check(decode(file))
        print('Matched below and to the right:',int(np.sum((result[:,0]>0)&(result[:,1]<0))),'/ 8')
