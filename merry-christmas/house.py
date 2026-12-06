"""v14 house checks on the ENCODED preview: size, fps, duration (<= 60 s), integrated loudness and true peak (ffmpeg
ebur128), black frames (ffmpeg blackdetect), frame 0 in motion (frame 0 vs 1 differ), and the captions/card inside the
safe area (from timeline.py's layout asserts).  usage: python house.py out/final.mp4 -> out/house_final.json"""
import sys, os, json, re, subprocess
J = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, J); os.chdir(J)
import numpy as np
mp4 = sys.argv[1]
pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,nb_frames:format=duration",
                                "-of", "json", mp4], capture_output=True, text=True).stdout)
v = [s for s in pr["streams"] if s.get("width")][0]; a = [s for s in pr["streams"] if not s.get("width")][0]
eb = subprocess.run(["ffmpeg", "-nostats", "-i", mp4, "-filter_complex", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
summ = eb[eb.rfind("Summary"):]
I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1)); TP = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", summ).group(1))
bd = subprocess.run(["ffmpeg", "-nostats", "-i", mp4, "-vf", "blackdetect=d=0.03:pix_th=0.10", "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", bd)
fr = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vframes", "2", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
w, h = int(v["width"]), int(v["height"]); f0 = np.frombuffer(fr[:w * h], np.uint8).astype(float); f1 = np.frombuffer(fr[w * h:2 * w * h], np.uint8).astype(float)
import timeline as T                                      # captions + card: layout asserts against SAFE run when drawing
from PIL import Image
safe_ok = True
try:
    for f in range(0, T.N_TOTAL, 15):
        img = T.overlay(Image.new("RGB", (T.W, T.H)), f)
        if f / T.FPS >= T.V_CARD: T.end_card(img, img, f)
except AssertionError as e:
    safe_ok = False
res = dict(file=mp4, video=f"{v['codec_name']} {w}x{h} @ {v['r_frame_rate']}", frames=int(v["nb_frames"]), audio=a["codec_name"],
           duration_s=round(float(pr["format"]["duration"]), 3), loudness_lufs=I, true_peak_dbtp=TP,
           loudness_ok=abs(I + 14.0) <= 0.5, true_peak_ok=TP <= -1.0, duration_ok=float(pr["format"]["duration"]) <= 60.0,
           black_segments=blacks, frame0_motion_mean_abs_diff=round(float(np.abs(f0 - f1).mean()), 2), captions_card_in_safe_area=safe_ok)
# v13: the loop -- the last frame vs frame 0 (the card dissolves back into frame 0), and the end card's text
nfr = int(v["nb_frames"]); fl = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf", f"select=eq(n\\,{nfr - 1})", "-vframes", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
fL = np.frombuffer(fl[:w * h], np.uint8).astype(float)
src = open(os.path.join(J, "timeline.py")).read()
res.update(fps_ok=v["r_frame_rate"] == "30/1", size_ok=(w, h) == (1080, 1920), codecs_ok=(v["codec_name"], a["codec_name"]) == ("h264", "aac"),
           loop_last_vs_frame0_mean_abs_diff=round(float(np.abs(fL - f0).mean()), 2),
           card_text=dict(made_by_code='"Made by code."' in src, url="github.com/beingcognitive/unreelcode" in src),
           first_frame_black=bool(f0.mean() < 16))
json.dump(res, open(os.path.join(J, "out/house_final.json"), "w"), indent=1); print(json.dumps(res))
