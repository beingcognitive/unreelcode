"""Mochi Pop / Jingle Bells. J. Pierpont, 1857. Eb major, 4/4, 200 bpm.
One bar = 1.2 s = 36 frames. Fifty bars make the minute."""
import instruments as band
from instruments import R, freq
import numpy as np
from scipy import signal
from scipy.io.wavfile import write
from pathlib import Path
import csv
out=Path("build");out.mkdir(exist_ok=True)

def start(bpm,beats,bottles,pipes):
    global beat,events
    beat=60/bpm
    events=[]
    band.start(bpm,beats+4,bottles,pipes)
def note(at,player,num,vol=1,dur=.5):
    events.append((at,player,num,vol,dur))
def bass(at,n,v=1): note(at,'pipe',n,v)
def tin(at,n,v=1): note(at,'tin',n,v)
def melody(at,n,v=1,d=.5):
    if n in band.notes:note(at,'bottle',band.notes.index(n),v,d)
    else:note(at,'whistle',n,v,d)
def chord(at,ns,v=.5,d=.65):
    for i,n in enumerate(ns):note(at+.018*i,'air',n,v,d)
def sleigh(at,v):note(at,'sleigh',0,v)
def strum(at,ns,v=.5):
    for i,n in enumerate(ns):note(at+.03*i,'pluck',n,v,.7)
# Players and pictures share a story clock with four bars missing after bar 18.
GAP,CUT=16,72
def film(k):return k if k<CUT else k-GAP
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
def finish(name,beats):
    for k,who,n,vol,dur in sorted(events):
        band.level=vol
        if who=='tin':band.level*=[.78,.80,.70,.68][n]
        if who=='pipe':band.level*=.74
        if who=='sleigh':band.level*=.88
        if who=='bottle':band.level*=.86
        assert k<CUT or k>=CUT+GAP-.03,(k,who)
        st=film(k)*beat
        if who in ('bottle','pipe','tin'):
            band.voice(st,{'bottle':1,'pipe':0,'tin':2}[who],n)
            continue
        t=np.arange(max(1,int(dur*beat*R)))/R
        u=t/(dur*beat)
        if who in ['bun','cat','bear']:
            # Each singer has an independent vowel, pitch slide and stereo seat.
            ix=['bun','cat','bear'].index(who)
            base=freq(n)
            env=np.minimum(1,(1-u)*3.55)*(1-np.exp(-t*100))*np.exp(-.21*u)
            phase=base*t+[.037,.046,.017][ix]*np.sin(t*44)+[.34,.55,.16][ix]*np.exp(-t*76)
            osc=lambda h: np.sin(2*np.pi*phase*h)
            wave=osc(1)+[.32,.47,.58][ix]*osc(2)+[.13,.24,.17][ix]*osc(3)
            if ix==1:wave+=.14*osc(4)*np.sin(np.pi*u)
            if ix==2:wave+=.11*osc(5)*np.exp(-t*42)
            # A smile in the voice: upper partials that open with each syllable.
            wave+=[.16,.13,.15][ix]*osc(4)+[.13,.12,.12][ix]*osc(6)*np.exp(-.8*u)+.08*osc(8)*np.exp(-1.6*u)
            band.put(st,wave*env,.176,[0,-.46,.46][ix])
        elif who=='harp':
            # Round attack, then damp the upper partials faster than the root.
            f=freq(n)
            wave=sum(g*np.sin(2*np.pi*f*h*t)*np.exp(-t*rate)
                     for h,g,rate in [(1,1,3.9),(2.003,.47,6),(3.008,.21,9),(4.017,.16,15)])
            band.put(st,wave*(1-np.exp(-360*t))*np.minimum(1,(1-u)*6),.176,.26 if n>65 else -.3)
        elif who=='glock':
            # Steel bar, hard beater.
            f=freq(n)
            wave=sum(g*np.sin(2*np.pi*f*h*t)*np.exp(-t/l) for h,g,l in [(1,1,.42),(2.756,.42,.20),(5.404,.20,.09),(8.93,.08,.04)])
            wave+=.35*band.noise(t,[4000,12000],'bandpass')*np.exp(-t/.004)
            band.put(st,wave*(1-np.exp(-t*4000))*np.minimum(1,(1-u)*6),.105,.22 if n%2 else -.22)
        elif who=='pluck':
            # A small nylon-string strum.
            f=freq(n);wave=sum(np.sin(2*np.pi*f*h*t+.3*h)*np.exp(-t*(7+3.2*h))*abs(np.sin(np.pi*h*.19))/h**.85 for h in range(1,13) if f*h<14000)
            wave+=.22*band.noise(t,[1800,7000],'bandpass')*np.exp(-t/.005)
            band.put(st,wave*(1-np.exp(-t*2500))*np.minimum(1,(1-u)*5),.150,-.34)
        elif who=='clap':
            # Three hands, not quite together.
            wave=sum(np.where(t>=d,np.exp(-np.maximum(0,t-d)/l),0) for d,l in ((0,.006),(.009,.006),(.019,.045)))
            band.put(st,wave*band.noise(t,[1000,7500],'bandpass'),.36,.16)
        elif who=='pop':
            hz=[480,630,310][n]
            wave=np.sin(2*np.pi*(hz*t+2.9*np.exp(-t*89)))
            band.put(st,wave*np.exp(-t*47),.163,[0,-.35,.35][n])
        elif who=='clonk':
            # A toy bell with something soft inside. Wood, cloth, no ring.
            g=[1,.42][n]
            wave=np.sin(2*np.pi*(188*t+1.9*(1-np.exp(-t*60))))*np.exp(-t/.060)
            wave+=.55*np.sin(2*np.pi*411*t)*np.exp(-t/.026)+.25*np.sin(2*np.pi*689*t)*np.exp(-t/.014)
            wave+=.9*band.noise(t,[300,1900],'bandpass')*np.exp(-t/.011)
            band.put(st,g*wave*(1-np.exp(-t*2500)),.62,.12)
        elif who=='jing':
            # Many little pellets strike a tuned brass shell.
            rng=np.random.default_rng(int(k*97)+n)
            wave=np.zeros_like(t)
            parts=[(1244.5,.55,.42),(2489.,.8,.40),(3322.,.45,.30),(3729.3,.62,.31),(4978.,.55,.25),(5919.9,.4,.2),(7458.6,.3,.15),(9397.,.16,.09)]
            hits=[(0,[2.6,1.3][n])]+[(d,.50*np.exp(-d*9)) for d in np.sort(rng.uniform(.012,[.34,.13][n],[15,6][n]))]
            for d,a in hits:
                w=np.maximum(0,t-d);on=(t>=d)
                for f,g,l in parts:
                    wave+=on*a*g*rng.uniform(.5,1.1)*np.sin(2*np.pi*f*rng.uniform(.997,1.003)*w)*np.exp(-w/(l*[1.5,.62][n]))
            if n==0:
                for f,g,l in [(311.1,.8,.9),(622.3,1.0,1.0),(933.4,.45,.6)]:
                    wave+=1.6*g*np.sin(2*np.pi*f*t)*np.exp(-t/l)
            wave+=[3.2,.8][n]*band.noise(t,[2500,11000],'bandpass')*np.exp(-t/.007)   # the striker
            wave*=(1-np.exp(-t*3000))*np.minimum(1,(1-u)*8)
            band.put(st,wave,[.095,.062][n],.10)
        elif who=='snore':
            # In through the nose, out through a tiny whistle.
            half=u<.52
            a=np.where(half,np.sin(np.pi*np.clip(u/.52,0,1))**1.4,0)
            b=np.where(half,0,np.sin(np.pi*np.clip((u-.52)/.48,0,1))**1.2)
            rattle=.5+.5*np.sign(np.sin(2*np.pi*31*t))*np.abs(np.sin(2*np.pi*31*t))**.6
            low=band.noise(t,[230,1100],'bandpass')*3.4*rattle+.5*np.sin(2*np.pi*118*t)*rattle
            f0=1040-330*np.clip((u-.52)/.48,0,1)+18*np.sin(2*np.pi*7*t)
            whistle=np.sin(2*np.pi*np.cumsum(f0)/R)*.55+.25*band.noise(t,[900,2400],'bandpass')
            band.put(st,a*low*.62+b*whistle,.150,.14)
        elif who=='yawn':
            f0=freq(n)*(.82+.52*np.sin(np.pi*np.minimum(1,u*1.12))**1.3-.30*u)
            ph=np.cumsum(f0)/R
            open_=np.sin(np.pi*u)**.7
            wave=np.zeros_like(t)
            for h in range(1,12):
                hz=h*f0
                wave+=(.5/h**1.4+.6*np.exp(-((hz-(620+700*open_))/380)**2)/h**.5)*np.sin(2*np.pi*h*ph+.2*h)
            band.put(st,wave*open_+.12*band.noise(t,[1500,6000],'bandpass')*open_,.105,.12)
        elif who=='clop':
            f=[1180,890][n]
            wave=np.sin(2*np.pi*(f*t+.5*(1-np.exp(-t*160))))*np.exp(-t/.017)+.4*np.sin(2*np.pi*f*2.31*t)*np.exp(-t/.008)
            band.put(st,wave*(1-np.exp(-t*3000)),.155,[-.3,.3][n])
        elif who=='whoosh':
            x=band.noise(t,[500,5200],'bandpass')*np.sin(np.pi*u)**2
            band.put(st,x,.30,0)
        elif who=='thump':
            x=np.sin(2*np.pi*(58*t+3.2*(1-np.exp(-t/.03))))*np.exp(-t/.11)+.8*band.noise(t,[900,7000],'bandpass')*np.exp(-t/.09)
            band.put(st,x*(1-np.exp(-t*1200)),.42,0)
        elif who=='chirp':
            f=freq(n)*(1+.55*np.exp(-((u-.45)/.24)**2))
            ph=np.cumsum(f)/R
            band.put(st,(np.sin(2*np.pi*ph)+.22*np.sin(4*np.pi*ph))*np.sin(np.pi*u)**.6,.115,.13)
        elif who in ('choir','lilac','honey'):
            # Offset, detuned vowel layers with a breath at each reattack.
            env=np.minimum(1,(1-u)*5)*(1-np.exp(-t*39))*np.exp(-u*.44)
            for i in range(3):
                f=freq(n)*(1+.004*(i-1))
                phase=f*t+.034*np.sin(2*np.pi*(4.5+.5*i)*t+i)-.16*(1-np.exp(-85*t))
                voice=np.zeros_like(t)
                for m in range(1,12):
                    hz=f*m
                    gain=.59/m+.34*np.exp(-((hz-690)/205)**2)+.18*np.exp(-((hz-1210)/207)**2)+.077*np.exp(-((hz-2490)/350)**2)
                    voice+=gain*np.sin(2*np.pi*m*phase+.18*i*m)
                band.put(st+.011*i,voice*env,.062,(-.63 if who=='lilac' else .63 if who=='honey' else (i-1)*.69))
        elif who=='sleigh':
            for j,f in enumerate([1653,2691,3335,4576,5742,7125]):
                w=t-j*.0038
                a=np.maximum(0,w)
                y=np.sin(2*np.pi*f*a)*np.exp(-a*26)*(w>=0)
                band.put(st,y,.027,(-1)**j*.56)
        else:
            p=freq(n)*t
            phase=p+.041*np.sin(t*35)-(.74 if who=='whistle' else .055)*(1-np.exp(-t*95))
            wave=np.sin(phase*2*np.pi)
            if who=='whistle':
                wave+=.29*np.sin(4*np.pi*phase)+.165*np.sin(6*np.pi*phase)
                env=(1-np.exp(-t*100))*np.minimum(1,(1-u)*5)
                band.put(st,wave*env,.165,-.12)
            else:
                wave+=.33*np.sin(4*np.pi*p)+.12*np.sin(6*np.pi*p)
                env=(1-np.exp(-t*90))*np.minimum(1,(1-u)*3)*np.exp(-u*2.1)
                band.put(st,wave*env,.052,.31 if n%2==0 else -.31)
    sound=band.audio
    for i in range(2):
        t=np.arange(R)/R
        ir=band.noise(t,[360,7200],'bandpass')*np.exp(-t*7.6)*(t>.026)
        sound[:,i]+=signal.fftconvolve(sound[:,i],ir)[:len(sound)]*.204/np.linalg.norm(ir)
    sound=signal.sosfilt(signal.butter(2,31,'highpass',fs=R,output='sos'),sound,axis=0)
    # Clear the 330 Hz fog the bottles, voices and pipes all share, then open the top.
    def biquad(x,b,a):return signal.lfilter(np.array(b)/a[0],np.array(a)/a[0],x,axis=0)
    w=2*np.pi*330/R;A=10**(-4.0/40);al=np.sin(w)/(2*.75)
    sound=biquad(sound,[1+al*A,-2*np.cos(w),1-al*A],[1+al/A,-2*np.cos(w),1-al/A])
    w=2*np.pi*2600/R;A=10**(3.0/40);al=np.sin(w)/2*np.sqrt(2);c=np.cos(w);q=2*np.sqrt(A)*al
    sound=biquad(sound,[A*((A+1)+(A-1)*c+q),-2*A*((A-1)+(A+1)*c),A*((A+1)+(A-1)*c-q)],[(A+1)-(A-1)*c+q,2*((A-1)-(A+1)*c),(A+1)-(A-1)*c-q])
    sound=sound[:round(R*beat*beats)]
    sound=master(sound)
    sound[-int(R*.10):]*=np.linspace(1,0,int(R*.10))[:,None]
    with (out/(name+'.csv')).open('w') as f:
        w=csv.writer(f);w.writerow(['second','player','index_or_midi','velocity','beats'])
        for k,who,n,vol,d in sorted(events):w.writerow([round(film(k)*beat,5),who,n,vol,d])
    data=np.round(sound*32767).astype(np.int16)
    ids={'pipe':0,'bottle':1,'tin':2,'whistle':3,'choir':4,'air':5,'sleigh':6,'bun':7,'cat':8,'bear':9,'pop':10,'harp':12,'lilac':13,'honey':14,'clonk':17,'jing':18}
    with (out/'notes.txt').open('w') as f:
        for k,who,n,v,d in sorted(events):
            if who in ids:print(k*beat,ids[who],n,file=f)
    write(out/(name+'.wav'),R,data)
    print(name,round(len(data)/R,2))


start(200,184,[75,77,79,80,82],[39,44,46])
DO=63
DEG={'5,':58,'6,':60,'7,':62,1:63,2:65,3:67,4:68,5:70,6:72}
# (degree, beats) by bar
CHORUS=[[(3,1),(3,1),(3,2)],[(3,1),(3,1),(3,2)],[(3,1),(5,1),(1,1.5),(2,.5)],[(3,4)],
 [(4,1),(4,1),(4,1.5),(4,.5)],[(4,1),(3,1),(3,1),(3,.5),(3,.5)],[(3,1),(2,1),(2,1),(3,1)],[(2,2),(5,2)]]
ENDING=CHORUS[:6]+[[(5,1),(5,1),(4,1),(2,1)],[(1,4)]]
VERSE=[[('5,',1),(3,1),(2,1),(1,1)],[('5,',3),('5,',.5),('5,',.5)],[('5,',1),(3,1),(2,1),(1,1)],[('6,',4)],
 [('6,',1),(4,1),(3,1),(2,1)],[('7,',4)],[(5,1),(5,1),(4,1),(2,1)],[(3,4)]]
HARM_A=['I','I','I','I','IV','I','ii','V']
HARM_B=['I','I','I','I','IV','I','V7','I']
HARM_V=['I','I','I','IV','ii','V','V7','I']
SHAPE={'I':[55,58,63],'IV':[56,60,63],'ii':[56,60,65],'V':[53,58,62],'V7':[56,58,62]}
BASS={'I':(0,2),'IV':(1,0),'ii':(1,2),'V':(2,2),'V7':(2,2)}
def tune(bar,phrase):
    for m,cells in enumerate(phrase):
        k=0
        for d,l in cells:
            yield bar+m,4*(bar+m)+k,DEG[d],l
            k+=l
        assert k==4
def sing(who,bar,phrase,v=1.,shift=0,skip=(),cap=2.6):
    for m,k,n,l in tune(bar,phrase):
        if k in skip:continue
        note(k,who,n+shift,v*(1.08 if k%4==0 else 1),min(l*.92,cap))
def play(bar,phrase,v=1.,skip=()):
    for m,k,n,l in tune(bar,phrase):
        if k in skip:continue
        melody(k,n+12,v*(1.12 if k%4==0 else .97),min(l*.9,1.6))
        note(k,'glock',n+24,min(1,.35+.5*v)*(.80 if k%4==0 else .66),max(1.2,min(l,2)))
def backing(bar,harm,level):
    """level 1 bass and bells, 2 adds kit, 3 adds eighths and pads, 4 tutti"""
    for i,h in enumerate(harm):
        m=bar+i;k=4*m;lo,hi=BASS[h]
        bass(k,lo,.86);bass(k+2,hi,.70)
        for q in range(4):sleigh(k+q,.72 if q%2 else .60)
        for q in range(4):strum(k+q+.5,[x+12 for x in SHAPE[h]],.62 if q%2 else .5)
        if m!=9:
            for q in (1,3):note(k+q,'clap',0,[.5,.62,.85,.95][level-1],.6)
        if level>=2:
            tin(k,0,.66);tin(k+2,0,.58);tin(k+1,1,.44);tin(k+3,1,.50)
            for q in range(4):tin(k+q+.5,2,.34)
        if level>=2:chord(k,SHAPE[h],.62,3.7)
        if level>=3:
            for q in range(4):sleigh(k+q+.5,.38)
            for q in (1,3):chord(k+q,[x+12 for x in SHAPE[h]],.20,.55)
        if level>=4:
            for x in SHAPE[h]:note(k,'choir',x+12,.20,3.9)
        if level>=2 and i%4==3:tin(k+3.5,1,.42);tin(k+2.5,1,.30)
def harp(k,ns,v=.55,step=.5,d=2.4):
    for j,n in enumerate(ns):note(k+j*step,'harp',n,v*(1 if j%2==0 else .8),d)

# 0-2 Hook. A grand swing at the golden bell. Clonk.
harp(0,[58,62,65,68],.50,.45,1.3)
note(2,'clonk',0,1.,.9)
note(3.6,'pop',1,.32,.2)              # two eyes open in the dark
for k in (6,7):tin(k,1,.40);sleigh(k,.45)
tin(7.5,1,.34)

# 2-10 The band plays the first eight bars. The bell owes them its answer.
play(2,CHORUS,skip=(38,))
backing(2,HARM_A[:2],1);backing(4,HARM_A[2:7],2)
bass(36,2,.86);tin(36,0,.6);chord(36,SHAPE['V'],.6,1.6);sleigh(36,.6);sleigh(37,.6);tin(37,1,.5)
note(38,'clonk',0,1.05,.9)
tin(39,1,.42);tin(39.5,1,.48)

# 10-18 Three guests take over, bar by bar.
sing('bun',10,ENDING[:2],1.1)
sing('cat',12,ENDING[2:4],1.02)
sing('bear',14,ENDING[4:6],1.15,-12)
for who,sh,v in (('bun',0,.95),('cat',-5,.0),('bear',-12,.85)):
    if v:sing(who,16,ENDING[6:],v,sh,cap=1.9)
for k,n in zip([64,65,66,67,68],[62,62,60,58,58]):note(k,'cat',n,.72,.9 if k<68 else 1.8)
play(10,ENDING[:7],.42)
backing(10,HARM_B[:7],2)
bass(68,0,.9);tin(68,0,.7);tin(68,3,.40);chord(68,SHAPE['I'],.7,1.7);sleigh(68,.7);melody(68,75,.9,1.2)
note(70,'clonk',0,1.1,.9)              # the answer again. Everyone stops.

# 22-24 on the story clock, 18-20 on film: knock, knock, pop. The beat never stops.
# Story beats 72 to 88 do not exist. See film() below.
for k,v in ((88,.70),(89,.70),(89.5,.60),(90,.95)):note(k,'clonk',1,v,.5)
for q in range(8):
    sleigh(88+q,.62 if q%2 else .5);tin(88+q+.5,2,.42)
for k in (89,91,93,95):note(k,'clap',0,.55 if k<91 else .8,.6)
note(91,'pop',2,1.1,.3);harp(91,[75,79,82,87],.55,.125,1.6)     # the lid flies open
note(92,'chirp',86,1.1,.42);note(92.75,'chirp',91,1.1,.5)
for k,v in [(93,.8),(93.5,.85),(94,.9),(94.5,.95),(95,1.),(95.5,1.05)]:note(k,'jing',1,v,1.2)
bass(92,2,.8);bass(94,2,.7);tin(92,0,.6);tin(94,0,.55)
for j,n in enumerate([70,74,75,77,79,80,82]):note(92.5+j*.5,'glock',n+12,.42+.05*j,1.2)
for q in (92,93,94,95):strum(q+.5,[70,74,80],.55)
for j in range(6):tin(93+j*.5,1,.22+.06*j)

# 24-32 Dashing through the snow. The band sings on stage, one line each.
# 'bun' is the strawberry mochi here, 'cat' the drummer, 'bear' the pipes.
for m,k,n,l in tune(24,VERSE):note(k,'glock',n+24,.40,1.4)
sing('bun',24,VERSE[:2],1.12)
sing('cat',26,VERSE[2:4],1.02)
sing('bear',28,VERSE[4:6],1.15,0)
for who,sh,v in (('bun',0,1.),('bear',-12,.9)):sing(who,30,VERSE[6:],v,sh)
for k,n,l in [(120,62,1),(121,62,1),(122,60,1),(123,58,1),(124,58,2.6)]:note(k,'cat',n,.7,l*.92)
# Bottles answer under the voices, only with notes the five of them own.
COMP={'I':[75,79,82,79],'IV':[75,80,75,80],'ii':[77,80,77,80],'V':[77,82,77,82],'V7':[77,80,82,80]}
for i,h in enumerate(HARM_V):
    k=4*(24+i);lo,hi=BASS[h]
    bass(k,lo,.78);bass(k+2,hi,.64);chord(k,SHAPE[h],.62,3.8)
    for q in range(4):
        if i==7 and q>0:break             # the right hand leaves for the bell
        melody(k+q,COMP[h][q],.46 if q%2==0 else .38,.9)
    tin(k,0,.56);tin(k+2,0,.48);tin(k+1,1,.34);tin(k+3,1,.38)
    for q in range(4):
        tin(k+q+.5,2,.32);sleigh(k+q,.56 if q%2==0 else .66);strum(k+q+.5,[x+12 for x in SHAPE[h]],.55)
    if i<7:
        for q in (1,3):note(k+q,'clap',0,.55 if i<4 else .7,.6)
    if i>=6:note(k,'jing',1,.44,.9)
    arp=[x+12 for x in SHAPE[h]]+[SHAPE[h][0]+24]
    harp(k,[arp[q%4] for q in (0,1,2,3,2,1,2,1)],.24,.5,1.6)
note(126,'jing',0,.85,2.2);tin(126,3,.4)  # one good ring closes the verse
for j in range(3):tin(127+j/3,1,.4+.07*j)

for k in (126,158,190):note(k+.3,'chirp',94,1.05,.55)  # its house gets hit

# 32-48 Everybody. Rows enter on two-bar cues.
entrances=(32,34,36,38,40)
(out/'rows.h').write_text('static constexpr float rowCue[5] = {'+','.join(f'{b*1.2:.4f}f' for b in entrances)+'};\n')
FULL=CHORUS+ENDING
sing('bun',32,FULL,1.05,skip=(158,))
play(32,FULL,.62,skip=(158,190))
HARM=HARM_A+HARM_B
backing(32,HARM[:7],3);backing(40,HARM_B[:7],4)
THIRD={63:58,65:62,67:63,68:65,70:67}
for m,k,n,l in tune(32,FULL):
    if m>=34 and k!=158:note(k,'cat',THIRD[n],.72,min(l*.92,2.6))
    if m>=36 and k!=158:note(k,'bear',n-12,.86,min(l*.92,2.6))
for i,h in enumerate(HARM):
    m=32+i
    if m in (39,47):continue
    if m>=38:note(4*m,'lilac',SHAPE[h][1],.46,3.8)
    if m>=40:note(4*m,'honey',SHAPE[h][2]+12,.42,3.8)
    if m>=36:harp(4*m,[x+y for y in (0,12) for x in SHAPE[h]],.42,.5,2.)
for b in entrances:tin(4*b,3,.62)
tin(176,3,.6)
for b in entrances[1:]:note(4*b,'pop',b%3,.8,.29)
for m in range(40,47):note(4*m,'jing',1,.55,1.);note(4*m+2,'jing',1,.45,1.)
# The answer, at last. Twice.
bass(156,2,.9);tin(156,0,.7);chord(156,SHAPE['V'],.7,1.7);tin(157,1,.5);note(156,'lilac',58,.4,1.8);sleigh(156,.7);sleigh(157,.7)
note(158,'jing',0,1.25,4.4);tin(158,3,.5);bass(158,2,.8);tin(159,1,.4);tin(159.5,1,.5)
bass(188,0,.95);tin(188,0,.75);tin(188,3,.6);chord(188,[55,58,63,67],.85,3.)
for n in [58,63,67,75]:note(188,'choir',n,.42,3.6)
note(188,'lilac',58,.42,2.6);note(188,'honey',79,.32,2.6)
harp(188,[63,67,70,75,79,82],.5,.33,3.)
note(190,'jing',0,1.35,5.);tin(190,0,.7);bass(190,0,.9)

# 48-50 Lullaby. The clapper goes back to bed, and the mallet goes back up.
# No lullaby notes after the last ring: nobody on stage plays them. They stay in the
# score at no volume, so the picture, which reads these cues, is unchanged.
for k,n in [(192,67),(193,67),(194,67)]:note(k,'harp',n+12,0,2.6);note(k,'jing',1,0,.9)
harp(192,[51,58,63],0,.5,4.)
note(192.8,'yawn',76,.8,1.7)
note(195.5,'pop',2,.72,.25)
note(196,'snore',0,.75,3.0)
sung=[]
with (out/'turns.txt').open('w') as f:
    for bar,a in ((10,0),(12,1),(14,2)):print(round(1.2*bar-.42,4),21.5,a,0,file=f)
finish('JingleBells',184)
