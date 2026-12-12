"""Opening test: frames (out/open_test/f_*.png) + the caption + the sound -> out/open_test.mp4 (1080x1920, 30 fps).
The caption is film #10's gift tag (cream tag, Fredoka, dark red ink, a snow cap), on from frame 0.

    python compose_test.py
"""
import os, sys, glob, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts/Fredoka[wdth,wght].ttf")       # OFL
TAG_BG = (255, 251, 243); TAG_INK = (122, 18, 32); TAG_EDGE = (196, 160, 118); SNOW = (252, 254, 255)
W, H, FPS = 1080, 1920, 30
LINES = ["O Christmas Tree,", "one bauble per note."]


def tag(im, alpha):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    f = ImageFont.truetype(FONT, 58); f.set_variation_by_name("SemiBold")
    x0, y0 = 96, 300; y = y0; boxes = []
    for ln in LINES:
        bb = d.textbbox((x0, y), ln, font=f); boxes.append((ln, (x0, y), bb)); y = bb[3] + 12
    bx0 = min(b[2][0] for b in boxes) - 26; by0 = min(b[2][1] for b in boxes) - 20
    bx1 = max(b[2][2] for b in boxes) + 30; by1 = max(b[2][3] for b in boxes) + 22
    a8 = int(255 * alpha); my = (by0 + by1) / 2; pt = bx0 - 34
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=22, fill=TAG_BG + (int(238 * alpha),), outline=TAG_EDGE + (a8,), width=3)
    d.polygon([(bx0 + 2, by0 + 10), (pt, my), (bx0 + 2, by1 - 10)], fill=TAG_BG + (int(238 * alpha),))
    d.line([(bx0, by0 + 10), (pt, my), (bx0, by1 - 10)], fill=TAG_EDGE + (a8,), width=3)
    hx = pt + 22; d.ellipse((hx - 9, my - 9, hx + 9, my + 9), outline=TAG_EDGE + (a8,), width=3)
    rs = np.random.default_rng(7); xx = bx0 + 10
    while xx < bx1 - 10:
        rr = rs.uniform(14, 24); d.ellipse((xx - rr, by0 - rr * 0.75, xx + rr, by0 + rr * 0.55), fill=SNOW + (a8,), outline=(205, 220, 238, int(150 * alpha)), width=2)
        xx += rr * 1.35
    for ln, xy, _ in boxes: d.text(xy, ln, font=f, fill=TAG_INK + (a8,))
    return Image.alpha_composite(im, lay)


def main():
    fd = os.path.join(HERE, os.environ.get("FR_DIR", "out/open_test"))
    src = sorted(glob.glob(os.path.join(fd, "f_*.png"))); tmp = os.path.join(fd, "comp"); os.makedirs(tmp, exist_ok=True)
    for k, p in enumerate(src):
        im = Image.open(p).convert("RGBA").resize((W, H), Image.LANCZOS)
        im = (im if os.environ.get("NOCAP") else tag(im, min(1.0, k / (0.15 * FPS) + 0.35))).convert("RGB"); im.save(os.path.join(tmp, f"c_{k:04d}.png"))
    fps_in = float(os.environ.get("FPS_IN", FPS)); slow = float(os.environ.get("SLOW", 1.0)); t0 = float(os.environ.get("T0", 0.0))
    dur = len(src) / fps_in
    # the sound: audition.py's mix (bauble strikes at the notes + felt piano), cut to the clip with a short fade
    full = os.path.join(fd, "full.wav")
    if os.environ.get("AUDIO"): full = os.path.join(HERE, os.environ["AUDIO"])      # e.g. out/music_pop.wav (music.py)
    else: subprocess.run([sys.executable, "audition.py"], cwd=HERE, check=True, env=dict(os.environ, AUD_OUT=os.path.relpath(full, HERE)))
    with wave.open(full) as w_: sr = w_.getframerate(); x = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).reshape(-1, 2).astype(float)
    if slow != 1.0:                                          # slow motion: the picture only (the sound would just be stretched)
        x = np.zeros((int(dur * slow * sr), 2))
    else:
        x = x[int(t0 * sr):int(t0 * sr) + int(dur * sr)]
        if len(x) < int(dur * sr): x = np.concatenate([x, np.zeros((int(dur * sr) - len(x), 2))])      # silence past the mix
    n = len(x); x = x.copy(); nf = int(0.35 * sr); x[-nf:] *= np.linspace(1, 0, nf)[:, None]
    cut = os.path.join(fd, "cut.wav")
    with wave.open(cut, "wb") as w_: w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(sr); w_.writeframes(x.astype(np.int16).tobytes())
    out = os.path.join(HERE, os.environ.get("OUT", "out/open_test.mp4"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps_in / slow), "-i", os.path.join(tmp, "c_%04d.png"), "-i", cut,
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    print(out, f"{dur:.2f} s")


if __name__ == "__main__":
    main()
