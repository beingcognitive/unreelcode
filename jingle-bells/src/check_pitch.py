"""Measured pitch of the metered bottles, and the tune against the 1857 melody."""
from pathlib import Path
import csv,re
import numpy as np
from scipy.io.wavfile import read
from bottles import INNER,SCALE,DEPTH,tune
notes=[75,77,79,80,82]
dose,frac,model=np.array([tune(n) for n in notes]).T
header=Path('build/bottles.h').read_text()
depth=np.array([float(x) for x in re.findall(r'(0\.\d+)f',header.split('};')[0])])
assert np.allclose(depth*SCALE,frac*DEPTH,atol=1e-8,rtol=0)
rate,mix=read('build/JingleBells.wav');assert rate==48000 and mix.shape==(round(55.2*rate),2)
rows=[(float(r['second']),r['player'],int(r['index_or_midi']),float(r['beats'])) for r in csv.DictReader(open('build/JingleBells.csv'))]
hits=sorted((t,n) for t,p,n,_ in rows if p=='bottle' and 2.4<=t<11.2)
for k in range(5):
    target=440*2**((notes[k]-69)/12);got=[]
    for (t,n),(e,_) in zip(hits,hits[1:]+[(11.3,0)]):
        if n!=k:continue
        y=mix[round((t+.012)*rate):round((min(e,t+.6)-.007)*rate)].mean(axis=1)
        s=abs(np.fft.rfft(y*np.hanning(len(y)),rate*8));lo,hi=int(target*.94*8),int(target*1.06*8)
        got.append((lo+int(np.argmax(s[lo:hi])))/8)
    cents=[round(float(1200*np.log2(g/target)),1) for g in got]
    print(f'bottle {k} MIDI {notes[k]} target {target:.1f} Hz model error {1200*np.log2(model[k]/target):+.2f} c, in mix {cents} c')
    assert abs(1200*np.log2(model[k]/target))<.5 and all(abs(c)<15 for c in cents)
# Scale degrees and beats, typed independently of score.py.
A='3:1 3:1 3:2 3:1 3:1 3:2 3:1 5:1 1:1.5 2:.5 3:4 4:1 4:1 4:1.5 4:.5 4:1 3:1 3:1 3:.5 3:.5 3:1 2:1 2:1 3:1 2:2 5:2'
B='3:1 3:1 3:2 3:1 3:1 3:2 3:1 5:1 1:1.5 2:.5 3:4 4:1 4:1 4:1.5 4:.5 4:1 3:1 3:1 3:.5 3:.5 5:1 5:1 4:1 2:1 1:4'
W='l5:1 3:1 2:1 1:1 l5:3 l5:.5 l5:.5 l5:1 3:1 2:1 1:1 l6:4 l6:1 4:1 3:1 2:1 l7:4 5:1 5:1 4:1 2:1 3:4'
semi={'1':0,'2':2,'3':4,'4':5,'5':7,'l5':-5,'l6':-3,'l7':-1}
def expect(text,bar):
    k=bar*4;o=[]
    for c in text.split():
        d,l=c.split(':');o.append((round(k*.3,4),63+semi[d]));k+=float(l)
    assert k==4*(bar+(len(o) and round(k/4)-bar));return o
def sung(who,a,b,shift=0):return [(round(t,4),n-shift) for t,p,n,_ in rows if p in who and a*1.2-1e-6<=t<b*1.2-1e-6]
def bottles(a,b):
    return [(round(t,4),(notes[n] if p=='bottle' else n)-12) for t,p,n,_ in rows if p in('bottle','whistle') and a*1.2-1e-6<=t<b*1.2-1e-6]
def same(got,want,hole=None):
    want=[x for x in want if hole is None or abs(x[0]-hole)>1e-3]
    assert sorted(got)==want,(got[:6],want[:6]);return len(want)
# Every tune note from the instrument must come from a bottle you can see.
assert not [r for r in rows if r[1]=='whistle']
n=same(bottles(2,10),expect(A,2),38*.3)
b=expect(B,10)
n+=same(sung(('bun',),10,12)+sung(('cat',),12,14)+sung(('bear',),14,16,-12)+sung(('bun',),16,18),b)
w=expect(W,20)
n+=same(sung(('bun',),20,22)+sung(('cat',),22,24)+sung(('bear',),24,26)+sung(('bun',),26,28),w)
n+=same(sung(('bun',),28,44),expect(A,28)+expect(B,36),142*.3)
print(f'{n} melody notes match Jingle Bells in pitch and time. The missing sol is answered by the bell at 11.4 s and 42.6 s.')
