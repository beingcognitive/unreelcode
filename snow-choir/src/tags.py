"""Six snow-capped tags in the style of the local Joy production.
The clean render is kept. Only the two-second pieces carrying a tag
are re-encoded. Every deliverable receives identical audio packets.
"""
from pathlib import Path
from functools import lru_cache
import os,sys,subprocess as sp,math,hashlib,random,json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT=Path(__file__).resolve().parent.parent
ENG=ROOT/'fonts/Fredoka.ttf'
cues=[
 (0,3.48,('Where’s that','sound coming from?'),57),
 (10.80,12.71,('25 tiny','voices!'),58),
 (16.00,17.42,('Voices','on the left'),44),
 (17.60,19.02,('Voices','on the right'),44),
 (28.82,32.76,('Next stop,','the new year!'),57),
 (48.88,52.13,('Happy','New Year!'),62),
]
def ease(x):
    q=max(0.,min(1.,x))
    return q*q*(3-2*q)
@lru_cache(96)
def font(size):
    f=ImageFont.truetype(str(ENG),size)
    f.set_variation_by_name('SemiBold')
    return f
def layout(which):
    _,_,lines,size=cues[which]
    opts=[]
    f=font(size)
    for line,words in enumerate(lines):
        x=110
        for j,word in enumerate(words.split(' ')):
            w=f.getlength(word)
            xmid=x+.5*w
            opts.append((word,xmid,312+line*65,line,j))
            x+=w+f.getlength(' ')
    x0=83
    x1=math.ceil(max(xmid+.5*f.getlength(word) for word,xmid,*_ in opts)+28)
    y0=264;y1=426
    if which in (2,3):
        # Read the directional words on the attack. The two cards have
        # identical edges, one on either side of the clock.
        x1=math.ceil(126+f.getlength('on the right'))
        y0,y1=284,412
        opts=[(s,(x0+x1)*.5,321+line*54,line,0) for line,s in enumerate(lines)]
    return opts,(x0,y0,x1,y1),size

def tag(which,age,alpha):
    opts,(x,y,r,b),size=layout(which)
    canvas=Image.new('RGBA',(1080,496))
    shapes=Image.new('RGBA',canvas.size)
    ink=(121,28,43,255)
    edge=(192,155,109,255)
    twine=(161,110,63,255)
    card=(255,251,241,249)
    d=ImageDraw.Draw(shapes)
    my=(y+b)//2;pt=x-32
    d.rounded_rectangle((x,y,r,b),22,fill=card,outline=edge,width=3)
    d.polygon([(x+5,y+9),(pt,my),(x+5,b-9)],fill=card)
    d.line([(x+2,y+10),(pt,my),(x+2,b-10)],fill=edge,width=3,joint='curve')
    hx=pt+21
    d.ellipse((hx-9,my-9,hx+9,my+9),fill=(0,0,0,0),outline=edge,width=3)
    d.line([(hx-3,my),(hx-20,my-24),(hx-25,my-57)],fill=twine,width=4)
    # A continuous rim beneath the soft snow clumps, with a tiny blue shadow.
    rng=random.Random((212,213,216,217,214,215)[which])
    x0=x+12
    d.rounded_rectangle((x+5,y-7,r-5,y+7),6,fill=(208,222,239,239))
    while x0<r-9:
        rr=rng.uniform(12.5,21.5)
        d.ellipse((x0-rr,y-rr*.77,x0+rr,y+rr*.44),fill=(253,254,255,255),
                  outline=(203,219,236,246),width=2)
        x0+=rr*1.35
    if which==3:
        # Mirror the paper and thread only. The writing stays upright.
        shapes=shapes.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        opts=[(s,1080-cx,cy,line,col) for s,cx,cy,line,col in opts]
    sh=Image.new('RGBA',canvas.size,(22,15,41,0))
    sh.putalpha(shapes.getchannel('A').filter(ImageFilter.GaussianBlur(7)).point(lambda p:round(.29*p)))
    canvas.alpha_composite(sh,(0,8))
    canvas.alpha_composite(shapes)
    txt=Image.new('RGBA',canvas.size)
    dr=ImageDraw.Draw(txt)
    for word,cx,cy,line,col in opts:
        elapsed=age-line*.04 if which in (2,3) else age-line*.36-col*.083
        if elapsed<0:continue
        amount=1.+(.032 if which in (2,3) else .123)*(1-ease(elapsed/.166))
        f=font(round(size*amount))
        bb=f.getbbox(word)
        # Keep all words on the same baseline as they settle.
        normal=font(size).getbbox('Agy')
        ypos=cy-.5*(normal[1]+normal[3])*amount
        dr.text((round(cx-(bb[0]+bb[2])*.5),round(ypos)),word,
                font=f,fill=(*ink[:3],round(255*ease(elapsed/.064))))
    canvas.alpha_composite(txt)
    canvas.putalpha(canvas.getchannel('A').point(lambda p:round(p*alpha)))
    return canvas
class Plates:
    def __init__(self,w):
        self.width=w
        self.w=w
        self.h=math.ceil(496*w/1080/2)*2
        self.empty=bytes(self.w*self.h*4)
        self.cache={}
    def render(self,sec):
        for i,(s,e,*_) in enumerate(cues):
            if not s<=sec<e:continue
            age=4 if i==0 else sec-s+.033
            a=ease((e-sec)/.23)*(1 if i==0 else ease(age/.095))
            stable=age>.99 and a==1.
            if stable and i in self.cache:return self.cache[i]
            plate=tag(i,age,a)
            box=plate.getchannel('A').getbbox()
            if box:
                x,y,r,b=box
                assert x>12 and y>207 and r<1068 and b<482,(i,box)
                if i==2:assert r<424
                if i==3:assert x>656
            buf=plate.resize((self.w,self.h),Image.Resampling.LANCZOS).tobytes()
            if stable:self.cache[i]=buf
            return buf
        return self.empty
def seconds(fps):
    return [(round(t*fps),round(e*fps)) for t,e,*_ in cues]
def render_subs(raw,folder,output):
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',raw]))
    v=meta['streams'][0]; width=v['width'];fps=int(v['avg_frame_rate'].split('/')[0])
    from timeline import BEATS, B
    n=int(v['nb_frames'])
    assert fps in (30,60) and n==round(fps*B*BEATS)
    plates=Plates(width)
    key=hashlib.sha256(Path(__file__).read_bytes()+ENG.read_bytes()).hexdigest()[:10]
    cache=folder/('en-'+key);cache.mkdir(exist_ok=True)
    pieces=[]
    for begin in range(0,n,2*fps):
        start=begin/fps
        source=folder/f'{begin:04d}.mp4'
        assert source.is_file()
        if all(start>=b or start+2<=a for a,b,*_ in cues):
            pieces.append(source)
            continue
        target=cache/source.name
        tmp=target.with_suffix('.part.mp4')
        pieces.append(target)
        if target.exists() and target.stat().st_mtime>=source.stat().st_mtime:continue
        vf=('[1:v]scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuva420p[label];'
            '[0:v][label]overlay=x=0:y=0:format=yuv420:shortest=1[out]')
        cmd=['ffmpeg','-nostdin','-v','error','-y','-threads','2','-i',source,
             '-f','rawvideo','-pixel_format','rgba','-video_size',f'{plates.w}x{plates.h}',
             '-framerate',str(fps),'-i','pipe:0','-filter_complex_threads','1','-filter_complex',vf,
             '-map','[out]','-c:v','libx264','-crf','13','-preset','medium','-threads','4',
             '-profile:v','high','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
             '-color_trc','bt709','-color_range','tv',tmp]
        with sp.Popen(cmd,stdin=sp.PIPE) as proc:
            frames=min(n-begin,fps*2)
            for i in range(frames):
                proc.stdin.write(plates.render(start+i/fps))
            proc.stdin.close()
            if proc.wait():raise RuntimeError('Tag encode failed at %.1f'%start)
        assert sp.check_output(['ffprobe','-v','error','-show_entries','stream=nb_frames','-of','csv=p=0',tmp]).strip()==str(frames).encode()
        tmp.replace(target)
    listing=cache/(raw.stem+'-pieces.txt')
    listing.write_text(''.join("file '%s'\n"%os.path.relpath(p,cache) for p in pieces))
    tmp=cache/'film.part.mp4'
    sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0','-i',listing,'-i',raw,
            '-map','0:v','-map','1:a','-c','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',
            '-color_primaries:v','bt709','-color_trc:v','bt709','-colorspace:v','bt709',
            '-metadata','title=Mochi Pop | Snow Choir | Happy New Year 2027','-movflags','+faststart',tmp],check=True)
    tmp.replace(output)
    print('Caption version',output,'cached plates',cache,flush=True)
if __name__=='__main__':
    render_subs(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
