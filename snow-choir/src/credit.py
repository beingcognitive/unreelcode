"""Attribution on exported files, including copies without visible titles."""
from pathlib import Path
import struct
import subprocess as sp

TEXT=("Mochi Pop / Snow Choir. Binaural HRTFs by Bill Gardner and Keith Martin, "
      "MIT Media Laboratory, 1994. https://sound.media.mit.edu/resources/KEMAR.html")

def wave_credit(filename):
    # RIFF uses an even byte boundary. Preserve every audio sample.
    p=Path(filename)
    text=TEXT.encode("ascii")+b"\0"
    item=b"ICMT"+struct.pack("<I",len(text))+text+b"\0"*(len(text)%2)
    body=b"INFO"+item
    tag=b"LIST"+struct.pack("<I",len(body))+body
    with p.open("r+b") as out:
        assert out.read(4)==b"RIFF"
        out.seek(-len(tag),2)
        if out.read()==tag:return
        out.write(tag)
        size=out.tell()
        out.seek(4)
        out.write(struct.pack("<I",size-8))

def movie_credit(filename):
    p=Path(filename)
    existing=sp.check_output(["ffprobe","-v","error","-show_entries","format_tags=comment",
                              "-of","default=nk=1:nw=1",str(p)]).decode().strip()
    if existing==TEXT:return
    tmp=p.with_suffix(".credits.mp4")
    sp.run(["ffmpeg","-nostdin","-y","-v","error","-i",str(p),"-map","0:v:0","-map","0:a:0",
            "-c","copy","-metadata","comment="+TEXT,"-movflags","+faststart",str(tmp)],check=True)
    tmp.replace(p)
