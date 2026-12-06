"""Video timeline for Joy to the World v2: camera, the held mallet and arm, bell swing (from solve.py's pendulum) and
glow, the lift-off, overlays, end card. DISPLAY except what it reads from out/solve.json (the sleigh's s(t), the track,
the bells, their touch times and their simulated swings). Real time throughout: sim t = video t - V0.

  python timeline.py info      # print the timing
  python timeline.py json      # write out/timeline.json for scene.py
"""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
import solve as SV, catch as CT, suspension as SUSP  # noqa: E402
import terrain as _TRN  # noqa: E402
def TRN_ground(x, y): return float(np.ravel(_TRN.ground_z(x, y))[0])

SJ = json.load(open(os.path.join(ROOT, "out/solve.json"))); B = SJ["bells"]; P = SJ["p"]; NB = len(B)
_t, _s, _v = np.array(SJ["t"]), np.array(SJ["s"]), np.array(SJ["v"])
TR = SV.Track(P["TH_DEG"], _s, _v)
ST, SS, SVv = SV.rk4(P, 75.0, dt=2e-3)                 # the same ODE, run long enough to cover the flight (v9: two songs)
FPS = 30; W, H = 1080, 1920
V0 = -4.1                                             # v6 cold open: video 0 = sim 4.1 s (sleigh already moving), first catch at video 0.4 s
T_LAST = B[-1]["t"]; T_LIFT = T_LAST + 1.2            # sim time of lift-off (display)
S_LIP = SV.s_lip()                                    # v12: the take-off ramp's lip (track ends there; the solved arrival time)
if S_LIP is not None: T_LIFT = float(np.interp(S_LIP, SS, ST))
S_FL0, T_FL0 = S_LIP, T_LIFT                         # v13: the ballistic flight starts 5 cm before the lip, where the
if S_LIP is not None:                                 # kicker's curvature is already ~0 (smoothstep), so the path is
    S_FL0 = S_LIP - 0.05; T_FL0 = float(np.interp(S_FL0, SS, ST))   # continuous in position AND direction (v12 restarted
                                                      # the flight 3 cm back at the lip: a 3 cm step in the drive path)
DETACH, RISE, OV_HOLD, HOP_A, HOVER_A, HOP_B, HOVER_B = 0.7, 3.0, 2.2, 2.2, 2.2, 0.0, 2.4   # v3: a clean cut between the hovers
CARD_LEN = 4.0; LOOP_DISSOLVE = 0.5
V_LIFT = V0 + T_LIFT; V_DETACH = V_LIFT + DETACH; V_OV = V_DETACH + RISE; V_HOPA = V_OV + OV_HOLD
# v8 back half: a top-down REPLAY of the last phrase ("And heav'n and heav'n and nature sing", notes 48-57), a re-render of
# the same simulation (no re-sim): sim time tau = T_R0 + (video - V_R). V_R is put on the same bar grid as the music,
# so the reprise of the strikes and the accompaniment continues the beat. Extend the film by appending more segments
# after V_RE (each a (video start, sim start, length, camera) block in REPLAYS).
PHRASE0 = 47                                          # 0-based index of the phrase's first note ("And")
T_R0 = B[PHRASE0]["t"] - 0.1; T_R1 = B[-1]["t"] + B[-1]["beats"] * SV.BEAT + 0.5
BAR = 2 * SV.BEAT
V_R = V_HOPA + 0.2; V_R = V0 + T_R0 + math.ceil((V_R - V0 - T_R0) / BAR - 1e-9) * BAR     # bar-aligned
V_RE = V_R + (T_R1 - T_R0)
REPLAYS = []                                          # v9: no replay (the block mechanism is kept): song 2 follows instead
V_A = V_HOPB = V_B = V_R                              # (v7 names, kept for old callers)
V_CARD = V_LIFT + 1.0                                 # v9: straight from the lift-off to the card (no payoff, no replay)
CARD_LEN = 2.5                                        # v12: the card fades in OVER the sky while the sleigh climbs (3D continues)
V13 = True                                            # v13: look up, the camera lifts out and looks back at the course, white-out, card
V14 = os.environ.get("V14", "1") == "1"               # v14: a slower, unhurried ending (calmer climb, slower look-up, longer look-back)
if V13 and S_LIP is not None:
    WHITE_A, WHITE_B = 1.30, 1.75                     # white-out, seconds after the lip (v13b: a tighter tail, <= 60 s)
    V_CARD = V_LIFT + 1.60; CARD_LEN = 1.70
    if V14:                                           # v14: 5.2 s after the lip (v13: 3.3 s) -- the 1.9 s the shorter holds saved
        WHITE_A, WHITE_B = 3.35, 3.75; V_CARD = V_LIFT + 3.65; CARD_LEN = 1.55
V_DETACH = V_CARD + 99.0; V_OV = V_DETACH + RISE; V_HOPA = V_OV + OV_HOLD   # (the payoff hop is never reached)
T_TOTAL = V_CARD + CARD_LEN
N_TOTAL = int(round(T_TOTAL * FPS)); N3D = N_TOTAL                      # v12: 3D frames through the end (the sky)
P_HEAD = np.array(SV.P_HEAD); HEAD_R = SV.R_HEAD
V16 = os.environ.get("V16", "1") == "1"
V16C = os.environ.get("V16C", "1") == "1"        # v16b (director): the cold-open caption whole at frame 0; the card holds to the end, no dissolve back into frame 0               # v16 (director: "make the pot strikes big and easy to see"): CHOSEN framing B4 -- eye 0.2 m ahead/right, yaw 29, pitched 8 down, tighter 66 deg
_E, _Y, _P, _H = (("0.2,0.2,1.45", 29.0, -8.0, 66.0) if V16 else ("0,0,1.45", 26.0, -3.5, 78.0))
EYE = np.array([float(x) for x in os.environ.get("EYE", _E).split(",")]); YAW, PITCH = math.radians(float(os.environ.get("YAW", _Y))), math.radians(float(os.environ.get("PITCH", _P))); HFOV = float(os.environ.get("HFOV", _H))   # v9: pitched 2.5 deg up (keeps the stick below the centre with the bigger shake and kick)
FOV_V_POV = 2 * math.degrees(math.atan(math.tan(math.radians(HFOV / 2)) * H / W))
STICK_L = 1.15
SHOULDER = np.array([0.06, 0.28, 1.10]); L_UP, L_FORE = 0.36, 0.36   # v2b: lower, further right
W0 = np.array([0.25, 0.40, 1.12])                       # the stick points from here through the head (rider frame)
SHOULDER_L = np.array([0.02, -0.24, 1.18]); HAND_L = np.array([0.60, -0.32, 0.90])
TN = np.array([b["t"] for b in B])
SMEN = json.load(open(os.path.join(ROOT, "out/snowmen.json")))
_PZ = np.load(os.path.join(ROOT, "cache/pots.npz")); PT, PPOS, PQUAT = _PZ["t"], _PZ["pos"], _PZ["quat"]
PHINGE = _PZ["hinge"] if "hinge" in _PZ.files else None
_SJN = [str(x) for x in _PZ["sjn"]] if "sjn" in _PZ.files else []          # v11: the striker's joints recorded by the full run
PMOCHI = np.stack([_PZ["sq"][:, _SJN.index(f"mochi_{a}")] for a in "xyz"], 1) if "mochi_x" in _SJN else None   # hook frame (m)
PMPEN = _PZ["mpen"] if "mpen" in _PZ.files else None
# v12: for DRAWING, the striker over the take-off comes from cache/tail12.npz (the same striker re-simulated on the
# path the sleigh actually flies; see cache/tail12.py); the full-run arrays above stay as they are for the statistics
SPT, SHINGE, SMOCHI, SMPEN = PT, PHINGE, PMOCHI, PMPEN
_TP = os.path.join(ROOT, "cache/tail12.npz")
if os.path.exists(_TP) and PMOCHI is not None and not (V13 and os.environ.get("TAIL12") != "1"):   # v13: the full run follows the flight
    _TZ = np.load(_TP); _tn = [str(x) for x in _TZ["sjn"]]; _k = PT < float(_TZ["t0"])
    SPT = np.concatenate([PT[_k], _TZ["t"]]); SHINGE = np.concatenate([PHINGE[_k], _TZ["sq"][:, _tn.index("hookhinge")]])
    SMOCHI = np.concatenate([PMOCHI[_k], np.stack([_TZ["sq"][:, _tn.index(f"mochi_{a}")] for a in "xyz"], 1)])
    SMPEN = np.concatenate([PMPEN[_k], _TZ["mpen"]])
PJ = json.load(open(os.path.join(ROOT, "out/pots.json"))); FIRST_HIT = PJ["first_hit"]


def pot_poses(t):
    """every pot's (pos, quat) at sim time t, from the MuJoCo run (linear / normalised-lerp between 240 Hz samples)"""
    t = min(max(t, PT[0]), PT[-1]); i = int(np.clip(np.searchsorted(PT, t) - 1, 0, len(PT) - 2)); u = (t - PT[i]) / (PT[i + 1] - PT[i])
    pos = PPOS[i] * (1 - u) + PPOS[i + 1] * u
    q0, q1 = PQUAT[i], PQUAT[i + 1].copy(); sgn = np.sign(np.sum(q0 * q1, axis=1))[:, None]; q1 = q1 * np.where(sgn == 0, 1, sgn)
    q = q0 * (1 - u) + q1 * u; q /= np.linalg.norm(q, axis=1)[:, None]
    return pos, q


def sim_t(v):
    """sim time shown at video time v (v8: inside a replay block, the replayed sim time)"""
    for vr, tr, ln, _ in REPLAYS:
        if vr <= v < vr + ln + 1.0: return tr + min(v - vr, ln)
    return max(0.0, v - V0)


def in_replay(v): return any(vr <= v < vr + ln + 1.0 for vr, tr, ln, _ in REPLAYS)


import striker as _STK  # noqa: E402
SPRUNG = PHINGE is not None and PJ.get("spring") is not None
_HAX = np.array(PJ["spring"]["axis"], float) / np.linalg.norm(PJ["spring"]["axis"]) if SPRUNG else None
def hinge_angle(t): return float(np.interp(t, SPT, SHINGE)) if SPRUNG else 0.0


MOCHI_ON = SPRUNG and bool(PJ["spring"].get("mochi"))
COMP = (PMPEN if PMPEN is not None else np.array([_STK.mochi_compression(a, PJ["spring"]) for a in PHINGE])) if MOCHI_ON else None   # v11: the simulated squash
WINCE, HAPPY = 0.0015, 0.6                              # display: wince while squeezed > 1.5 mm (v9), then the rule below


WINCE_HOLD = 0.17                                       # v9 display: the wince holds at least 5 frames, then 0.5 s happy
HAPPY = 0.5


LAUGH, EASE = 0.5, 0.12                                  # v10 display: a big laugh for 0.5 s from each simulated catch, then a
LAUGH, EASE, POP = 0.22, 0.08, 0.10                      # v11: a short burst -- 0.22 s laugh with a quick pop-in, 0.08 s easing
HITS = np.array(sorted(h for h in FIRST_HIT if h is not None))            # 0.12 s "easing" smile, then the small idle smile


def mochi_state(t):
    """(simulated compression m, face 0 small smile / 1 BIG laugh / 2 easing smile) -- v10 display rule: no winces;
    every simulated contact of the stick with a pot (its first-contact time) starts a 0.5 s big laugh"""
    if not MOCHI_ON: return None
    c = float(np.interp(t, PT, COMP))
    k = np.searchsorted(HITS, t, side="right") - 1
    if k < 0: return c, 0
    dt = t - HITS[k]
    return c, (1 if dt < LAUGH else (2 if dt < LAUGH + EASE else 0))


def mochi_pop(t):
    """v11 display: the laugh pops in -- a quick scale overshoot (up to +14 %) over the first 0.1 s of each laugh"""
    k = np.searchsorted(HITS, t, side="right") - 1
    if k < 0: return 1.0
    dt = t - HITS[k]
    return 1.0 + 0.14 * math.sin(math.pi * dt / POP) if dt < POP else 1.0


# v10: the mochi's own soft-body wobble -- SIMULATED (a damped 3-D spring-mass in the sleigh body, one-way coupled):
# driven by the seat's specific force (sleigh acceleration, curves, the ride shake, gravity's tilt in the body frame)
# and by the stick's push (the simulated compression). Not fed back into MuJoCo (the mochi's mass is tiny).
JIG_F, JIG_Z, JIG_MAX = 2.6, 0.12, 0.035
_JIG = None


def _jiggle_table():
    global _JIG
    if _JIG is not None: return _JIG
    dt = 1.0 / 240.0; tt = np.arange(0.0, min(T_LIFT + 0.5, PT[-1]), dt)
    c_h, n_h = _STK.mochi_center(); cr = _STK.STEM_BOTTOM + np.array([c_h[0], -c_h[1], c_h[2]])       # rider frame
    nr = np.array([n_h[0], -n_h[1], n_h[2]])
    P = np.empty((len(tt), 3)); R = np.empty((len(tt), 3, 3))
    for k, t in enumerate(tt):
        o, Rm = sleigh_frame(t); P[k] = o + Rm @ cr; R[k] = Rm
    acc = np.gradient(np.gradient(P, dt, axis=0), dt, axis=0)
    kk = np.ones(9) / 9; acc = np.stack([np.convolve(acc[:, j], kk, mode="same") for j in range(3)], 1)   # differentiation noise
    g = np.array([0, 0, -9.81]); sf = np.einsum("kji,kj->ki", R, acc - g)          # specific force in the rider frame
    sf0 = np.array([0, 0, 9.81]); w = 2 * math.pi * JIG_F; c = 2 * JIG_Z * w
    comp = np.interp(tt, PT, COMP) if MOCHI_ON else np.zeros_like(tt)
    x = np.zeros(3); v = np.zeros(3); X = np.zeros((len(tt), 3))
    for k in range(len(tt)):
        f = -(sf[k] - sf0) + w * w * comp[k] * nr                                 # inertia + the stick's push
        a_ = f - c * v - w * w * x; v = v + a_ * dt; x = x + v * dt               # semi-implicit Euler at 240 Hz
        n_ = np.linalg.norm(x)
        if n_ > JIG_MAX: x *= JIG_MAX / n_; v *= 0.5
        X[k] = x
    _JIG = (tt, X); return _JIG


def mochi_jiggle(t):
    """the soft-body offset of the mochi in the rider frame (m). v11: straight from the MuJoCo run (the mochi is a sprung
    body there, two-way coupled with the stick), so the drawn mochi IS the simulated one"""
    if SMOCHI is not None:
        if t > SPT[-1]: return np.zeros(3)
        h = np.array([np.interp(t, SPT, SMOCHI[:, j]) for j in range(3)]); return np.array([h[0], -h[1], h[2]])
    tt, X = _jiggle_table()
    if t > tt[-1]: return np.zeros(3)
    return np.array([np.interp(t, tt, X[:, j]) for j in range(3)])


SADDLE_R, SADDLE_H, POST_L = _STK.SADDLE_R, _STK.SADDLE_H, _STK.POST_L


def mochi_pose(t):
    """v12: how the simulated mochi is drawn, in the sleigh-local / hook frame (x fwd, y left, z up). The mochi and its
    saddle are ONE sprung MuJoCo body (they move together, so they can't clip). Squash (DISPLAY of the simulated stick
    overlap `comp`): flattened along the contact normal about its far side (volume kept), with the laugh's pop-in, and
    always re-seated so its lowest point rests exactly on the saddle top. Arms (DISPLAY): from the mochi's sides to the
    cane at the grip point, which turns with the simulated hinge."""
    r = _STK.SPRING["mochi"]["r"]; c0, n = _STK.mochi_center(); n = np.asarray(n, float)
    jig = np.array([np.interp(t, SPT, SMOCHI[:, j]) for j in range(3)]) if (SMOCHI is not None and t <= SPT[-1]) else np.zeros(3)
    pop = mochi_pop(t) if MOCHI_ON else 1.0
    csim = c0 + jig; top = csim[2] - r                                   # the saddle top (rides with the mochi)
    m0 = _STK.H(_STK.MOUNT); sa, sb2 = _STK.rig_segments()[0][:2]
    Rh0 = hinge_rot_at(hinge_angle(t)) if SPRUNG else np.eye(3)
    A_, B_ = m0 + Rh0 @ (sa - m0), m0 + Rh0 @ (sb2 - m0); dd = B_ - A_; ss = np.clip((csim - A_) @ dd / (dd @ dd), 0, 1)
    qn = csim - (A_ + ss * dd); dq = float(np.linalg.norm(qn))
    n = qn / dq                                                          # v12: the contact normal NOW (strut -> mochi)
    comp = max(0.0, r + _STK.CANE_R - dq)                                # the overlap of the simulated bodies NOW
    sn = max(0.55, 1.0 - comp / (2 * r)); sp = 1.0 / math.sqrt(sn)
    e3 = -n; e1 = np.cross(e3, [0.0, 0.0, 1.0]); e1 = e1 / np.linalg.norm(e1) if np.linalg.norm(e1) > 1e-6 else np.array([1.0, 0, 0]); e2 = np.cross(e3, e1)
    R = np.stack([e1, e2, e3], 1); M = R @ np.diag([sp, sp, sn]) @ R.T          # v12: the pop-in is on the face only (not the body)
    # place the squashed shape so it is tangent to BOTH the saddle top (below) and the stick surface (along -n):
    # c = csim + a n + b z, with (-n).c + r|M n| = (-n).csim + r - comp and c_z - r|M z| = top
    hz = float(np.linalg.norm(M[2, :])); nz = float(n[2]); den = 1.0 - nz * nz
    b = (r * (hz - 1.0) - comp * nz / 2) / den if den > 0.05 else 0.0
    a = comp / 2 - b * nz
    c = csim + a * n + np.array([0.0, 0.0, b])
    m_ = _STK.H(_STK.MOUNT); a_, b_ = _STK.rig_segments()[0][:2]; sd = (b_ - a_) / np.linalg.norm(b_ - a_)
    u = float(np.clip((c0 - a_) @ sd, 0.0, np.linalg.norm(b_ - a_))); g0 = a_ + sd * u
    Rh = hinge_rot_at(hinge_angle(t)) if SPRUNG else np.eye(3); g = m_ + Rh @ (g0 - m_); sdt = Rh @ sd
    arms = []                                                            # both arms on the cane side (never across the face)
    for sgn in (-1, 1):
        dv = -n * math.cos(math.radians(48)) + sgn * sdt * math.sin(math.radians(48)); dv /= np.linalg.norm(dv)
        sh = c + M @ (r * 0.9 * dv)
        gp = g + sdt * sgn * 0.065 + n * (_STK.CANE_R * 0.7)
        arms.append((sh, gp))
    return dict(c=c, M=M, n=n, csim=csim, comp=comp, pop=pop, saddle=np.array([csim[0], csim[1], top]),
                anchor=_STK.seat_anchor(), arms=arms, sn=sn, sp=sp)


def hinge_rot(t):
    """the sprung strut's rotation in the HOOK frame (x fwd, y left, z up) -- identity when rigid"""
    if not SPRUNG: return np.eye(3)
    return hinge_rot_at(hinge_angle(t))


def hinge_rot_at(th):
    a = np.array([_HAX[0], -_HAX[1], _HAX[2]]); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K
def unit(x): x = np.asarray(x, float); return x / np.linalg.norm(x)
def ease(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)
def ease5(u): u = min(max(u, 0.0), 1.0); return u * u * u * (u * (u * 6 - 15) + 10)
def s_at(t): return float(np.interp(t, ST, SS))
def v_at(t): return float(np.interp(t, ST, SVv))


def rot(axis, ang):
    a = unit(axis); x, y, z = a; c, s = math.cos(ang), math.sin(ang); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def frame_bank(s, bank_scale=1.0):
    """track frame at s with the bank scaled (the head partly levels itself)"""
    Pp, psi, ph = TR.at(s); th = float(np.interp(s, TR.S, TR.TH)); ph *= bank_scale          # v10: slope varies
    T = np.array([math.cos(th) * math.cos(psi), math.cos(th) * math.sin(psi), -math.sin(th)])
    r0 = np.array([math.sin(psi), -math.cos(psi), 0.0]); u0 = np.cross(r0, T)
    u = math.cos(ph) * u0 + math.sin(ph) * r0; r = math.cos(ph) * r0 - math.sin(ph) * u0
    return Pp, np.stack([T, r, u], 1)


def sleigh_frame(t, bank_scale=1.0, head=False):
    """origin and rotation (columns forward, right, up) of the sleigh BODY at sim time t: the track frame plus the
    simulated ride (suspension.py: heave, pitch, roll; fades out after lift-off). After T_LIFT: display flight."""
    o, R, h = sleigh_frame0(t, bank_scale)
    w = 1.0 if t <= T_LIFT else max(0.0, 1 - (t - T_LIFT) / 0.4)
    z, a, b, hh = SUSP.body(t) * w
    Rb = SUSP.rot_pr(a, b); o = o + R @ (SUSP.C_ROT - Rb @ SUSP.C_ROT + np.array([0, 0, z]))
    return (o, R @ Rb, hh) if head else (o, R @ Rb)


G_ACC, A_CLIMB, CLIMB_PITCH = 9.81, 4.0, math.radians(32.0)
if V13: A_CLIMB = 7.0                                 # v13 DISPLAY climb: higher, so the look back shows the course from above
CLIMB_EASE = 1.5
if V14: A_CLIMB, CLIMB_EASE = 3.0, 3.0                # v14 DISPLAY: a calmer climb, the nose eases up over 3 s
LOOK_S, LOOK_FOV = 12.0, 72.0                         # v13c look-back: aim between mi and high do; lens (vertical deg)
LOOKUP_T, LIFT_T0, LIFT_T = 1.0, 0.8, 2.2             # v14: the look up takes 1.0 s; the crane out starts at 0.8 s, takes 2.2 s
VAN, VAN_RISE, LOOK_PAN = (6.0, 5.0, 10.0), 0.6, 4.0  # v14 vantage (m past the lip, right, up), slow rise m/s, slow pan back (m)
LOOK_S14 = 7.0                                        # v14 aim: 7 m before the lip (+ the slow pan back)
V15 = os.environ.get("V15", "1") == "1"               # v15 (director: "a little smoother"): DISPLAY camera smoothing of the ending
if V15: LIFT_T0, LIFT_T = 0.6, 2.6                    # the crane starts a touch earlier and takes longer (sine ease, lower peak rate)
CAM_SIG, CAM_A0, CAM_A1 = 0.35, -1.8, -1.0            # gaussian on the view direction + lens (s), ramping in 0.9..0.3 s before the lip
CAM_PSIG, CAM_P0, CAM_P1 = 0.25, 0.3, 0.9             # gaussian on the position (s), ramping in 0.3..0.9 s after the lip (looking at the sky)
def ease_sin(u): u = min(max(u, 0.0), 1.0); return 0.5 - 0.5 * math.cos(math.pi * u)


def vslerp(a, b, w):
    """unit vectors a -> b at a constant angular rate (w 0..1)"""
    a, b = unit(a), unit(b); c = float(np.clip(a @ b, -1, 1)); th = math.acos(c)
    if th < 1e-6: return b
    return unit((math.sin((1 - w) * th) * a + math.sin(w * th) * b) / math.sin(th))
SKY_AZ, SKY_EL = 75.0, 22.0                           # v12: where the camera ends up looking (the sun is at az 100, el 28)
_FL = None


V_SONG2 = V0 + SV.T2; V_MI = V0 + SV.T2 + 60 * SV.BEAT2       # v13: the song change; the held "mi" (beat 60 of Deck)


def grade(v):
    """v13 DISPLAY/CHOSEN lighting: dusk (0 day .. 1 blue hour) from the song change, brightening back from the held mi
    through the take-off; white (0..1) is the white-out before the card"""
    dusk = ease((v - (V_SONG2 - 1.3)) / 1.6)
    if v > V_MI: dusk *= 1 - ease((v - V_MI) / max(0.5, V_LIFT + 0.6 - V_MI))
    white = ease((v - V_LIFT - WHITE_A) / (WHITE_B - WHITE_A)) if (V13 and S_LIP is not None) else 0.0
    deco = ease((v - (V_SONG2 - 0.6)) / 0.45)                  # item 6: the decorations pop on at the song change
    return dict(dusk=float(dusk), white=float(white), deco=float(deco))


def flight():
    """v12 take-off. From the lip: SIMULATED ballistic flight (gravity + the same quadratic air drag as the sleigh ODE;
    no torques, so the body keeps the lip's attitude) up to the apex. After the apex: DISPLAY -- the Christmas flying
    sleigh keeps climbing (a constant extra upward acceleration A_CLIMB) and noses up toward its climb angle."""
    global _FL
    if _FL is not None: return _FL
    sq = S_FL0                                             # (v13: 5 cm before the lip, at T_FL0; see above)
    Pp, Rm = frame_bank(sq, 1.0); th = float(np.interp(sq, TR.S, TR.TH)); psi = float(np.interp(sq, TR.S, TR.PSI))
    V = Rm[:, 0] * v_at(T_FL0); P_ = Pp.copy(); k = 0.5 * P["RHO"] * P["CDA"] / P["M"]; dt = 1e-3
    taus = [0.0]; Ps = [P_.copy()]; Vs = [V.copy()]; tau_a = None
    while taus[-1] < 6.0:
        def acc(V_): return np.array([0, 0, -G_ACC]) - k * np.linalg.norm(V_) * V_
        k1 = acc(V); k2 = acc(V + 0.5 * dt * k1); k3 = acc(V + 0.5 * dt * k2); k4 = acc(V + dt * k3)
        P_ = P_ + dt * (V + dt / 6 * (k1 + k2 + k3)); V = V + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        taus.append(taus[-1] + dt); Ps.append(P_.copy()); Vs.append(V.copy())
        if tau_a is None and V[2] <= 0: tau_a = taus[-1]
    _FL = dict(tau=np.array(taus), P=np.array(Ps), V=np.array(Vs), tau_a=tau_a, th_lip=th, psi=psi, P_lip=Pp)
    return _FL


def flight_pose(tau):
    """(position of the track-frame origin, rotation) tau seconds after the lip"""
    F = flight(); ta = F["tau_a"]
    if tau <= ta:
        P_ = np.array([np.interp(tau, F["tau"], F["P"][:, j]) for j in range(3)]); pitch = -F["th_lip"]
    else:
        Pa = np.array([np.interp(ta, F["tau"], F["P"][:, j]) for j in range(3)]); Va = np.array([np.interp(ta, F["tau"], F["V"][:, j]) for j in range(3)])
        d = tau - ta; P_ = Pa + Va * d + np.array([0, 0, 0.5 * A_CLIMB * d * d])                      # DISPLAY climb
        pitch = -F["th_lip"] + (CLIMB_PITCH + F["th_lip"]) * ease(d / CLIMB_EASE)
    psi = F["psi"]; thv = -pitch
    T_ = np.array([math.cos(thv) * math.cos(psi), math.cos(thv) * math.sin(psi), -math.sin(thv)])
    r0 = np.array([math.sin(psi), -math.cos(psi), 0.0]); u0 = np.cross(r0, T_)
    return P_, np.stack([T_, r0, u0], 1)


def sleigh_frame0(t, bank_scale=1.0):
    """the track frame (no ride)"""
    if t <= T_FL0:
        return frame_bank(s_at(t), bank_scale) + (0.0,)
    if S_LIP is not None:                                  # v12: the take-off (simulated ballistic, then display climb)
        P_, R_ = flight_pose(t - T_FL0); return P_, R_, 0.0
    tau = t - T_LIFT
    Pp, Rm = frame_bank(s_at(t), bank_scale * max(0.0, 1 - tau / 1.2))
    up = 1.1 * tau * tau / (1 + 0.15 * tau)
    pitch = math.radians(14.0) * ease(tau / 1.0) * (1 - 0.5 * ease((tau - 2) / 3))
    Rm = rot(Rm[:, 1], -pitch) @ Rm
    return Pp + np.array([0, 0, up]), Rm, 0.0


# ------------------------------------------------------------------------------------------------ the held mallet (display)
def gate(t):
    """0 at every touch time, ~1 away from them: the head is exactly on its solved line when it meets a bell"""
    d = (t - TN) / 0.035
    return float(np.prod(1 - np.exp(-d * d)))


def head_offset(t):
    """small, anticipatory hand motion (display): a slight lift before each touch, a small give after it, a gentle sway"""
    o = np.array([0.0, 0.012 * math.sin(2 * math.pi * 0.7 * t), 0.010 * math.sin(2 * math.pi * 1.1 * t + 1.0)])
    cues = list(TN) + [TN[0] - k * SV.BEAT for k in (1, 2, 3, 4)]
    for tn in cues:
        x = (t - (tn - 0.32)) / 0.26
        if 0 < x < 1: o[2] += 0.022 * math.sin(math.pi * x)                   # ready: lift a little, settle into the line
        y = (t - tn - 0.01) / 0.06
        if 0 < y < 6 and tn in TN: o += np.array([-0.02, -0.03, 0.0]) * y * math.exp(1 - y)   # the give after the brush
    return o * gate(t)


def ik(sh, hand, L1, L2, pole):
    v = hand - sh; L = min(np.linalg.norm(v), L1 + L2 - 1e-4); dv = unit(v); hand_r = sh + dv * L
    a = (L1 ** 2 - L2 ** 2 + L * L) / (2 * L); hgt = math.sqrt(max(L1 ** 2 - a * a, 0.0))
    pole = unit(pole - (pole @ dv) * dv)
    return hand_r, sh + dv * a + pole * hgt


CH = CT.Choreo(B)
HAND0 = np.array([0.95, 0.85, 1.30])               # v5: where the mitten holds the handle (rider frame), above and inboard of the bowl
LADLE_L = 0.70                                      # handle, neck to hand
NECK = 0.07                                         # the neck rises this far off the bowl rim before the handle starts
SLEEVE_END = np.array([0.30, 1.35, 1.05])           # the forearm's sleeve runs from the cuff out past the frame's right edge


def ladle_local(t):
    """v5: a real ladle in the rider frame. Bowl centre and mouth normal come from the shared choreography (the same
    pose MuJoCo uses). The neck leaves the bowl's rim on the side facing the hand and bends up into the handle, so the
    bowl sits roughly perpendicular to the handle; the hand holds the handle's far end; the forearm runs off-frame."""
    off, n = CH.disc_local(t); c = P_HEAD + off
    w = HAND0 - c; w = w - (w @ n) * n; w = w / np.linalg.norm(w)              # in the mouth plane, towards the hand
    joint = c + w * CT.BOWL_R                                                   # where the neck meets the rim
    neck_end = joint + w * NECK * 0.4 + n * 0.0 + (HAND0 - joint) / np.linalg.norm(HAND0 - joint) * NECK * 0.6
    d = unit(HAND0 - neck_end); hand = neck_end + LADLE_L * d
    return dict(center=c, normal=n, joint=joint, neck_end=neck_end, hand=hand, tip=hand + d * 0.11, sleeve_end=SLEEVE_END + (hand - HAND0))


def mallet_local(t):
    head = P_HEAD + head_offset(t)
    d = unit(head - W0); hand = head - STICK_L * d
    hand_r, elbow = ik(SHOULDER, hand, L_UP, L_FORE, np.array([-0.2, 0.4, -1.0]))
    return dict(head=head, hand=hand_r, elbow=elbow, shoulder=SHOULDER)


CANE_RH = 0.045                                       # the hook's bend radius


def cane_pose(hand, contact):
    """candy cane: a straight shaft from the hand, then a hook whose outer bend is exactly the contact point.
    Returns origin (hand), quaternion of the frame (X = curl direction, Z = shaft), shaft length."""
    H0 = np.asarray(hand); C = np.asarray(contact); up = np.array([0, 0, 1.0]); Z = unit(C - H0)
    for _ in range(3):
        X = unit(up - (up @ Z) * Z); S = C - Z * CANE_RH - X * CANE_RH; Z = unit(S - H0)
    X = unit(up - (up @ Z) * Z); Y = np.cross(Z, X)
    return dict(o=H0.tolist(), q=mat_to_quat(np.stack([X, Y, Z], 1)).tolist(), L=float(np.linalg.norm(S - H0)))


def left_arm_local():
    hand, elbow = ik(SHOULDER_L, HAND_L, L_UP, L_FORE, np.array([0.0, -0.5, -1.0]))
    return dict(shoulder=SHOULDER_L, elbow=elbow, hand=hand)


# ------------------------------------------------------------------------------------------------ bells
def bell_swing(n, t):
    """the simulated pendulum from solve.py (theta > 0 = mouth outward)"""
    x = t - B[n]["t"]
    if x <= 0: return 0.0
    sw = B[n]["swing"]; k = x / B[n]["swing_dt"]
    if k >= len(sw) - 1: return sw[-1] * math.exp(-(x - 4.0) / 2.5)
    i = int(k); u = k - i; return sw[i] * (1 - u) + sw[i + 1] * u


def bell_glow(n, t):
    x = t - B[n]["t"]
    if x < 0: return 0.0
    return min(1.0, x / 0.03) * math.exp(-x / 0.45)


# ------------------------------------------------------------------------------------------------ camera
def mat_to_quat(Rm):
    """rotation matrix -> (w, x, y, z)"""
    m = Rm; tr = m[0, 0] + m[1, 1] + m[2, 2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2; w = 0.25 * s; x = (m[2, 1] - m[1, 2]) / s; y = (m[0, 2] - m[2, 0]) / s; z = (m[1, 0] - m[0, 1]) / s
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2; w = (m[2, 1] - m[1, 2]) / s; x = 0.25 * s; y = (m[0, 1] + m[1, 0]) / s; z = (m[0, 2] + m[2, 0]) / s
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2; w = (m[0, 2] - m[2, 0]) / s; x = (m[0, 1] + m[1, 0]) / s; y = 0.25 * s; z = (m[1, 2] + m[2, 1]) / s
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2; w = (m[1, 0] - m[0, 1]) / s; x = (m[0, 2] + m[2, 0]) / s; y = (m[1, 2] + m[2, 1]) / s; z = 0.25 * s
    q = np.array([w, x, y, z]); return q / np.linalg.norm(q)


def quat_to_mat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(q1, q2, u):
    d = float(q1 @ q2)
    if d < 0: q2 = -q2; d = -d
    if d > 0.9995: q = q1 + (q2 - q1) * u; return q / np.linalg.norm(q)
    om = math.acos(d); return (math.sin((1 - u) * om) * q1 + math.sin(u * om) * q2) / math.sin(om)


def pov(t):
    Pp, Rm, hh = sleigh_frame(t, bank_scale=0.6, head=True)             # v8: the camera rides the simulated body + head
    pos = Pp + Rm @ (EYE + np.array([0, 0, hh]))
    # yaw right about the rider's up, then pitch down about the new right
    f0, r0, u0 = Rm[:, 0], Rm[:, 1], Rm[:, 2]
    Ry = rot(u0, -YAW); f1, r1 = Ry @ f0, Ry @ r0
    Rp = rot(r1, PITCH); f2 = Rp @ f1; u2 = Rp @ u0          # PITCH < 0 looks down
    return pos, f2, u2


def cam_quat(f, up):
    r = np.cross(f, up); r = unit(r); up = np.cross(r, f)
    return mat_to_quat(np.stack([r, up, -f], 1))     # Blender camera: -Z forward, +Y up


def proj_pose(pos, f, up, fov, p):
    r = unit(np.cross(f, up)); up = np.cross(r, f); rel = np.asarray(p) - pos; z = rel @ f
    if z < 0.05: return None
    fy = (H / 2) / math.tan(math.radians(fov / 2))
    return (W / 2 + fy * (rel @ r) / z, H / 2 - fy * (rel @ up) / z, z)


BELL_PTS = np.array([[b["axis"][0], b["axis"][1], b["rim_z"]] for b in B])     # v3: the snowmen's head tops


SM_BALLS = np.array([[s_["axis"][0], s_["axis"][1], z, r] for s_ in SMEN for z, r in zip(s_["z"], s_["r"])])


def hidden(cam, p):
    """v8: is the landed pot at p hidden behind a snowman (any snowball within 85% of its radius of the sight line)?"""
    d = p - cam; L = float(np.linalg.norm(d)); d = d / L
    c = SM_BALLS[:, :3] - cam; tt = np.clip(c @ d, 0, L - 0.2); q = c - tt[:, None] * d
    return bool(np.any(np.linalg.norm(q, axis=1) < 1.05 * SM_BALLS[:, 3] + 0.08))


def overview(min_faces=1, min_pots=3):
    """v6 payoff (replaces v5's wide overview, where the pots read as dots): a LOW, close camera on the track side
    looking out across a few bare-headed snowmen (faces toward the camera) with landed pots lying in the snow beside
    and behind them. Found by a search over every snowman group: as many landed pots as possible, as large as possible,
    in the frame below the caption; at least 3 snowmen; the camera 1.6+ m from every snowman and pot."""
    SA = np.array([[s_["axis"][0], s_["axis"][1]] for s_ in SMEN]); FACE = np.array([s_["face"] for s_ in SMEN])
    Pf = PPOS[-1]; best = None
    for k in range(4, NB - 2):
        cen = np.array([*SA[k], BELL_PTS[k][2] - 0.45])
        nb = [j for j in range(NB) if np.linalg.norm(SA[j] - SA[k]) < 7.0]
        pots = [j for j in range(NB) if np.linalg.norm(Pf[j, :2] - SA[k]) < 8.0]
        if len(pots) < min_pots: continue
        outv = np.array(SMEN[k]["out"]); fwd = np.array(SMEN[k]["u"])
        for ang in range(-80, 1, 10):                              # from behind-inside: the snowmen face the oncoming sleigh
            a_ = math.radians(ang); d2 = -outv * math.cos(a_) + fwd * math.sin(a_)       # from the track side
            for dist in (2.2, 3.0, 4.0, 5.0):                      # v7: closer (the landed pots read bigger)
                for h in (0.3, 0.6, 1.1, 1.8):
                    for fov in (45.0, 58.0):
                        xy = SA[k] + d2 * dist; gz = float(TRN_ground(xy[0], xy[1])); pos = np.array([xy[0], xy[1], gz + h + 0.3])
                        if min(np.linalg.norm(SA - xy, axis=1).min(), np.linalg.norm(Pf[:, :2] - xy, axis=1).min()) < 1.2: continue
                        f = unit(cen - pos); up = unit(np.array([0, 0, 1.0]) - f[2] * f)
                        inn = 0; size = 0.0; heads = 0; faces = 0
                        for j in nb:
                            pr = proj_pose(pos, f, up, fov, BELL_PTS[j])
                            if pr and 80 < pr[0] < W - 80 and 560 < pr[1] < 1780:
                                heads += 1; faces += float(FACE[j] @ unit(xy - SA[j])) > 0.2
                        for j in pots:
                            pr = proj_pose(pos, f, up, fov, Pf[j])
                            fy_ = (H / 2) / math.tan(math.radians(fov / 2))
                            if pr and 60 < pr[0] < W - 60 and 700 < pr[1] < 1840 and B[j]["D"] / pr[2] * fy_ > 40 and not hidden(pos, Pf[j]):
                                inn += 1; size += B[j]["D"] / pr[2]          # v8: only pots that read (> 40 px across, not behind a snowman)
                        if heads < 2 or inn < min_pots or faces < min_faces: continue
                        fy = (H / 2) / math.tan(math.radians(fov / 2))
                        sc = inn + 0.05 * size * fy + 1.0 * faces                  # v7: weight pot size more
                        if best is None or sc > best[0]: best = (sc, pos, f, up, fov, k, inn, heads, faces)
    if best is None: return overview(0, max(0, min_pots - 1)) if min_pots > 0 else (np.array([0, 0, 10.0]), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), 50.0)
    sc, pos, f, up, fov, k, inn, heads, faces = best
    print(f"payoff: snowman {k}, {inn} landed pots and {heads} snowmen in frame ({faces} facing), camera {pos[2] - TRN_ground(pos[0], pos[1]):.2f} m up, fov {fov}", file=sys.stderr)
    return pos, f, up, fov


OV_POS, OV_F, OV_UP, OV_FOV = (overview() if os.environ.get("PAYOFF") else (np.zeros(3), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), 50.0))   # v9: unused
GL_H, GL_TILT, GL_FOV = 8.5, math.radians(28.0), 50.0     # hover: height over the bell line, tilt from straight down


def glide_pose(sc):
    """camera looking down at the bell line at arc length sc, screen-up = downhill"""
    Pp, Rm = SV.Track.frame(TR, sc)
    hd = Rm[:, 0].copy(); hd[2] = 0; hd = unit(hd); rh = np.array([hd[1], -hd[0], 0.0])
    tgt = Pp + rh * 1.6 + np.array([0, 0, 0.9])
    f = unit(np.array([0, 0, -1.0]) * math.cos(GL_TILT) + hd * math.sin(GL_TILT))
    up = unit(hd - (hd @ f) * f)
    return tgt - f * (GL_H / math.cos(GL_TILT)), f, up


EIGHTHS = [b for b in B[:-1] if b["beats"] == 0.5]
E_A, E_B = EIGHTHS[0], EIGHTHS[-1]                      # the first and last eighth-note pairs
def s_mid(b): return 0.5 * (b["s_rider"] + B[b["i"] + 1]["s_rider"]) + P_HEAD[0]
S_A, S_B = s_mid(E_A), s_mid(E_B)
GAP_A, GAP_B = E_A["gap"], E_B["gap"]


RP_DIST, RP_TILT, RP_FOV, RP_AHEAD = 11.5, math.radians(38.0), 50.0, 5.5


def replay_pose(t):
    """v8 replay camera (display): high and behind, looking down the line, locked to the solved sleigh (screen-up =
    forward), so each strike happens in the lower half and the snowmen still to come stream in from the top"""
    Pp, Rm = frame_bank(s_at(min(t, T_LIFT)), 0.0)
    hd = Rm[:, 0].copy(); hd[2] = 0; hd = unit(hd); rh = np.array([hd[1], -hd[0], 0.0])
    tgt = Pp + hd * RP_AHEAD + rh * 0.9 + np.array([0, 0, 0.4])
    f = unit(np.array([0, 0, -1.0]) * math.cos(RP_TILT) + hd * math.sin(RP_TILT))
    up = unit(hd - (hd @ f) * f)
    return tgt - f * RP_DIST, cam_quat(f, up), RP_FOV


def hop(p1, p2, u, arc):
    (a_pos, a_q, a_fov), (b_pos, b_q, b_fov) = p1, p2
    e = ease5(u); pos = a_pos * (1 - e) + b_pos * e + np.array([0, 0, arc * math.sin(math.pi * e) ** 0.4])   # v2b: climbs early, lands late
    return pos, slerp(a_q, b_q, e), a_fov + (b_fov - a_fov) * e


def hover(sc):
    gp, gf, gu = glide_pose(sc); return gp, cam_quat(gf, gu), GL_FOV


_CAMRAW = {}
def _cam_raw(fi):
    if fi not in _CAMRAW: _CAMRAW[fi] = _camera_raw(fi)
    return _CAMRAW[fi]


def _gsm(fi, s, fn):
    n = int(3 * s * FPS) + 1; acc = 0.0; wt = 0.0
    for k in range(-n, n + 1):
        w = math.exp(-0.5 * (k / (s * FPS)) ** 2); acc = acc + w * fn(_cam_raw(fi + k)); wt += w
    return acc / wt


def camera(fi):
    """v15 DISPLAY: the ending camera, smoothed in time (a gimbal's ease): a gaussian on the view direction and lens from
    just before the lip (it rounds the ramp's pitch-up into the look-up, the look-up into the crane), and on the
    position once the camera is looking at the sky (it softens the crane's start and its arrival over the ramp)"""
    c = dict(_cam_raw(fi))
    if not (V15 and V14 and S_LIP is not None): return c
    v = fi / FPS; s = CAM_SIG * ease((v - (V_LIFT + CAM_A0)) / (CAM_A1 - CAM_A0)); sp = CAM_PSIG * ease((v - (V_LIFT + CAM_P0)) / (CAM_P1 - CAM_P0))
    if s > 1e-3:
        f = _gsm(fi, s, lambda r: -quat_to_mat(np.array(r["quat"]))[:, 2]); f = f / np.linalg.norm(f)
        up = _gsm(fi, s, lambda r: quat_to_mat(np.array(r["quat"]))[:, 1]); up = unit(up - (up @ f) * f); c["quat"] = cam_quat(f, up).tolist(); c["fov"] = float(_gsm(fi, s, lambda r: r["fov"]))
    if sp > 1e-3: c["pos"] = _gsm(fi, sp, lambda r: np.array(r["pos"], float)).tolist()
    return c


def _camera_raw(fi):
    v = fi / FPS; t = sim_t(v)
    pos, f, up = pov(t); q = cam_quat(f, up); fov = FOV_V_POV + 4.0 * min(1.0, v_at(min(t, T_LIFT)) / 14.8) * (1.0 if t <= T_LIFT else 1.0); u = 0.0   # v5: up to 4 deg wider at speed (display)
    ov = (OV_POS + np.array([0, 0, 0.0]), cam_quat(OV_F, OV_UP), OV_FOV)
    if S_LIP is not None and t > T_LIFT and V13:          # v13 DISPLAY camera: up into the sky, then lift out of the sleigh
        tau = t - T_LIFT                                  # and look back down at the lit course, then the white-out
        az, el = math.radians(SKY_AZ), math.radians(SKY_EL)
        ft = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
        w1 = ease(tau / (LOOKUP_T if V14 else 0.6)); f2 = unit((1 - w1) * np.asarray(f) + w1 * ft)
        w2 = (ease_sin if V15 else ease5)((tau - LIFT_T0) / LIFT_T) if V14 else ease((tau - 0.42) / 0.95)
        if w2 > 0 and V14:                                # v14: a slow crane out of the sleigh to a vantage above the ramp,
            psi = flight()["psi"]; Pl = np.asarray(TR.at(S_LIP)[0])         # rising gently, looking back over the course
            fw, rt = np.array([math.cos(psi), math.sin(psi), 0.0]), np.array([math.sin(psi), -math.cos(psi), 0.0])
            van = Pl + fw * VAN[0] + rt * VAN[1] + np.array([0, 0, VAN[2] + VAN_RISE * max(0.0, tau - LIFT_T0)])
            pos = (1 - w2) * np.asarray(pos) + w2 * van
            sc_ = S_LIP - LOOK_S14 - LOOK_PAN * ease((tau - LIFT_T0) / 3.0); P_c, _, _ = TR.at(sc_); P_c = np.asarray(P_c) + np.array([0, 0, 0.3])
            fb = unit(P_c - pos); f2 = vslerp(f2, fb, w2); u = max(u, w2)    # v14: spherical blend (no whip through the turn)
            fov = fov + (LOOK_FOV - fov) * w2
        elif w2 > 0:
            Pp, Rm = sleigh_frame(t); psi = flight()["psi"]
            off = np.array([0, 0, 6.0]) + np.array([math.sin(psi), -math.cos(psi), 0.0]) * 4.0 - np.array([math.cos(psi), math.sin(psi), 0.0]) * 6.0
            pos = np.asarray(pos) + w2 * off                                     # out of the sleigh, up and to the right
            sc_ = S_LIP - LOOK_S; P_c, _, _ = TR.at(sc_); P_c = np.asarray(P_c) + np.array([0, 0, 0.3])
            fb = unit(P_c - pos); f2 = unit((1 - w2) * f2 + w2 * fb); u = max(u, w2)
            fov = fov + (LOOK_FOV - fov) * w2                 # v13c: zoom in as it looks back, so the ramp's mi / sol /
                                                              # high-do snowmen read (DISPLAY lens move)
        up2 = unit(np.array([0, 0, 1.0]) - f2 * f2[2]); q = cam_quat(f2, up2)
    elif S_LIP is not None and t > T_LIFT:                # v12 DISPLAY camera move: look up and left into the sky (sun, clouds)
        w = ease((t - T_LIFT) / 2.2); az, el = math.radians(SKY_AZ), math.radians(SKY_EL)
        ft = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
        f2 = unit((1 - w) * np.asarray(f) + w * ft); up2 = unit(np.array([0, 0, 1.0]) - f2 * f2[2]); up2 = unit((1 - w) * np.asarray(up) + w * up2)
        q = cam_quat(f2, up2)
    if v > V_DETACH:
        u = min(1.0, (v - V_DETACH) / RISE)
        pos, q, fov = hop((pos, q, fov), ov, u, 22.0); u = max(u, 1e-3)       # v6: a higher arc (the payoff is low, behind a rise)
        pos = np.array(pos, float); pos[2] = max(pos[2], TRN_ground(pos[0], pos[1]) + 0.8)   # never under the snow
    if v > V_OV:
        d = min(1.0, (v - V_OV) / OV_HOLD)                    # a slow drift during the hold
        pos = OV_POS + OV_F * 0.6 * ease(d); q = ov[1]; fov = OV_FOV        # v6: a slow push-in, low over the snow
    if v > V_HOPA:                                        # hold the payoff until the bar-aligned cut
        pos = OV_POS + OV_F * 0.6 * ease(min(1.0, (v - V_OV) / (V_R - V_OV))); q = ov[1]; fov = OV_FOV
    if in_replay(v):                                      # v8: cut to the replay from above
        pos, q, fov = replay_pose(t); u = 1.0
    return dict(pos=pos.tolist(), quat=q.tolist(), fov=float(fov), u=float(u))


def proj(cam, p):
    Rm = quat_to_mat(np.array(cam["quat"])); r, up, f = Rm[:, 0], Rm[:, 1], -Rm[:, 2]
    rel = np.asarray(p) - np.array(cam["pos"]); z = rel @ f
    if z < 0.05: return None
    fy = (H / 2) / math.tan(math.radians(cam["fov"] / 2))
    return (W / 2 + fy * (rel @ r) / z, H / 2 - fy * (rel @ up) / z, z)


# ------------------------------------------------------------------------------------------------ export for Blender
def to_world(t, loc, bank=1.0):
    Pp, Rm = sleigh_frame(t, bank); return (Pp + Rm @ np.asarray(loc)).tolist()


def frame_data(fi):
    v = fi / FPS; t = sim_t(v)
    c = camera(fi)
    Pp, Rm = sleigh_frame(t)
    m = mallet_local(t); la = left_arm_local()
    Rh = np.stack([Rm[:, 0], -Rm[:, 1], Rm[:, 2]], 1)          # right-handed: local X fwd, Y left, Z up
    c["sleigh"] = dict(o=Pp.tolist(), q=mat_to_quat(Rh).tolist())
    c["arm"] = {k: to_world(t, m[k]) for k in ("shoulder", "elbow", "hand", "head")}
    c["arm_l"] = {k: to_world(t, la[k]) for k in ("shoulder", "elbow", "hand")}
    if SPRUNG: c["hinge"] = hinge_angle(t)                     # v6 sprung variant: the strut's hinge angle (MuJoCo)
    if MOCHI_ON:
        c["mochi"] = list(mochi_state(t)); j = mochi_jiggle(t); c["mochi_jig"] = [float(j[0]), float(-j[1]), float(j[2])]   # sleigh-local (Y left)
        c["mochi_pop"] = mochi_pop(t)
        mp = mochi_pose(t)                                                    # v12: the drawn pose (sleigh-local)
        c["mochi_v12"] = dict(c=mp["c"].tolist(), sp=mp["sp"], sn=mp["sn"], pop=mp["pop"], nrm=mp["n"].tolist(), saddle=mp["saddle"].tolist(),
                              anchor=mp["anchor"].tolist(), arms=[[a.tolist(), b.tolist()] for a, b in mp["arms"]])
    pp, pq = pot_poses(t); c["pots"] = [[*map(float, a), *map(float, b)] for a, b in zip(pp, pq)]
    c["hatless"] = [bool(FIRST_HIT[n] is not None and t >= FIRST_HIT[n]) for n in range(NB)]
    c["lamp"] = 0.0                                                   # v8 daylight: lanterns off
    c["grade"] = grade(v)                                             # v13: dusk / white-out / decorations
    c["t"] = t; c["santa"] = c["u"] > 0.08          # the rider's own head and body only once the camera has let go
    return c


# ------------------------------------------------------------------------------------------------ overlays
FONT = "/System/Library/Fonts/Avenir Next.ttc"
F_CAP = ImageFont.truetype(FONT, 66, index=2); F_CAP_S = ImageFont.truetype(FONT, 50, index=2)
F_URL = ImageFont.truetype(FONT, 40, index=5)
F_TAG = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 76)          # has the sharp sign (Avenir Next does not)
try: F_TAG.set_variation_by_name("Bold")
except Exception: pass
F_RO = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 40); F_BR = ImageFont.truetype(FONT, 54, index=2)
F_BR_S = ImageFont.truetype(FONT, 34, index=1)
INK = (30, 24, 24); PANEL = (250, 246, 238); CARD_BG = (238, 245, 252); URL_INK = (40, 70, 150)          # v9: a bright card for the daylight look; RO_INK = (36, 30, 30)
SAFE = (40, 220, 940, 1540)
NAME = [b["note"].replace("#", "♯") for b in B]
FIRST_IN_BAR = {b["bar"]: b["i"] for b in reversed(B)}
CAPTIONS = [
    (0.0, 2.8, ["Joy to the World,", "one pot per note."]),
    (V0 + B[FIRST_IN_BAR[8]]["t"] - 0.2, V0 + B[FIRST_IN_BAR[12]]["t"], ["Faster sleigh,", "same beat."]),
    (V0 + SV.T2 - 1.4, V0 + SV.T2 + 1.8, ["Next song, same sleigh:", "Deck the Halls."]),
]
CAPTIONS_V13 = [
    (0.0, 2.8, ["Joy to the World,", "one pot per note."]),
    (V0 + B[FIRST_IN_BAR[8]]["t"] - 0.2, V0 + B[FIRST_IN_BAR[12]]["t"], ["Faster sleigh,", "same beat."]),
    (V0 + SV.T2 - 1.4, V0 + SV.T2 + 2.0, ["Next song: Deck the Halls.", "So... deck the sleigh!"], 56),
]
if V13: CAPTIONS = CAPTIONS_V13


def fade(t, a, b, r=0.25):
    if t < a or t > b: return 0.0
    if a <= 0: return min(1.0, (b - t) / r)
    return min(1.0, (t - a) / r, (b - t) / r)


def layout(xy, lines, font, spacing=10):
    x, y = xy; out = []; d = ImageDraw.Draw(Image.new("L", (1, 1)))
    for ln in lines:
        bb = d.textbbox((x, y), ln, font=font); out.append((ln, (x, y), bb)); y = bb[3] + spacing
    return out, y


def text_block(dr, xy, lines, font, alpha, fill=INK, spacing=10, panel=None):
    lay, y = layout(xy, lines, font, spacing); boxes = [bb for _, _, bb in lay]
    if panel is not None:
        pd, col = panel
        box = (min(b[0] for b in boxes) - 18, min(b[1] for b in boxes) - 14, max(b[2] for b in boxes) + 18, max(b[3] for b in boxes) + 16)
        pd.rounded_rectangle(box, radius=18, fill=col[:3] + (int(col[3] * alpha),)); boxes = [box]
    for ln, (x, yy), bb in lay: dr.text((x, yy), ln, font=font, fill=fill + (int(255 * alpha),))
    return boxes, y


def note_now(t):
    return sum(1 for b in B if t >= b["t"] - 1e-9)


SPRAY_DT = 1 / 240.0
_CS = {}


def cam_sim(t):
    """the POV camera at sim time t (for the spray streaks)"""
    k = round(t, 4)
    if k not in _CS:
        pos, f, up = pov(t); _CS[k] = dict(pos=list(pos), quat=list(cam_quat(f, up)), fov=FOV_V_POV + 4.0 * min(1.0, v_at(t) / 14.8))
    return _CS[k]
def spray(img, fi, cam):
    """v5: runner snow spray (display): particles born at the two front runner tips at a rate proportional to the
    solved speed, thrown out and up, falling under gravity; drawn as soft dots"""
    v = fi / FPS; t = sim_t(v)
    if t > T_LIFT or cam["u"] > 0.001: return img.convert("RGBA")
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); sx = img.size[0] / W
    DT_ = SPRAY_DT / (2.5 if V13 else 1.0); LIFE = 0.6 if V13 else 0.5        # v13 item 1: denser, with streaks
    dk = grade(v)["dusk"]; SNOWC = tuple(int(a + (b - a) * dk) for a, b in zip((245, 248, 255), (176, 178, 214)))   # dimmer at dusk
    k1 = int(t / DT_); k0 = max(0, int((t - LIFE) / DT_))
    for k in range(k0, k1 + 1):
        tb = k * DT_; age = t - tb
        if age < 0: continue
        vb = v_at(tb); rng = np.random.default_rng(k)
        r = rng.random(6)
        if r[0] > (vb / 14.8) ** (1.8 if V13 else 1.3): continue                 # birth rate grows with speed
        Pp, Rm = sleigh_frame(tb); side = 1 if r[1] < 0.5 else -1
        p0 = Pp + Rm @ np.array([1.15, 0.46 * side, 0.05])
        if V13:                                   # v13: the curled runner tips plough the berm and throw it forward, out
            side = 1 if r[1] < 0.3 else -1        # and up (emission CHOSEN, a fraction of the solved speed); flight
            p0 = Pp + Rm @ np.array([1.30, 0.46 * side, 0.12])   # SIMULATED: gravity + drag (tau 0.35 s)
            vel = Rm @ np.array([(0.55 + 0.3 * r[2]) * vb, side * (0.8 + 1.8 * r[3]) * vb / 10, (1.4 + 1.8 * r[4]) * vb / 10])
            TAU = 0.35; p = p0 + vel * TAU * (1 - math.exp(-age / TAU)) + np.array([0, 0, -4.9 * age * age])
        else:
            vel = Rm @ np.array([0.10 * vb * (r[2] - 0.3), side * (0.5 + 1.4 * r[3]) * vb / 10, (0.6 + 1.6 * r[4]) * vb / 10])
            p = p0 + vel * age + np.array([0, 0, -4.9 * age * age])
        Pn, Rn = sleigh_frame(t); loc = Rn.T @ (p - Pn)
        if abs(loc[1]) < 0.62 and loc[0] < 1.4: continue                    # hidden by the sleigh body (no 3D occlusion in an overlay)
        if V13:                                   # v13: behind the side panel or the dash, seen from the eye (0, 0, 1.45)?
            e = np.array([0.0, 0.0, 1.45]); dq = loc - e
            if abs(loc[1]) > 0.5:
                sp_ = 0.5 / abs(loc[1]); xc, zc = dq[0] * sp_, e[2] + dq[2] * sp_
                if -0.8 < xc < 1.25 and zc < 0.70: continue
            if loc[0] > 1.18:
                sp_ = 1.18 / loc[0]; yc, zc = dq[1] * sp_, e[2] + dq[2] * sp_
                if abs(yc) < 0.52 and zc < 0.66: continue
        pr = proj(cam, p)
        if pr is None or pr[2] < 0.3: continue
        rad = max(1.2, (18.0 if V13 else 14.0) * (0.6 + r[5]) / pr[2]) * sx; al = int(200 * max(0.0, 1 - age / LIFE))
        if V13: rad = min(rad, 5.0 * sx)                                     # no big blobs right in front of the eye
        x, y = pr[0] * sx, pr[1] * sx
        if V13:                                                              # the streak over the shutter (1/100 s)
            ap = max(0.0, age - 0.012); pq = p0 + vel * TAU * (1 - math.exp(-ap / TAU)) + np.array([0, 0, -4.9 * ap * ap])
            pr2 = proj(cam_sim(t - 0.012), pq)
            if pr2 is not None and math.dist(pr2[:2], pr[:2]) < 90: d.line([(pr2[0] * sx, pr2[1] * sx), (x, y)], fill=SNOWC + (al,), width=max(1, int(rad * 1.2)))
        d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=SNOWC + (al,))
    lay = lay.filter(ImageFilter.GaussianBlur(1.6 * sx))
    return Image.alpha_composite(img.convert("RGBA"), lay)


def overlay(img, fi):
    v = fi / FPS; t = sim_t(v); cam = camera(fi)
    base = spray(img, fi, cam)
    pan = Image.new("RGBA", base.size, (0, 0, 0, 0)); pdr = ImageDraw.Draw(pan)
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
    boxes = []; y = 262
    gr = grade(v)
    if gr["white"] > 0:                                                  # v13: the white-out before the card (display)
        base = Image.blend(base.convert("RGB"), Image.new("RGB", base.size, CARD_BG), gr["white"]).convert("RGBA")
    for cap in CAPTIONS:
        a, b, lines = cap[:3]; al = fade(v, a, b)
        if al > 0 and V13:
            beat = SV.BEAT if a < V_SONG2 - 2.0 else SV.BEAT2
            age = v - max(a, 0.0) + ((99.0 if V16C else 0.4) if a <= 0 else 0.0)   # v13c: the cold-open caption's first line is already up (v16b: both lines)
            bx, y2 = caption_tag(pan, lay, (112, y + 14), lines, cap[3] if len(cap) > 3 else 62, al, age, beat); boxes += bx; y = y2 + 40   # at frame 0 (no empty tag)
        elif al > 0:
            bx, y2 = text_block(dr, (70, y), lines, F_CAP_S if len(cap) > 3 else F_CAP, al, panel=(pdr, PANEL + (225,))); boxes += bx; y = y2 + 40
    # the comic pop at each pot as it is clipped (display): word by pot size, note name beneath; it avoids the arm
    if cam["u"] < 0.001 and os.environ.get("POPS"):              # v4: no pops by default (POPS=1 brings them back)
        arm = [proj(cam, np.array(fd)) for fd in ARM_PTS(fi)]
        arm = [a_ for a_ in arm if a_ is not None]
        ab = (min(a_[0] for a_ in arm) - 50, min(a_[1] for a_ in arm) - 50, W, H) if arm else None
        for n, b in enumerate(B):
            age = t - b["t"]
            if 0 <= age < POP_LIFE:
                anchor = proj(cam, np.array([b["axis"][0], b["axis"][1], b["rim_z"] + b["H"] / 2]))
                if anchor is None: continue
                bx = comic_pop(lay, n, age, anchor, ab)
                if bx: boxes.append(bx)
    # (v5: no readout during the performance)
    if False:
        al = min(1.0, (v - 0.6) / 0.4) * (1.0 if v < V_LIFT else max(0.0, 1 - (v - V_LIFT) / 0.3))
        k = note_now(t)
        l1 = f"note {k}/{NB}  {NAME[k-1]:<3s} {B[k-1]['f']:3.0f} Hz" if k else f"note 0/{NB}"
        l2 = f"speed {v_at(t):4.1f} m/s"
        bx, _ = text_block(dr, (70, 1400), [l1, l2], F_RO, al * 0.92, fill=RO_INK, spacing=8, panel=(pdr, PANEL + (200,)))
        boxes += bx
    # the hovers: a bracket on each eighth-note pair while both bells are in view
    BR = []                                               # v8: in the replay, each gap gets a bracket once its first pot is struck
    if in_replay(v):
        for n in range(PHRASE0, NB - 1):                  # each gap is marked from just before its first strike to its second
            ta, tb = B[n]["t"] - 0.6, B[n + 1]["t"] + 0.1
            if ta <= t < tb: BR.append((B[n], B[n]["gap"], V_R + (ta - T_R0), V_R + (tb - T_R0)))
    for bA, gap, va, vb in BR:
        if not (va < v < vb): continue
        if True:
            n = bA["i"]; pa = proj(cam, BELL_PTS[n]); pb = proj(cam, BELL_PTS[n + 1])
            if pa is None or pb is None: continue
            a2, b2 = np.array(pa[:2]), np.array(pb[:2])
            vis = min(min(a2[1], b2[1]) - 300, 1960 - max(a2[1], b2[1]))       # px inside the band y 300..1500
            al = min(1.0, max(0.0, vis / 120)) * min(1.0, (v - va) / 0.3, (vb - v) / 0.3)
            if al <= 0: continue
            dvec = unit(b2 - a2); nrm = np.array([-dvec[1], dvec[0]])
            if nrm[0] > 0: nrm = -nrm                        # bracket on the track side (left of the bells)
            off = 70; q1, q2 = a2 + nrm * off, b2 + nrm * off
            col = (255, 214, 120, int(255 * al))
            dr.line([tuple(q1), tuple(q2)], fill=col, width=6)
            for qq, pp in ((q1, a2), (q2, b2)): dr.line([tuple(qq), tuple(pp + nrm * 22)], fill=col, width=5)
            bt = bA["beats"]; lab = f"{gap:.1f} m"; mid = (q1 + q2) / 2
            sub = {0.25: "1/4 beat", 0.5: "1/2 beat", 0.75: "3/4 beat", 1: "1 beat", 1.5: "1.5 beats", 2: "2 beats"}.get(bt, f"{bt} beats")
            bb = dr.textbbox((0, 0), lab, font=F_BR); tw, th = bb[2] - bb[0], bb[3] - bb[1]
            lx = min(max(mid[0] - tw - 40, SAFE[0] + 20), SAFE[2] - tw - 20); ly = min(max(mid[1] - th, SAFE[1] + 450), SAFE[3] - th - 80)        # below the caption
            bx, _ = text_block(dr, (lx, ly), [lab], F_BR, al, fill=(255, 230, 160), panel=(pdr, (20, 22, 40, 200)))
            bx2, _ = text_block(dr, (lx, ly + th + 26), [sub], F_BR_S, al, fill=(235, 236, 244), panel=(pdr, (20, 22, 40, 170)))
            boxes += bx + bx2
    if False:                                             # (v7's summary line; the replay caption says it now)
        al = 0
        bx, _ = text_block(dr, (70, y), ["Same note length:", f"{GAP_A:.1f} m, then {GAP_B:.1f} m apart"], F_CAP_S, al, fill=(255, 236, 190),
                           panel=(pdr, (20, 22, 40, 200)))
        boxes += bx
    for bb in boxes:
        assert SAFE[0] <= bb[0] and bb[2] <= SAFE[2] and SAFE[1] <= bb[1] and bb[3] <= SAFE[3], (bb, fi)
    return Image.alpha_composite(Image.alpha_composite(base, pan), lay).convert("RGB")


def bell_icon(dr, cx, mouth_y, D, scale, col):
    """a side-view bell outline of diameter D (m) at scale px/m, mouth centre at (cx, mouth_y)"""
    prof = [(0, .5), (.04, .49), (.1, .44), (.2, .385), (.35, .345), (.5, .325), (.65, .31), (.8, .29), (.9, .25), (.96, .17), (1, 0)]
    Hh = 0.95 * D
    pts = [(cx + r * D * scale, mouth_y - z * Hh * scale) for z, r in prof] + [(cx - r * D * scale, mouth_y - z * Hh * scale) for z, r in prof[::-1]]
    dr.polygon(pts, fill=col)


FONT_POP = os.path.join(ROOT, "fonts/Bangers-Regular.ttf")          # OFL (fonts/OFL-Bangers.txt)
F13 = os.path.join(ROOT, "fonts/Fredoka[wdth,wght].ttf")            # v13 captions + card: Fredoka, OFL (fonts/OFL-Fredoka.txt)
_FC = {}


def fredoka(size, weight="SemiBold"):
    k = (int(size), weight)
    if k not in _FC: f = ImageFont.truetype(F13, int(size)); f.set_variation_by_name(weight); _FC[k] = f
    return _FC[k]


TAG_BG = (255, 251, 243); TAG_INK = (122, 18, 32); TAG_EDGE = (196, 160, 118); TWINE = (176, 128, 74); SNOW = (252, 254, 255)


def caption_tag(pan, lay, xy, lines, size, alpha, age, beat):
    """v13 caption: a gift tag (pointed left end, punched hole, twine) with a snow cap, Fredoka text; the words pop
    in one after another, each line starting on a beat. Returns the text boxes (for the safe-area check)."""
    pd = ImageDraw.Draw(pan); dr = ImageDraw.Draw(lay); f = fredoka(size); x0, y0 = xy
    words = []; y = y0; dd = ImageDraw.Draw(Image.new("L", (1, 1)))
    for li, ln in enumerate(lines):
        x = x0
        for wi, wd in enumerate(ln.split(" ")):
            bb = dd.textbbox((x, y), wd, font=f); words.append((wd, (x, y), bb, li, wi)); x = bb[2] + dd.textlength(" ", font=f)
        y = dd.textbbox((x0, y), ln, font=f)[3] + 12
    bx0 = min(w[2][0] for w in words) - 26; by0 = min(w[2][1] for w in words) - 20
    bx1 = max(w[2][2] for w in words) + 30; by1 = max(w[2][3] for w in words) + 22
    a8 = int(255 * alpha); my = (by0 + by1) / 2; pt = bx0 - 34
    pd.rounded_rectangle((bx0, by0, bx1, by1), radius=22, fill=TAG_BG + (int(238 * alpha),), outline=TAG_EDGE + (a8,), width=3)
    pd.polygon([(bx0 + 2, by0 + 10), (pt, my), (bx0 + 2, by1 - 10)], fill=TAG_BG + (int(238 * alpha),))
    pd.line([(bx0, by0 + 10), (pt, my), (bx0, by1 - 10)], fill=TAG_EDGE + (a8,), width=3)
    hx = pt + 22; pd.ellipse((hx - 9, my - 9, hx + 9, my + 9), fill=(0, 0, 0, 0), outline=TAG_EDGE + (a8,), width=3)
    pd.line([(hx - 4, my), (hx - 20, my - 26), (max(SAFE[0] + 2, hx - 26), my - 60)], fill=TWINE + (a8,), width=4)
    rs = np.random.default_rng(len(lines[0]))                         # the snow cap: soft lumps along the top edge
    xx = bx0 + 10
    while xx < bx1 - 10:
        rr = rs.uniform(14, 24); pd.ellipse((xx - rr, by0 - rr * 0.75, xx + rr, by0 + rr * 0.55), fill=SNOW + (a8,), outline=(205, 220, 238, int(150 * alpha)), width=2)
        xx += rr * 1.35
    boxes = []
    for wd, (x, y), bb, li, wi in words:
        tw = li * beat + wi * 0.09; a = age - tw                       # each line starts on a beat; words 90 ms apart
        if a < 0: continue
        pop = 1.0 + 0.28 * max(0.0, 1 - a / 0.16) ** 2; wa = alpha * min(1.0, a / 0.08)
        if pop > 1.001:
            fp = fredoka(size * pop); cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2; b2 = dd.textbbox((0, 0), wd, font=fp)
            dr.text((cx - (b2[2] - b2[0]) / 2 - b2[0], cy - (b2[3] - b2[1]) / 2 - b2[1]), wd, font=fp, fill=TAG_INK + (int(255 * wa),))
        else:
            dr.text((x, y), wd, font=f, fill=TAG_INK + (int(255 * wa),))
        boxes.append(bb)
    return boxes, by1
F_POP = ImageFont.truetype(FONT_POP, 96); F_POP_NOTE = ImageFont.truetype(FONT_POP, 58); F_POP_NOTE_S = ImageFont.truetype(FONT_POP, 40)
F_SHARP = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 52); F_SHARP_S = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 36)
POP_LIFE = 0.62
WORD = {"stockpot": "BONG!", "saucepan": "CLANG!", "milkpan": "TINK!"}
BURST = {"stockpot": (255, 140, 40), "saucepan": (255, 206, 60), "milkpan": (150, 225, 255)}
_prng = np.random.default_rng(57); POP_ROT = _prng.uniform(-9, 9, NB); POP_DX = _prng.uniform(-40, 40, NB)


def ARM_PTS(fi):
    """the arm and cane in world space for frame fi (to keep pops off them)"""
    t = sim_t(fi / FPS); m = mallet_local(t)
    pts = [to_world(t, m[k]) for k in ("shoulder", "elbow", "hand", "head")]
    return pts + [list((np.array(pts[2]) + np.array(pts[3])) / 2)]


def draw_note(dr, xy, note, font, alpha, fill, center=False, stroke=None):
    """a note name like F#4 with a real sharp sign (Bangers has no U+266F; the sharp comes from SF)"""
    parts = [(note[0], font)] + ([("♯", F_SHARP if font.size > 45 else F_SHARP_S)] if "#" in note else []) + [(note[-1], font)]
    ws = [dr.textbbox((0, 0), p, font=f)[2] for p, f in parts]; x, y = xy
    if center: x -= sum(ws) / 2
    for (p, f), w_ in zip(parts, ws):
        yy = y + (6 if f in (F_SHARP, F_SHARP_S) else 0)
        dr.text((x, yy), p, font=f, fill=fill + (int(255 * alpha),), stroke_width=(4 if stroke else 0), stroke_fill=(stroke or (0, 0, 0)) + (int(255 * alpha),))
        x += w_
    return x


def comic_pop(lay, n, age, anchor, arm_box):
    b = B[n]; fam = b["family"]
    s_ = 1.35 - 0.35 * min(1.0, age / 0.07)                               # pops in fast
    al = 1.0 if age < POP_LIFE - 0.2 else max(0.0, (POP_LIFE - age) / 0.2)
    img = Image.new("RGBA", (440, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    cx, cy = 220, 135; pts = []
    for k in range(28):
        r = (128 if k % 2 == 0 else 92) * (1 + 0.05 * math.sin(k * 2.3 + n))
        a_ = 2 * math.pi * k / 28; pts.append((cx + 1.45 * r * math.cos(a_), cy + r * math.sin(a_)))
    d.polygon(pts, fill=BURST[fam] + (235,), outline=(40, 20, 10, 255), width=5)
    w = WORD[fam]; bb = d.textbbox((0, 0), w, font=F_POP); tw = bb[2] - bb[0]
    d.text((cx - tw / 2, cy - 82), w, font=F_POP, fill=(255, 255, 255), stroke_width=6, stroke_fill=(40, 20, 10))
    draw_note(d, (cx, cy + 18), b["note"], F_POP_NOTE, 1.0, (40, 20, 10), center=True)
    img = img.rotate(POP_ROT[n], resample=Image.BICUBIC, expand=False)
    sz = (int(440 * s_ * 0.78), int(300 * s_ * 0.78)); img = img.resize(sz, Image.LANCZOS)
    if al < 1: img.putalpha(img.getchannel("A").point(lambda q: int(q * al)))
    x = anchor[0] - sz[0] * 0.75 + POP_DX[n]; y = anchor[1] - sz[1] - 70 - 120 * age        # up and to the left of the pot
    if arm_box is not None and x + sz[0] > arm_box[0] and y + sz[1] > arm_box[1]:
        x = min(x, arm_box[0] - sz[0] - 10)                                     # never over the arm or the cane
    x = min(max(x, SAFE[0]), SAFE[2] - sz[0]); y = min(max(y, SAFE[1] + 290), SAFE[3] - sz[1] - 200)
    lay.alpha_composite(img, (int(x), int(y)))
    return (int(x), int(y), int(x) + sz[0], int(y) + sz[1])


def pot_icon(dr, cx, base_y, D, Hh, fam, sc, al):
    """a side-view pot (upright) of diameter D, height Hh at sc px/m"""
    w, h = D * sc, Hh * sc; col = {"stockpot": (200, 30, 25), "saucepan": (205, 120, 70), "milkpan": (20, 120, 130)}[fam]   # v9: the enamel colours
    dr.rounded_rectangle((cx - w / 2, base_y - h, cx + w / 2, base_y), radius=max(3, w * 0.06), fill=col + (int(255 * al),))
    dr.rectangle((cx - w / 2 - 4, base_y - h - 4, cx + w / 2 + 4, base_y - h + 4), fill=col + (int(255 * al),))
    if fam == "stockpot":
        for sx in (-1, 1): dr.rounded_rectangle((cx + sx * w / 2 - (14 if sx < 0 else 0), base_y - h * 0.85, cx + sx * w / 2 + (14 if sx > 0 else 0), base_y - h * 0.75), radius=4, fill=(90, 90, 96, int(255 * al)))
    else:
        L = (0.17 if fam == "saucepan" else 0.12) * sc
        dr.rounded_rectangle((cx + w / 2, base_y - h * 0.9, cx + w / 2 + L, base_y - h * 0.9 + 10), radius=5, fill=(40, 30, 25, int(255 * al)))


POT_COL = {"stockpot": (196, 32, 28), "saucepan": (214, 122, 68), "milkpan": (24, 128, 138)}   # the film's enamel colours


def card_icon(lay, cx, base_y, al, t, k_=1.0):
    """v13 end-card icon (a clean illustration): the nine pitches as snowmen wearing their pot hats (hat size = the
    pot's size, low to high), the mochi on its spring saddle holding the candy cane at the end, one pot mid-flight.
    k_ scales the whole drawing (v13b: the hero of the card, about the card's full width)."""
    dr = ImageDraw.Draw(lay); a8 = int(255 * al)
    uniq = sorted({b["note"]: (b["D"], b["H"], b["family"], b["midi"]) for b in B}.items(), key=lambda q: q[1][3])
    n = len(uniq); step = 84 * k_; x0 = cx - (n - 1) * step / 2 - 44 * k_; sc = 64.0 * k_ / max(q[1][0] for q in uniq)
    outline = (176, 194, 218, a8); lw = max(2, int(3 * k_))
    fn = fredoka(30 * k_, "SemiBold")
    for k, (nm, (D, Hh, fam, mi)) in enumerate(uniq):
        x = x0 + k * step; rb, rh = 33 * k_, 23 * k_; yb = base_y - rb; yh = yb - rb - rh + 8 * k_
        dr.ellipse((x - rb, yb - rb, x + rb, yb + rb), fill=(255, 255, 255, a8), outline=outline, width=lw)
        dr.ellipse((x - rh, yh - rh, x + rh, yh + rh), fill=(255, 255, 255, a8), outline=outline, width=lw)
        sc_col = [(200, 40, 50), (40, 130, 80), (60, 90, 170), (230, 160, 40)][k % 4]
        dr.rounded_rectangle((x - rh - 2 * k_, yh + rh - 7 * k_, x + rh + 2 * k_, yh + rh + 3 * k_), radius=4 * k_, fill=sc_col + (a8,))
        for ex in (-7, 7): dr.ellipse((x + (ex - 2.6) * k_, yh - 6 * k_, x + (ex + 2.6) * k_, yh - 1 * k_), fill=(40, 34, 40, a8))
        dr.polygon([(x - 2 * k_, yh + 1 * k_), (x + 2 * k_, yh + 1 * k_), (x + 13 * k_, yh + 4 * k_)], fill=(240, 130, 30, a8))
        w, h = D * sc, Hh * sc; ty = yh - rh + 3 * k_; col = POT_COL[fam] + (a8,)       # the pot hat, upside down
        dr.rounded_rectangle((x - w / 2, ty - h, x + w / 2, ty), radius=max(3, w * 0.10), fill=col)
        dr.rectangle((x - w / 2 - 3 * k_, ty - 4 * k_, x + w / 2 + 3 * k_, ty), fill=col)
        lab = nm.replace("#", "♯"); bb = dr.textbbox((0, 0), lab, font=fn)
        dr.text((x - (bb[2] - bb[0]) / 2 - bb[0], base_y + 10 * k_), lab, font=fn, fill=(70, 66, 80, a8))
    xm = x0 + n * step + 26 * k_; ym = base_y - 34 * k_                 # the mochi on its saddle, with the cane
    dr.line([(xm, base_y), (xm, ym + 26 * k_)], fill=(70, 70, 76, a8), width=int(4 * k_))
    for z in range(5): dr.line([(xm - 7 * k_, base_y - (3 + z * 5) * k_), (xm + 7 * k_, base_y - (5 + z * 5) * k_)], fill=(90, 90, 96, a8), width=int(3 * k_))
    dr.rounded_rectangle((xm - 28 * k_, ym + 20 * k_, xm + 28 * k_, ym + 30 * k_), radius=5 * k_, fill=(150, 20, 34, a8))
    dr.ellipse((xm - 30 * k_, ym - 30 * k_, xm + 30 * k_, ym + 24 * k_), fill=(244, 150, 190, a8), outline=(214, 110, 150, a8), width=lw)
    for ex in (-10, 10): dr.ellipse((xm + (ex - 3) * k_, ym - 10 * k_, xm + (ex + 3) * k_, ym - 4 * k_), fill=(40, 30, 36, a8))
    dr.arc((xm - 11 * k_, ym - 8 * k_, xm + 11 * k_, ym + 8 * k_), 20, 160, fill=(60, 30, 40, a8), width=lw)
    hat = [(xm - 24 * k_, ym - 22 * k_), (xm + 22 * k_, ym - 26 * k_), (xm + 10 * k_, ym - 58 * k_)]   # its Santa hat
    dr.polygon(hat, fill=(196, 28, 36, a8)); dr.ellipse((xm + 4 * k_, ym - 66 * k_, xm + 16 * k_, ym - 54 * k_), fill=(250, 250, 250, a8))
    dr.rounded_rectangle((xm - 27 * k_, ym - 29 * k_, xm + 25 * k_, ym - 20 * k_), radius=4 * k_, fill=(250, 250, 250, a8))
    cx0, cy0, cx1, cy1 = xm - 24 * k_, ym + 4 * k_, xm - 60 * k_, ym - 120 * k_    # the cane: base at the mochi, up-left
    for i in range(10):
        u0, u1 = i / 10, (i + 1) / 10
        dr.line([(cx0 + (cx1 - cx0) * u0, cy0 + (cy1 - cy0) * u0), (cx0 + (cx1 - cx0) * u1, cy0 + (cy1 - cy0) * u1)], fill=((205, 30, 40) if i % 2 else (255, 255, 255)) + (a8,), width=int(10 * k_))
    dr.arc((cx1 - 34 * k_, cy1 - 22 * k_, cx1 + 6 * k_, cy1 + 18 * k_), 180, 360, fill=(205, 30, 40, a8), width=int(10 * k_))
    ph = 0.5 + 0.5 * math.sin(2 * math.pi * t / 2.0)                  # the pot mid-flight (a gentle loop)
    fx, fy = cx1 - (70 + 40 * ph) * k_, cy1 - (40 + 18 * math.sin(math.pi * ph)) * k_
    for j in range(5):                                               # its arc
        u = j / 5; px_, py_ = fx + (40 + 22 * j) * k_, fy + (8 + 6 * j * j) * k_
        dr.ellipse((px_ - 3 * k_, py_ - 3 * k_, px_ + 3 * k_, py_ + 3 * k_), fill=(150, 170, 200, int(a8 * (1 - u))))
    pw, ph_ = int(70 * k_), int(50 * k_); pot = Image.new("RGBA", (pw, ph_), (0, 0, 0, 0)); pd = ImageDraw.Draw(pot)
    pd.rounded_rectangle((8 * k_, 8 * k_, 52 * k_, 40 * k_), radius=5 * k_, fill=POT_COL["saucepan"] + (a8,)); pd.rounded_rectangle((52 * k_, 14 * k_, 68 * k_, 20 * k_), radius=3 * k_, fill=(40, 30, 25, a8))
    pot = pot.rotate(28 + 30 * ph, resample=Image.BICUBIC, expand=True); lay.alpha_composite(pot, (int(fx - pot.size[0] / 2), int(fy - pot.size[1] / 2)))


CARD_X0, CARD_X1, CARD_BASE = 52, 930, 850           # v13c card layout: the lineup spans the safe width; its snow line
CARD_CX = (CARD_X0 + CARD_X1) / 2                      # at y 800; the text is centred under it; the block sits mid-frame


def centered_block(dr, cx, y, lines, font, alpha, fill, spacing):
    """lines centred on cx from y down; returns their boxes"""
    out = []
    for ln in lines:
        bb = dr.textbbox((0, 0), ln, font=font); x = cx - (bb[2] - bb[0]) / 2 - bb[0]; yy = y - bb[1]
        dr.text((x, yy), ln, font=font, fill=fill + (int(255 * alpha),)); out.append(dr.textbbox((x, yy), ln, font=font)); y = out[-1][3] + spacing
    return out


_SF = {}


def note_label(dr, cx, y, nm, size, fill):
    """a note name centred on cx, top at y, in Fredoka with a REAL sharp sign (Fredoka has no U+266F; the sharp is SF)"""
    f = fredoka(size, "SemiBold")
    if size not in _SF:
        _SF[size] = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", int(size * 1.12))
        try: _SF[size].set_variation_by_name("Bold")
        except Exception: pass
    parts = [(nm[0], f, 0)] + ([("\u266f", _SF[size], -0.16 * size)] if "#" in nm else []) + [(nm[-1], f, 0)]
    ws = [dr.textlength(p, font=ff) + (2 if ff is not f else 0) for p, ff, _ in parts]; x = cx - sum(ws) / 2
    top = dr.textbbox((0, 0), nm[0], font=f)[1]
    for (p, ff, dy), w_ in zip(parts, ws):
        bt = dr.textbbox((0, 0), p, font=ff)[1] if ff is not f else top
        dr.text((x + (1 if ff is not f else 0), y - top + (0 if ff is f else (top - bt) * 0 + dy)), p, font=ff, fill=fill); x += w_
    return x


def card_icon13(lay, x0, x1, base_y, al, t):
    """v13c end-card illustration: the nine pitches as snowmen wearing their pot hats (hat width = the pot's diameter
    to scale, low to high), on a snow bank, then the mochi on its spring saddle (Santa hat) holding the candy cane, one
    pot looping mid-flight above. Spans x0..x1 (the safe width). Returns its bounding box."""
    dr = ImageDraw.Draw(lay); a8 = int(255 * al)
    uniq = sorted({b["note"]: (b["D"], b["H"], b["family"], b["midi"]) for b in B}.items(), key=lambda q: q[1][3])
    n = len(uniq); WM = 150.0; step = (x1 - x0 - WM) / n; k_ = step / 84.0
    rb, rm, rh = 0.47 * step, 0.37 * step, 0.30 * step; sc = 0.90 * step / max(q[1][0] for q in uniq)
    outline = (172, 190, 216, a8); lw = max(2, int(3 * k_))
    dr.rounded_rectangle((x0 - 8, base_y - 10, x1 + 4, base_y + 16), radius=13, fill=(226, 236, 248, a8))   # the snow bank
    top = base_y
    for k, (nm, (D, Hh, fam, mi)) in enumerate(uniq):
        x = x0 + step * (k + 0.5); yb = base_y - rb + 4; ym_ = yb - rb - rm + 10 * k_; yh = ym_ - rm - rh + 9 * k_
        dr.ellipse((x - rb, yb - rb, x + rb, yb + rb), fill=(255, 255, 255, a8), outline=outline, width=lw)
        dr.ellipse((x - rm, ym_ - rm, x + rm, ym_ + rm), fill=(255, 255, 255, a8), outline=outline, width=lw)
        for bz in (-0.35, 0.15): dr.ellipse((x - 4 * k_, ym_ + bz * rm - 4 * k_, x + 4 * k_, ym_ + bz * rm + 4 * k_), fill=(60, 56, 66, a8))
        dr.ellipse((x - rh, yh - rh, x + rh, yh + rh), fill=(255, 255, 255, a8), outline=outline, width=lw)
        sc_col = [(200, 40, 50), (40, 130, 80), (60, 90, 170), (230, 160, 40)][k % 4]
        dr.rounded_rectangle((x - rh - 3 * k_, yh + rh - 8 * k_, x + rh + 3 * k_, yh + rh + 4 * k_), radius=5 * k_, fill=sc_col + (a8,))
        for ex in (-8, 8): dr.ellipse((x + (ex - 3.2) * k_, yh - 8 * k_, x + (ex + 3.2) * k_, yh - 1.6 * k_), fill=(40, 34, 40, a8))
        dr.polygon([(x - 2.5 * k_, yh + 1 * k_), (x + 2.5 * k_, yh + 1 * k_), (x + 16 * k_, yh + 5 * k_)], fill=(240, 130, 30, a8))
        w, h = D * sc, Hh * sc; ty = yh - rh + 5 * k_; col = POT_COL[fam] + (a8,)          # the pot hat, upside down
        dr.rounded_rectangle((x - w / 2, ty - h, x + w / 2, ty), radius=max(3, w * 0.10), fill=col)
        dr.rectangle((x - w / 2 - 4 * k_, ty - 5 * k_, x + w / 2 + 4 * k_, ty), fill=col); top = min(top, ty - h)
        note_label(dr, x, base_y + 26, nm, int(36 * k_), (70, 66, 80, a8))
    km = 1.32 * k_; xm = x1 - 58 * km; ym = base_y - 40 * km               # the mochi on its saddle, with the cane
    dr.line([(xm, base_y), (xm, ym + 26 * km)], fill=(70, 70, 76, a8), width=int(4 * km))
    for z in range(5): dr.line([(xm - 8 * km, base_y - (3 + z * 5) * km), (xm + 8 * km, base_y - (5 + z * 5) * km)], fill=(90, 90, 96, a8), width=int(3 * km))
    dr.rounded_rectangle((xm - 30 * km, ym + 20 * km, xm + 30 * km, ym + 30 * km), radius=5 * km, fill=(150, 20, 34, a8))
    dr.ellipse((xm - 32 * km, ym - 32 * km, xm + 32 * km, ym + 24 * km), fill=(244, 150, 190, a8), outline=(214, 110, 150, a8), width=lw)
    for ex in (-11, 11): dr.ellipse((xm + (ex - 3.4) * km, ym - 11 * km, xm + (ex + 3.4) * km, ym - 4 * km), fill=(40, 30, 36, a8))
    dr.chord((xm - 12 * km, ym - 7 * km, xm + 12 * km, ym + 12 * km), 0, 180, fill=(60, 30, 40, a8))   # the laugh
    for ex in (-20, 20): dr.ellipse((xm + (ex - 5) * km, ym - 2 * km, xm + (ex + 5) * km, ym + 4 * km), fill=(250, 120, 150, a8))
    hat = [(xm - 26 * km, ym - 23 * km), (xm + 24 * km, ym - 27 * km), (xm + 12 * km, ym - 62 * km)]   # its Santa hat
    dr.polygon(hat, fill=(196, 28, 36, a8)); dr.ellipse((xm + 5 * km, ym - 70 * km, xm + 19 * km, ym - 56 * km), fill=(250, 250, 250, a8))
    dr.rounded_rectangle((xm - 29 * km, ym - 31 * km, xm + 27 * km, ym - 21 * km), radius=4 * km, fill=(250, 250, 250, a8))
    cx0, cy0, cx1, cy1 = xm - 26 * km, ym + 4 * km, xm - 62 * km, ym - 124 * km    # the cane: base at the mochi, up-left
    for i in range(10):
        u0, u1 = i / 10, (i + 1) / 10
        dr.line([(cx0 + (cx1 - cx0) * u0, cy0 + (cy1 - cy0) * u0), (cx0 + (cx1 - cx0) * u1, cy0 + (cy1 - cy0) * u1)], fill=((205, 30, 40) if i % 2 else (255, 255, 255)) + (a8,), width=int(10 * km))
    dr.arc((cx1 - 34 * km, cy1 - 22 * km, cx1 + 6 * km, cy1 + 18 * km), 180, 360, fill=(205, 30, 40, a8), width=int(10 * km))
    ph = 0.5 + 0.5 * math.sin(2 * math.pi * t / 2.0)                  # the pot mid-flight (a gentle loop)
    fx, fy = cx1 - (74 + 36 * ph) * km, cy1 - (44 + 18 * math.sin(math.pi * ph)) * km
    for j in range(5):                                               # its arc
        u = j / 5; px_, py_ = fx + (40 + 20 * j) * km, fy + (8 + 6 * j * j) * km
        dr.ellipse((px_ - 3 * km, py_ - 3 * km, px_ + 3 * km, py_ + 3 * km), fill=(150, 170, 200, int(a8 * (1 - u))))
    pw, ph_ = int(70 * km), int(50 * km); pot = Image.new("RGBA", (pw, ph_), (0, 0, 0, 0)); pd = ImageDraw.Draw(pot)
    pd.rounded_rectangle((8 * km, 8 * km, 52 * km, 40 * km), radius=5 * km, fill=POT_COL["saucepan"] + (a8,)); pd.rounded_rectangle((52 * km, 14 * km, 68 * km, 20 * km), radius=3 * km, fill=(40, 30, 25, a8))
    pot = pot.rotate(28 + 30 * ph, resample=Image.BICUBIC, expand=True); lay.alpha_composite(pot, (int(fx - pot.size[0] / 2), int(fy - pot.size[1] / 2)))
    top = min(top, fy - 46 * km)
    return (int(x0 - 8), int(top), int(x1 + 4), int(base_y + 26 + 44 * k_))


def end_card(last_img, frame0_img, fi):
    t = fi / FPS - V_CARD
    if V13 and S_LIP is not None:                         # v13: on white (after the white-out), illustrated, Fredoka type
        img = Image.blend(last_img.convert("RGB"), Image.new("RGB", (W, H), CARD_BG), ease(t / 0.25))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
        al = fade(t, 0.15, CARD_LEN + (1.0 if V16C else -LOOP_DISSOLVE), 0.25)   # v16b: no fade-out at the end
        ibox = card_icon13(lay, CARD_X0, CARD_X1, CARD_BASE, al, t)     # v13c: the lineup is the hero, full safe width
        f1, f2, f3 = fredoka(100, "SemiBold"), fredoka(56, "Medium"), fredoka(42, "Medium")
        bx = centered_block(dr, CARD_CX, CARD_BASE + 118, ["Made by code."], f1, al, TAG_INK, 0)
        bx1 = centered_block(dr, CARD_CX, bx[-1][3] + 34, ["Every snowman placed from", "the solved sleigh speed."], f2, al, (70, 60, 64), 14)
        bx2 = centered_block(dr, CARD_CX, bx1[-1][3] + 46, ["github.com/beingcognitive/unreelcode"], f3, al, URL_INK, 0)
        for bb in bx + bx1 + bx2 + [ibox]: assert SAFE[0] <= bb[0] and bb[2] <= SAFE[2] and SAFE[1] <= bb[1] and bb[3] <= SAFE[3], bb
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
        td = CARD_LEN - LOOP_DISSOLVE
        if t >= td and not V16C: img = Image.blend(img, frame0_img, ease((t - td) / LOOP_DISSOLVE))
        return img
    if S_LIP is not None:                                 # v12: over the sky (the 3D frame), on a soft white panel
        img = last_img.convert("RGBA"); pan = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dp = ImageDraw.Draw(pan)
        dp.rounded_rectangle((45, 600, 935, 1330), radius=48, fill=(250, 252, 255, int(200 * ease(t / 0.45))))
        img = Image.alpha_composite(img, pan).convert("RGB")
    else:
        bg = Image.new("RGB", (W, H), CARD_BG); img = Image.blend(last_img, bg, ease(t / 0.5))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
    al = fade(t, 0.35, CARD_LEN - LOOP_DISSOLVE, 0.3)
    # the 8 pots to scale, big to small (bigger = lower), with their notes
    uniq = sorted({b["note"]: (b["D"], b["H"], b["family"]) for b in B}.items(), key=lambda q: -q[1][0])
    sc = 720.0 / sum(D for _, (D, _, _) in uniq); widths = [D * sc for _, (D, _, _) in uniq]; gap = (870 - 50 - sum(widths)) / (len(uniq) - 1); x = 85   # v4: fit the bigger pots
    for (nm, (D, Hh, fam)), wd in zip(uniq, widths):
        pot_icon(dr, x + wd / 2, 760, D, Hh, fam, sc, al)
        draw_note(dr, (x + wd / 2, 780), nm, F_POP_NOTE_S, al, (40, 40, 50), center=True)
        x += wd + gap
    bx, y = text_block(dr, (70, 860), ["Made by code."], F_CAP, al, fill=INK)
    bx1, y = text_block(dr, (70, y + 18), ["Every snowman placed from", "the solved sleigh speed."], F_CAP_S, al, fill=(60, 56, 60))
    bx2, _ = text_block(dr, (70, y + 40), ["github.com/beingcognitive/unreelcode"], F_URL, al, fill=URL_INK)
    for bb in bx + bx1 + bx2: assert SAFE[0] <= bb[0] and bb[2] <= SAFE[2] and SAFE[1] <= bb[1] and bb[3] <= SAFE[3], bb
    img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    td = CARD_LEN - LOOP_DISSOLVE
    if t >= td: img = Image.blend(img, frame0_img, ease((t - td) / LOOP_DISSOLVE))
    return img


def puffs():
    """a snow puff at the first two landings of each pot (sim pot-snow contacts above 0.8 m/s)"""
    out = []; seen = {}
    for e in PJ["events"]:
        if e["kind"] != "snow" or e["v"] < 0.8: continue
        k = seen.get(e["pot"], 0)
        if k >= 2: continue
        seen[e["pot"]] = k + 1; out.append(dict(t=e["t"], pos=e["pos"], v=e["v"], pot=e["pot"]))
    return out


def poles():
    """v5: candy-striped marker poles every 3 m along the left edge of the track (speed cue, not on the beat)"""
    out = []
    for sp in np.arange(-6.0, float(TR.S[-1]) - 60.0, 3.0):              # v9: along the whole two-song track
        Pp, Rm = SV.Track.frame(TR, sp); p = Pp + Rm @ np.array([0.0, -1.35, 0.0]); out.append([float(x) for x in p])
    return out


def export(path):
    fr = [frame_data(f) for f in range(N3D)]
    json.dump(dict(fps=FPS, frames=fr, n_total=N_TOTAL, n3d=N3D, v0=V0, hinge_axis=None if not SPRUNG else [float(_HAX[0]), -float(_HAX[1]), float(_HAX[2])], t_lift=T_LIFT, puffs=puffs(), poles=poles()), open(path, "w"))
    return N3D


def info():
    print(f"{SJ['bpm']:.0f} BPM; first touch video {V0 + B[0]['t']:.3f} s, last {V0 + T_LAST:.3f} s; lift-off {V_LIFT:.2f}; detach {V_DETACH:.2f}; "
          f"overview {V_OV:.2f}; hover A {V_A:.2f}; hover B {V_B:.2f}; card {V_CARD:.2f}; total {T_TOTAL:.2f} s = {N_TOTAL} frames (3D {N3D})")
    print(f"POV vertical fov {FOV_V_POV:.1f} deg; overview at height {OV_POS[2] - BELL_PTS[-1][2]:.0f} m above the last bell")
    print(f"eighth-note pairs {E_A['i']+1}-{E_A['i']+2}: {GAP_A:.3f} -> '{GAP_A:.1f} m'; {E_B['i']+1}-{E_B['i']+2}: {GAP_B:.3f} -> '{GAP_B:.1f} m'")
    worst = 0.0
    for n in range(NB):
        tn = B[n]["t"]; hd = np.array(to_world(tn, mallet_local(tn)["head"]))
        dd = math.hypot(hd[0] - B[n]["axis"][0], hd[1] - B[n]["axis"][1]) - B[n]["Rc"]; worst = max(worst, abs(dd))
    print(f"held-mallet head at each touch time vs the solved first-touch distance: worst {worst*1e3:.3f} mm")
    for n in (0, 4, 28, NB - 1):
        f = int(round((V0 + B[n]["t"]) * FPS)); c = camera(f); p = proj(c, BELL_PTS[n])
        print(f"  bell {n+1:2d}: touch frame {f}; bell lip on screen at ({p[0]:.0f}, {p[1]:.0f}), {p[2]:.2f} m away")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "info"
    info()
    if cmd == "json": print("exported", export(os.environ.get("TL_OUT", os.path.join(ROOT, "out/timeline.json"))))


