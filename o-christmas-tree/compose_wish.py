"""Compose the film: rendered frames + captions (film #10's gift tag) + the end card, encoded with the music.

    FR_DIR=out/prev_v10 OUT=out/prev_v10_cap.mp4 AUDIO=out/music_pop.wav python compose_wish.py

Film time: frame k is film time k / 30; story time = film time - rig.PRE (the opening's pre-roll).
Captions (director, round 10: "자막과 엔드카드 작업 해봐요"), drafts:
  - the cold open, from frame 0: "O Christmas Tree, / one bell per note."
  - verse 2 (the slide steepens, 180 bpm): "Steeper slide, / faster song."
The end card (round 11, director: "기존 예시들 살펴봐줘요"): joy's v13 card -- the last frame whites out to cream; the nine
pitches as golden bells to scale with the mochi in its sled; "Made by code." / "Every bell placed from the solved slide
speed." / the repository. The credit ("Made by Claude Code · directed by being.cognitive.") goes in the post caption, as
on every film. Everything inside joy's Reels/Shorts safe box.
"""
import os, glob, subprocess, wave, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
import rig as RG  # noqa: E402
from compose_test import tag as _tag_unused  # noqa: E402,F401  (the same gift tag, re-drawn below with its own text)

FONT = os.path.join(HERE, "fonts/Fredoka[wdth,wght].ttf")       # OFL
TAG_BG = (255, 251, 243); TAG_INK = (122, 18, 32); TAG_EDGE = (196, 160, 118); SNOW = (252, 254, 255)
URL_INK = (40, 70, 150); CARD_BG = (255, 249, 240)
W, H, FPS = 1080, 1920, 30
SAFE = (40, 220, 940, 1540)                     # joy: clear of the Reels/Shorts header, side buttons and caption
CARD_LEN = 3.6
V2_FILM = 24.3 + RG.PRE
CAPTIONS = [
    (0.35, 3.3, ["O Christmas Tree,", "one bell per note."], "left", 255),   # final 2 (13333: the tag sat on the mochi's
                                                                                 # head during the hop): in at 0.35 s, 45 px up
    (V2_FILM - 0.2, V2_FILM + 2.4, ["Steeper slide,", "faster song."]),
]                                                                     # v21: "Hooray~!" dropped; v22: the hat caption too
if os.environ.get("HOORAY", "0") == "1":                              # v34: back for good (director: "미련을 못버리겠다")
    CAPTIONS.append((28.4 + RG.PRE + 0.4, 31.0 + RG.PRE + 0.15, ["Hooray~!"]))   # (left, on the barrel roll, as in v20)
END_FILM = float(os.environ.get("END_FILM", 47.8))                    # v21 (panel 20/22: option 4): no 2D card -- the film
END_TAGS = []                                                         # v22: no corner tags ("Made by code." dropped)
SIGN_T0 = float(os.environ.get("SIGN_T0", 45.55)); SIGN_TEXT = os.environ.get("SIGN_TEXT", "Make a wish.")
STRIKE_FX = os.environ.get("STRIKE_FX", "1") == "1"                   # v21's flash + ring; v22: off ("예전이 더 쿨")
GRADE = os.environ.get("GRADE", "1") == "1"                           # v21: a gentle lift in the darkest stretches


def font(size, style="SemiBold"):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_name(style); return f


def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


def fade(t, a, b, r=0.25):
    if t < a or t > b: return 0.0
    if a <= 0: return min(1.0, (b - t) / r)
    return min(1.0, (t - a) / r, (b - t) / r)


def tag(im, lines, alpha, y0=300, size=58, side="left"):
    """film #10's gift tag: a cream tag with a pointed left end, a punched hole and a snow cap; Fredoka, dark red ink"""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); f = font(size)
    x0 = 112; y = y0; boxes = []
    if side == "right":                                                # the tag's right edge 70 px inside the safe area
        tw = max(d.textbbox((0, 0), ln, font=f)[2] for ln in lines); x0 = SAFE[2] - 70 - 30 - tw
    for ln in lines:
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
    assert SAFE[0] <= pt and bx1 <= SAFE[2] and SAFE[1] <= by0 - 30 and by1 <= SAFE[3], (pt, by0, bx1, by1)
    return Image.alpha_composite(im, lay)


# ---- v21: strike flashes (the panel, 22/22: "one bell per note" does not read in the wide/dark shots) -- a warm glow
# and a thin expanding ring on each bell at its strike, projected through the film's own camera; skipped if the tree's
# foliage is between the camera and the bell
_SPR = None


def _sprite(n=128):
    yy, xx = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]; r = np.hypot(xx, yy)
    return np.clip(np.exp(-(r / 0.38) ** 2) + 0.35 * np.exp(-(r / 0.09) ** 2), 0, None)


STRIKE_SEL = os.environ.get("STRIKE_SEL", "bar")    # all | bar (downbeats: 강 + 중) | strong (강 only: odd bars)


def strike_on(j):
    """v22d (director: "강약약 중약약인데, 강, 중에만 넣거나, 강에만"): which struck notes get the flash"""
    import score as S_
    if STRIKE_SEL == "all": return True
    nt = S_.NOTES[j]; down = abs(((nt["beat"] - S_.PICKUP) % 3.0)) < 1e-6
    if STRIKE_SEL == "bar": return down
    return down and nt["bar"] % 2 == 1


def strike_fx(arr, t):
    """arr: float RGB HxWx3 (0..255), t: story time"""
    global _SPR
    import camera as CM
    if _SPR is None:
        _SPR = dict(B=RG.placed(), TC=np.load(os.path.join(HERE, f"out/strike{RG.TAG}.npz"))["t_contact"], spr=_sprite())
    B, TC = _SPR["B"], _SPR["TC"]; hits = [j for j in np.nonzero((t - TC >= -0.01) & (t - TC < 0.32))[0] if strike_on(j)]
    if not hits: return arr
    pos, look, lens, roll = CM.pose(t); d, rt, up = CM._cam_basis(pos, look, roll); k = lens / 18.0
    for j in hits:
        c = np.asarray(B[j]["c"], float); sc = CM._screen(pos, d, rt, up, k, c)
        if sc is None or abs(sc[0]) > 0.62 or abs(sc[1]) > 1.05: continue
        dist = np.linalg.norm(c - pos); hidden = False
        for u in np.linspace(0.05, 1.0, 24):
            q = pos + (c - pos) * u
            if np.linalg.norm(q - c) < 1.2: break
            if math.hypot(q[0], q[1]) < CM.tree_R(q) - 0.4: hidden = True; break
        if hidden: continue
        px, py = W / 2 + sc[0] * H / 2, H / 2 - sc[1] * H / 2
        rb = max(B[j]["r"] / dist * k * H / 2, 6.0)                      # the bell's radius in pixels
        u = t - TC[j]; a = min(1.0, (u + 0.01) / 0.03) * math.exp(-max(u, 0) / 0.09)
        R = min(max(26.0, 3.2 * rb), 110.0); n = int(2 * R)
        if n < 4: continue
        g = np.asarray(Image.fromarray((_SPR["spr"] * 255).clip(0, 255).astype(np.uint8)).resize((n, n), Image.BILINEAR), float) / 255
        x0, y0 = int(px - R), int(py - R); xa, ya = max(x0, 0), max(y0, 0); xb, yb = min(x0 + n, W), min(y0 + n, H)
        if xa < xb and ya < yb:
            gg = g[ya - y0:yb - y0, xa - x0:xb - x0][..., None] * a
            arr[ya:yb, xa:xb] += gg * np.array([255, 214, 140]) * 1.25
        if u > 0:                                                        # the ring: out from the bell, fading
            rr = min(max(14.0, 1.4 * rb), 60.0) + min(max(60.0, 6 * rb), 90.0) * (1 - math.exp(-u / 0.10)); al = 0.55 * math.exp(-u / 0.12)
            ring = Image.new("L", (W, H), 0); ImageDraw.Draw(ring).ellipse((px - rr, py - rr, px + rr, py + rr), outline=int(255 * al), width=4)
            arr += (np.asarray(ring, float)[..., None] / 255) * np.array([255, 228, 170])
    return arr


_SIGN_P = None


def hang_sign(im, v):
    """v22 (director: "Make a wish ... 트리 가운데에 살짝 팻말이 걸리는 느낌으로"): a small cream board hung on the tree's
    middle -- a red bow on a hook, two cords, a snow cap; it drops in and swings, settling. Projected through the film's
    camera so it stays on the tree."""
    import camera as CM
    u = v - SIGN_T0
    if u < 0: return im
    pos, look, lens, roll = CM.pose(v - RG.PRE); d, rt, up = CM._cam_basis(pos, look, roll); k = lens / 18.0
    global _SIGN_P
    if _SIGN_P is None:                                                # v22c (director: "나무에 딱 걸린 느낌 ... 지금은 약간
        zt = RG.RJ["z_top"]; hz = 0.50 * zt                            # 떠 있는 느낌"): FIXED in the world (it slid round
        pe = CM.pose(RG.T_END)[0]; dirc = pe - np.array([0, 0, hz]); dirc[2] = 0; dirc /= np.linalg.norm(dirc)   # the tree
        r_ = CM.track_R(hz) + 0.7                                      # facing each frame's camera) and ON the foliage's
        for _ in range(3):                                             # outer surface (it sat at 55 % of the radius, inside
            r_ = CM.tree_R(np.array([dirc[0] * r_, dirc[1] * r_, hz])) # the boughs: parallax)
        _SIGN_P = np.array([dirc[0], dirc[1], 0.0]) * (r_ - 0.25) + np.array([0, 0, hz])
    P = _SIGN_P
    sc = CM._screen(pos, d, rt, up, k, P); sc2 = CM._screen(pos, d, rt, up, k, P + np.array([0, 0, 1.0]))
    if sc is None or sc2 is None: return im
    hx, hy = W / 2 + sc[0] * H / 2, H / 2 - sc[1] * H / 2; m_px = abs(sc2[1] - sc[1]) * H / 2      # pixels per metre
    S2 = 2; bw = int(max(250, 6.9 * m_px)); fs_ = int(bw * 0.138); f = font(fs_); tw = f.getbbox(SIGN_TEXT)
    bw = max(bw, int((tw[2] - tw[0]) * 1.55)); bh = int(bw * 0.40); cord = int(bw * 0.28)   # v22b: more padding
    Wc, Hc = (bw + 60) * S2, (bh + cord + 70) * S2; lay = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
    cx = Wc // 2; hy0 = 26 * S2; by0 = hy0 + cord * S2; bx0, bx1 = cx - bw * S2 // 2, cx + bw * S2 // 2; by1 = by0 + bh * S2
    gold = (196, 150, 70, 255)
    dd.line([(cx, hy0), (bx0 + 18 * S2, by0 + 6 * S2)], fill=gold, width=3 * S2); dd.line([(cx, hy0), (bx1 - 18 * S2, by0 + 6 * S2)], fill=gold, width=3 * S2)
    dd.rounded_rectangle((bx0, by0, bx1, by1), radius=16 * S2, fill=TAG_BG + (250,), outline=TAG_EDGE + (255,), width=3 * S2)
    rs = np.random.default_rng(3); xx = bx0 + 8 * S2
    while xx < bx1 - 8 * S2:                                           # the snow cap
        rr = rs.uniform(10, 17) * S2; dd.ellipse((xx - rr, by0 - rr * 0.75, xx + rr, by0 + rr * 0.5), fill=SNOW + (255,), outline=(205, 220, 238, 160), width=S2)
        xx += rr * 1.35
    f2 = font(fs_ * S2); tb_ = dd.textbbox((0, 0), SIGN_TEXT, font=f2)
    dd.text((cx - (tb_[2] - tb_[0]) / 2 - tb_[0], (by0 + by1) / 2 - (tb_[3] - tb_[1]) / 2 - tb_[1] + 7 * S2), SIGN_TEXT, font=f2, fill=TAG_INK + (255,))
    for sx in (-1, 1):                                                 # the red bow on the hook
        dd.polygon([(cx, hy0), (cx + sx * 26 * S2, hy0 - 14 * S2), (cx + sx * 26 * S2, hy0 + 14 * S2)], fill=(178, 22, 38, 255))
    dd.ellipse((cx - 7 * S2, hy0 - 7 * S2, cx + 7 * S2, hy0 + 7 * S2), fill=(140, 14, 28, 255))
    lay = lay.resize((Wc // S2, Hc // S2), Image.LANCZOS)
    r_, g_, b_, a_ = lay.split()                                       # lit by the tree at night: a touch dimmer, warmer
    lay = Image.merge("RGBA", (r_.point(lambda q: int(q * 0.93)), g_.point(lambda q: int(q * 0.88)), b_.point(lambda q: int(q * 0.78)), a_))
    th = 16.0 * math.exp(-u / 0.45) * math.cos(2 * math.pi * u / 0.85)   # it swings in from the side and settles
    lay = lay.rotate(th, resample=Image.BICUBIC, center=(Wc // S2 // 2, 26), expand=False)
    drop = -60 * (1 - min(u / 0.28, 1.0)) ** 2; a = min(1.0, u / 0.18)
    if a < 1: lay.putalpha(lay.getchannel("A").point(lambda q: int(q * a)))
    ox, oy = int(hx - Wc // S2 // 2), int(hy - 26 + drop); out = im.copy()
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sh.putalpha(lay.getchannel("A").point(lambda q: int(q * 0.45)))   # a soft
    sh = sh.filter(ImageFilter.GaussianBlur(7)); out.alpha_composite(sh, (ox + 5, oy + 9))   # shadow on the boughs behind it
    out.alpha_composite(lay, (ox, oy))
    return out


FOCUS = os.environ.get("FOCUS", "1") == "1"          # v27: the eye goes to the mochi -- the lift is strongest round it
_YY, _XX = None, None


def focus_map(t):
    """0..1 near the mochi's screen position (a soft disc, ~0.30 H), None if it is off screen"""
    global _YY, _XX
    import camera as CM
    pos, look, lens, roll = CM.pose(t); d, rt, up = CM._cam_basis(pos, look, roll)
    o, R = RG.sled_pose(t); m = o + R @ (RG.MOCHI_C + (RG.hop_offset(t) if hasattr(RG, "hop_offset") else 0))
    sc = CM._screen(pos, d, rt, up, lens / 18.0, m)
    if sc is None or abs(sc[0]) > 0.62 or abs(sc[1]) > 1.05: return None
    if _YY is None: _YY, _XX = np.mgrid[0:H, 0:W].astype(np.float32)
    px, py = W / 2 + sc[0] * H / 2, H / 2 - sc[1] * H / 2; s2 = (0.30 * H) ** 2
    return np.exp(-((_XX - px) ** 2 + (_YY - py) ** 2) / (2 * s2))[..., None]


def focus_w(v):
    """the focus vignette's weight over the ride (film s): from after the opening caption to the last note"""
    return max(0.0, min(1.0, (v - 3.4) / 0.5, (37.6 - v) / 0.5))


def grade_w(v):
    """v21: the lift's weight over the film's darkest stretches (film s): the verse-1 dark orbit and the last dark chase"""
    w = 0.0
    for a_, b_ in ((7.0, 19.6), (31.9, 37.6)):
        w = max(w, min(1.0, (v - a_) / 0.6, (b_ - v) / 0.6))
    return max(w, 0.0)


def bell_icon(d, cx, cy, s, a8):
    """a small golden bell (the film's bell outline, rig.BELL), a bow on top"""
    right = [(cx + rad * s, cy - z * s) for rad, z in RG.BELL]; left = [(cx - rad * s, cy - z * s) for rad, z in reversed(RG.BELL)]
    d.polygon(right + left, fill=(232, 176, 70, a8), outline=(160, 108, 30, a8))
    d.ellipse((cx - 0.16 * s, cy + 0.70 * s, cx + 0.16 * s, cy + 1.02 * s), fill=(190, 130, 40, a8))          # the clapper
    d.ellipse((cx - 0.32 * s, cy - 0.68 * s, cx - 0.12 * s, cy - 0.46 * s), fill=(255, 236, 170, a8))         # a glint
    for sx in (-1, 1):                                                                                          # a red bow
        d.polygon([(cx, cy - 1.0 * s), (cx + sx * 0.55 * s, cy - 1.32 * s), (cx + sx * 0.5 * s, cy - 0.86 * s)], fill=(190, 20, 30, a8))
    d.ellipse((cx - 0.12 * s, cy - 1.12 * s, cx + 0.12 * s, cy - 0.88 * s), fill=(160, 10, 20, a8))


def centered(d, cx, y, lines, f, fill, a8, gap=10):
    out = []
    for ln in lines:
        bb = d.textbbox((0, 0), ln, font=f); w = bb[2] - bb[0]; x = cx - w / 2
        d.text((x, y), ln, font=f, fill=fill + (a8,)); bb = d.textbbox((x, y), ln, font=f); out.append(bb); y = bb[3] + gap
    return out, y


def card_icon(d, x0, x1, base_y, a8):
    """the end card's illustration (joy's v13 grammar): the nine pitches as golden bells to scale (rig.bauble_r: low and
    big on the left, high and small on the right) hanging from their red ribbons, the note names beneath; then the
    mochi in its red sled, Santa hat on, the candy cane raised toward the bells"""
    import score as S
    uniq = sorted({n["midi"]: n["name"] for n in S.NOTES}.items())
    n = len(uniq); WM = 170.0; step = (x1 - x0 - WM) / n; s0 = 0.52 * step / 0.150
    top = base_y
    for k, (m, nm) in enumerate(uniq):
        x = x0 + step * (k + 0.5); s = RG.bauble_r(m) * s0; cy = base_y - 0.80 * s - 14
        d.line([(x, cy - 1.0 * s - 46), (x, cy - 1.0 * s)], fill=(190, 20, 30, a8), width=3)          # its ribbon
        bell_icon(d, x, cy, s, a8); top = min(top, cy - 1.0 * s - 46)
        lab = nm; f = font(32, "Medium"); bb = d.textbbox((0, 0), lab, font=f)
        d.text((x - (bb[2] - bb[0]) / 2, base_y + 6), lab, font=f, fill=(90, 80, 84, a8))
    km = 1.25; xm = x1 - 62 * km; ym = base_y - 44 * km                       # the mochi in its sled (joy's drawing)
    d.rounded_rectangle((xm - 40 * km, base_y - 16 * km, xm + 40 * km, base_y - 4 * km), radius=6 * km, fill=(170, 20, 30, a8))
    d.arc((xm + 26 * km, base_y - 34 * km, xm + 52 * km, base_y - 4 * km), 270, 90, fill=(170, 20, 30, a8), width=int(6 * km))
    d.ellipse((xm - 32 * km, ym - 32 * km, xm + 32 * km, ym + 24 * km), fill=(244, 150, 190, a8), outline=(214, 110, 150, a8), width=3)
    for ex in (-11, 11):                                                    # ^ ^ eyes and the open laugh
        d.arc((xm + (ex - 6) * km, ym - 13 * km, xm + (ex + 6) * km, ym - 1 * km), 200, 340, fill=(40, 30, 36, a8), width=int(3 * km))
    d.chord((xm - 12 * km, ym - 3 * km, xm + 12 * km, ym + 14 * km), 0, 180, fill=(60, 30, 40, a8))
    for ex in (-20, 20): d.ellipse((xm + (ex - 5) * km, ym + 0 * km, xm + (ex + 5) * km, ym + 6 * km), fill=(250, 120, 150, a8))
    d.polygon([(xm - 26 * km, ym - 23 * km), (xm + 24 * km, ym - 27 * km), (xm + 12 * km, ym - 62 * km)], fill=(196, 28, 36, a8))
    d.ellipse((xm + 5 * km, ym - 70 * km, xm + 19 * km, ym - 56 * km), fill=(250, 250, 250, a8))
    d.rounded_rectangle((xm - 29 * km, ym - 31 * km, xm + 27 * km, ym - 21 * km), radius=4 * km, fill=(250, 250, 250, a8))
    cx0, cy0, cx1, cy1 = xm - 26 * km, ym + 4 * km, xm - 66 * km, ym - 118 * km   # the cane, raised up-left
    for i in range(10):
        u0, u1 = i / 10, (i + 1) / 10
        d.line([(cx0 + (cx1 - cx0) * u0, cy0 + (cy1 - cy0) * u0), (cx0 + (cx1 - cx0) * u1, cy0 + (cy1 - cy0) * u1)], fill=((205, 30, 40) if i % 2 else (255, 255, 255)) + (a8,), width=int(9 * km))
    d.arc((cx1 - 34 * km, cy1 - 20 * km, cx1 + 6 * km, cy1 + 20 * km), 180, 360, fill=(205, 30, 40, a8), width=int(9 * km))
    return (x0, min(top, cy1 - 20 * km), x1, base_y + 40)


CARD_CX, MOUND_Y = 540, 860
T_HAT, T_TWITCH, T_POPC, T_TEXT = 0.35, 0.95, 1.65, 2.15        # the card's beats (s from the card's start)


SS = 2                                                  # the card is drawn at 2x and scaled down (smooth edges)


def draw_mochi(d, xm, ym, k, a8, face, sq=0.0, arms=0.0, hat_tilt=0.0):
    """round 13 (director: the card "뭔가 안귀엽다"): a rounder, softer mochi -- a squashy rice-cake body (wider than
    tall, flat-ish bottom) with a light top, a shine, big blush; face 0 = sleepy (buried), 1 = surprised, 2 = laughing;
    little arms up for "만세" (arms 0..1); a Santa hat with a droopy tip and a pom-pom. k = px per unit at 2x."""
    sx, sy = k * (1 + 0.5 * sq), k * (1 - sq)
    W_, H_ = 46 * sx, 36 * sy; top = ym - H_; bot = ym + 0.75 * H_
    for side in (-1, 1):                                                 # little arms, raised up and out ("만세")
        if arms > 0:
            an = math.radians(90 - (25 + 30 * arms)) * side; L_, R_ = 17 * k, 7.5 * k
            bx, by = xm + side * W_ * 0.86, ym + 6 * sy                    # the shoulder, on the body's side
            ccx, ccy = bx + math.sin(an) * L_ * 0.55, by - math.cos(an) * L_ * 0.55
            pts = [(ccx + math.sin(an) * L_ * 0.55 * math.cos(q) + math.cos(an) * R_ * math.sin(q),
                    ccy - math.cos(an) * L_ * 0.55 * math.cos(q) + math.sin(an) * R_ * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 28)]
            d.polygon(pts, fill=(246, 156, 192, a8), outline=(222, 120, 160, a8))
    for j in range(14):                                                  # the body: a soft vertical gradient
        f = j / 13; c = (int(248 - 6 * f), int(172 - 26 * f), int(204 - 16 * f))
        y0 = top + (bot - top) * f * 0.92
        d.ellipse((xm - W_ * (1 - 0.0 * f), y0, xm + W_, bot + 0.0), fill=c + (a8,)) if j == 0 else None
    d.rounded_rectangle((xm - W_, top, xm + W_, bot), radius=int(min(W_, (bot - top)) * 0.62), fill=(246, 160, 196, a8), outline=(222, 120, 160, a8), width=int(2.5 * SS))
    d.ellipse((xm - W_ * 0.62, top + 6 * sy, xm - W_ * 0.12, top + 20 * sy), fill=(255, 214, 230, a8))   # the shine
    for ex in (-1, 1): d.ellipse((xm + ex * W_ * 0.56 - 10 * sx, ym + 2 * sy, xm + ex * W_ * 0.56 + 10 * sx, ym + 11 * sy), fill=(255, 112, 150, a8))
    ink = (60, 34, 44, a8)
    if face == 0:                                                        # sleepy: closed arcs
        for ex in (-1, 1): d.arc((xm + ex * 15 * sx - 7 * sx, ym - 8 * sy, xm + ex * 15 * sx + 7 * sx, ym + 2 * sy), 20, 160, fill=ink, width=int(3 * SS))
    elif face == 1:                                                      # surprised: big shiny eyes, an "o"
        for ex in (-1, 1):
            d.ellipse((xm + ex * 15 * sx - 6.5 * sx, ym - 13 * sy, xm + ex * 15 * sx + 6.5 * sx, ym + 1 * sy), fill=ink)
            d.ellipse((xm + ex * 15 * sx - 3.5 * sx, ym - 11 * sy, xm + ex * 15 * sx - 0.5 * sx, ym - 7 * sy), fill=(255, 255, 255, a8))
        d.ellipse((xm - 5 * sx, ym + 4 * sy, xm + 5 * sx, ym + 14 * sy), fill=(120, 40, 60, a8))
    else:                                                                # laughing: ^ ^ and an open smile
        for ex in (-1, 1): d.arc((xm + ex * 15 * sx - 7 * sx, ym - 12 * sy, xm + ex * 15 * sx + 7 * sx, ym + 0 * sy), 200, 340, fill=ink, width=int(3.2 * SS))
        d.chord((xm - 12 * sx, ym - 1 * sy, xm + 12 * sx, ym + 17 * sy), 0, 180, fill=(110, 36, 56, a8))
        d.chord((xm - 6 * sx, ym + 8 * sy, xm + 6 * sx, ym + 17 * sy), 0, 180, fill=(255, 120, 140, a8))          # the tongue
    # the Santa hat: a soft cone leaning, its tip drooping to a pom-pom; a fluffy brim
    th = math.radians(-14 + hat_tilt); cx_, cy_ = xm + 4 * sx, top + 4 * sy
    def R(px, py): return (cx_ + px * math.cos(th) - py * math.sin(th), cy_ + px * math.sin(th) + py * math.cos(th))
    d.polygon([R(-30 * k, 0), R(30 * k, 0), R(16 * k, -34 * k), R(26 * k, -44 * k), R(6 * k, -40 * k)], fill=(206, 32, 44, a8))
    px_, py_ = R(30 * k, -44 * k); d.ellipse((px_ - 8 * k, py_ - 8 * k, px_ + 8 * k, py_ + 8 * k), fill=(255, 255, 255, a8), outline=(225, 230, 238, a8))
    for q in range(7):
        bx, by = R(-28 * k + q * 9.3 * k, 1 * k); d.ellipse((bx - 7 * k, by - 7 * k, bx + 7 * k, by + 7 * k), fill=(255, 255, 255, a8), outline=(228, 232, 240, a8))


def sparkle(d, x, y, r, a8, col=(255, 200, 70)):
    d.polygon([(x, y - r), (x + 0.22 * r, y - 0.22 * r), (x + r, y), (x + 0.22 * r, y + 0.22 * r), (x, y + r), (x - 0.22 * r, y + 0.22 * r), (x - r, y), (x - 0.22 * r, y - 0.22 * r)], fill=col + (a8,))


def end_card(last, t):
    """round 12/13: the film's gag once more, on the card, cuter -- the last frame whites out to cream; snow falling;
    a round snow drift with only the hat's tip; a twitch (the false start); "뽀옥~" -- out it pops, eyes wide for a
    beat, then laughing with its arms up, sparkles and snow flying, bouncing twice on the drift; then the words"""
    img = Image.blend(last.convert("RGB"), Image.new("RGB", (W, H), CARD_BG), ease(t / 0.4)).convert("RGBA")
    L = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    a8 = int(255 * ease((t - 0.25) / 0.2)); k = 3.2 * SS; cx = CARD_CX * SS; my = MOUND_Y * SS
    r = np.random.default_rng(2)
    for q in range(40):                                                  # slow snowfall on the card
        x0 = r.uniform(0, W * SS); y0 = r.uniform(-200, H * SS); sp = r.uniform(60, 130) * SS; rr = r.uniform(3, 7) * SS
        y = (y0 + sp * t) % (H * SS); x = x0 + 18 * SS * math.sin(t * 1.3 + q)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(214, 224, 238, int(a8 * 0.7)))
    buried = 74 * k / SS * SS; rise, sq, face, arms, tilt = -buried, 0.0, 0, 0.0, 0.0
    tw = t - T_TWITCH
    if 0 <= tw < 0.28: rise += 10 * k * math.sin(math.pi * tw / 0.28) ** 1.5; tilt = 10 * math.sin(2 * math.pi * tw / 0.28)
    tp = t - T_POPC
    if tp >= 0:
        face = 1 if tp < 0.16 else 2; arms = min(1.0, max(0.0, (tp - 0.12) / 0.12))
        h1 = 40 * k                                                      # up, and two bounces on the drift's top
        if tp < 0.42: rise = -buried + (buried + h1) * math.sin(math.pi / 2 * min(tp / 0.18, 1.0)) - (h1 * max(0.0, (tp - 0.18) / 0.24) ** 2 if tp > 0.18 else 0)
        else:
            b = tp - 0.42; rise = 12 * k * abs(math.sin(math.pi * b / 0.26)) * math.exp(-b / 0.25)
        sq = (-0.22 * math.exp(-tp / 0.08) if tp < 0.3 else 0.0) + (0.18 * math.exp(-(tp - 0.42) / 0.06) if tp >= 0.42 else 0.0)
        tilt = 16 * math.exp(-tp / 0.3) * math.sin(2 * math.pi * tp / 0.35)
    ym = my - 34 * k - rise
    if a8 > 0:
        draw_mochi(d, cx, ym, k, a8, face, sq, arms, tilt)
        d.rectangle((0, my + 60 * SS, W * SS, my + 430 * SS), fill=CARD_BG + (a8,))           # the ground hides the body
        d.ellipse((cx - 300 * SS, my - 70 * SS, cx + 300 * SS, my + 80 * SS), fill=(255, 255, 255, a8))
        d.rectangle((cx - 296 * SS, my, cx + 296 * SS, my + 62 * SS), fill=(255, 255, 255, a8))
        d.ellipse((cx - 330 * SS, my + 44 * SS, cx + 330 * SS, my + 84 * SS), fill=(226, 234, 246, a8))   # a soft shadow
        d.rectangle((cx - 296 * SS, my + 40 * SS, cx + 296 * SS, my + 62 * SS), fill=(255, 255, 255, a8))
        for (sx_, sy_) in ((-180, -30), (150, -42), (230, 10)): sparkle(d, cx + sx_ * SS, my + sy_ * SS, 9 * SS, int(a8 * (0.5 + 0.5 * math.sin(t * 5 + sx_))), (190, 210, 240))
        if 0 <= tp < 1.0:                                                # the pop: sparkles and snow flying
            rr_ = np.random.default_rng(4)
            for q in range(18):
                an = rr_.uniform(math.radians(15), math.radians(165)); sp = rr_.uniform(300, 700) * SS
                px = cx + sp * math.cos(an) * tp; py = my - 50 * SS - sp * math.sin(an) * tp + 900 * SS * tp * tp; fade = max(0.0, 1 - tp)
                if q % 3 == 0: sparkle(d, px, py, 16 * SS * fade, int(a8 * fade))
                else: rr2 = rr_.uniform(6, 12) * SS * fade; d.ellipse((px - rr2, py - rr2, px + rr2, py + rr2), fill=(255, 255, 255, int(a8 * fade)), outline=(205, 215, 232, int(a8 * fade)))
    lay = L.resize((W, H), Image.LANCZOS); d2 = ImageDraw.Draw(lay)
    at = int(255 * ease((t - T_TEXT) / 0.3))
    if at > 0:
        b1, y = centered(d2, CARD_CX, MOUND_Y + 120, ["Made by code."], font(100), TAG_INK, at)
        b2, y = centered(d2, CARD_CX, y + 22, ["Every bell placed from", "the solved slide speed."], font(56, "Medium"), (70, 60, 64), at, 14)
        b3, y = centered(d2, CARD_CX, y + 40, ["github.com/beingcognitive/unreelcode"], font(42, "Medium"), URL_INK, at)
        for bb in b1 + b2 + b3: assert SAFE[0] <= bb[0] and bb[2] <= SAFE[2] and SAFE[1] <= bb[1] and bb[3] <= SAFE[3], bb
    return Image.alpha_composite(img, lay)


def card_sfx(x, sr, t_card0):
    """the card's sounds: the twitch's little crunch, the pop (music.py's snow burst)"""
    import music as M
    for tt, y in ((T_TWITCH + 0.02, M.soft_bloop(0.05, dur=0.09, f0=260, f1=420)), (T_POPC - 0.01, M.soft_bloop(0.32, dur=0.30))):   # "뽀옥~" only
        i = int((t_card0 + tt) * sr); y = y[:max(0, len(x) - i)]
        x[i:i + len(y), 0] += y * 32767 * 0.8; x[i:i + len(y), 1] += y * 32767 * 0.8
    return x


def main():
    fd = os.path.join(HERE, os.environ.get("FR_DIR", "out/prev_v10")); src = sorted(glob.glob(os.path.join(fd, "f_*.png")))
    tmp = os.path.join(fd, "capcomp"); os.makedirs(tmp, exist_ok=True)
    FZ_N = int(os.environ.get("FREEZE_N", 3))                          # v26: hold the jump's apex frame FZ_N more frames
    if FZ_N > 0:                                                       # (music.py moves every later sound as much)
        ia = int(round(RG.T_APEX * FPS)) + int(round(-RG.PRE * FPS)) * -1
        src = src[:ia + 1] + [src[ia]] * FZ_N + src[ia + 1:]
    CARD = os.environ.get("CARD", "0") == "1"
    n3d = len(src) if CARD else min(len(src), int(round(END_FILM * FPS)) + FZ_N); ncard = int(CARD_LEN * FPS) if CARD else 0; last = None
    for k in range(n3d + ncard):
        v = k / FPS
        if k < n3d:
            im = Image.open(src[k]).convert("RGB").resize((W, H), Image.LANCZOS)
            if GRADE or STRIKE_FX:
                arr = np.asarray(im, float)
                gw = grade_w(v) if GRADE else 0.0; fw = focus_w(v) if FOCUS else 0.0
                near = focus_map(v - RG.PRE) if (gw > 0 or fw > 0) and FOCUS else None
                if gw > 0:                                               # lift the shadows/mids, not the highlights
                    g_ = gw if near is None else gw * (0.30 + 0.70 * near)   # v27: mostly round the mochi
                    x_ = arr / 255; arr = 255 * (x_ ** (1 - 0.22 * g_) + 0.025 * g_ * (1 - x_))
                if fw > 0 and near is not None:                          # v27: a soft vignette that follows the mochi
                    arr = arr * (1 - 0.13 * fw * (1 - near))
                if STRIKE_FX: arr = strike_fx(arr, v - RG.PRE)
                im = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
            im = im.convert("RGBA"); last = im
            for c_ in CAPTIONS:
                al = fade(v, c_[0], c_[1])
                if al > 0: im = tag(im, c_[2], al, side=c_[3] if len(c_) > 3 else "left", y0=c_[4] if len(c_) > 4 else 300)
            if not CARD:
                if os.environ.get("SIGN2D", "0") == "1": im = hang_sign(im, v)   # v23: the sign is 3D now (scene.py)
                for t0_, lines_, y0_ in END_TAGS:
                    if v >= t0_: im = tag(im, lines_, min(1.0, (v - t0_) / 0.3), y0=y0_)
        else:
            im = end_card(last, (k - n3d) / FPS)
        im.convert("RGB").save(os.path.join(tmp, f"c_{k:04d}.png"))
    dur = (n3d + ncard) / FPS
    with wave.open(os.path.join(HERE, os.environ.get("AUDIO", "out/music_pop.wav"))) as w_:
        sr = w_.getframerate(); x = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).reshape(-1, 2).astype(float)
    n = int(dur * sr); x = x[:n] if len(x) >= n else np.concatenate([x, np.zeros((n - len(x), 2))])
    x = card_sfx(x.copy(), sr, n3d / FPS) if CARD else x.copy()
    nf = int((0.3 if CARD else 0.7) * sr); x[-nf:] *= np.linspace(1, 0, nf)[:, None]; x = np.clip(x, -32767, 32767)
    cut = os.path.join(fd, "cut.wav")
    with wave.open(cut, "wb") as w_: w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(sr); w_.writeframes(x.astype(np.int16).tobytes())
    out = os.path.join(HERE, os.environ.get("OUT", "out/prev_v10_cap.mp4"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "c_%04d.png"), "-i", cut,
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    print(out, f"{dur:.2f} s")


if __name__ == "__main__":
    main()
