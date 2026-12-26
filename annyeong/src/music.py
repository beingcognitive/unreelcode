"""The music of 안녕. Every sound is even in time about its own centre, so the piece is the same played backwards.
Bass going out: D C# B A G F# E.  Coming back, the same notes climb home and close on A -> D."""
import numpy as np, sys
from scipy.io import wavfile
from scipy.signal import fftconvolve
SR=48000; N=64*SR; HALF=N//2; B=2/3
rng=np.random.default_rng(1225)
hz=lambda m:440*2**((m-69)/12)
NM={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def m(n): return NM[n[0]]+('#' in n)+12*(int(n[-1])+1)
L=np.zeros(N);R=np.zeros(N)
def put(t,x,g,pan=0):          # x has odd length and is centred on t; the time line is a ring
    c=int(round(t*SR)); i=(np.arange(len(x))-len(x)//2+c)%N; a=(pan+1)*np.pi/4
    np.add.at(L,i,x*g*np.cos(a)*1.414); np.add.at(R,i,x*g*np.sin(a)*1.414)
def both(t,x,g,pan=0):
    put(t,x,g,pan)
    if t not in(0,32): put(64-t,x,g,pan)
def axis(d): k=int(d*SR); return np.arange(-k,k+1)/SR
def breath(f,d,bright=1.):     # a bowed, glassy note: slow swell in, the same swell out
    t=axis(d); e=np.cos(np.pi*t/(2*d))**2; e=e**.8; x=0
    for k,a in enumerate([1,.42,.20,.10,.05,.025],1):
        for q in(-1.3,0,1.6): x=x+a*bright**(k-1)*np.cos(2*np.pi*f*k*(1+q*7e-4)*t)*e**(1+.35*k)/3
    return x
def bell(f,tau=.42):           # a bell heard with its own mirror image
    t=axis(2.4); r=np.sqrt(t*t+.007**2)-.007; w=np.cos(np.pi*t/4.8)**2; x=0
    for k,a,d in[(1,1,1),(2,.34,.6),(3,.13,.42),(4.02,.07,.3),(5.4,.03,.2)]: x=x+a*np.cos(2*np.pi*f*k*t)*np.exp(-r/(tau*d))
    return x*w
CH=[('D2','A3 D4 F#4'),('C#2','A3 C#4 E4'),('B1','F#3 B3 D4'),('A1','F#3 A3 C#4'),('G1','G3 B3 D4'),('F#1','A3 D4 F#4'),('E2','G3 B3 D4'),('E2','G3 B3 F#4')]
for i,(b,c) in enumerate(CH):
    t=i*4+2; g=1-.05*i
    both(t,breath(hz(m(b)+12),3.6,.8),.17*g); both(t,breath(hz(m(b)),3.6,1.1),.10*g)
    for j,n in enumerate(c.split()): both(t,breath(hz(m(n)),3.5,.7),.072*g,(-.6,.1,.6)[j]); both(t,breath(hz(m(n)+12),3.0,.4),.014*g,(.6,-.3,-.6)[j])
MEL=[(0,'D5'),(2,'F#5'),(3,'A5'),(5,'F#5'),(6,'E5'),(8,'A5'),(9,'C#6'),(11,'B5'),(12,'D6'),(14,'C#6'),(15,'B5'),(17,'F#5'),(18,'A5'),(20,'C#6'),(21,'F#5'),(23,'E5'),
     (24,'B5'),(26,'A5'),(27,'G5'),(29,'D5'),(30,'F#5'),(32,'A5'),(33,'D5'),(35,'E5'),(36,'G5'),(38,'F#5'),(39,'E5'),(41,'B4'),(42,'D5'),(45,'B4'),(48,'F#5')]
for k,(b,n) in enumerate(MEL):
    t=b*B; g=.20*(1-.45*t/32); f=hz(m(n)); p=.25*np.sin(k*1.7)
    both(t,bell(f),g,p); both(t,breath(f,1.05,.5),g*.42,p)
for i,(b,c) in enumerate(CH[:7]):  # a quiet rocking figure under the tune while they are together
    c=c.split()
    for k in range(6):
        t=i*4+k*B
        if t>0: both(t,bell(hz(m(c[[0,1,2,1,2,1][k]])),.3),.05*(1-i*.09),(-.5,.5)[k%2])
# a room whose echo comes before the sound as well as after it
k=int(3.2*SR); t=np.arange(k)/SR
def room():
    h=rng.standard_normal(k)*np.exp(-t/.62)*(1-np.exp(-t/.02)); h=np.convolve(h,np.ones(7)/7,'same'); h=np.r_[h[:0:-1],h]; return h/np.sqrt((h*h).sum())
def ring(x,h):
    y=fftconvolve(np.r_[x[-k:],x,x[:k]],h,'same'); return y[k:-k]
L,R=L+.34*ring(.7*L+.3*R,room()),R+.34*ring(.7*R+.3*L,room())
# the water: shaped noise, made for the goodbye only and folded over for the return
def noise():
    F=np.fft.rfftfreq(N,1/SR); X=np.fft.rfft(rng.standard_normal(N))*np.where(F>25,1,0)/np.sqrt(np.maximum(F,60))/(1+(F/2600)**2); x=np.fft.irfft(X,N); return x/x.std()
T=np.arange(N)/SR; sea=.011*(1+.75*np.sin(2*np.pi*T/6.4+.7)*np.sin(2*np.pi*T/9.14)); 
L+=noise()*sea; R+=noise()*sea
steps=np.array([float(x) for x in open(sys.argv[2]).read().split()]); q=axis(.16); we=np.cos(np.pi*q/.32)**4
for j,x in enumerate(steps):
    s=np.convolve(rng.standard_normal(len(q)+40),np.hanning(9)/4.5,'same')[20:-20]*we; put(x,s,.030/(1+(x-7)*.16),.15)
def fold(x): y=x[:HALF]; return np.r_[y,y[::-1]]     # sample n equals sample N-1-n
L,R=fold(L),fold(R); X=np.stack([L,R],1); g=float(sys.argv[3]) if len(sys.argv)>3 else .5
print('peak before gain',abs(X).max()); X=np.tanh(X*g*1.0); X=(np.round(X*32767)).astype(np.int16); assert (X==X[::-1]).all(); wavfile.write(sys.argv[1],SR,X)
