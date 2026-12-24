"""Every loud event starts on its frame, and the mallet meets the bell on that frame."""
import csv,subprocess
import numpy as np
from scipy import signal
from scipy.io.wavfile import read
rate,x=read('build/JingleBells.wav');x=x.astype(float).mean(axis=1)/32768
hp=signal.sosfiltfilt(signal.butter(4,1500,'highpass',fs=rate,output='sos'),x)
rows=[(float(r['second']),r['player'],int(r['index_or_midi'])) for r in csv.DictReader(open('build/JingleBells.csv'))]
worst=0
for t,p,n in rows:
    if p not in('clonk','jing') or n:continue
    i=round(t*rate);e=hp[i-2400:i+2400+96]**2
    c=np.concatenate([[0],np.cumsum(e)]);k=np.arange(96,4800)
    # steepest 2 ms over 2 ms energy step near the event
    rise=int(k[np.argmax((c[k+96]-c[k])-(c[k]-c[k-96]))])-2400
    f=t*30;assert abs(f-round(f))<1e-6
    worst=max(worst,abs(rise)/rate*1000);print(f'{p:5s} {t:6.2f} s frame {round(f)} audio onset {rise/rate*1000:+.1f} ms')
assert worst<17
beats=[t for t,p,n in rows if p=='tin' and n in(0,1)]
print(len(beats),'drum strokes, max distance from a frame boundary',round(max(abs(t*30-round(t*30)) for t in beats)/30*1000,1),'ms')
out=subprocess.check_output(['build/mochi','18','0','1656','1','--contacts'],text=True)
out='\n'.join(l for l in out.splitlines() if l.startswith('mallet'))   # the air lines belong to check_bell_clearance.py
print(out.strip())
gaps=[float(l.split()[-2]) for l in out.splitlines()]
assert len(gaps)>=5 and max(gaps)<.06
