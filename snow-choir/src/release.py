"""Apply the English cards to clean masters and check each version."""
import os,shutil,sys
from pathlib import Path
from credit import movie_credit
from tags import render_subs
from verify import check_beats,check_theme,timing,decode

def release(width,rate,full_check=True):
    full=(width,rate)==(1080,60)
    prefix=Path('.') if full else Path('preview')
    suffix='-Clean' if full else f'-{width}p-{rate}'
    pointer=os.getenv('POINTER','source')
    folder=Path(Path(f'build/{pointer}-{width}-{rate}.txt').read_text().strip())
    check_theme()
    check_beats()
    from timeline import NAME
    master=prefix/(NAME+suffix+'.mp4')
    if full:shutil.copyfile('build/'+NAME+'.wav',NAME+'.wav')
    name=NAME if full or (width,rate)==(432,30) else NAME+suffix+'-EN'
    out=prefix/(name+'.mp4')
    assert master!=out
    render_subs(master,folder,out)
    for f in [master,out]:
        movie_credit(f)
        n,d=timing(f)
        if full_check:decode(f,n,d)

if __name__=='__main__':
    release(int(os.getenv('WIDTH','1080')),int(os.getenv('FPS','60')))
