"""Check the artwork, stereo track, captions and excerpts against the same frames."""
from fractions import Fraction
from pathlib import Path
import json, sys, subprocess as sp
import numpy as np
from scipy.io.wavfile import read
from credit import TEXT
from tags import cues
from verify import timing
from excerpts import NAME, FEATURE, CLEAN, SHARE, CLIPS, STILLS, END

ff=['ffmpeg','-v','error','-nostdin','-xerror','-threads','3','-filter_threads','1']

def media(path,w,fps,dur,has_sound=True):
    obj=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',path]))
    streams=obj['streams']
    v=streams[0]
    assert len(streams)==1+has_sound and v['codec_name']=='h264' and v['pix_fmt']=='yuv420p'
    assert (w,16*w//9)==(v['width'],v['height'])
    assert v['color_range']=='tv' and v['color_space']=='bt709'
    # The temporary H.264 pieces receive their transfer and primaries tags
    # at the final ffmpeg h264_metadata pass. Check both on every deliverable.
    if has_sound:assert v['color_primaries']==v['color_transfer']=='bt709'
    assert Fraction(v['avg_frame_rate'])==fps and int(v['nb_frames'])==round(fps*dur)
    for stream in [obj['format'],*streams]:
        assert abs(float(stream['duration'])-dur)<.001 and abs(float(stream['start_time']))<.0001,(path,stream.get('codec_name'),stream['duration'],stream['start_time'])
    if has_sound:
        a=streams[1]
        assert a['codec_name']=='aac' and a['channels']==2 and a['sample_rate']=='48000'
        assert obj['format']['tags']['comment']==TEXT,path
        obj=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','a','-show_entries','packet=pts,duration','-of','json',path]))
        pkt=[(int(p['pts']),int(p['duration'])) for p in obj['packets']]
        assert all(t+d==u for (t,d),(u,e) in zip(pkt,pkt[1:]))
        assert sum(pkt[-1])==round(48000*dur)
        with path.open("rb") as stream:buf=stream.read(1600000)
        assert 0<buf.find(b'moov')<buf.find(b'mdat')
def pcm(p):
    return np.frombuffer(sp.check_output([*ff,'-i',p,'-map','0:a','-ar','48000','-ac','2','-f','f32le','-']),'<f4').reshape(-1,2)
def sound_id(p):
    return sp.check_output([*ff,'-i',p,'-map','0:a','-c:a','copy','-f','hash','-hash','sha256','-']).decode().strip()
def thumbs(p,step=1):
    vf=('select=not(mod(n\\,%d)),'%step if step>1 else '')+'scale=108:192:flags=area,format=gray'
    return np.frombuffer(sp.check_output([*ff,'-i',p,'-an','-vf',vf,'-fps_mode','passthrough','-f','rawvideo','-']),'u1').reshape(-1,192,108)
def hash_decode(inp):
    x=sp.check_output([*ff,*inp,'-map','0:v','-fps_mode','passthrough','-f','framehash','-hash','MD5','-'])
    return [row.split(b',')[-1].strip() for row in x.splitlines() if not row.startswith(b'#')]
def gap(a,b,kind,threshold):
    assert a.shape==b.shape
    d=np.empty(len(a))
    for i in range(0,len(a),90):
        d[i:i+90]=np.abs(a[i:i+90].astype('i2')-b[i:i+90]).mean(axis=(1,2))
    print(kind,len(a),'frames. Mean, peak absolute differences / 255 and peak index',round(d.mean(),3),round(d.max(),3),d.argmax(),flush=True)
    assert d.max()<threshold

def audit(pilot=False):
    fps,w=(30,432) if pilot else (60,1080)
    base=Path('preview') if pilot else Path('.')
    master=base/(NAME+'-432p-30.mp4') if pilot else CLEAN
    feature=base/FEATURE
    folder=Path(Path(f'build/source-{w}-{fps}.txt').read_text().strip())
    n=round(END*fps)
    steps=list(range(0,n,2*fps))
    for start in steps:
        media(folder/f'{start:04d}.mp4',w,fps,min(n-start,2*fps)/fps,False)
    print(len(steps),'picture segments, including the last 0.4 s',flush=True)
    media(master,w,fps,END)
    media(feature,w,fps,END)
    assert timing(master)==timing(feature)==(n,END)
    sound=sound_id(master)
    assert sound_id(feature)==sound
    recipe=folder/(NAME+'-pieces.txt')
    assert recipe.read_text()==''.join(f"file '{start:04d}.mp4'\n" for start in steps)
    clean=hash_decode(['-i',master])
    assert len(set(clean))==len(clean)==n
    assert clean==hash_decode(['-f','concat','-safe','0','-i',recipe])
    english=hash_decode(['-i',feature])
    assert len(set(english))==len(english)==n
    keep=0
    for start in steps:
        if any(start/fps<b and start/fps+2>a for a,b,*_ in cues):continue
        stop=min(start+fps*2,n)
        assert english[start:stop]==clean[start:stop]
        keep+=stop-start
    print(n,'unique clean frames match in order.',keep,'unlabelled frames identical.',flush=True)
    ref=thumbs(master)
    img=thumbs(feature)
    gap(img[:,50:],ref[:,50:],'Uncaptioned area',1.2)
    time=np.arange(n)/fps
    top=np.abs(img[:,:48].astype('i2')-ref[:,:48]).mean((1,2))
    free=np.ones(n,dtype=bool)
    for start,end,*_ in cues:
        active=(time>start+.2)&(time<end-.25)
        assert top[active].min()>4,(start,end,top[active].min())
        free&=(time<start)|(time>end)
    assert top[free].max()<1.6
    assert len(cues)==6
    for which,at,side in [(2,16.,0),(3,17.6,1)]:
        begin,end,lines,_=cues[which]
        assert begin==at and lines==('Voices','on the '+('right' if side else 'left'))
        shown=(time>begin+.18)&(time<end-.24)
        diff=np.abs(img[shown,24:44].astype('i2')-ref[shown,24:44])
        halves=diff.reshape(len(diff),20,2,54).mean((1,3))
        assert halves[:,side].min()>12. and halves[:,1-side].max()<2.
    print('Left and right cards stay on the singing side.',flush=True)
    print(len(cues),'English cards, only in the planned intervals.',flush=True)
    if pilot:return
    wav=Path(NAME+'.wav')
    assert wav.read_bytes()==(Path('build')/wav).read_bytes()
    assert TEXT.encode() in wav.read_bytes()[-512:]
    rate,data=read(wav)
    assert rate==48000 and data.shape==(round(END*rate),2)
    media(SHARE,720,30,END)
    assert timing(SHARE)==(round(END*30),END) and sound_id(SHARE)==sound
    gap(thumbs(SHARE),img[::2],'Share',2.)
    print('Identical stereo packets across all three films.',sound,flush=True)
    src=pcm(feature)
    for name,(begin,end) in CLIPS.items():
        p=Path('preview')/(name+'.mp4')
        media(p,720,fps,round(end-begin,4))
        gap(thumbs(p),img[round(begin*fps):round(end*fps)],name,2.)
        audio=pcm(p)
        start=round(begin*rate)
        lo=4800
        hi=round((end-begin)*rate)-14400
        align=np.corrcoef(audio[lo:hi].ravel(),src[start+lo:start+hi].ravel())[0,1]
        print(name,'audio alignment',round(float(align),7),flush=True)
        assert align>.997
    for name,index in STILLS.items():
        p=Path('stills')/(name+'.png')
        src=img if name=='Greeting' else ref
        gap(thumbs(p),src[index:index+1],name,2.)
    print('All stills match the requested frame numbers.',flush=True)

if __name__=='__main__':audit('--pilot' in sys.argv)
