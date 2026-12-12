"""The two little ninja helpers (director, 8 Dec: on "D G G G / A B B B" the 2nd and 3rd repeated note is played by
helpers that pop out of the tree; "cuteness comes from how they move -- like ninjas, 샤샥").

DISPLAY (hand-made motion), per helper strike: peek out of the boughs (pop + anticipation squash), leap out on an arc
(stretched along the motion), slash the bauble with a tiny candy cane exactly on the note, front-flip back into the
boughs and vanish in a puff. The slash's tip path is what strike.py uses: the bauble is hung on it so first contact is
at the note, and the hit, swing and light are simulated like every other bauble. Pure numpy (strike.py + scene.py).
"""
import os, math
import numpy as np

import score as S

CANE_LEN = 0.26                       # the helpers' tiny candy-cane "katana"
DEEP = float(os.environ.get("DEEP", 0.15))   # their baubles hang a little toward the tree from the mochi's cane tip ...
LIFT = float(os.environ.get("LIFT", 0.30))   # ... and this much ABOVE it (out of the recoiling cane's reach, same depth on screen)
HOME = 0.95                                  # the helpers hide this far further in, in the boughs
RISE = (LIFT, LIFT + float(os.environ.get("RISE1", 0.20)))   # helper 1's bauble hangs higher (G2 and G3 are only ~0.5 m apart)
T_PEEK, T_LAUNCH, T_LAND = 0.42, 0.20, 0.34          # s before / after the note
HAND = np.array([0.0, 0.0, 0.02])


def helper_notes(which=os.environ.get("HELPERS", "none")):      # director, 8 Dec: helpers on hold (mochi alone first)
    """note index -> helper (0, 1): in an A section's 1st and 2nd bars, the 2nd and 3rd notes ("-mas tree")"""
    out = {}
    if which == "none": return out
    parts = sorted({n["part"] for n in S.NOTES if n["sec"] == "v1"})
    for part in parts[:1] if which == "first" else parts:
        sec = [n for n in S.NOTES if n["part"] == part]
        if sec[0]["name"] != "D4": continue                               # an A section (starts on the D pickup)
        for bar in (1, 2):
            bn = [n for n in sec if n["bar"] == bar]
            out[bn[1]["i"]] = 0; out[bn[2]["i"]] = 1
    return out


def _bez(a, c, b, u): return (1 - u) ** 2 * a + 2 * (1 - u) * u * c + u * u * b


def _ease(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)


def pose(t, X, f, tr, tn):
    """the helper at time t for a strike at tn near X (f: forward, tr: toward the tree, both level unit vectors).
    Returns None (hidden) or dict(pos, vel, scale (along vel, across), spin (rad about tr), cane (unit dir), tip, face, puff)"""
    z = np.array([0, 0, 1.0])
    H0 = X + tr * HOME + z * 0.10                          # home: in the boughs
    H = H0 - tr * 0.10                                     # where the peek leans out to (the leap starts here)
    Sp = X + z * 0.36 - f * 0.14 + tr * 0.06                # the strike: above and behind the bauble
    Lp = X + tr * (HOME + 0.05) - f * 0.02 - z * 0.02     # landing: back in the boughs
    TH1, TH2 = math.radians(131), math.radians(-33)        # the chop, in the (forward, up) plane: up-back -> over -> down-forward
    def blade(t_):
        th = TH1 + (TH2 - TH1) * _ease((t_ - (tn - 0.10)) / 0.20); return f * math.cos(th) + z * math.sin(th)
    raised = blade(tn - 1.0); down = blade(tn + 1.0)
    tp, tl, te = tn - T_PEEK, tn - T_LAUNCH, tn + T_LAND
    if t < tp or t > te + 0.12: return None
    face = 0; puff = None; spin = 0.0
    if t < tl:                                              # peek: pop out (0.08 s), look, crouch (anticipation)
        u = (t - tp) / (tl - tp); pop = min(1.0, (t - tp) / 0.08)
        pos = H0 + (H - H0) * _ease(u * 2); vel = -tr
        crouch = max(0.0, (u - 0.65) / 0.35)
        sc = (pop * (1 - 0.25 * crouch), pop * (1 + 0.15 * crouch)); cane = raised
    elif t < tn:                                            # the leap: fast, stretched along the motion
        u0 = (t - tl) / (tn - tl); u = 1 - (1 - u0) ** 2; C = (H + Sp) / 2 + z * 0.28      # eases to a stop at the strike
        pos = _bez(H, C, Sp, u); vel = (2 * (1 - u) * (C - H) + 2 * u * (Sp - C)) * 2 * (1 - u0) / (tn - tl)
        k = min(1.0, np.linalg.norm(vel) / 6.0); sc = (1 + 0.45 * k, 1 - 0.18 * k)
        cane = blade(t)
        if t < tl + 0.05: puff = (H, (t - tl) / 0.05)
    elif t <= te:                                           # after the hit: a front flip back into the boughs
        u = (t - tn) / (te - tn); C = (Sp + Lp) / 2 + z * 0.22
        pos = _bez(Sp, C, Lp, u); vel = (2 * (1 - u) * (C - Sp) + 2 * u * (Lp - C)) / (te - tn)
        spin = -2 * math.pi * _ease(u * 1.1); face = 1
        hit = max(0.0, 1 - (t - tn) / 0.06)                 # the squash of the hit, then round again
        sc = (1 - 0.2 * hit, 1 + 0.12 * hit)
        cane = blade(t)
        if u > 0.85: s_ = max(0.0, 1 - (u - 0.85) / 0.15); sc = (sc[0] * s_, sc[1] * s_)
    else:                                                   # gone; the puff where it dived in
        return dict(pos=Lp, vel=-tr, scale=(0.0, 0.0), spin=0.0, cane=down, tip=Lp, face=1, puff=(Lp, (t - te) / 0.12))
    tip = pos + HAND + cane * CANE_LEN
    return dict(pos=pos, vel=vel, scale=sc, spin=spin, cane=cane, tip=tip, face=face, puff=puff)
