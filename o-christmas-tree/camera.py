"""The film's camera (director, 8 Dec: "박진감 넘치게" -- push-ins, pull-outs, zooms). DISPLAY. Pure numpy.

(v1 with holds, whips and a cut: camera_v1_cuts.py.) Old notes on v1 follow.
A shot is either RIDE (relative to the sled: behind, out (away from the tree, level), up (world z), look-ahead,
look-left, look-up, lens mm) or WORLD (pos, look, lens). KEYS are (time, shot, ease into it from the previous key):
  smooth  -- smoothstep            whip -- a fast whip (most of the move in the middle 30 %)
  cut     -- jumps at the key      in / out -- ease-in / ease-out only
Two RIDE shots blend in their parameters (so a move from behind to in front swings round the outside: an orbit);
otherwise positions and look points blend in world space. Lens blends in log space (a zoom). In verse 2 a small
handheld shake is added.

Beats (film time; score.py + ride.json): verse 1 lines at 0.5 / 6.5 / 12.5 (B, "Not only green") / 18.5; the slide
steepens at 23.5; verse 2 at 24.3 (180 bpm) / 28.3 (B) / 32.3 (last line, broadening from 34.5); last note 36.27.

    python camera.py          checks every frame for the camera inside the tree's foliage or the slide's wall
"""
import os, math
import numpy as np

import rig as RG
import solve as SV

# ONE CONTINUOUS TAKE (director, 9 Dec: "완벽한 원테이크", no stops, no cuts, zooms in and out without a break,
# "속도감이 잘 느껴지는 화려한 카메라워크"). The camera is a C1 spline (Catmull-Rom, non-uniform times) through KEYS; no two
# consecutive keys are equal, so it never stops. Per key:
#   th   -- orbit angle round the sled, level, from straight behind (0) over the outside (90) to straight in front (180)
#   d, h -- distance (level) and height above the sled's contact point
#   la, ll, lu -- the look point: ahead, toward the tree (level), up
#   lens -- mm (blended in log space: zooms)      roll -- deg, the horizon tilts with the bank (verse 2)
#   a    -- 0..1: the look point moves to the tree's middle and "outside" to radially outward (the final reveal)
KEY_FIELDS = ("t", "th", "d", "h", "la", "ll", "lu", "lens", "roll", "a")
KEYS = [
    # verse 1, line 1: side on (the cane, the bauble, the light, the face), drifting forward and in
    (0.0,   102, 1.25, 1.30, 0.50, 0.40, 0.60, 24, 0, 0),
    (2.5,   112, 1.15, 1.15, 0.45, 0.35, 0.58, 27, 0, 0),
    (5.0,   148, 1.20, 0.85, 0.10, 0.10, 0.45, 36, 0, 0),        # round to the front: the laugh, close
    # "branches" held: the crane rises while swinging back over the outside; the spiral opens below
    (6.8,   118, 2.60, 3.60, 1.50, 0.20, -0.50, 20, 0, 0),
    (8.8,    62, 2.70, 4.30, 2.60, 0.20, -1.20, 17, 0, 0),
    (10.6,   26, 2.00, 1.65, 2.60, 0.30, 0.60, 20, 0, 0),       # down into the chase: the baubles ahead
    (12.4,  148, 1.80, 1.20, 0.00, 0.20, 0.55, 22, 0, 0),       # a fast orbit round the outside to the front
    # B ("Not only green"): out over the drop (zoom out), then a long zoom in while drifting
    (14.5,   96, 5.00, 2.00, 0.60, 0.00, 0.35, 24, 0, 0),
    (16.6,   84, 5.20, 2.60, 0.60, 0.00, 0.35, 64, 0, 0),
    (18.6,  100, 1.40, 1.20, 0.50, 0.40, 0.60, 24, 0, 0),       # rush back in, side on
    (21.0,   60, 1.60, 1.30, 1.50, 0.35, 0.60, 21, 0, 0),
    (22.8,   20, 1.90, 1.45, 2.60, 0.30, 0.70, 20, 0, 0),       # the chase
    (24.3,   10, 5.20, 2.40, 0.00, 0.00, 0.35, 50, 0, 0),       # the slide steepens: dolly zoom (pull back, zoom in)
    # verse 2, 180 bpm: swoop in low and wide in front, the horizon tilting with the bank
    (25.4,  120, 1.30, 0.65, 0.40, 0.15, 0.50, 17, 12, 0),
    (26.8,  165, 1.20, 0.60, 0.30, 0.15, 0.50, 16, -8, 0),
    (28.3,  100, 1.10, 1.00, 0.70, 0.40, 0.55, 18, 6, 0),       # side on: the strikes streaming past
    (29.6,   62, 1.70, 3.00, 2.20, 0.40, -2.00, 15, 0, 0),      # rise: down the vortex
    (30.9,   48, 1.60, 3.20, 2.20, 0.30, -2.40, 15, 0, 0),
    (31.9,   45, 1.50, 1.00, 2.50, 0.25, 0.55, 18, -10, 0),     # drop to the low chase
    (33.2,  135, 1.70, 1.20, 0.00, 0.20, 0.55, 22, 0, 0),       # orbit to the face
    (34.8,  142, 2.30, 1.45, 0.00, 0.15, 0.45, 32, 0, 0),
    (36.27, 125, 2.90, 1.80, 0.00, 0.15, 0.40, 42, 0, 0),       # the last note: the face (outside the tree's skirt)
    # the star lights; along the run-out, round to the front: the kicker, the flight ("붕~"), the plop in the drift ("푹")
    (37.3,  150, 4.00, 1.30, 0.00, 0.10, 0.45, 30, 0, 0),
    (37.98, 166, 5.50, 0.90, 0.00, 0.00, 0.50, 30, 0, 0),       # the apex, from low in front: the tree behind
    (38.65, 174, 4.80, 0.80, 0.00, 0.00, 0.35, 34, 0, 0.05),     # the plop, toward the camera
    (39.9,  177, 9.00, 2.00, 0.00, 0.00, 0.40, 28, 0, 0.45),     # pull back and up: the mochi in the snow, the tree
    (41.6,  178, 16.0, 3.50, 0.00, 0.00, 0.50, 22, 0, 0.80),
    (43.6,  178, 22.0, 4.50, 0.00, 0.00, 0.50, 20, 0, 0.90),
]
# ACTION (director, 9 Dec: "액션영화 수준까지"): the same one take (spline, never stops), pushed: close near-miss passes,
# snap zooms, two full barrel rolls (the crane over the spiral; spinning down the vortex in verse 2), a harder dolly
# zoom, an ultra-low 14 mm swoop at the 180 turn, faster orbits. CAMV=action selects it; the smooth take stays default.
KEYS_ACTION = [
    (0.0,    70, 0.75, 1.15, 0.90, 0.45, 0.95, 40, -8, 0),      # tight behind on the first bell: the strike, big
    (0.6,   110, 0.95, 1.05, 0.50, 0.35, 0.80, 30, 4, 0),       # swing round as it rings
    (1.6,   150, 1.00, 0.75, 0.10, 0.10, 0.45, 26, 0, 0),       # the face
    (2.8,   100, 0.80, 1.35, 1.20, 0.40, 0.90, 20, -10, 0),     # skim alongside the bells
    (4.4,    30, 1.00, 1.20, 2.50, 0.30, 0.70, 16, 6, 0),       # low behind, wide
    (5.6,   150, 1.20, 0.90, 0.00, 0.10, 0.45, 45, 0, 0),       # whip-orbit to the front, punch in
    (7.0,   120, 3.00, 4.50, 1.20, 0.20, -0.80, 18, 180, 0),    # crane up -- half a barrel roll
    (8.6,    60, 2.80, 4.80, 2.60, 0.20, -1.60, 16, 360, 0),    # ... the full roll; the spiral below
    (10.0,   15, 1.30, 1.00, 2.60, 0.30, 0.60, 16, 360, 0),     # dive to the chase
    (11.2,   95, 0.85, 1.30, 1.00, 0.40, 0.85, 22, 352, 0),     # side skim
    (12.4,  160, 1.60, 0.80, 0.00, 0.20, 0.50, 24, 360, 0),
    (13.6,   98, 6.00, 2.20, 0.60, 0.00, 0.35, 20, 360, 0),     # rip out over the drop
    (15.4,   80, 6.50, 3.00, 0.60, 0.00, 0.35, 85, 365, 0),     # snap zoom in (85 mm)
    (16.6,   95, 6.00, 2.20, 0.60, 0.00, 0.35, 24, 358, 0),     # ... and out
    (18.2,  105, 1.10, 1.15, 0.60, 0.40, 0.70, 20, 360, 0),     # rush back in
    (19.8,   40, 0.90, 0.80, 2.00, 0.30, 0.60, 15, 352, 0),
    (21.3,  140, 1.20, 0.70, 0.20, 0.15, 0.50, 18, 368, 0),
    (22.8,   20, 1.80, 1.50, 2.60, 0.30, 0.70, 18, 360, 0),
    (24.3,    5, 6.50, 2.60, 0.00, 0.00, 0.35, 80, 360, 0),     # the hardest dolly zoom
    (25.2,  130, 1.10, 0.55, 0.40, 0.15, 0.50, 14, 375, 0),     # 180 bpm: swoop in front, ultra-low, 14 mm
    (26.3,  170, 1.00, 0.55, 0.30, 0.15, 0.50, 14, 345, 0),
    (27.4,  100, 0.85, 1.10, 0.90, 0.40, 0.75, 16, 370, 0),     # side skim at speed
    (28.4,   35, 1.50, 3.20, 2.40, 0.30, -2.20, 14, 450, 0),    # rise into the vortex, rolling ...
    (29.8,   72, 1.90, 3.40, 2.40, 0.30, -2.60, 14, 630, 0),
    (31.0,   38, 1.40, 0.90, 2.60, 0.25, 0.60, 15, 720, 0),     # ... the second full roll, down to the low chase
    (32.2,  120, 1.00, 0.65, 0.50, 0.20, 0.55, 16, 730, 0),
    (33.4,  146, 1.40, 0.75, 0.00, 0.15, 0.45, 20, 712, 0),
    (34.8,  130, 2.30, 1.30, 0.00, 0.15, 0.45, 30, 720, 0),
] + [(k[0], *k[1:8], k[8] + 720, k[9]) for k in KEYS if k[0] >= 36.0]
KEYS_SMOOTH = KEYS
# MIX (director, 9 Dec, after the 22-reviewer panel: "2절에서 빨라지면서 다이나믹을 넣는게 좋을 것 같아서, 네 추천대로"):
# ACTION's opening (tight on the first bell, the face big), SMOOTH's level verse 1 (no barrel roll: the establishing
# crane stays readable), ACTION's hardest dolly zoom + 14 mm swoop for the 180 bpm turn, ONE barrel roll down the
# vortex (pulled in closer than either preview), then the last line and the last note re-keyed so no bough crosses the
# face (the panel's top finding; scene.py --los checks it). Rolls of 360 = level.
# the end frame (director, round 4: "아래쪽 흰부분은 바닥으로 붙이면 트리 전체가 더 잘 보이겠지?"): solved by end_frame.py --
# the star at the top, the snow a strip at the foot, the mochi just above it (t, th, d, h, la, ll, lu, lens, roll, a)
END_KEY = (45.1, 172, 11.5, 5.00, 0.00, 0.00, 0.50, 17, 360, 0.90)   # round 16 (the landing moved): star 0.86, mochi -0.77, tree foot -0.59
HOLD_TH = float(os.environ.get("HOLD_TH", {"rocket": 140, "astra2": 125}.get(RG.JUMPSTYLE, 160)))  # round 17: 160 -> 140 (the run-out berm sat behind the pause)
POP_HOLD = float(os.environ.get("POP_HOLD", 0.10))   # 17g (director: "cane 들고 zoom out 직전에 0.1초 정도 더 pause ...
                                                    # 귀요미 얼굴 좀 더 보고 싶어서"): the pull-out starts 0.1 s later
def HOLD_KEY(t): return (t, HOLD_TH, 2.40, 0.72, 0.00, 0.00, 0.44, 50, 360, 0.0)


KEYS_MIX = [
    # round 4, the pre-roll (rig.PRE, story t < 0): side on, a little behind -- the mochi in the slide, the sled ahead;
    # the hop ("호잇!") and the landing kick-off, swinging in behind for the first bell
    (-RG.PRE, 84, 1.95, 1.60, -0.45, 0.30, 0.35, 25, 0, 0),      # from above the outer rim: looking down into the slide
    (-0.32,  80, 1.30, 1.35, 0.20, 0.20, 0.45, 28, -3, 0),      # the landing in the seat
    # round 8 (director: "처음에 뽀옥 들어올 때 카메라 밖으로 나가지 않게"): the first bell shot pulled back a little so the
    # mochi (just landed) and the first 4 bells share the frame (k0 search; the framing assist is on from frame 0)
    (0.0,    70, 1.35, 1.20, 0.80, 0.40, 0.75, 34, -6, 0),
    (0.6,   110, 1.35, 1.05, 0.50, 0.35, 0.70, 30, 4, 0),
    (1.6,   150, 1.00, 0.75, 0.10, 0.25, 0.50, 26, 0, 0),       # the face (look a touch toward the bell: it was cut off)
    (2.8,   100, 0.80, 1.35, 1.20, 0.40, 0.90, 20, -6, 0),      # skim alongside the bells
] + [k for k in KEYS_SMOOTH if 5.0 <= k[0] <= 12.4] + [
    # round 9 (director: 16-22 s "약간 지루함" -> "A+D"): ACTION's B-section rhythm -- rip out over the drop, a snap zoom in
    # and out, rush back in side on, a low 15 mm skim, a whip round to the face (rolls -360: ACTION had rolled once already)
] + [(k[0], *k[1:8], k[8] - 360, k[9]) for k in KEYS_ACTION if 13.5 <= k[0] <= 21.4 and k[0] != 19.8] + [
    # round 14: ACTION's low skim from BEHIND at 19.8 reversed the swing right after the hat gag's 3/4 front (the scan:
    # a stall in the turn at film 19.8 s); the low 15 mm skim now runs in FRONT, later, so the swing never reverses
    (20.3,  155, 0.95, 0.55, 0.40, 0.25, 0.50, 15, -6, 0),
] + [          # SMOOTH: verse 1, level
    # round 4 (director: 22-23 s "약간 지루함"): round to the front, low -- the laughing face and the bells streaming at
    # us -- then whip back over the outside as the mochi tucks in for the drop, into the dolly zoom
    (22.35, 150, 1.40, 0.70, 0.30, 0.20, 0.50, 20, 0, 0),
    (23.45,  35, 1.70, 1.60, 2.20, 0.30, 0.50, 17, 0, 0),
    (24.3,    5, 6.50, 2.60, 0.00, 0.00, 0.35, 80, 0, 0),       # ACTION: the hardest dolly zoom
    (25.2,  130, 1.10, 0.55, 0.40, 0.15, 0.50, 14, 15, 0),      # 180 bpm: the ultra-low 14 mm swoop
    (26.3,  170, 1.00, 0.55, 0.30, 0.15, 0.50, 14, -15, 0),
    (27.4,  100, 0.85, 1.10, 0.90, 0.40, 0.75, 16, 10, 0),      # side skim
    (28.4,   40, 1.30, 2.40, 2.30, 0.30, -1.60, 15, 70, 0),     # the one barrel roll, down the vortex (closer)
    (29.7,   72, 1.60, 2.60, 2.30, 0.30, -1.90, 15, 230, 0),
    (31.0,   38, 1.30, 0.90, 2.60, 0.25, 0.60, 16, 360, 0),
    (32.2,  120, 1.00, 0.65, 0.50, 0.20, 0.55, 17, 366, 0),
    (33.4,  146, 1.40, 0.75, 0.40, 0.15, 0.45, 20, 356, 0),
    (34.8,  140, 1.50, 0.90, 0.60, 0.15, 0.45, 23, 360, 0),     # the last line: stay inside the bough line, close
    (36.27, 145, 1.60, 0.95, 0.40, 0.15, 0.45, 25, 360, 0),     # the last note: face + bell clear (look ahead + wider:
                                                                # the bells were struck just past the right edge, 9 Dec)
    (37.3,  150, 4.00, 1.30, 0.00, 0.10, 0.45, 30, 360, 0),     # along the run-out to the front
    # round 4 (director: "점프하면서 파묻혔다가 뽁 나올 때에도 좀 더 클로즈업이 과감하게 ... 00:38부터"): from the apex a
    # long lens close on the mochi -- the flight, the plop, the long pause on the hat's tip (pushing in), the pop --
    # then a fast pull-out to the whole tree as the lights run down
    # round 12: the apex of the bigger jump -- low (below the sled), a 3/4 front, 55 mm: the face against the sky
    (RG.T_APEX, 122, 2.10, 0.30, 0.00, 0.00, 0.30, 52, 360, 0),   # round 14: at face height, more to the side -- the
                                                                  # sled's curled bow passes below the face (it hid the mouth)
    # round 5 (director: "파묻히고 난 다음에는 더 줌인 들어갈 필요 없어. 이 상태에서 화면 중앙 그대로 다시 뽀옥 나온 다음에
    # 줌아웃 ... 귀요미를 잘 살린 앵글"): push in to the plop, then the camera is LOCKED (four equal keys = an exact
    # hold) -- a 3/4 front view at the mochi's eye level; the buried hat tip and the popped face both at the frame's
    # centre (hold.py search: popped mochi ~43 % of the frame height) -- until 0.55 s after the pop; then out
    HOLD_KEY(RG.T_LAND), HOLD_KEY(RG.T_LAND + 0.10), HOLD_KEY(RG.T_POP + 0.45 + POP_HOLD), HOLD_KEY(RG.T_POP + 0.55 + POP_HOLD),
    # round 14: an easing key -- the pull-out starts gently (the scan: the turn rate jumped 6 -> 23 deg/s at film 43.3)
    (RG.T_POP + 0.85 + POP_HOLD,) + tuple(a_ + 0.10 * (b_ - a_) for a_, b_ in zip(HOLD_KEY(0)[1:], (170, 4.50, 1.10, 0.00, 0.00, 0.45, 32, 360, 0.20))),
    (RG.T_POP + 1.30 + POP_HOLD, 170, 4.50, 1.10, 0.00, 0.00, 0.45, 32, 360, 0.20),
    (RG.T_POP + 2.30 + POP_HOLD, 175, 8.50, 2.40, 0.00, 0.00, 0.45, 22, 360, 0.60),
] + [(RG.T_END,) + END_KEY[1:]]                                  # the whole tree, the ground at the frame's foot
# round 13 (director: the hat gag "너무 사이드에서 지나가서 잘 안보임"): swing round to a 3/4 front for the hat's flight
# (18.79-19.25) -- the face, the jolt, and the hat flipping above -- before the low skim
CAM1320 = os.environ.get("CAM1320", "v23")           # v24 (director: 13-20 s "줌아웃줌인이 두번 ... 어지러운"): A = no
_K1320 = {"A": {15.4: (80, 6.5, 3.0, 0.6, 0.0, 0.35, 24, 5, 0)},  # telephoto punch (one out, one in); B = stay close
          "B": {13.6: (100, 2.5, 1.35, 0.6, 0.1, 0.45, 22, 0, 0), 15.4: (85, 2.7, 1.45, 0.6, 0.1, 0.45, 24, 3, 0),
                16.6: (95, 2.5, 1.35, 0.6, 0.15, 0.5, 22, -2, 0)},       # (a low side chase, no wide)
          "C": {13.6: (95, 4.6, 2.0, 0.6, 0.0, 0.35, 21, 2, 0), 15.4: (82, 7.2, 3.0, 0.6, 0.0, 0.35, 23, 4, 0),
                16.6: (95, 5.2, 2.5, 0.6, 0.0, 0.35, 22, -2, 0)}}        # director: ONE big breath, same amplitude
CAM1320 = os.environ.get("CAM1320", "v23")
if CAM1320 in _K1320:
    KEYS_MIX = [((k[0],) + _K1320[CAM1320][k[0]]) if k[0] in _K1320[CAM1320] else k for k in KEYS_MIX]
if os.environ.get("HATGAG", "v1") != "v2":                     # (v2 moves the gag to verse 2's first note: no 19.0 key)
    KEYS_MIX = KEYS_MIX + [(19.5, 132, 1.30, 1.05, 0.30, 0.25, 0.80, 22, 0, 0)]     # 17e: with the gag, 19.0 -> 19.5
KEYS_MIX = sorted(KEYS_MIX, key=lambda k: k[0])          # round 15: ALWAYS in time order -- unsorted (v14b) the spline
assert all(a[0] < b[0] for a, b in zip(KEYS_MIX, KEYS_MIX[1:]))   # jumped at film 22.07 s (a cut in the one take)
CAMV = os.environ.get("CAMV", "mix")
KEYS = {"action": KEYS_ACTION, "smooth": KEYS_SMOOTH}.get(CAMV, KEYS_MIX)


_TM = np.array([0.0, 0.0, 26.0])
_LD = RG.FLIGHT[-1, 1:4] if RG.FLIGHT is not None else _TM
TREE_MID = _LD + (_TM - _LD) * 0.55 + np.array([0, 0, 0.0])     # the end's look point: between the mochi in the snow and the tree
SHAKE = (24.6, 34.5)                              # verse 2: a light handheld shake on top
SHAKE_AMP = {"action": 0.045, "smooth": 0.02}.get(CAMV, 0.03)
KICKS = [(RG.RJ["t_notes"][-1], 0.035), (RG.T_LAND, 0.06)] if RG.T_LAND else []   # a jolt on the last note and the plop


def _spline(t):
    """Catmull-Rom (non-uniform, Barry-Goldman) through KEYS at t; lens in log space"""
    T = np.array([k[0] for k in KEYS]); V = np.array([k[1:] for k in KEYS], float); V[:, 6] = np.log(V[:, 6])
    t = min(max(t, T[0]), T[-1]); i = int(np.searchsorted(T, t, side="right") - 1); i = min(i, len(T) - 2)
    i0, i1, i2, i3 = max(i - 1, 0), i, i + 1, min(i + 2, len(T) - 1)
    t0, t1, t2, t3 = T[i0], T[i1], T[i2], T[i3]
    p0, p1, p2, p3 = V[i0], V[i1], V[i2], V[i3]
    if i0 == i1: t0 = t1 - (t2 - t1); p0 = p1 - (p2 - p1)
    if i3 == i2: t3 = t2 + (t2 - t1); p3 = p2 + (p2 - p1)
    A1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
    A2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
    A3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
    B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
    B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
    out = (t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2
    out[6] = math.exp(out[6]); return dict(zip(KEY_FIELDS[1:], out))


# round 14 (director: "카메라 움직임이 discreet하게 바뀌는 구간이 있는지"): the scan found one -- at film 37.1 s the view's turn
# rate fell 78 -> 34 deg/s in one frame, on the keyed path itself. Cause: the slide's curvature steps 0.08 -> 0 /m where
# the spiral meets the straight run-out (just after the last note), so the sled's HEADING stops turning at once, and the
# camera rides in the sled's (level) heading. Around that junction the camera now follows a smoothed heading (Gaussian,
# sigma 0.15 s), blended in and out over 0.2 s; the sled's position is unchanged.
# (the same at the pre-roll's end, story 0: the straight start meets the spiral -- the heading's turn rate stepped 0 ->
# ~27 deg/s; the scan's other find, at film 0.8 s)
_g = np.exp(-0.5 * (np.arange(-120, 121) / (0.15 * 240)) ** 2); _g /= _g.sum()
_HWS = []
for _w0, _w1 in ((-0.45, 0.45), (35.75, 36.95)):
    _ht = np.arange(_w0 - 0.6, _w1 + 0.6, 1 / 240.0)
    _hy = np.unwrap([math.atan2(*(lambda F: (F[1], F[0]))(RG.sled_pose(x)[1][:, 0])) for x in _ht])
    _HWS.append((_w0, _w1, _ht, _hy, np.convolve(np.pad(_hy, 120, mode="edge"), _g, mode="valid")))


def _heading(t, F):
    for w0, w1, ht, hy, hys in _HWS:
        if w0 < t < w1:
            w = min(1.0, (t - w0) / 0.2, (w1 - t) / 0.2); w = w * w * (3 - 2 * w)
            y = float(np.interp(t, ht, hy)) * (1 - w) + float(np.interp(t, ht, hys)) * w
            return np.array([math.cos(y), math.sin(y), 0.0])
    return F


def _base(t):
    """the keyed camera (no assist, shake or jolt): position, look point, lens, roll"""
    k = _spline(t); s, v = RG.state(t); o, R = RG.sled_pose(t)
    z = np.array([0, 0, 1.0]); F = R[:, 0] - (R[:, 0] @ z) * z; F /= np.linalg.norm(F)
    F = _heading(t, F); L = np.cross(z, F); L /= np.linalg.norm(L)
    a = min(max(k["a"], 0.0), 1.0)
    rad = np.array([o[0], o[1], 0.0]); rad /= np.linalg.norm(rad)            # radially outward from the tree
    out = -L * (1 - a) + rad * a; out /= np.linalg.norm(out); back = -F
    th = math.radians(min(max(k["th"], 0.0), 178.0))                        # never round the tree's side
    pos = o + k["d"] * (back * math.cos(th) + out * math.sin(th)) + z * k["h"]
    look = (o + F * k["la"] + L * k["ll"] + z * k["lu"]) * (1 - a) + TREE_MID * a
    return pos, look, k["lens"], k["roll"]


# FRAMING ASSIST (director, 9 Dec: "주인공이 … 카메라 바깥으로 너무 자주 나가면 안될 것 같아", 11 s and 32 s; and the
# strikes read as "just passing" -- in the last line every bell was hit just past the right edge). Like an operator
# keeping the subject in frame: the keyed camera's POSITION is untouched (so the tree check and --los still hold); only
# its aim turns, minimally, to keep the mochi inside a safe box, and, from 0.25 s before to 0.12 s after each hit, the
# struck bell too; if both cannot fit it zooms out a little. Solved per frame, then smoothed (no jitter). Off for the
# opening (to 0.8 s: the tight first bell, approved). Screen units: y -1..1 (bottom..top), x -9/16..9/16.
ASSIST = os.environ.get("ASSIST", "1") != "0"
BOX_M = (-0.40, 0.34, -0.52, 0.72)        # the mochi: x0, x1, y0, y1 (right edge and bottom kept clear of the Reels UI)
BOX_B = (-0.48, 0.44, -0.72, 0.86)        # a struck bell
_SUB_FPS = 30.0


def _cam_basis(pos, look, roll):
    d = look - pos; d = d / np.linalg.norm(d); z = np.array([0, 0, 1.0])
    rt = np.cross(d, z); rt /= np.linalg.norm(rt); up = np.cross(rt, d)
    a = math.radians(roll); return d, rt * math.cos(a) + up * math.sin(a), up * math.cos(a) - rt * math.sin(a)


def _screen(pos, d, rt, up, k, p):
    q = p - pos; dz = q @ d
    return None if dz < 0.05 else np.array([(q @ rt) / dz * k, (q @ up) / dz * k])


def _assist_table():
    B = RG.placed(); TC = np.load(os.path.join(RG.HERE, f"out/strike{RG.TAG}.npz"))["t_contact"]
    C = np.array([b["c"] for b in B])
    n = int((RG.T_END + RG.PRE + 0.2) * _SUB_FPS); ts = np.arange(n) / _SUB_FPS - RG.PRE; cx = np.zeros(n); cy = np.zeros(n); zm = np.ones(n)
    for i, t in enumerate(ts):
        wm = min(1.0, max((RG.T_LAND - t) / 0.2, 0.0))
        if RG.JUMPSTYLE == "rocket": wm = min(wm, max((RG.T_LIP - 0.40 - t) / 0.3, 0.0))   # round 17: the rocket camera rules      # round 8: on from frame 0 (the hop-in must stay in frame)       # off from the plop: the locked
                                                                                           # end frame rules (round 4)
        if wm <= 0: continue
        pos, look, lens, roll = _base(t); d, rt, up = _cam_basis(pos, look, roll); k = lens / 18.0
        o, R = RG.sled_pose(t); subs = []
        sm = _screen(pos, d, rt, up, k, o + R @ (RG.MOCHI_C + RG.hop_offset(t)))
        if sm is not None: subs.append((sm, BOX_M, 4.0 * wm))            # the mochi first
        for j in np.nonzero((t - TC > -0.25) & (t - TC < 0.12))[0]:
            u = t - TC[j]; w = min((u + 0.25) / 0.10, 1.0, (0.12 - u) / 0.05); w = w * w * (3 - 2 * w)
            sb = _screen(pos, d, rt, up, k, C[j])
            if sb is None or np.abs(sb).max() > 1.6: continue                     # out of reach of a small turn: let it go
            subs.append((sb, BOX_B, 1.0 * w * wm))
        if not subs: continue
        c = []
        for ax in (0, 1):            # the aim shift: weighted least squares onto each subject's feasible interval
            lo = [(s[ax] - bx[2 * ax + 1], s[ax] - bx[2 * ax], w) for s, bx, w in subs]
            grid = np.linspace(-2.0, 2.0, 801)
            cost = sum(w * (np.maximum(a_ - grid, 0) ** 2 + np.maximum(grid - b_, 0) ** 2) for a_, b_, w in lo)
            c.append(float(np.clip(grid[int(np.argmin(cost + 1e-4 * grid ** 2))], -0.45, 0.45)))   # a small turn only
        cx[i], cy[i] = c
        z_ = 1.0                     # zoom out if a subject is still outside after the shift (a bell: a little only)
        for s, bx, w in subs:
            for ax in (0, 1):
                u = s[ax] - c[ax]; lim = bx[2 * ax + 1] if u > 0 else bx[2 * ax]
                if abs(u) > 1e-6 and u / lim > 1.0: z_ = min(z_, max(lim / u, 0.75 if bx is BOX_M else 0.90))
        zm[i] = z_
    g = np.exp(-0.5 * (np.arange(-12, 13) / (0.16 * _SUB_FPS)) ** 2); g /= g.sum()
    pad = lambda a: np.convolve(np.pad(a, 12, mode="edge"), g, mode="valid")
    zmin = np.array([zm[max(0, i - 6):i + 7].min() for i in range(n)])          # hold a zoom-out over +-0.2 s, then ease
    return ts, pad(cx), pad(cy), pad(zmin)


_AT = _assist_table() if ASSIST else None


_LANDCAM = None


# round 17 (the 13333 review: 22 of 22 -- "the camera rides the sled, so no arc reads"): the ROCKET camera. From
# JC_A before the lip the camera lets go of the sled and is world-anchored on the pause shot's own azimuth: low at the
# lip (the mochi enters low in the frame), rising LATE behind the climb (so the mochi travels up the frame, growing),
# arriving at the pause framing lifted to the apex ("엘리베이터": the hold shot + the apex-minus-landing offset) just
# after the stop; locked through the hang; on the drop it stays frozen JC_FREEZE s (the mochi falls out of a still
# frame: "뚝"), then cranes straight down into the locked pause shot, landing on it JC_SETTLE s after the plop.
JC = RG.JUMPSTYLE == "rocket"
JC_A, JC_FREEZE, JC_SETTLE = 0.40, 0.10, 0.30
_JC = None


def _mochi(t):
    o, R = RG.sled_pose(t); return o + R @ RG.MOCHI_C


def _jc_setup():
    tA, tL = RG.T_LIP - JC_A, RG.T_LAND + JC_SETTLE
    pH, lH, nH, rH = _base(tL)                                          # the locked pause shot
    D = _mochi(RG.T_APEX + 0.15) - _mochi(RG.T_LAND)                    # the elevator's rise
    D[:2] *= 0.0; D[2] -= 0.05                                          # straight up (the drop is nearly vertical)
    pA, lA = pH + D, lH + D
    zl = _mochi(RG.T_LIP)[2] + 0.55                                     # the camera's height at the lip
    return dict(tA=tA, tL=tL, pH=pH, lH=lH, nH=nH, pA=pA, lA=lA, zl=zl, base_A=_base(tA))


def _ss(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


def _aim(pos, cl, M, y_pct, lens, sx=None):
    """a look point that keeps cl's heading (or turns so the mochi sits at screen x sx) and tilts so the mochi M sits
    y_pct % from the top of the frame"""
    v = M - pos; hz = math.hypot(v[0], v[1]); eM = math.atan2(v[2], hz)
    sy = 1 - y_pct / 50.0; el = eM - math.atan(sy / (lens / 18.0))
    h = cl - pos; h[2] = 0; h /= np.linalg.norm(h); D = np.linalg.norm(cl - pos)
    if sx is not None:
        az = math.atan2(v[1], v[0]) + math.atan(sx * math.cos(el) / (lens / 18.0)); h = np.array([math.cos(az), math.sin(az), 0.0])
    return pos + D * (math.cos(el) * h + math.sin(el) * np.array([0, 0, 1.0]))


def _jc(t, pos, look, lens):
    """the rocket camera: (position, look, lens) in the jump window, else the keyed ones unchanged"""
    global _JC
    if _JC is None: _JC = _jc_setup()
    J = _JC; tA, tL = J["tA"], J["tL"]
    if not (tA < t < tL): return pos, look, lens
    t1 = RG.T_LIP + 0.05; tz = RG.T_APEX + 0.12; tD = RG.T_DROP; tF = tD + JC_FREEZE
    zc = J["zl"] + (J["pA"][2] - J["zl"]) * _ss((t - RG.T_LIP + 0.05) / (tz - RG.T_LIP + 0.05))
    off = J["lA"] - _mochi(RG.T_APEX)
    if t <= tD:                                                         # the climb and the hang
        M = _mochi(t); cp = np.array([J["pA"][0], J["pA"][1], zc])
        cn = JC_LENS0 + (J["nH"] - JC_LENS0) * _ss((t - t1) / (tz - t1))
        h0, hA = _mochi(RG.T_LIP)[2], _mochi(RG.T_APEX)[2]
        u = min(max((M[2] - h0) / (hA - h0), 0.0), 1.0) if t > RG.T_LIP else 0.0
        y = JC_Y0 + (JC_YA - JC_Y0) * u                                 # the mochi's screen height follows its real height
        cl = _aim(cp, np.array([M[0] + off[0], M[1] + off[1], M[2]]), M, y, cn, JC_X)
        e = _ss((t - tA) / (t1 - tA))                                   # hand-over from the riding camera
        return pos * (1 - e) + cp * e, look * (1 - e) + cl * e, lens * (1 - e) + cn * e
    if J.get("lD") is None:
        J["lD"] = _jc(tD - 1e-4, pos, look, lens)[1]                    # the hang's last look (frozen into the drop)
    if t <= tF: return J["pA"], J["lD"], J["nH"]
    w = _ss((t - tF) / (tL - tF)) ** 0.8                                # the crane down into the locked pause shot
    cp = J["pA"] + (J["pH"] - J["pA"]) * w; M = _mochi(min(t, RG.T_LAND))
    if J.get("yF") is None:
        v = _mochi(tF) - J["pA"]; d, rt, up = _cam_basis(J["pA"], J["lD"], 0.0); k = J["nH"] / 18.0
        J["yF"] = 50 * (1 - (v @ up) / (v @ d) * k)
    if t <= RG.T_LAND:
        y = J["yF"] + (JC_YL - J["yF"]) * _ss((t - tF) / 0.10)
    else:
        y = JC_YL
    cl = _aim(cp, J["lD"] + (J["lH"] - J["lD"]) * w, M, y, J["nH"])
    b = _ss((t - RG.T_LAND) / (tL - RG.T_LAND))                         # into the locked shot's own look
    return cp, cl * (1 - b) + J["lH"] * b, J["nH"]


JC_Y0, JC_YA, JC_YL = (float(os.environ.get(k, d)) for k, d in (("JC_Y0", 68.0), ("JC_YA", 37.0), ("JC_YL", 64.0)))
JC_FREEZE = float(os.environ.get("JC_FREEZE", 0.067)); JC_X = float(os.environ.get("JC_X", -0.04))
JC_LIFT, JC_LENS0 = float(os.environ.get("JC_LIFT", 0.9)), float(os.environ.get("JC_LENS0", 30.0))


def _astra(t, pos, look, lens):
    start = RG.T_LIP - 0.85
    if not (start < t < RG.T_LAND): return pos, look
    o, R = RG.sled_pose(t)
    face = o + R @ (RG.MOCHI_C + np.array([0, 0, 0.08]))
    # The v14 travelling three-quarter shot. Look over the near snowbank on
    # approach, then let the sled climb past the camera into the close-up.
    top = RG.FLIGHT[:, 3].max()
    rising = t <= RG.T_APEX
    base_z = RG.FLIGHT[0 if rising else -1, 3]
    height = (o[2] - base_z) / (top - base_z)
    blend = _ss((t - start) / (RG.T_LIP - start))
    lift = blend * (1.25 - height if rising else 0.25 * height)
    if rising:
        approach = 0.18 * blend * (1 - max(0.0, height))
        pos[:2] += approach * (o[:2] - pos[:2])

    # Lead the landing mark with the dolly, braking horizontally by contact.
    # Let the vertical move run on into the existing 0.12 s sink.
    brake = min(0.36, RG.T_LAND - RG.T_APEX)
    u = (t - (RG.T_LAND - brake)) / brake
    if u > 0:
        lead = brake * u * u * (1 - u)
        ahead = _base(t + lead)[0]
        pos[:2] = ahead[:2]
        pos[2] += 0.7 * (ahead[2] - pos[2])
    pos[2] += lift

    y = (59.0 if rising else 57.0) * (1 - height) + 37.5 * height
    framed = _aim(pos, look, face, y, lens)
    blend *= _ss((RG.T_LAND - t) / 0.16)
    return pos, look + blend * (framed - look)


def _astra2_face(t):
    o, R = RG.sled_pose(t)
    return o + R @ (RG.MOCHI_C + np.array([0.0, 0.0, 0.08]))


def _astra2_marks():
    o, R = RG.sled_pose(RG.T_APEX)
    # Outside the cane hand, high enough to see the smile over the curled bow.
    crest_pos = o + 1.48 * R[:, 0] - 1.28 * R[:, 1] + np.array([0.0, 0.0, 0.51])
    face = _astra2_face(RG.T_APEX)
    crest_look = _aim(crest_pos, face, face, 30.0, 48, sx=0.0)
    land_pos, land_look, land_lens, _ = _base(RG.T_LAND)

    def screen_y(pos, look, lens, t):
        d, rt, up = _cam_basis(pos, look, 0)
        _, y = _screen(pos, d, rt, up, lens / 18, _astra2_face(t))
        return 50 * (1 - y)

    return (crest_pos, crest_look, land_pos, land_look, land_lens,
            screen_y(crest_pos, crest_look, 48, RG.T_DROP),
            screen_y(land_pos, land_look, land_lens, RG.T_LAND))


_ASTRA2_MARKS = _astra2_marks() if RG.JUMPSTYLE == "astra2" and RG.FLIGHT is not None else None


def _astra2(t, pos, look, lens):
    start = RG.T_LIP - 0.65
    if _ASTRA2_MARKS is None or t <= start or t >= RG.T_LAND:
        return pos, look, lens
    crest, crest_look, land, land_look, land_lens, drop_y, land_y = _ASTRA2_MARKS
    face = _astra2_face(t)
    if t < RG.T_APEX:
        # Brake into a fixed horizontal mark. The rider approaches the lens
        # while the crane lets the face climb through the portrait frame.
        u = (t - RG.T_LIP) / (RG.T_APEX - RG.T_LIP)
        cam = crest.copy()
        cam[2] -= 0.25 * (1 - _ss(u))
        height = max(0.0, (face[2] - _astra2_face(RG.T_LIP)[2]) /
                     (_astra2_face(RG.T_APEX)[2] - _astra2_face(RG.T_LIP)[2]))
        aim = _aim(cam, face, face, 65 - 35 * height, 48, sx=0.0)
        w = _ss((t - start) / (RG.T_LIP - start))
        return pos + w * (cam - pos), look + w * (aim - look), lens + w * (48 - lens)
    if t <= RG.T_DROP:
        return crest, crest_look, 48.0

    u = (t - RG.T_DROP) / (RG.T_LAND - RG.T_DROP)
    # Settle the pan, tilt and lens two frames before impact. Solve crane
    # height for the falling face, leaving the last 10% of screen travel for
    # the mochi to cross under its own motion as the crane reaches its stop.
    w = _ss((t - RG.T_DROP) / (RG.T_LAND - 2 / 30 - RG.T_DROP))
    cam = crest + w * (land - crest)
    ray = (1 - w) * (crest_look - crest) + w * (land_look - land)
    lens = 48 + w * (land_lens - 48)
    travel = 1.12 * u**2 / (0.12 + u)
    y = drop_y + travel * (land_y - 10 - drop_y)
    horizontal = np.linalg.norm(ray[:2])
    depth = (face[:2] - cam[:2]) @ ray[:2] / horizontal
    tilt = math.atan2(ray[2], horizontal) + math.atan((1 - y / 50) * 18 / lens)
    clearance = face[2] - depth * math.tan(tilt) - land[2]
    # Smooth maximum over the last 16 cm of crane travel.
    if clearance < 0.08:
        clearance = max(0.0, clearance + 0.08)**2 / 0.32
    cam[2] = land[2] + clearance
    return cam, cam + ray, lens


def pose(t):
    """camera position, look point, lens (mm) and roll (deg) at film time t"""
    global _LANDCAM
    pos, look, lens, roll = _base(t); z = np.array([0, 0, 1.0])
    t0 = RG.T_DROP - 0.10
    if RG.JUMPSTYLE == "astra": pos, look = _astra(t, pos, look, lens)
    elif RG.JUMPSTYLE == "astra2": pos, look, lens = _astra2(t, pos, look, lens)
    elif JC: pos, look, lens = _jc(t, pos, look, lens)
    elif t0 < t < RG.T_LAND:                                 # round 16: the drop -- from mid-hang the camera leaves the sled
        if _LANDCAM is None: _LANDCAM = (_base(t0), _base(RG.T_LAND), RG.sled_pose(t0)[0], RG.sled_pose(RG.T_LAND)[0])
        (pd, ld, nd, _), (pl, ll, nl, _), od, ol = _LANDCAM  # and cranes down (world space, eased in and out) to where the
        w = (t - t0) / (RG.T_LAND - t0); w = w * w * (3 - 2 * w)   # plop will be; the mochi falls faster, dropping INTO the
        o_t = RG.sled_pose(t)[0]; oc = od + (ol - od) * w          # lower frame, and the camera settles as it lands ("뚝")
        cp = pd + (pl - pd) * w; cl = ld + (ll - ld) * w + (1.0 - 0.5 * w) * (o_t - oc); cn = nd + (nl - nd) * w
        e = min(1.0, (t - t0) / 0.15); e = e * e * (3 - 2 * e)      # a soft hand-over from the riding camera (no step)
        pos = pos * (1 - e) + cp * e; look = look * (1 - e) + cl * e; lens = lens * (1 - e) + cn * e
    if _AT is not None:
        ts, cx, cy, zm = _AT; ax_, ay_, az_ = (float(np.interp(t, ts, a_)) for a_ in (cx, cy, zm))
        if ax_ or ay_ or az_ != 1.0:
            d, rt, up = _cam_basis(pos, look, roll); k = lens / 18.0; D = np.linalg.norm(look - pos)
            look = pos + (d + (ax_ * rt + ay_ * up) / k) / np.linalg.norm(d + (ax_ * rt + ay_ * up) / k) * D
            lens = lens * az_
    if SHAKE[0] <= t < SHAKE[1]:
        amp = SHAKE_AMP * min(1.0, (t - SHAKE[0]) / 0.5, (SHAKE[1] - t) / 0.5)
        pos = pos + amp * np.array([math.sin(7.1 * t), math.sin(5.3 * t + 1.0), 0.6 * math.sin(9.7 * t + 2.0)])
        look = look + 1.5 * amp * np.array([math.sin(4.3 * t + 0.5), math.sin(6.1 * t + 2.2), 0.5 * math.sin(8.3 * t)])
    for tk, A in KICKS:                                    # DISPLAY: a short jolt (down, back up, settled by ~0.25 s); it starts
                                                           # from 0 (it began at full depth: a visible jump at 36.27, 9 Dec)
        dt = t - tk
        if 0 <= dt < 0.4: j = -z * A * 1.6 * math.sin(2 * math.pi * dt / 0.12) * math.exp(-dt / 0.06); pos = pos + j; look = look + j
    if t > RG.T_POP + 1.3:                                 # v30 (director: "크리스마스트리가 정중앙에 오게"): a slight pan so
        w = min(1.0, (t - RG.T_POP - 1.3) / 1.0); w = w * w * (3 - 2 * w)   # the tree's axis sits at the frame's centre,
        for _ in range(2):                                 # eased in over the pull-out
            d_, rt_, up_ = _cam_basis(pos, look, roll); sc = _screen(pos, d_, rt_, up_, lens / 18.0, np.array([0, 0, 0.45 * RG.RJ["z_top"]]))
            if sc is None: break
            a_ = -math.atan(sc[0] / (lens / 18.0)) * w; v = look - pos; ca, sa = math.cos(a_), math.sin(a_)
            look = pos + np.array([ca * v[0] - sa * v[1], sa * v[0] + ca * v[1], v[2]])
    dl = t - RG.T_LAND                                     # round 8: a punch-in on the plop (+12 % lens, back in ~0.2 s)
    if 0 <= dl < 0.4: lens = lens * (1 + 0.12 * math.sin(math.pi * min(dl / 0.05, 1.0) / 2) * math.exp(-max(dl - 0.05, 0) / 0.08))
    return pos, look, lens, roll


# ---- clipping check: the tree's surface (as scene.build_tree makes it) and the slide's wall
_K_R = (SV.R_BOT - SV.R_TOP) / (RG.RJ["z_top"] - SV.Z_BOT)
def track_R(z): return SV.R_TOP + _K_R * (RG.RJ["z_top"] - z) if z > SV.Z_BOT else SV.R_BOT


_RR = np.hypot(RG.P[:, 0], RG.P[:, 1]); _n_sp = int(np.argmax(_RR > SV.R_BOT + 2.5)) or len(RG.P)   # as scene.helix_heights:
_P = np.concatenate([np.array([RG.at(s_)[0] for s_ in np.arange(-2.0, 0.0, SV.DS * 5)]), RG.P[:_n_sp]])   # + the pre-roll
_RC = np.hypot(_P[:, 0], _P[:, 1])                                                                 # spiral + run-out
_PHI = np.unwrap(np.arctan2(_P[:, 1], _P[:, 0])); _ZC = _P[:, 2]


def tree_R(p):
    """the foliage surface's outer radius at p's height and angle (conservative: the tier tips, +6 % jag)"""
    z = p[2]; zt = RG.RJ["z_top"]
    if z > zt + 2.6 or z < 0: return 0.0
    cone = (track_R(z) + 0.7) if z <= zt else (SV.R_TOP + 0.7) * ((zt + 2.6 - z) / 2.6) ** 1.1
    r = cone * 1.06; a = math.atan2(p[1], p[0])
    for k in range(-1, 12):
        tg = a + 2 * math.pi * k
        if _PHI[0] <= tg <= _PHI[-1]:
            zh = float(np.interp(tg, _PHI, _ZC)); rh = float(np.interp(tg, _PHI, _RC))
            if zh - 0.55 + 0.45 <= z <= zh + 2.3 - 0.6: r = min(r, rh - RG.ARM_Y + 0.05)
    return r


def check(fps=30, t_end=None):
    from clearance import xsec
    bad = []; t_end = t_end or RG.T_END
    for f in range(int(-RG.PRE * fps), int(t_end * fps)):
        t = f / fps; pos, look, lens, roll = pose(t)
        rad = math.hypot(pos[0], pos[1]); tr = tree_R(pos)
        if rad < tr + 0.25: bad.append((round(t, 2), "tree", round(rad - tr, 2)))
        s, v = RG.state(t); y, zz = xsec(pos, s)
        rr = math.hypot(y, zz)
        if zz < 0.05 and RG.RT - 0.1 < rr < RG.RT + 0.15: bad.append((round(t, 2), "wall", round(rr - RG.RT, 2)))
    return bad


if __name__ == "__main__":
    bad = check()
    spans = []
    for t, what, x in bad:
        if spans and spans[-1][1] == what and t - spans[-1][2] < 0.05: spans[-1][2] = t
        else: spans.append([t, what, t, x])
    print(f"{len(bad)} frames with the camera too close to the tree / inside the wall")
    sp = [np.linalg.norm(pose((f + 1) / 30)[0] - pose(f / 30)[0]) * 30 for f in range(int(-RG.PRE * 30), int((RG.T_END - 0.1) * 30))]
    print(f"camera speed (world): min {min(sp):.2f} m/s, max {max(sp):.1f} m/s")
    for a, what, b, x in spans:
        mn = min(x_ for t_, w_, x_ in bad if w_ == what and a <= t_ <= b)
        print(f"  {a:6.2f} .. {b:6.2f} s  {what}  (closest {mn:+.2f} m from the surface; < 0 = inside)")
