"""Check that the delivery decodes and its streams match the score."""
import json
from pathlib import Path
import subprocess
import sys
import wave

movie = Path(sys.argv[1] if len(sys.argv) > 1 else 'JingleBells.mp4')
data = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',movie]))
video, audio = [next(x for x in data['streams'] if x['codec_type'] == kind) for kind in ('video','audio')]
assert (video['width'], video['height'], video['codec_name'], video['pix_fmt']) == (1080,1920,'h264','yuv420p')
assert (video['avg_frame_rate'], int(video['nb_frames'])) == ('30/1',1656)
assert (audio['codec_name'], audio['channels'], int(audio['sample_rate'])) == ('aac',2,48000)
assert all(abs(float(stream['duration'])-55.2) < .025 for stream in (video,audio))
with wave.open('build/'+movie.stem.split('-')[0]+'.wav','rb') as f:
    assert f.getnframes()==2649600 and f.getframerate()==48000
subprocess.run(['ffmpeg','-v','error','-xerror','-i',movie,'-f','null','-'],check=True)
print('Full decode passed • 1656 frames • 1080 × 1920 • 30 fps • stereo • 55.2 s')
