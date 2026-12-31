"""Chunk the one-take so an interrupted render can be resumed. Each piece is
keyed to the source, motion cues, dimensions and frame rate."""
import hashlib
import os
from pathlib import Path
import subprocess as sp
import time
from timeline import B, BEATS, NAME

opening=os.getenv('OPENING','8')
assert opening in ('6','7','8')

def run(cmd):
    sp.run(cmd,check=True)

def count(p):
    return int(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',str(p)]))

src=Path(__file__).resolve().parent
w=int(os.getenv('WIDTH','1080'))
fps=int(os.getenv('FPS','60'))
jobs=int(os.getenv('JOBS','6'))
assert w%18==0 and fps in (30,60) and jobs>0
h=w*16//9
rw=w*2
rh=rw*16//9
count_total=round(BEATS*B*fps)
full=(w,fps)==(1080,60)
base=Path('.') if full else Path('preview')
base.mkdir(exist_ok=True)
suffix='-Clean' if full else f'-{w}p-{fps}'
tag=hashlib.sha256()
tag.update(os.environ.get("MOCHI","mixed").encode())
tag.update(os.environ.get("COSTUME","winter").encode())
tag.update(b'snow-choir-hop')
tag.update(opening.encode())
year=os.getenv('YEAR','2')
assert year in ('0','1','2','3')
tag.update(year.encode())
tag.update(os.getenv("LOOK","6").encode())
assert not os.environ.get("LOCK_VIEW"),"LOCK_VIEW is for a colour proof only"
for file in sorted([*src.glob('*.h'),src/'midnight.cpp',Path('build/notes.txt'),Path('build/timeline.h'),Path(__file__)]):
    tag.update(file.read_bytes())
root=Path(f'build/render-{w}-{fps}-{tag.hexdigest()[:10]}')
root.mkdir(parents=True,exist_ok=True)
pointer=os.getenv('POINTER','source')
Path(f'build/{pointer}-{w}-{fps}.txt').write_text(str(root)+'\n')
if os.getenv('PRINT_ROOT')=='1':
    print(str(root))
    raise SystemExit
print(f'{w}x{h} @ {fps} frames/sec, {count_total} frames, {root}. Opening {opening}, year {year}, direct ending',flush=True)
start=time.time()
size=2*fps
timeline=list(range(0,count_total,size))
order=timeline
# Independent two-second chunks allow interrupted exports to resume.
# The last segment holds the final beat (24 frames in the master).
def piece_for(begin):
    return root/f'{begin:04d}.mp4'
if 'STARTS' in os.environ:
    order=[round(float(t)*fps) for t in os.environ['STARTS'].split(',')]
    assert len(order)==len(set(order)) and set(order)<=set(timeline)
    assert os.getenv('PICTURE_ONLY')=='1'
total=sum(min(size,count_total-i) for i in order)
finished=0
for begin in order:
    end=min(begin+size,count_total)
    piece=piece_for(begin)
    tmp=piece.with_suffix('.part.mp4')
    finished+=end-begin
    if piece.is_file() and count(piece)==end-begin:continue
    # Camera and optics use one constant 2x spatial oversample for every frame.
    assert (rw,rh)==(w*2,h*2)
    with sp.Popen([os.getenv('RENDERER','build/film'),str(rw),str(begin),str(end),str(jobs)],stdout=sp.PIPE,env=dict(os.environ,FPS=str(fps),OPENING=opening,YEAR=year)) as proc:
        try:
            sp.run(['ffmpeg','-nostdin','-loglevel','error','-y','-progress',str(root/'progress.txt'),
                '-f','rawvideo','-pixel_format','rgb24','-video_size',f'{rw}x{rh}','-framerate',str(fps),'-i','pipe:0',
                '-vf',f'scale={w}:{h}:flags=lanczos+accurate_rnd:out_color_matrix=bt709:out_range=tv,format=yuv420p',
                '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',
                '-c:v','libx264','-preset','medium','-profile:v','high','-crf','15','-threads','4',str(tmp)],
                stdin=proc.stdout,check=True)
        finally:
            proc.stdout.close()
        if proc.wait() or count(tmp)!=end-begin:raise RuntimeError(f'Failed at {begin}')
    tmp.replace(piece)
    print(f'Hop {finished:4d}/{total} {time.time()-start:7.1f} s  through f{end-1:04d}',flush=True)
def combine(stem,n):
    name=base/(stem+suffix+'.mp4')
    for i in timeline:
        assert piece_for(i).is_file() and count(piece_for(i))==min(size,n-i)
    tmp=root/(stem+'.part.mp4')
    lst=root/(stem+'-pieces.txt')
    lst.write_text(''.join(f"file '{piece_for(i).name}'\n" for i in range(0,n,size)))
    run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',str(lst),
        '-i',f'build/{stem}.wav',
        '-map','0:v','-map','1:a','-c:v','copy',
        '-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',
        '-color_primaries:v','bt709','-color_trc:v','bt709','-colorspace:v','bt709','-c:a','aac','-b:a','320k','-ar','48000',
        '-movflags','+faststart','-metadata','title=Mochi Pop | Snow Choir | Happy New Year 2027',str(tmp)])
    assert count(tmp)==n
    tmp.replace(name)
    print('Clean film',name,flush=True)
if os.getenv('PICTURE_ONLY')!='1':
    combine(NAME,count_total)
