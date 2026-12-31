"""Verify timing, decoded frames, musical gestures and the glass transition."""
from fractions import Fraction
from pathlib import Path
import json
from timeline import NAME, ENTRY_BEAT, INTRO, MIDNIGHT_BEAT, FINALE_BEAT, BEATS, B
import subprocess as sp
import sys

import numpy as np
from scipy import signal


source_duration=BEATS*B
def probe(path, *options):
    return json.loads(sp.check_output(['ffprobe','-v','error',*options,'-of','json',str(path)]))


def rms(x):
    return np.sqrt(np.mean(x**2))


def db(x):
    return 20*np.log10(max(x,1.e-12))


def timing(path):
    meta=probe(path,'-show_streams','-show_format')
    v,a=meta['streams']
    assert (v['codec_name'],v['pix_fmt'],a['codec_name'])==('h264','yuv420p','aac')
    rate=Fraction(v['avg_frame_rate'])
    assert rate in (30,60)
    rate=int(rate)
    assert a['sample_rate']=='48000' and a['channels']==2
    assert v['width']*16==v['height']*9
    duration=round(source_duration,4)
    assert all(abs(float(m['duration'])-duration)<.001 for m in (v,a,meta['format']))
    assert all(abs(float(m['start_time']))<.001 for m in (v,a))
    assert v['color_space']==v['color_primaries']==v['color_transfer']=='bt709'
    n=round(duration*rate)
    assert int(v['nb_frames'])==n
    frames=probe(path,'-select_streams','v','-show_entries','packet=pts')['packets']
    times=sorted(int(item['pts']) for item in frames)
    assert len(times)==n
    assert all(Fraction(t)*Fraction(v['time_base'])==Fraction(i,rate) for i,t in enumerate(times))
    print(f'{path}  {v["width"]} x {v["height"]}   {n} frames   {rate} fps   {duration} s')
    return n,duration


def decode(path,n,duration):
    # Decode every frame, checking for blank, clipped or frozen pictures.
    cmd=['ffmpeg','-v','error','-xerror','-threads','3','-filter_threads','1','-i',str(path),'-map','0:v','-vf',
         'scale=90:160:flags=area,format=gray','-f','rawvideo','-']
    frames=np.frombuffer(sp.check_output(cmd),dtype='uint8').reshape(-1,160,90)
    assert len(frames)==n
    brightness=frames.mean(axis=(1,2))
    change=np.abs(np.diff(frames.astype('int16'),axis=0)).mean(axis=(1,2))
    assert min(brightness)>22 and max(brightness)<248
    assert min(change)>.004
    print('Full decode OK. Adjacent frame difference', np.round(np.percentile(change,[0,50,100]),3))
    # Compare the same tune in the room and at the stage, and test the
    # immediate change in timbre as the lens enters the globe.
    rate=48000
    pcm=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-xerror','-threads','3','-filter_threads','1','-i',str(path),
        '-map','0:a','-f','f32le','-ac','2','-ar',str(rate),'-']),'<f4').reshape(-1,2).astype(float)
    samples=round(duration*rate)
    assert samples<=len(pcm)<samples+1024
    assert np.all(np.isfinite(pcm)) and np.max(np.abs(pcm))<1.
    from scipy.io.wavfile import read
    hz,wav=read('build/'+NAME+'.wav')
    assert hz==rate and len(wav)==samples
    cc=np.corrcoef(pcm[:samples].ravel(),wav.ravel())[0,1]
    assert cc>.99
    print('Decoded audio and score correlation',round(cc,6))
    timbre(pcm,rate,duration,wav)

def timbre(pcm,rate,duration,wav):
    from scipy.io.wavfile import read
    samples=round(duration*rate)
    metrics=[]
    for name,start in [('outside',INTRO*B+.08),('inside',ENTRY_BEAT*B+.08),('midnight',MIDNIGHT_BEAT*B+.064)]:
        segment=pcm[round(start*rate):round((start+2.74)*rate)]
        hi=signal.sosfilt(signal.butter(5,4000,fs=rate,output='sos',btype='highpass'),segment,axis=0)
        mid=segment.mean(axis=1)
        side=(segment[:,0]-segment[:,1])*.5
        values=(db(rms(segment)),db(rms(hi)/rms(segment)),db(rms(side)/rms(mid)))
        print(name,'RMS dBFS / high band dB / side-to-mid dB',np.round(values,1))
        metrics.append(np.array(values))
    for value in metrics[1:]:
        change=value-metrics[0]
        assert change[0]>4. and change[1]>18 and change[2]>8
    dynamics(pcm[:samples],rate)
    arrival(pcm[:samples],rate)
    assert db(rms(pcm[-960:])) < -55
    intro=[db(rms(pcm[round(t*rate):round((t+1.6)*rate)])) for t in (3.2,4.8,6.4,8.,9.6)]
    print("Closing lens, dBFS per bar",np.round(intro,1))
    assert min(np.diff(intro))>.34 and intro[-1]-intro[0]>8.

def check_reply():
    data=np.loadtxt('build/notes.txt')
    lifts=data[data[:,1]==9]
    assert len(lifts)==2
    for side,(at,band,way,duration) in enumerate(lifts):
        assert (at,way)==((16.,-1),(17.6,1))[side]
        active=data[(data[:,1]>=10)&(abs(data[:,0]-at)<.02)]
        assert len(active)==11
        from phrasing import who
        assert set(active[:,1].astype(int)-10)==set(who(round(at/B)))
    assert FINALE_BEAT==MIDNIGHT_BEAT+32 and BEATS==FINALE_BEAT+11
    assert not len(data[(data[:,0]>=48)&(data[:,0]<49.2)&(data[:,1]>=10)])
    assert np.allclose(data[data[:,1]==6,0],[48.4,48.8,50.2])
    print("Lift on the two sung lines at 16 and 17.6 s, direct tonic to solo, no extra bar.")

def dynamics(pcm,rate):
    cues=np.loadtxt('build/notes.txt')
    sizes,levels,balance=[],[],[]
    for start,band,n,sec in cues[cues[:,1]==8]:
        if not n or start>=FINALE_BEAT*B:continue
        active=cues[(abs(cues[:,0]-start)<.02)&(cues[:,1]>=10)]
        assert len(active)==n
        chunk=pcm[round(start*rate):round((start+sec)*rate)]
        sizes.append(n)
        levels.append(db(rms(chunk)))
        side=int(cues[(cues[:,0]==start)&(cues[:,1]==7),2][0])
        if side:
            assert n==11
            balance.append(side*(db(rms(chunk[:,1]))-db(rms(chunk[:,0]))))
    corr=np.corrcoef(sizes,levels)[0,1]
    gain=np.mean(np.array(levels)[np.array(sizes)==25])-np.mean(np.array(levels)[np.array(sizes)==11])
    print('Phrase count / dB correlation %.3f, 25 vs 11: %+.2f dB, cue separation %.2f..%.2f dB' %
          (corr,gain,min(balance),max(balance)))
    assert corr>.72 and gain>2.6 and len(balance)==6 and min(balance)>1.
    # Each pair of chuffs has its own exhaust. The engine approaches,
    # the second group of four is a little closer than the first.
    puffs=[db(rms(pcm[round(k*B*rate):round((k+1)*B*rate)])) for k in range(INTRO)]
    assert len(puffs)==8 and min(puffs)>-40 and np.mean(puffs[4:])>np.mean(puffs[:4])+2
    print('Two train calls',np.round(puffs,1))



def arrival(pcm,rate):
    """Check bearings from the actual shot, then the decoded ear channels."""
    path=np.loadtxt("build/train-path.tsv")
    first=path[:round(INTRO*B*60):24]
    assert len(first)==8 and np.ptp(first[:,2])>18
    assert (first[:,2]>0).all() and (first[:,3]<-25).all()
    assert np.all(np.diff(first[:,1])<0) and np.all(first[:,4]>first[:,1])
    assert path[round(4.8*60),2]>0 and path[round(5.6*60),2]<0
    returning=path[24*60:28*60:24]
    assert returning[0,2]>60 and returning[-1,2]<35 and np.all(np.diff(returning[:,1])<0)
    assert path[round(28*60),2]>0 and path[round(30*60),2]<0
    lag=[];level=[];loss=[]
    bp=signal.butter(4,[240,7000],btype="bandpass",fs=rate,output="sos")
    for sec in first[:,0]:
        sound=pcm[round(rate*sec):round(rate*(sec+.32))]
        left,right=signal.sosfilt(bp,sound,axis=0).T
        cc=signal.correlate(left,right)
        centre=len(left)-1
        ix=int(np.argmax(cc[centre-43:centre+44]))-43
        lag.append(ix/rate*1000)
        level.append(db(rms(sound[:,1])/rms(sound[:,0])))
        loss.append(db(rms(sound.mean(axis=1))/rms(sound)))
    print("Chuffs, right ear leads %.3f to %.3f ms and %+.2f to %+.2f dB. Worst mono fold-down %+.2f dB."%
        (lag[0],lag[-1],level[0],level[-1],min(loss)))
    assert .25<lag[0]<.46 and .06<lag[-1]<.23 and min(lag)>0
    assert min(level)>1.8 and level[0]>5 and level[-1]<level[0]-2 and min(loss)>-5
    assert np.corrcoef(lag,first[:,2])[0,1]>.92


def check_theme():
    # Independent reading in concert D, expanded from the printed solo
    # and choral response, mm.241–264. Durations are eighth notes.
    # A tied F sharp starts a beat before the bar in mm.252 and 260.
    stem=['F#2 F#2 G2 A2','A2 G2 F#2 E2','D2 D2 E2 F#2']
    pair=['E2 E2 F#2 D2','E2 F#1 G1 F#2 D2','E2 F#1 G1 F#2 E2',
          'D2 E2 a2 F#4','F#2 G2 A2','A2 G2 F#2 G1 E1','D2 D2 E2 F#2','E3 D1 D4']
    bars=stem+['F#3 E1 E4']+stem+['E3 D1 D4']+pair+pair
    pitch={'D':62,'E':64,'F#':66,'G':67,'A':69,'a':57}
    reference=[]
    time=0
    for i,bar in enumerate(bars):
        for note in bar.split():
            length=int(note[-1])*.5
            reference.append((time,pitch[note[:-1]],length))
            time+=length
        assert time==4*(i+1)+(1 if i in (11,19) else 0)
    assert time==96
    degrees={-1:58,1:63,2:65,3:67,4:68,5:70}
    score=np.loadtxt('build/lead.tsv',skiprows=1,usecols=(0,1,2))
    arranged=[(t-INTRO if t<INTRO+64 else t-INTRO-16,degrees[n]-1,d)
              for t,n,d in score if INTRO<=t<INTRO+64 or MIDNIGHT_BEAT<=t<MIDNIGHT_BEAT+32]
    assert arranged==reference
    assert all(t<FINALE_BEAT for t,n,d in score)
    cues=np.loadtxt('build/notes.txt')
    chimes={(round(t*60),int(n),round(d*60)) for t,b,n,d in cues if b==1 and t<FINALE_BEAT*B}
    expected={(round(t*24),int(n)-1,round(d*24)) for t,n,d in score
              if n>0 and (INTRO<=t<INTRO+64 or MIDNIGHT_BEAT<=t<MIDNIGHT_BEAT+32)}
    assert chimes==expected
    print(f'Op.125 IV, mm.241-264: {len(arranged)} lead attacks including ties and ornaments verified in E flat.')

def check_bells():
    """Audit the clock and fireworks against sung notes, including note-offs."""
    from csv import DictReader
    from collections import Counter
    notes=np.loadtxt("build/notes.txt")
    choir=notes[notes[:,1]>=10]
    first=MIDNIGHT_BEAT*B
    windows=[]
    # A passage at 150 bpm. Sample each chord in the middle of its
    # shortest notated division to avoid staggered consonant onsets.
    for eighth in range(32):
        t=first+eighth*B*.5
        centre=t+B*.25
        active=choir[(choir[:,0]<=centre)&(centre<choir[:,0]+choir[:,3])]
        chord=set(map(int,active[:,2]%12))
        assert chord in ({2,5,10},{3,7,10},{0,5,8})
        windows.append((t,t+B*.5,chord))
    with open('build/bells.tsv') as stream:
        ledger=list(DictReader(stream,delimiter='\t'))
    assert Counter(a['track'] for a in ledger)=={'carillon':20,'tower':4,'clockpair':4}
    overlaps=0
    for hit in ledger:
        onset=float(hit['seconds'])
        off=float(hit['stop_seconds'])
        note=int(hit['midi'])%12
        assert first-.0001<=onset<off<=first+16*B
        for t,e,chord in windows:
            if min(e,off)-max(t,onset)<1.e-5:continue
            assert note in chord,(hit,t,chord)
            overlaps+=1
    series=[]
    for k in range(4):
        beat=first+4*B*k
        pitches=[int(h['midi'])%12 for h in ledger if
                 h['track']=='carillon' and beat-.00001<=float(h['seconds'])<beat+B]
        assert len(pitches)==5 and set(pitches)==windows[k*8][2]
        series.append('Bb' if set(pitches)=={2,5,10} else 'Eb')
    if Path('build/salvo.tsv').is_file():
        shells=np.loadtxt('build/salvo.tsv')
        assert len(shells)==18 and len(np.unique(shells[:,1]))==18
        assert np.allclose(shells[0:14:4,1],[0.,1.6,3.2,4.8])
        assert np.all(shells[14:,2]<.7)
    print("Firework chords",series,"28 bell tones,",overlaps,"sounding intervals matched against 25 vocal tracks.")

def check_beats():
    check_bells()
    check_reply()
    data=np.loadtxt('build/notes.txt')
    assert np.isfinite(data).all()
    starts=data[:,0]
    assert (np.diff(starts)>=0).all() and starts[0]==0 and starts[-1]<source_duration
    assert np.max(np.abs(starts*60-np.round(starts*60)))<.0001
    cues={(round(t*60),int(b),int(n)) for t,b,n,d in data}
    assert len(cues)==len(data)
    changes=FINALE_BEAT
    # Clock downbeat, first clear note, and the three answers at the end.
    for beat,note in [(INTRO,2),(ENTRY_BEAT,2),(MIDNIGHT_BEAT,1)]:
        assert (beat*24,1,note) in cues
    for beat,note in [(1,82),(2,79),(5.5,87)]:
        assert ((changes+beat)*24,6,note) in cues
    ensemble=data[data[:,1]>=10]
    assert set(ensemble[:,1])==set(range(10,35))
    for k in range(25):
        events=ensemble[ensemble[:,1]==k+10]
        assert len(events)>=12
        assert np.all(events[:,3]>.08)
        assert max(events[:,0]+events[:,3])<source_duration
        assert (np.abs(events[:,0]-(changes+6)*B)<.021).any()
    assert ensemble[:,0].min()==INTRO*B and all(data[data[:,0]<INTRO*B,1]>=7)
    print(f'25 voices, {len(ensemble)} syllables. Entry at {ENTRY_BEAT*B:.1f} s, midnight at {MIDNIGHT_BEAT*B:.1f} s.')

if __name__=='__main__':
    check_theme()
    check_beats()
    for path in sys.argv[1:]:
        decode(path,*timing(path))
