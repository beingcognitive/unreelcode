"""Render a separate portrait with the film's cast, snow, light and gesture."""
import os
from pathlib import Path
import subprocess as sp
import tempfile

from PIL import Image

POSE = r'''
#define main production_main
#include "midnight.cpp"
#undef main

int main(){
    width=2160; height=3840; fps=60;
    readMusic();
    if(music.empty())return 2;
    Show portrait;
    const float t=2992.f/60.f;
    const Cam cam={{-.179f,-.151f,8.871f},3.64f,-.02f,.212f,1.51f};
    portrait.shutterStart=t;
    portrait.render(t,&cam);
    const auto &rgb=portrait.out;
    if(fwrite(rgb.data(),1,rgb.size(),stdout)!=rgb.size())return 3;
    return fflush(stdout)?4:0;
}
'''


def portrait_stage(dest):
    # Build a private set. The film and its cached frames must stay untouched.
    for path in [Path('src/midnight.cpp'), *Path('src').glob('*.h')]:
        data = path.read_text()
        if path.name == 'studio.h':
            # Keep the year and the far row legible on a phone.
            assert data.count('float APERTURE=.234f') == 1
            data = data.replace('float APERTURE=.234f', 'float APERTURE=.004f')
        if path.name == 'solo.h':
            # Bring the conductor forward on the same snow surface.
            assert data.count('7.127f') == 2
            data = data.replace('7.127f', '8.88f')
        if path.name == 'village.h':
            # Leave out the two partial snowmen at the edges of this framing.
            lines = data.splitlines(keepends=True)
            keep = [s for s in lines if not s.lstrip().startswith('villager({')]
            assert len(lines)-len(keep) == 2
            data = ''.join(keep)
        (dest/path.name).write_text(data)
    (dest/'portrait.cpp').write_text(POSE)


def render():
    os.chdir(Path(__file__).resolve().parents[1])
    if not all((Path('build')/p).is_file() for p in ['timeline.h','notes.txt']):
        raise SystemExit('Run python3 src/score.py before rendering the cover.')
    env = dict(os.environ, MOCHI='mixed', COSTUME='winter', LOOK='6',
               OPENING='8', YEAR='2', FPS='60')
    with tempfile.TemporaryDirectory(dir='build') as d:
        stage = Path(d)
        portrait_stage(stage)
        sp.run(['c++','-std=c++17','-O3','-ffast-math','-pthread','-Ibuild',
                stage/'portrait.cpp','-o',stage/'portrait'], check=True)
        target = stage/'cover.png'
        with sp.Popen([stage/'portrait'], stdout=sp.PIPE, env=env) as proc:
            sp.run(['ffmpeg','-nostdin','-y','-v','error','-threads','1',
                    '-filter_threads','1','-f','rawvideo','-pix_fmt','rgb24',
                    '-video_size','2160x3840','-i','pipe:0','-vf',
                    'scale=1080:1920:flags=lanczos+accurate_rnd,format=rgb24',
                    '-frames:v','1','-threads','1',target],
                   stdin=proc.stdout, check=True)
            if proc.wait():
                raise RuntimeError('Portrait render failed')
        with Image.open(target) as pic:
            assert pic.size==(1080,1920) and pic.mode=='RGB'
            pic.verify()
        Path('post').mkdir(exist_ok=True)
        target.replace('post/cover.png')
        print('Cover verified at 1080 x 1920 in post/cover.png')


if __name__ == '__main__':
    render()
