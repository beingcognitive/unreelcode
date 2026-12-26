"""src/ + the first half of the song -> annyeong.html (one file, no network)"""
import base64,json,os,subprocess
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); os.makedirs('cache',exist_ok=True)
subprocess.run('ffmpeg -v error -y -t 32 -i out/annyeong.wav -c:a libmp3lame -b:a 192k cache/half.mp3',shell=True,check=True)
r=lambda f:open('src/'+f,encoding='utf8').read()
h=r('page.html').replace('/*GLSL*/""','`'+r('film.glsl')+'`').replace('/*FILM*/',r('film.js')).replace('/*MP3*/',base64.b64encode(open('cache/half.mp3','rb').read()).decode())
open('annyeong.html','w',encoding='utf8').write(h); print(len(h))
