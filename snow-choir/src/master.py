import numpy as np
from scipy import signal
R=48000
def master(x):
    """Glue, then a look-ahead limiter on the 4x oversampled peak, to -14 LUFS."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    x=np.tanh(x*.95)/.95
    def loud(y):
        # ITU-R BS.1770 integrated loudness
        z=signal.lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],y,axis=0)
        z=signal.lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],z,axis=0)
        p=np.cumsum(np.vstack([np.zeros(2),z**2]),axis=0)
        w,h=int(.4*R),int(.1*R)
        e=(p[w::h][:len(range(0,len(y)-w,h))]-p[:len(y)-w:h])/w
        e=e.sum(axis=1);l=-.691+10*np.log10(e+1e-12)
        e=e[l>-70];l=l[l>-70]
        g=-.691+10*np.log10(e.mean())-10
        return -.691+10*np.log10(e[l>g].mean())
    top=10**(-1.6/20)
    gain=1.
    for _ in range(12):
        y=x*gain
        peak=np.abs(signal.resample_poly(y,4,1,axis=0)).max(axis=1).reshape(-1,4).max(axis=1)
        need=np.minimum(1,top/np.maximum(peak,1e-9))
        L=int(.004*R)|1
        env=-maximum_filter1d(-need,2*L+1)
        env=uniform_filter1d(env,L)
        rel=np.empty_like(env);g=1.;a=np.exp(-1/(.080*R))
        for q in range(0,len(env)):          # instant attack, 80 ms release
            g=min(env[q],1-(1-g)*a);rel[q]=g
        z=y*rel[:,None]
        l=loud(z)
        if abs(l+14)<.05:break
        gain*=10**((-14-l)/20)
    print(f'Master {l:.2f} LUFS, max reduction {20*np.log10(rel.min()):.1f} dB')
    return z
