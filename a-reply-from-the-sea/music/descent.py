"""New last movement for the vertical cut. Cue positions are seconds into the film."""
import numpy as np
from scipy.signal import sosfilt, butter, fftconvolve
from scipy.io.wavfile import read, write
import subprocess,json
R=48000
tau=2*np.pi
g=np.random.default_rng(2303)
sr,x=read('cache/reply60.wav')
assert sr==R and len(x)==60*R
track=x.T/2147483648.
def clock(d):return np.arange(round(d*R))/R
def smooth(a,b,t):
    k=np.clip((t-a)/(b-a),0,1)
    return k*k*(3-2*k)
def hz(m):return 440*2**((m-69)/12)
def band(x,a,b):
    return sosfilt(butter(2,[a,b],btype='bandpass',fs=R,output='sos'),x)
def noise(n,a,b):
    z=band(g.normal(size=n),a,b)
    return z/np.std(z)
T=clock(60)
track*=smooth(41.37,40.22,T)
# The ember passes the listener, then the shoal parts.
for i,side in enumerate([-1,1]):
    t=clock(14)+20
    glint=np.sin(tau*(t*1174.66+.27*np.sin(t*3)+8*np.exp(-((t-24)*.86)**2)))
    track[i,20*R:34*R]+=glint*.009*np.exp(-((t-22.16)/.63)**2)
    waves=noise(len(t),161,452)*.013+noise(len(t),900,3600)*.003
    track[i,20*R:34*R]+=waves*(.73+.37*np.sin(t*4.2+side))*np.exp(-((t-28.06-.36*side)/2.3)**2)
N=20*R
m=np.zeros((2,N))
fx=m.copy()
def play(sec,y,pan=0,reverb=.52):
    k=round((sec-40)*R)
    l=max(0,-k)
    r=min(len(y),N-k)
    if r<=l:return
    for i in range(2):
        sample=y[l:r]*np.sqrt(.5+(i-.5)*pan)
        m[i,k+l:k+r]+=sample
        fx[i,k+l:k+r]+=sample*reverb

def glass(sec,n,v,p,decay=1):
    t=clock(4.6)
    f=hz(n)
    y=np.zeros_like(t)
    for k,gain in [(1,.69),(1.0018,.33),(2.003,.42),(3.007,.19),(4.013,.08),(5.114,.052),(7.031,.02)]:
        y+=gain*np.sin(tau*f*k*t)*np.exp(-t*(.88+.69*k**1.24)*decay)
    y+=.062*noise(len(t),f*.76,3.6*f)*np.exp(-62*t)
    play(sec,y*v*smooth(0,.006,t)*smooth(4.55,4.19,t),p,.63)
def strings(a,b,notes,gain):
    t=clock(b-a)
    for j,n in enumerate(notes):
        f=hz(n)
        for s in [-1,1]:
            q=g.random()*tau
            vib=(s*3.27+2.2*np.sin(2.6*t+q)+4.3*np.sin(t*31+q)*smooth(.2,1.4,t))
            phase=np.cumsum(f*2**(vib/1200))*tau/R+q
            y=sum(k**-1.48*np.sin(phase*k+.28*k) for k in range(1,10))
            env=smooth(0,1.46,t)*smooth(b-a,(b-a)*.61,t)
            y+=.014*noise(len(t),340,2170)
            play(a+j*.036,y*env*(.85+.14*np.sin(t*2.7+q))*gain*[.052,.038,.032,.031,.025,.024][j],.52*s+.19*np.cos(j*3),.57)
# A held E answers the unfinished motif. The shell opens into an ascending canon.
for a,b,notes,gain in [(40.58,45.4,[40,47,55,62,66,71],.89),
   (43.44,48.11,[31,43,50,59,62,69],1.02),(46.34,50.99,[35,42,50,57,62,66],1.1),
   (49.04,54,[33,45,52,59,62,69],1.08),(51.67,56.33,[31,43,50,59,66,71],.87),
   (54.27,59.68,[38,45,54,57,64,69],.79)]:
    strings(a,b,notes,gain)
for sec,note,amp,pan in [(41.5,76,.109,-.25),(41.537,64,.051,-.17),(42.36,71,.05,.15),
        (43.37,74,.048,.2),(44.15,76,.072,.19),(45.38,78,.058,-.2),
        (46.5,81,.078,-.16),(47.75,83,.072,.04),(49.5,88,.054,.22),
        (50.63,86,.047,.13),(51.6,81,.061,-.21),(52.42,78,.053,-.12),
        (53.69,71,.055,.15),(54.9,76,.071,.07),(56.65,74,.081,.02),(56.65,62,.077,-.12)]:
    glass(sec,note,amp,pan,.82)
for sec,notes in [(42,[40,47,55,62,66,71,76]),(44.4,[43,50,59,62,66,69,74]),
   (47.12,[47,54,57,62,66,71,78]),(49.79,[45,52,59,62,64,69,76]),
   (52.37,[43,50,59,62,66,69,74]),(54.9,[38,45,54,57,62,64,69])]:
    for k,n in enumerate(notes):glass(sec+[0,.19,.38,.76,1.14,1.55,1.93][k],n,.062-k*.006,-.42+.129*k)
for i in range(25):
    glass(41.54+g.random()*2.9,int(g.choice([71,76,78,81,83,86,88])),g.uniform(.003,.009),g.uniform(-.63,.63),1.29)
for side in [-1,1]:
    t=clock(20)+40
    floor=.012*noise(N,31,104)+.0037*noise(N,125,465)+.0011*noise(N,730,3200)
    play(40,floor*(.68+.33*np.cos(.95*t+side)),side,.18)
    for sec in (44.65,45.69,46.74,47.68,48.8,49.61,50.65,51.78,52.6,53.77,54.7,55.73):
        t=clock(1.38)
        wave=.017*noise(len(t),64,183)+.005*noise(len(t),290,790)+.00091*noise(len(t),1200,4600)
        play(sec-.41+.059*side,wave*np.exp(-((t-.42)/.22)**2),side*.74,.27)
    t=clock(7)
    play(52,(.006*noise(len(t),600,2200)+.0035*noise(len(t),2200,6400))*smooth(0,4,t)*smooth(7,5,t),side,.57)
for i in range(95):
    sec=g.uniform(44,57.2)
    f=10**g.uniform(2.52,3.5)
    t=clock(.27)
    y=np.sin(tau*f*(t+.981*t*t))*np.exp(-t/(.017*np.sqrt(700/f)))*smooth(0,.002,t)
    play(sec,y*g.uniform(.003,.016),g.uniform(-.92,.92),.61)
for sec in (41.5,44.4,46.5,49.5,52.37,54.9):
    t=clock(2.5)
    p=tau*(36.71*t-1.82*np.exp(-12*t))
    play(sec,(np.sin(p)+.21*np.sin(2*p))*.075*smooth(0,.049,t)*np.exp(-t*3.29),0,.14)
for i in range(2):
    t=clock(5.3)
    ir=np.zeros_like(t)
    for lo,hi,d,k in [(105,940,5,.81),(940,3100,3.7,.56),(3100,9300,1.7,.24)]:
        z=noise(len(t),lo,hi)*smooth(.04,.19,t)*np.exp(-6.91*t/d)
        ir+=z*k*np.sqrt(2*(hi-lo)/R)/np.linalg.norm(z)
    for delay,v in [(.078,.29),(.18,.19),(.286,.17),(.427,.12)]:
        ir[round((delay+g.uniform(-.012,.012))*R)]+=v
    m[i]+=fftconvolve(fx[i]*.74+fx[1-i]*.26,ir)[:N]
    m[i]=band(m[i],27,14500)
m=np.tanh(1.61*m)*smooth(40.17,41.32,T[-N:])*smooth(59.94,57.9,T[-N:])
write('cache/tail.wav',R,m.T.astype('f4'))
q=subprocess.run(['ffmpeg','-hide_banner','-i','cache/tail.wav','-af','loudnorm=I=-16:TP=-1.9:LRA=11:print_format=json','-f','null','-'],stderr=subprocess.PIPE,check=True).stderr.decode()
level=json.loads(q[q.rindex('{'):q.rindex('}')+1])
gain=min(-15.9-float(level['input_i']),-1.9-float(level['input_tp']))
print('tail loudness and gain',level['input_i'],gain)
track[:,40*R:]+=m*10**(gain/20)
assert np.max(abs(track))<.985
write('cache/sound.wav',R,track.T.astype('f4'))
