"""Is the film its own reverse? Everything but the hourglass must be. Independent looks, run side by side."""
import subprocess as sp, numpy as np, json, glob, os
from concurrent.futures import ThreadPoolExecutor as TP
from scipy.io import wavfile
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
run=lambda *a:sp.run(a,capture_output=True,text=True,check=True).stdout
def md5(g): return [l.split(',')[-1].strip() for f in g for l in open(f) if l[0]!='#']
def source():
    a=md5(sorted(glob.glob('cache/md5/a0[0-9]'))); b=md5(sorted(glob.glob('cache/md5/b*'))[::-1])
    return {'reversed_pairs':len(a),'reversed_pairs_identical':sum(x==y for x,y in zip(a,b[::-1]))}
def boxed(parts,box): # frames filmed straight through, with a black box over the one thing that may differ
    def part(n): return [l.split(',')[-1].strip() for l in run('ffmpeg','-v','error','-i',f'cache/f/{n}.mkv','-vf','drawbox='+box+':color=black:t=fill','-pix_fmt','rgb24','-f','framemd5','-').splitlines() if l[0]!='#']
    with TP(2) as q: m=sum(q.map(part,parts),[])
    return len(m)//2,sum(m[i]==m[-1-i] for i in range(len(m)//2))
def middle(): n,k=boxed(('10','11','12','13'),'x=470:y=750:w=140:h=136'); return {'middle_pairs':n,'middle_pairs_identical_but_for_the_hourglass':k}
def mp4():
    w,h=270,480; x=np.frombuffer(sp.run(['ffmpeg','-v','error','-i','out/annyeong.mp4','-vf',f'scale={w}:{h}:flags=area','-pix_fmt','gray','-f','rawvideo','-'],capture_output=True,check=True).stdout,np.uint8).reshape(-1,h,w)
    n=len(x); m=[float(np.mean((x[i].astype(int)-x[n-1-i])**2)) for i in range(1600)]; d=[float(np.abs(x[(i+1)%n].astype(int)-x[i]).mean()) for i in range(n)]
    return {'mp4_frames':n,'mp4_reversed_part_mirror_psnr_min_db_at_270x480':round(10*np.log10(65025/max(max(m),1e-9)),1),'step_loop_seam':round(d[-1],3),'step_median':round(float(np.median(d)),3),'step_max':round(max(d),3),'step_max_at_s':round(int(np.argmax(d))/60,2)}
def audio():
    r,w=wavfile.read('out/annyeong.wav'); return {'wav_samples':len(w),'wav_equals_its_reverse':bool((w==w[::-1]).all()),'wav_loop_step':int(np.abs(w[0].astype(int)-w[-1]).max())}
with TP(4) as ex: R={k:v for f in [ex.submit(g) for g in(source,middle,mp4,audio)] for k,v in f.result().items()}
json.dump(R,open('out/verify.json','w'),indent=1); print(json.dumps(R,indent=1))
