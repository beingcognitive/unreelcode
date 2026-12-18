"""Four independently re-renderable sections with absolute times and closed GOPs."""
from pathlib import Path
import os,sys,json
from subprocess import run,Popen,PIPE
os.chdir(Path(__file__).resolve().parent)
for d in ['cache','out']:Path(d).mkdir(parents=True,exist_ok=True)
shots={'bell':(0,12),'whale':(12,26),'reef':(26,44),'swim':(44,64)}
master='out/a-reply-from-the-sea.mp4'
def ff(*args,**kw):
    run(['ffmpeg','-nostdin','-v','error','-y',*args],check=True,**kw)
def tag(file):
    tmp=Path('cache')/Path(file).name
    ff('-i',file,'-map','0','-c','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1',
       '-movflags','+faststart',str(tmp))
    tmp.replace(file)
def picture(name):
    a,b=shots[name]
    exe='cache/'+name
    run(['clang++','-std=c++17','-O3','-mcpu=native','-ffast-math','film.cpp','-o',exe],check=True)
    with Popen([exe,'1080','1920','30',str(a*30),str((b-a)*30),'5','2'],stdout=PIPE) as r:
        try:
            ff('-f','rawvideo','-s','1080x1920','-r','30','-pix_fmt','rgb24','-i','-','-an',
               '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709',
               '-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','medium',
               '-g','60','-crf','14','-threads','5','-x264-params','aq-mode=3:aq-strength=0.84',exe+'.mp4',stdin=r.stdout)
        finally:r.stdout.close()
        if r.wait():raise RuntimeError(name)
# The score grew in four stages, each reading the one before it:
# score.py (the first 36 s), coda.py (to 60 s), descent.py (the vertical
# cut's last movement) and tide.py (the 64 s loop with the turtle's answer).
def reply36():
    run([sys.executable,'music/score.py'],check=True)
    target='loudnorm=I=-16:TP=-1.8:LRA=11'
    m=run(['ffmpeg','-hide_banner','-i','cache/take.wav','-af',target+':print_format=json','-f','null','-'],stderr=PIPE,check=True).stderr.decode()
    m=json.loads(m[m.rindex('{'):m.rindex('}')+1])
    print('original mix',m)
    target+=':linear=true:offset='+m['target_offset']+''.join(':measured_'+k+'='+m['input_'+k] for k in ['i','tp','lra','thresh'])
    ff('-i','cache/take.wav','-af',target,'-ar','48000','-c:a','pcm_s24le','cache/reply36.wav')
def score():
    if not Path('cache/sound.wav').exists():
        if not Path('cache/reply60.wav').exists():
            if not Path('cache/reply36.wav').exists():
                reply36()
            run([sys.executable,'music/coda.py'],check=True)
        run([sys.executable,'music/descent.py'],check=True)
    run([sys.executable,'music/tide.py'],check=True)
    return Path('cache/tide.wav')
def breakdown():
    audio=score()
    run(['clang++','-std=c++17','-O3','-mcpu=native','-ffast-math','-DBREAKDOWN','film.cpp','-o','cache/passes'],check=True)
    with Popen(['cache/passes','1080','1920','30','1035','360','4','2'],stdout=PIPE) as r:
        try:
            ff('-f','rawvideo','-s','1080x1920','-r','30','-pix_fmt','rgb24','-i','-',
               '-ss','34.5','-t','12','-i',str(audio),'-af','afade=in:st=0:d=0.55,afade=out:st=10.6:d=1.4',
               '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709',
               '-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','medium',
               '-g','60','-crf','15','-threads','4','-c:a','aac','-b:a','256k','-movflags','+faststart',
               'out/Breakdown.mp4',stdin=r.stdout)
        finally:r.stdout.close()
        if r.wait():raise RuntimeError('breakdown')
    tag('out/Breakdown.mp4')
def finish():
    Path('cache/list.txt').write_text(''.join(f"file '{k}.mp4'\nduration {b-a}.0\n" for k,(a,b) in shots.items()))
    audio=score()
    ff('-f','concat','-safe','0','-i','cache/list.txt','-i',str(audio),'-map','0:v:0','-map','1:a:0',
       '-c:v','copy','-c:a','aac','-b:a','288k','-metadata','title=답신 · PELAGIC','-movflags','+faststart',master)
    exports()

def exports(preview_audio=None):
    codec=['-c:a','copy'] if preview_audio else ['-c:a','aac','-b:a','192k']
    ff('-threads','4','-i',master,'-i',preview_audio or 'cache/tide.wav','-map','0:v','-map','1:a',
       '-vf','scale=720:1280:flags=lanczos','-c:v','libx264','-preset','medium','-threads','6','-crf','18',
       *codec,'-movflags','+faststart','out/Preview.mp4')
    tag(master)
    tag('out/Preview.mp4')
    for t,k in [(1.15,'Bell'),(1.86,'Signal'),(12.06666,'Call'),(18.45,'Whale'),(20.6,'Encounter'),(41.5,'Cover'),(47.96,'Turtle'),(22.12,'Tear'),(15.4,'Shafts'),(26.1,'Shoal'),(27.6,'Layers'),(34.9,'Approach'),(37.83,'Glimmer'),(53.0,'Wake'),(59,'Relay'),(55.67,'Farewell'),(57.95,'Hold'),(58.94,'Return'),(59.22,'Mesh'),(61.82,'Ignition'),(62.74,'Unveil')]:
        ff('-ss',str(t),'-i',master,'-frames:v','1','-q:v','1','out/'+k+'.jpg')
    ff('-ss','18','-t','12','-i',master,'-vf','scale=720:1280:flags=lanczos',
       '-af','afade=in:d=0.15,afade=out:st=11.68:d=0.32','-c:v','libx264','-threads','4','-crf','16',
       '-c:a','aac','-b:a','256k','-movflags','+faststart','out/Descent.mp4')
    tag('out/Descent.mp4')
    # Join the last thirteen seconds to the first four inside one file so
    # a player without looping can also show the frame and sound transition.
    ff('-ss','51','-t','13','-i',master,'-t','4','-i',master,
       '-filter_complex','[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[cut][a];[cut]scale=720:1280:flags=lanczos[v]',
       '-map','[v]','-map','[a]','-c:v','libx264','-threads','4','-crf','16','-c:a','aac','-b:a','256k',
       '-movflags','+faststart','out/Loop.mp4')
    tag('out/Loop.mp4')
if __name__=='__main__':
    for step in sys.argv[1:] or [*shots,'finish']:
        if step=='finish':finish()
        elif step=='breakdown':breakdown()
        elif step=='score':score()
        elif step=='tag':
            for name in (master,'out/Preview.mp4','out/Breakdown.mp4'):tag(name)
        else:picture(step)
