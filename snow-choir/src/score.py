"""Snow Choir, in E flat. Freude theme from Beethoven op.125 IV,
Breitkopf & Härtel 1864, B.9. All instrumental parts and sound design here."""
from pathlib import Path
import timeline as timing
import bells
from glass import chuffs,crossing
from ears import stage, DIAL, BELL_L, BELL_R, BURST
import numpy as np
from scipy import signal as s
import instruments as kit
from voices import voice
from instruments import freq, R
from master import master

Path("build").mkdir(exist_ok=True)
timing.setup()
B=timing.B
length=timing.BEATS
kit.start(timing.BPM,length+8,[75,77,79,80,82])
rng=np.random.default_rng(234)
sin=lambda x:np.sin(2*np.pi*x)
events=[]
def play(b,i,n,g=1,d=.45):
    events.append((b,i,n,g,d))
def synth(b,i,n,g,d):
    t=np.arange(round(d*B*R))/R
    u=t/(d*B)
    e=lambda l:np.exp(-t/l)
    pan=0
    f=freq(n)
    env=(1-e(.002))*np.minimum(1,(1-u)*10)
    if i=='pizz':
        x=sum(v*sin(f*t*r+.015*e(.02))*e(l) for r,v,l in [(1,1,.29),(2.002,.35,.15),(3,.19,.12),(4.01,.1,.05)])
        x+=kit.noise(t,[380,2000],'bandpass')*.24*e(.012)
        pan=-.23 if n<65 else .47
    elif i=='bass':
        x=(sin(f*t+.06*(1-e(.02)))+.34*sin(2*f*t)+.12*sin(3*f*t)*e(.13))*e(.41)
        env*=1-e(.007)
    elif i=='keys':
        p=f*t+.012*sin(4.7*t)
        x=(sin(p+.116*sin(2*p)*e(.116))+.14*sin(2.003*p)+.09*sin(4*p)*e(.08))*e(.63)
        pan=.58 if n%2 else -.53
        env*=1-e(.015)
    elif i=='pad':
        a=rng.uniform(-1,1)
        x=sum((sin(f*t*k+.005*sin(5*t)*k)+.76*sin(f*t*k*1.006+.43))/k**1.3 for k in range(1,9))
        pan=a*.81
        env=(1-e(.14))*np.minimum(1,(1-u)*3)
    elif i=='chime':
        x=sum(v*sin(f*r*t)*e(l) for r,v,l in [(1,1,.44),(1.003,.27,.41),(2.76,.33,.105),(4.1,.11,.08),(5.84,.07,.03)])
        x+=kit.noise(t,5300,'highpass')*.3*e(.003)
        pan=.6*sin(b*.34)
    elif i=='carillon':
        # A rounder upper register than the small clock bells. Same timing
        # and noise budget per strike, so nothing else moves in the mix.
        x=sum(v*sin(f*r*t)*e(l) for r,v,l in
              [(1,1,.265),(1.0014,.18,.232),(2.005,.164,.078),(3.014,.079,.046),(5.1,.035,.019)])
        x+=kit.noise(t,5300,'highpass')*.25*e(.003)
        pan=.50*sin(b*.34)
    elif i=='clock':
        x=sin(1170*t)*e(.009)+.35*sin(2380*t)*e(.019)+kit.noise(t,[1400,6300],'bandpass')*e(.012)
        pan=.4*sin(.25*b)
    elif i=='spark':
        x=kit.noise(t,[4200,13000],'bandpass')*np.sin(np.pi*u)**3
        x+=sum(.24*sin((820+2320*u)*t*k)*np.sin(np.pi*u)**5/k for k in range(1,4))
    elif i=='boom':
        x=sin(46*t+1.6*(1-e(.072)))*e(.19)+kit.noise(t,2700)*e(.09)
        pan=.47*sin(.25*b)
    elif i=='tower':
        # Bell bronze. Paired modes split during the decay.
        x=sum(v*sin(f*k*t+.09)*e(l) for k,v,l in bells.bell_modes(n))
        x+=kit.noise(t,5500)*.34*e(.012)
        env*=1-e(.004)
    else:
        raise ValueError(i)
    if i in ('tower','chime','carillon','keys','pizz','bass','pad'):
        env*=bells.damper(t,b,n,parts)
    if i in ('clock','tower'):
        kit.emit(DIAL,b*B,x*env,g,pan)
    elif i=='boom':
        kit.emit(BURST+int(b-timing.MIDNIGHT_BEAT),b*B,x*env,g,pan)
    else:
        kit.put(b*B,x*env,g,pan)

# The children sing the public-domain theme in five parts, with a little
# glass resonance rounding off the first beat of each syllable.
import theme
theme.export()
chimes=[0,75,77,79,80,82]
midnight=timing.MIDNIGHT_BEAT
finale=timing.FINALE_BEAT
# Harmony in E flat. The first two ranks carry the melody. The back rows
# make the rounder lower vowels and a soft bass on the sustained syllables.
parts={
 -1:(58,53,50,46,46), 1:(63,58,55,51,51), 2:(65,62,58,53,46),
  3:(67,63,58,55,51), 4:(68,65,60,56,53), 5:(70,67,63,58,51)}
from phrasing import positions, who, direction, gates, lift_cues
cues=[]
# Cues 7 and 8 are silent. They describe real entrances, including rests.
for i,(time,group) in enumerate(gates):
    selected=who(time)
    duration=(gates[i+1][0] if i+1<len(gates) else length)-time
    cues.append((time*B,7,direction(selected),duration*B))
    cues.append((time*B,8,len(selected),duration*B))
    if time in lift_cues:
        assert len(selected)==11 and direction(selected)
        cues.append((time*B,9,direction(selected),1.17*B))
def sing(b,degree,d,section,phrase,tutti=False,answer=0):
    # Exactly one singer event per animated mouth event. The two tied notes
    # have a single envelope, so the lips never close in the middle of a tie.
    if answer:
        ids=[i for i,(r,k,x) in enumerate(positions)
             if r<=answer and (answer==4 or k%2!=int(phrase)%2)]
    else:ids=who(b)
    count=len(ids)
    assert count
    side=direction(ids)
    root=parts[degree]
    gain=(.776+.224*count/25)*(.96 if section==0 else 1.)
    if side==0 and count<25 and section>0:gain*=.89 if count<13 else .948
    if section==64:gain*=.741
    if tutti:gain*=1.12
    if answer:gain*=1.085
    for person in ids:
        row,col,x=positions[person]
        if row==0:pitch=root[0]
        if row==1:
            octave=12 if col%2==1 and section!=64 else 0
            pitch=root[0]+octave
        if row==2:pitch=root[1] if col%2==0 else root[0]
        if row==3:pitch=root[2]
        if row==4:
            pitch=root[4] if col%2 else root[3]
            if phrase in (0,4,8,12) and col in (1,5):pitch-=12
        vowel=(1 if int(phrase)%4 in [0,1,3] else 0) if row<3 else 2
        if pitch<56:vowel=0
        if row==2 and int(phrase)%3==1:vowel=3
        if tutti and pitch>=63:vowel=(1 if int(phrase)%4 else 3)
        if section==64:vowel=0 if row<3 or phrase>=8 else 2
        if section==80 and phrase>=8:vowel=1 if row<2 else 0
        if answer:vowel=0 if row>1 else 1
        power=[.0226,.0128,.0108,.0096,.0077][row]*(.754 if pitch>75 else 1.)
        power*=gain*(.965+.024*((person*7+int(b))%5))
        # Keep the first person dead on the bar, others within a video frame.
        ix=round(b*24)+(1 if (person*5+int(b))%7<2 and person!=ids[0] else 0)
        duration=max(.11,d*B-.005-(ix/60-b*B)-min(.039,d*.014)*((person*73+int(b))%4)/3)
        if section==0 and phrase+d==16:duration*=.879
        if b<midnight and b+d>=midnight:duration*=.864
        pan=max(-.88,min(.88,x*.234+(row-2)*.019+.122*side))
        voice(ix/60,person,row,pitch,duration,power,vowel,pan)
        cues.append((ix/60,10+person,pitch,duration))
    if answer:
        cues.append((b*B,8,count,d*B))
        accompany(b,degree,d,section,phrase,tutti)
def accompany(b,degree,d,section,phrase,tutti):
    registers=parts[degree]
    # Leave space around smaller groups, including in the bottle overtones.
    size=len(who(b)) if b<finale else 25
    space=.34+.66*(size/25)**.62
    if section==64:
        # Felt keys leave the engine a place in the low middle register.
        # Spread the notes of the choir chord over a bar of soft felt keys.
        play(b,'bass',registers[-1]-12,.063,3.22)
        for j,n in enumerate(registers[1:4]):
            play(b+.063*j,'pad',n,.016,3.92)
        cascade=(registers[3],registers[1],registers[0],registers[2]+12,
                 registers[1]+12,registers[2]+12,registers[0],registers[1])
        for j,n in enumerate(cascade):
            damp=.74
            play(b+.5*j,'keys',n,(.053 if j%2 else .074)*damp,1.86)
            if j in (1,5):play(b+.5*j,'chime',n+12,.019,1.63)
        return
    if degree>0:
        n=chimes[degree]
        # Glass is a quiet doubling. Its gain must not carry into the voices.
        level=(.144 if b>=20 else .152)*space if not tutti else .175
        kit.crystal(b*B,degree-1,level,bells.stop_at(b,n,parts))
        cues.append((b*B,1,degree-1,d*B))
        if phrase%2==0:play(b,'chime',n+12,.019*space if not tutti else .029,1.721)
        play(b+.018,'pizz',n-12,.042*space if not tutti else .063,min(1,d))
    if phrase%2==0:
        play(b,'bass',registers[-1]-12,.102*space,1.774)
        for j,pitch in enumerate(registers[1:4]):
            play(b+j*.036,'keys',pitch,.031*space,1.962)
            if b>=20:play(b+.496+j*.038,'pizz',pitch+12,.019*space,.755)
        if tutti:play(b,'pad',registers[0],.028,1.884)
for section,seq in theme.lines:
    start=theme.when(section)
    for q,n,d in seq:
        sing(start+q,n,d,section,q,False)
        accompany(start+q,n,d,section,q,False)
        if section in (32,80) and q==15:
            play(start+q,'keys',parts[n][0],.072,2.06)
        if section in (48,96) and q==7:
            play(start+q,'keys',parts[n][0]+12,.041,.58)
# Four bursts, the last one over an E-flat chord. Each release is
# damped by the incoming chord, even halfway through a beat.
for b,m,g,d in bells.tower:
    play(midnight+b,'tower',m,g,d)
for k,pitches in bells.flashes:
    play(midnight+k,'boom',0,.133 if k==0 else .097,2)
    for j,m in enumerate(pitches):
        play(midnight+k+.161*j,'carillon',m,[.022,.024,.026,.021,.019][j],1.76)
bells.write_ledger(events,parts)
# Turn straight into the conductor’s short reply after the cadence.
for k,n in enumerate([63,70,75,79,82]):
    play(finale+k*.054,'keys',n,.036,2.11)
for b,pitch in [(1,82),(2,79),(5.5,87)]:
    playtime=finale+b
    voice(playtime*B,25,0,pitch,.267,.049,1,-.04)
    cues.append((playtime*B,6,pitch,.267))
for beat,degree,d,group in [(3,1,.48,1),(3.5,3,.48,2),(4,5,1,3),(6,1,2.84,4)]:
    sing(finale+beat,degree,d,finale,beat,True,group)
for j,m in enumerate([51,58,63,67,70,75]):
    play(finale+6+j*.018,'keys',m,.082,3.39)
    play(finale+6+j*.021,'pizz',m,.079,2.31)
for j,m in enumerate([91,98,103]):play(finale+7.1+.127*j,'chime',m,.039,1.721)
for b in np.arange(midnight-77.5,midnight,2.5):play(float(b),'clock',0,.052 if b>midnight-12 else .027,.25)
play(timing.ENTRY_BEAT-.64,'spark',0,.013,1.115)
play(midnight-.792,'spark',0,.013,1.14)
# The attacks and their lighting accents both follow the vocal score.
# Keep the room and mechanical timbres of the original mix. Reserve
# the old noise stream positions when cutting the felt-key interlude.
# Only the noise generators advance here, nothing is sounded.
for b,i,n,g,d in events:
    if i=='tower' and b==midnight:
        rng.uniform(-1,1,3)
        kit.rng.normal(size=round(1.63*B*R))
    if i=='keys' and b==finale:
        kit.rng.normal(size=round(4.85*B*R)*3)
    synth(b,i,n,g,d)
assert not np.any(kit.audio[:round(timing.INTRO*B*R)])
fxrng=np.random.default_rng(1354)
chuffs(kit)
for b in [8,16,20,24,28,40,56,72,88,104,finale,finale+6]:
    cues.append((b*B,2,0,.27))
with open('build/notes.txt','w') as out:
    for start,channel,n,sec in sorted(cues):
        print('%.6f %d %d %.6f'%(start,channel,n,sec),file=out)
# Tails of four distant fireworks, scattered in a wide arc around the choir.
for offset,pan in [(0,.24),(4,-.62),(8,.71),(12,-.29)]:
    b=midnight+offset
    for j in range(17):
        q=np.arange(round(R*.13))/R
        noise=s.sosfilt(s.butter(2,fxrng.uniform(2500,7500),fs=R,output='sos'),fxrng.normal(size=len(q)))
        crackle=noise*np.exp(-q/fxrng.uniform(.005,.015))*np.minimum(q/.0017,1)
        at=fxrng.uniform(.089,.695)
        level=fxrng.uniform(.012,.027)
        scatter=fxrng.uniform(-.21,.21)
        # Tails from the pair of bursts at each of the four accents.
        emitter=BURST+offset+int((j%2==1) and at>.228)
        kit.emit(emitter,b*B+at,crackle,level,pan+scatter)
x=kit.audio[:round(length*B*R)]
# A single clock catch in the breath before the downbeat. Then the two
# little brass bells on top rattle in quick succession as the button goes down.
for b,side in [(55.56,-.15),(56,.15)]:
    q=np.arange(round(R*.118))/R
    snap=s.sosfilt(s.butter(2,5200,fs=R,output='sos'),fxrng.normal(size=len(q)))
    catch=(snap+.71*sin((2040 if side>0 else 1420)*q)+.422*sin(1831*q))*np.exp(-q/.011)
    kit.emit(DIAL,(b+midnight-56)*B,catch,.113,side)
for offset,m,g,side in bells.clock:
    b=midnight+offset
    q=np.arange(round(R*.955))/R
    f=freq(m)
    strike=sum(a*sin(k*f*q)*np.exp(-q/decay) for k,a,decay in
               [(1,.82,.25),(1.005,.46,.38),(1.51,.51,.118),(2.006,.25,.096),(2.91,.154,.085),(3.911,.057,.06)])
    strike*=bells.damper(q,b,m,parts)
    kit.emit(BELL_L if side<0 else BELL_R,b*B,strike*np.minimum(1,q/.0018),g,side)
steam=stage(x,kit.sources)
# Clear space for the clock as the singers take a breath.
# Leave the tail in the room so the performance keeps moving.
tt=np.arange(len(x))/R-(midnight-56)*B
quiet=np.clip((tt-21.39)/.79,0,1)
quiet=quiet**2*(3-2*quiet)*np.clip((22.4-tt)/.006,0,1)
x*=1-.58*quiet[:,None]
# Early reflections, then a short stereo room with a damped high end.
for a in range(2):
    t=np.arange(R)/R
    ir=rng.normal(size=R)*np.exp(-t*6.8)*np.minimum(t*33,1)
    ir=s.sosfilt(s.butter(2,6200,fs=R,output='sos'),ir)
    ir*=.265/np.linalg.norm(ir)
    for sec,g in [(.026,.124),(.058,.108),(.112,.068),(.30,.082)]:ir[round(R*(sec+.007*a))]+=g
    x[:,a]+=s.fftconvolve(x[:,a],ir)[:len(x)]
t=np.arange(len(x))/R
# Lift the air above the voices once we have crossed the glass.
x+=.163*s.sosfilt(s.butter(2,3350,fs=R,btype='highpass',output='sos'),x,axis=0)
x=crossing(x)
x[:len(steam)]+=steam
x*=np.minimum(1,t[:,None]/.004)*np.minimum(1,(length*B-t[:,None])/.52)
y=master(x)
from coda import finish
finish(y)
