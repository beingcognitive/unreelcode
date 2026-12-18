"""Check the decoded movie, the scene and wave transitions, presentation timestamps and score."""
from pathlib import Path
import os,json
from subprocess import check_output as read
import numpy as np
from PIL import Image
import sys
# Pass a path to check another copy, such as the release's file.
master=str(Path(sys.argv[1]).resolve()) if len(sys.argv)>1 else 'out/a-reply-from-the-sea.mp4'
os.chdir(Path(__file__).resolve().parent)
Path('cache').mkdir(exist_ok=True)
files=[(master,1080,1920)]
if len(sys.argv)==1:files.append(('out/Preview.mp4',720,1280))
for file,w,h in files:
    v,a=json.loads(read(['ffprobe','-v','error','-show_streams','-of','json',file]))['streams']
    assert all(v[k]=='bt709' for k in ('color_space','color_transfer','color_primaries'))
    assert (v['width'],v['height'])==(w,h) and v['avg_frame_rate']=='30/1'
    assert int(v['nb_frames'])==1920 and v['codec_name']=='h264' and v['pix_fmt']=='yuv420p'
    assert a['codec_name']=='aac' and a['channels']==2 and a['sample_rate']=='48000'
    assert all(abs(float(k['duration'])-64)<.001 and float(k['start_time'])==0 for k in [v,a])
    print(file,w,h,v['nb_frames'],v['duration'],a['duration'])
    pts=read(['ffprobe','-v','error','-select_streams','v','-show_entries','packet=pts_time','-of','csv=p=0',file])
    times=np.sort([float(row.split(b',')[0]) for row in pts.splitlines()])
    assert np.max(abs(times-np.arange(1920)/30))<.00001
def decode(*args):
    return read(['ffmpeg','-v','error','-xerror','-i',master,*args,'-'])
video=np.frombuffer(decode('-an','-vf','scale=144:256:flags=area','-pix_fmt','rgb24','-f','rawvideo'),np.uint8).reshape(-1,256,144,3)
assert len(video)==1920
luma=video.mean(axis=3,dtype='f4')
d=np.abs(np.diff(luma,axis=0)).mean(axis=(1,2))
print('maximum delta',np.max(d),np.argmax(d)/30)
for b in (177,360,714,780,921,1032,1033,1152,1320,1380,1560,1619,1678,1738):
    print('seam', b, d[b-3:b+3])
    assert d[b-1]<max(2,np.median(d[b-10:b+10])*2.3)
peak=int(d.argmax())
print('peak neighborhood', d[peak-6:peak+7])
med=np.median(np.lib.stride_tricks.sliding_window_view(d,11),axis=1)
excess=d[5:-5]-med
print('largest isolated change',excess.max(),(5+excess.argmax())/30)
print('largest mean change',np.abs(np.diff(luma.mean(axis=(1,2)))).max())

# A fast tracking move can have a large sustained delta. Reject isolated pops.
assert excess.max()<1.5 and np.abs(np.diff(luma.mean(axis=(1,2)))).max()<5
assert luma.mean(axis=(1,2)).min()>3 and d.min()>.005
wrap=np.abs(luma[-1]-luma[0]).mean()
adjacent=np.median(np.r_[d[-6:],d[:6]])
print('loop frame change and nearby median',wrap,adjacent)
assert .005<wrap<2.3*adjacent
times=[0,1.7,8.7,10.1,12.06667,15.4,18.5,20.6,21,22.12,22.6,25.6,27.4,32,35.5,37.9,41.6,43,45,47.7,49,50.5,51.9,53.0,55.67,57.97,59.2,61.82,62.74,63.9]
sheet=np.vstack([np.hstack([video[round(t*30)] for t in times[i:i+6]]) for i in range(0,30,6)])
Image.fromarray(sheet).save('cache/check.jpg',quality=96)
audio=np.frombuffer(decode('-vn','-acodec','pcm_f32le','-f','f32le'),'<f4').reshape(-1,2)
assert len(audio)>=64*48000 and np.max(abs(audio))<1
audio=audio[:64*48000]
step=np.max(abs(audio[0]-audio[-1]))
print("audio boundary",step)
assert step < .012 and np.mean(audio[-4800:]**2)>.000001
for t,f in [(1.03,659),(8,587),(9.25,880),(11,659),(36.5,587),(37.75,880),(41.5,659),(46.5,880),(47.75,988),(49.5,1319),(54.42,587),(55.67,880),(57.42,659),(60.35,330),(62.90,440)]:
    k=round(t*48000)
    fft=abs(np.fft.rfft(audio[k:k+24000].mean(axis=1)*np.hanning(24000),48000))/6000
    p=np.argmax(fft[f-6:f+7])+f-6
    print(t,p,round(20*np.log10(fft[p]),1))
    assert fft[p]>.004

# A single sample catches clicks. Compare energy over the musical pickup too.
for ms,limit in [(100,2.0),(300,3.0)]:
    n=ms*48
    levels=[10*np.log10(np.mean(y*y)) for y in (audio[-n:],audio[:n])]
    print('seam RMS',ms,*levels)
    assert abs(levels[1]-levels[0])<limit
