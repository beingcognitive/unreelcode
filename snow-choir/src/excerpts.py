"""Make the sharing copy, review cuts and full-size stills from the actual master."""
import json
from pathlib import Path
import subprocess as sp

from credit import TEXT, movie_credit
from timeline import NAME, BEATS, B

FEATURE=Path(NAME+'.mp4')
CLEAN=Path(NAME+'-Clean.mp4')
SHARE=Path(NAME+'-Share.mp4')
END=round(B*BEATS,4)
CLIPS={'Arrival':(8.,16.), 'Stereo-Lift':(14.8,19.6), 'Follow':(30.4,36.4),
       'Blue-Hour':(28.,42.8), 'Happy-New-Year':(44.8,END)}
STILLS={'Glass':286, 'Village':720, 'Left':973, 'Right':1069, 'Train':1996,
        'Midnight':2186, 'First-Light':2428, 'Hop':3032, 'Smile':3139, 'Greeting':2993}
work=Path('build/share')
ff=['ffmpeg','-v','error','-nostdin','-xerror','-y','-threads','3','-filter_threads','1']
shrink='scale=720:1280:flags=lanczos+accurate_rnd:in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p'
color=['-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',
       '-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0']

def write_movie(dest,start,stop,small=False):
    sec=round(stop-start,4)
    fps=30 if small else 60
    tmp=work/dest.name
    vf=(r'select=not(mod(n\,2)),setpts=N/(30*TB),' if small else '')+shrink
    cmd=ff+([] if small else ['-ss',str(start)])+['-i',FEATURE]
    if not small:cmd+=['-t',str(sec)]
    cmd+=['-map','0:v:0','-map','0:a:0','-vf',vf,'-r',str(fps),
          '-c:v','libx264','-threads','4','-preset','medium','-profile:v','high',*color]
    if small:
        cmd+=['-crf','17','-maxrate','5350k','-bufsize','10700k','-c:a','copy']
    else:
        fade='afade=t=in:d=0.03'
        if stop<END:fade+=f',afade=t=out:st={sec-.18:.3f}:d=0.18'
        cmd+=['-crf','16','-af',fade,'-c:a','aac','-b:a','256k']
    sp.run(cmd+['-metadata','comment='+TEXT,'-movflags','+faststart',tmp],check=True)
    movie_credit(tmp)
    v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',tmp]))['streams']
    assert (v['width'],v['height'],int(v['nb_frames']))==(720,1280,round(sec*fps))
    assert all(abs(float(m['duration'])-sec)<.001 for m in (v,a))
    tmp.replace(dest)
    print(dest,sec,'seconds',fps,'fps',flush=True)

def still(label,frame):
    assert 0<=frame<round(END*60)
    src=FEATURE if label=='Greeting' else CLEAN
    tmp=work/(label+'.png')
    filt=rf'select=eq(n\,{frame%60}),scale=1080:1920:flags=lanczos+accurate_rnd:in_color_matrix=bt709,format=rgb24'
    sp.run(ff+['-ss',str(frame//60),'-i',src,'-map','0:v:0','-vf',filt,'-frames:v','1','-threads','2',tmp],check=True)
    tmp.replace(Path('stills')/tmp.name)
    print(label,'frame',frame,flush=True)

def export():
    for p in [work,Path('preview'),Path('stills')]:p.mkdir(exist_ok=True,parents=True)
    for p in [FEATURE,CLEAN]:
        v=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',p]))['streams'][0]
        assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(1080,1920,'60/1',round(END*60))
    for label,(start,end) in CLIPS.items():write_movie(Path('preview')/(label+'.mp4'),start,end)
    for label,frame in STILLS.items():still(label,frame)
    write_movie(SHARE,0,END,True)

if __name__=='__main__':export()
