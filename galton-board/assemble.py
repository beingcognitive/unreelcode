"""Cut the rendered shots into the film: the two insets, the captions, the bell curve drawn over the last picture, the end card.
  python assemble.py out/final out/final.mp4        (needs out/curve_fit.json and out/curve_px.json from curve.py)"""
import sys, os, json, math, glob, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import captions

SRC, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
# every picture is real time; the cuts between shots skip ahead (simulated seconds in the comments)
SHOTS = [("o_feed", 0, 33),       # 6.8 - 7.9    the first ball, a brass one, leaves the wheel
         ("o_one2", 0, 141),       # 7.9 - 12.6   the camera goes down through the pins with it, then draws back to the whole machine
         ("o_wide", 0, 141),      # 12.6 - 17.3  one ball in one bin; the next ones start to land
         ("a_feed", 315, 456),    # 17.3 - 22.0  back at the wheel as the feed speeds up
         ("c_tour", 0, 1140),     # 32.0 - 70.0  one cut, ten seconds ahead; from here on the take is unbroken. The whole machine; the camera pushes in to the bins (52 - 54) and pulls back (64 - 66)
         ("d_end", 0, 345)]       # 70.0 - 81.5  the last balls
INSETS = [("e_macro", "c_tour", 240, 360, 0.25), ("g_feed", "d_end", 15, 210, 0.36)]     # (shot, over, first frame of that shot, frames, top of the crop)
FONT = "/System/Library/Fonts/Avenir Next.ttc"
curve = json.load(open(os.path.join(HERE, "out/curve_px.json")))        # the bell curve as points in the wide shot's picture (curve.py)
frames = []; start = {}
for s, f0, f1 in SHOTS:
    start[s] = len(frames); frames += [(s, os.path.join(SRC, s, f"{f:05d}.png")) for f in range(f0, f1)]
miss = [q for _, q in frames if not os.path.exists(q)]; assert not miss, f"{len(miss)} frames missing, first {miss[0]}"
W, H = Image.open(frames[0][1]).size; k = W / 1080
HOLD, CRED = 35, 122                       # frames: the last picture held under the curve; credits
n_film = len(frames)
C0 = n_film - 81                           # 62.0 s
STYLE = os.environ.get("CAPSTYLE", "A")
# captions: (lines with *accented* words, first frame, last frame). The first one comes up as the first ball leaves the wheel (frame 29).
CAPS = [(["Where will", "*one* *ball* land?"], 12, 125),
        (["*Nobody* knows.", "It's random."], start["o_wide"] + 4, start["o_wide"] + 79),      # as the one ball has landed
        (["Pure chance.", "Yet a *shape* appears."], start["c_tour"] + 670, start["c_tour"] + 800),     # the camera has just settled on the bins
        (["Almost there.."], start["d_end"] + 15 + 25, start["d_end"] + 15 + 150)]
# (the curve is not named anywhere in the film, and no figure is shown: the measured spread and the textbook value are in the README)


DROP = (80, 90, 96)                       # card frames at which the last dot lands, and lands again, and again


def end_card(j):
    """the channel's end card: a pale card, a small black pictogram of the film (here the pile, as dots), two lines and the address"""
    bg = Image.new("RGBA", (W, H), (245, 242, 235, 255)); last = Image.open(os.path.join(SRC, "cut", f"{n_film + HOLD - 1:05d}.png")).convert("RGBA")
    q = min(1.0, (j + 1) / 14); q = q * q * (3 - 2 * q); im = Image.blend(last, bg, q)
    al = max(0.0, min(1.0, (j - 8) / 10)); L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); ink = (28, 28, 30, int(255 * al))
    x0, base, r, pt = 72 * k, 700 * k, 8.5 * k, 22 * k
    for c, hgt in enumerate((1, 1, 2, 4, 6, 7, 6, 4, 2, 1, 1)):
        for m in range(hgt):
            dy = 0.0
            if c == 5 and m == hgt - 1:                # the last dot falls in and bounces twice: clinks at DROP[0], DROP[1], DROP[2]
                if j < DROP[0] - 14: continue
                if j < DROP[0]: dy = 150 * k * (1 - ((j - (DROP[0] - 14)) / 14) ** 2)
                elif j < DROP[1]: u = (j - DROP[0]) / (DROP[1] - DROP[0]); dy = 26 * k * 4 * u * (1 - u)
                elif j < DROP[2]: u = (j - DROP[1]) / (DROP[2] - DROP[1]); dy = 9 * k * 4 * u * (1 - u)
            d.ellipse((x0 + c * pt, base - 2 * r - m * pt - dy, x0 + c * pt + 2 * r, base - m * pt - dy), fill=ink)
    f0 = ImageFont.truetype(FONT, int(80 * k), index=0); f1 = ImageFont.truetype(FONT, int(46 * k), index=2); f2 = ImageFont.truetype(FONT, int(40 * k), index=5); f3 = ImageFont.truetype(FONT, int(30 * k), index=5)
    d.text((68 * k, 748 * k), "Chance has a shape", font=f0, fill=ink)
    d.text((70 * k, 880 * k), "Made by code.", font=f1, fill=ink); d.text((70 * k, 940 * k), "Every bounce is simulated.", font=f1, fill=ink)
    d.text((70 * k, 1040 * k), "github.com/beingcognitive/unreelcode", font=f2, fill=(60, 60, 66, int(255 * al)))
    d.text((70 * k, 1130 * k), "Made by Claude Code, Fable 5.2", font=f3, fill=(110, 110, 116, int(255 * al)))
    d.text((70 * k, 1172 * k), "Directed by being.cognitive", font=f3, fill=(110, 110, 116, int(255 * al)))
    return Image.alpha_composite(im, L)


os.makedirs(os.path.join(SRC, "cut"), exist_ok=True)
for o in glob.glob(os.path.join(SRC, "cut", "*.png")): os.remove(o)
total = n_film + HOLD + CRED
for i in range(total):
    if i < n_film + HOLD:
        im = Image.open(frames[min(i, n_film - 1)][1]).convert("RGBA")
        for ish, over, if0, ilen, top in INSETS:
          J0 = start[over] + if0; J1 = J0 + ilen
          if J0 <= i < J1:                   # the inset stays where it is; only its lower edge comes down and goes back up, uncovering it
              e = min(1.0, (i - J0 + 1) / 14, (J1 - i) / 14); e = e * e * (3 - 2 * e); hh = H // 2
              ins = Image.open(os.path.join(SRC, ish, f"{i - J0:05d}.png")).convert("RGBA").crop((0, int(top * H), W, int(top * H) + hh)); y0 = int(-(1 - e) * (hh + 12 * k)); ins = ins.crop((0, 0, W, max(1, hh + y0))); y0 = max(1, hh + y0) - hh
              shd = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(shd).rectangle((0, y0 + hh, W, y0 + hh + int(10 * k)), fill=(0, 0, 0, 150))
              im = Image.alpha_composite(im, shd.filter(ImageFilter.GaussianBlur(8 * k))); im.paste(ins, (0, 0))
              ImageDraw.Draw(im).rectangle((0, y0 + hh - int(2 * k), W, y0 + hh + int(2 * k)), fill=(12, 12, 13, 255))
        if i >= C0:                        # the curve draws itself from left to right in 2.2 s, starting as the last balls come down
            part = min(1.0, (i - C0) / 66); m = max(2, int(len(curve) * part))
            L = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
            pts = [(x * W * 2, y * H * 2) for x, y in curve[:m]]
            d.line(pts, fill=(255, 255, 255, 235), width=int(10 * k), joint="curve")
            im = Image.alpha_composite(im, L.resize((W, H), Image.LANCZOS))
        for lines, a, b in CAPS:           # the words come up one after another, three frames apart; the whole caption fades out
            if a <= i <= b: im = captions.draw(im, lines, STYLE, 0.10, alpha=min(1.0, (b - i) / 8), words=1 + (i - a) // 3)
    else:
        j = i - n_film - HOLD; im = end_card(j)
    im.convert("RGB").save(os.path.join(SRC, "cut", f"{i:05d}.png"))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(SRC, "cut", "%05d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "14", OUT], check=True)
print("frames", total, "seconds", total / 30, "->", OUT)
