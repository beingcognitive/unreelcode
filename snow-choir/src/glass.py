"""Two acoustic spaces, one choir. Times are in seconds."""
import numpy as np
from scipy import signal
from instruments import R
from ears import FLUE,AXLE,COACH
from timeline import B, ENTRY_BEAT, TRAIN_BEATS, PUFF_BEATS, TRAIN_SPEED, INTRO

def ease(u):
    x=np.clip(u,0.,1.)
    return x*x*(3-2*x)

def sine(cycles):
    return np.sin(2*np.pi*cycles)

def chuffs(kit):
    """Each cloud starts with a soft exhaust and a much shorter clack."""
    rng=np.random.default_rng(7803)
    for passage,cue in enumerate(TRAIN_BEATS):
        at=cue*B
        level=(.44,.94)[passage]
        for k in range(-16,23):
            sec=at+k*PUFF_BEATS*B
            if sec<-.001 or (passage and k< -14):continue
            sec=max(0.,sec)
            height=level*np.exp(-((sec-at-.35)/(3.03 if passage==1 else 2.58))**2)
            if passage and k<=0:
                # Two full four-beat calls start at 24s, around the bend,
                # before the wheel comes into frame. Keep a little air
                # above the choir even on that first distant pair.
                height=np.interp(k,[-14,-11,-8,-5,-2,0],[.431,.528,.657,.769,.868,.931])
            if height<.006:continue
            if passage==0:
                # The train is the only instrument audible in the room at first.
                height+=1.46*(.56+.44*ease(sec/(INTRO*B)))*(1-ease((sec-INTRO*B+.26)/.87))
            moment=(k+2*passage)%4
            pan=np.clip((at-sec)*TRAIN_SPEED*.118,-.81,.81)
            t=np.arange(round(R*.34))/R
            noise=rng.normal(size=len(t))
            steam=signal.sosfilt(signal.butter(2,([830,3920] if moment<2 else [382,2165]),fs=R,btype='bandpass',output='sos'),noise)
            steam*=ease(t/.016)*np.exp(-t/(.072 if moment<2 else .109))*ease((.34-t)/.05)
            thud=np.exp(-t/.081)*sine(76*t+2.26*(1-np.exp(-t/.043)))*ease(t/.005)
            wheeze=steam*(.113 if moment<2 else .145)+thud*(.022 if moment<2 else .04)
            if passage==0:
                # Two valves hiss, then the pair with the longer exhaust.
                # Keep the low knocks behind the steam for the distant intro.
                f=ease((INTRO*B+.32-sec)/.82)
                valve=signal.sosfilt(signal.butter(3,[1240 if moment<2 else 820,3750],
                    fs=R,btype='bandpass',output='sos'),noise)
                hiss=valve*ease(t/.035)*np.exp(-t/(.108 if moment<2 else .144))*ease((.339-t)/.098)
                wheeze=wheeze*(1-.59*f)+hiss*(.112 if moment<2 else .082)*f
                # The air column resonates briefly, with a downward pitch drift.
                wheeze+=.0078*f*sine(325*t+3.2*(1-np.exp(-t/.081)))*ease(t/.052)*ease((.25-t)/.185)
            # The short upper octave of the escaping air carries the
            # pinna cues. Keep it very soft under the body of the chuff.
            if passage==0:
                edge=signal.sosfilt(signal.butter(3,[4220,11800],fs=R,btype='bandpass',output='sos'),noise)
                air=edge*ease(t/.010)*np.exp(-t/(.068 if moment<2 else .084))*ease((.26-t)/.096)
                # Chik, chik, then two rounder bellows from a lower valve.
                bass_air=signal.sosfilt(signal.butter(2,[210,945],fs=R,btype='bandpass',output='sos'),noise)
                chest=bass_air*ease(t/.022)*np.exp(-t/.131)*ease((.334-t)/.12)
                wheeze*=1-(.064 if moment<2 else .213)*f
                wheeze+=air*(.024 if moment<2 else .017)*f+chest*(.037 if moment<2 else .155)*f
                if moment>=2:wheeze+=.018*f*thud
            else:
                # A higher whistle of pressure alternates with two lower,
                # longer strokes. The brighter edge emerges around the turn.
                u=ease((sec-23.82)/5.05)
                hi=signal.sosfilt(signal.butter(2,[1370 if moment<2 else 720,6040],
                    fs=R,btype="bandpass",output="sos"),noise)
                pulse=hi*ease(t/.016)*np.exp(-t/(.092 if moment<2 else .121))*ease((.333-t)/.079)
                air=signal.sosfilt(signal.butter(2,[4150,10960],fs=R,btype="bandpass",output="sos"),noise)
                edge=air*ease(t/.009)*np.exp(-t/.083)*ease((.278-t)/.081)
                wheeze=.75*wheeze+(.072 if moment<2 else .05)*pulse+(.011+.014*u)*edge
                if moment>=2:wheeze+=.008*thud
            kit.emit(FLUE,sec,wheeze,height,pan)
            knock=signal.sosfilt(signal.butter(2,1570,fs=R,output='sos'),noise)*np.exp(-t/.022)
            for tick,g in [(.142,.074),(.195,.049)]:
                kit.emit(AXLE,sec+tick,(knock+.11*sine(433*t)*np.exp(-t/.026))*ease(t/.001),g*height*(.52 if passage==0 else 1.),pan*.83)
    # Low wheel noise under the first eight strokes, no pitched accompaniment.
    rail_time=INTRO*B+1.54
    q=np.arange(round(R*rail_time))/R
    rail=np.random.default_rng(6650).normal(size=len(q))
    rail=signal.sosfilt(signal.butter(2,[97,410],fs=R,btype="bandpass",output='sos'),rail)
    kit.emit(AXLE,0.,rail*ease(q/.063)*ease((rail_time-q)/1.63)*(.84+.14*sine(q*2.5)),.05104,.21)
    # A little breath through a soft wooden steam pipe in the middle distance.
    # The two gentle pitches are already present in the choir voicing below.
    for b,d,n,g in [(64.7,1.22,67,.022),(66.0,1.91,63,.031)]:
        b+=INTRO
        t=np.arange(round(R*B*d))/R
        f=kit.freq(n+12)
        p=f*(t-.0018*(1-np.exp(-t/.066)))+.0105*sine(4.3*t)
        whistle=sine(p)+.14*sine(p*2.007)+.069*sine(p*3)
        breath=signal.sosfilt(signal.butter(2,[760,3200],fs=R,btype='bandpass',output='sos'),rng.normal(size=len(t)))
        env=ease(t/.127)*ease((B*d-t)/.241)
        kit.emit(FLUE,b*B,(whistle+.32*breath)*env,g,(TRAIN_BEATS[1]-b)*.132)
    # A little rolling sound follows the carriages around the bend.
    t=np.arange(round(R*12.6))/R
    rumble=signal.sosfilt(signal.butter(2,[69,249],fs=R,btype='bandpass',output='sos'),rng.normal(size=len(t)))
    kit.emit(COACH,TRAIN_BEATS[1]*B-5.85,rumble*ease(t/4.26)*ease((12.6-t)/4.4),.058,-.10)

def crossing(x, entrance=ENTRY_BEAT*B):
    """Muffled through glass, then a soft suction and a single short pop."""
    rng=np.random.default_rng(79005)
    # Only the approach needs the transmission filter.
    n=round((entrance+.72)*R)
    a=x[:n].copy()
    t=np.arange(n)/R
    mid=a.mean(axis=1,keepdims=True)
    spread=.103+.324*(1-ease((t[:,None]-INTRO*B-.31)/2.36))
    narrow=(1-spread)*mid+spread*a
    # A long diffuse tail softens the consonants in the distant room.
    tail=np.arange(round(R*1.93))/R
    ir=rng.normal(size=len(tail))*np.exp(-tail*3.58)*ease(tail/.106)
    ir=signal.sosfilt(signal.butter(2,1615,fs=R,output='sos'),ir)
    ir*=.349/np.linalg.norm(ir)
    ir[round(.061*R)]+=.118
    ir[round(.134*R)]+=.095
    cloud=signal.fftconvolve(mid[:,0],ir)[:n,None]
    far=signal.sosfilt(signal.butter(4,618,fs=R,output='sos'),narrow+cloud,axis=0)
    near=signal.sosfilt(signal.butter(4,968,fs=R,output='sos'),narrow+.58*cloud,axis=0)
    approach=ease(t[:,None]/entrance)
    exposed=.13+.77*approach**2
    quiet=far*(1-exposed)+near*exposed
    quiet=quiet*(.467+.178*approach**2)
    # Interpolate the true log range from the lens to the choir centre.
    # This continues to swell in the last little rush toward the glass.
    motion=np.loadtxt("build/listener.txt",usecols=range(2,2+25*3)).reshape(-1,25,3)
    d=np.linalg.norm(motion.mean(axis=1),axis=1)
    early=d[round(INTRO*B*60)]; late=d[round(entrance*60)]
    closing=np.clip(np.log(early/d)/np.log(early/late),0,1)**.89
    rise=np.interp(t,np.arange(len(d))/60,closing)
    quiet*=10**((-3.0+6.15*rise[:,None])/20)
    # Steam and wheels pass through their own directional glass
    # filter, and never go through the mono interior transmission bus.
    # One tiny intake of breath. The attack is on the first clear downbeat.
    quiet*=1-.288*np.exp(-((t[:,None]-entrance+.069)/.049)**2)
    air=ease((t[:,None]-entrance+.009)/.064)
    y=quiet*(1-air)+a*air
    pre=np.arange(round(.284*R))/R
    suction=signal.sosfilt(signal.butter(2,[355,2830],fs=R,output='sos',btype='bandpass'),rng.standard_normal(len(pre)))
    onset=round((entrance-.284)*R)
    y[onset:onset+len(pre)]+=(.013*suction*np.sin(np.pi*pre/.284)**1.5*ease(pre/.195))[:,None]
    # A fast upward resonance with a short, lower pressure release. The
    # high glass partials are quiet enough for the first vowel to read.
    q=np.arange(round(.445*R))/R
    phase=1318*q-(1318-332)*.043*(1-np.exp(-q/.043))
    pop=(sine(phase)+.23*sine(1.987*phase)*np.exp(-q/.026))*np.exp(-q/.033)*ease(q/.003)
    puff=sine(151*q+2.34*(1-np.exp(-q/.012)))*np.exp(-q/.023)*ease(q/.0025)
    crystal=(sine(3136*q)+.42*sine(4704*q))*np.exp(-q/.116)*ease(q/.016)
    onset=round((entrance-.006)*R)
    hit=(.216*pop+.192*puff+.020*crystal)*ease((.445-q)/.046)
    y[onset:onset+len(q)]+=hit[:,None]
    x[:n]=y
    return x
