"""The sled in the trough, the cane, and where every bauble hangs. Pure numpy (used by Blender and by the sims).

The trough is a half-pipe of radius RT whose lowest line is the solved centreline. The sled sits where the wall's
push balances gravity and the turn: opposite the normal force N of solve.py, so it rides up the outer wall and leans
into the turn. Its frame: F forward (the tangent), U up (along N), L left (toward the tree) = U x F.

A bauble hangs on a ribbon from a small candy-cane crook on the trough's inner rim. It is placed so that the cane's
tip, riding with the sled, first touches its glass exactly at the note's time (rest position; the strike sim checks it).
"""
import os, json, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = os.environ.get("TAG", "")                      # a variant's strike files: out/strike{TAG}.npz, out/baubles_struck{TAG}.json
import score as S  # noqa: E402
import solve as SV  # noqa: E402

RT = 0.45                      # trough radius (m)
SLED_H = 0.07                  # sled deck height above the trough surface
MOCHI_R = 0.20
MOCHI_C = np.array([-0.02, 0.0, SLED_H + 0.17])     # in the sled frame (F, L, U): the mochi sits on the deck, slightly squashed
# the cane is held UP (tip high above the mochi, a little ahead): the rig banks with the sled up to ~62 deg, and a cane
# held out to the side then points into the slide's floor (8 Dec: the strikes were hidden behind the inner wall).
# clearance.py checks the shaft, tip and baubles against the wall at every note.
SHAFT_TOP = np.array([0.45, 0.05, 1.00])            # the top of the cane's straight shaft in the sled frame (F, L, U)
GRIP = np.array([0.12, 0.17, 0.34])                 # where the mochi's paw holds the cane
# the candy cane's hook (director, 9 Dec: the straight stick "stabbed" the bauble): from the shaft's top it curls
# forward and down; it strikes with the hook's convex front, like a bell hammer. TIP = the hook's most forward point.
R_HOOK = 0.07
def hook_points(n=13, span=200.0):
    a = SHAFT_TOP - GRIP; a = a / np.linalg.norm(a); f = np.array([1.0, 0, 0]); nv = f - (f @ a) * a; nv /= np.linalg.norm(nv)
    C = SHAFT_TOP + nv * R_HOOK; ph = np.radians(np.linspace(0.0, span, n))
    return np.array([C - nv * R_HOOK * math.cos(p_) + a * R_HOOK * math.sin(p_) for p_ in ph])
_HK = hook_points(181)
TIP = _HK[int(np.argmax(_HK[:, 0]))]                # the striking point (the hook's front)
ARM_Y = 1.55                                        # the crooks' arms come out of the tree's boughs this far toward the
                                                    # tree from the trough's axis (the groove in the tree is cut to ARM_Y)
R_TIP = 0.022                                       # the cane's tip (a sphere for contact)
RIBBON = 0.16                                       # ribbon: from the crook's hook (the pendulum's pivot) to the bauble's top
# CHOSEN: how glancing each hit is. The tip's path passes the bauble's centre at (1 - overlap) x (r + R_TIP), on its
# tree side, so the hit pushes the bauble in toward the tree and the cane slides past (head-on, it would plough
# through). The overlap shrinks with speed (~ v^-1.2) so a fast hit is lighter and the swings stay ~20-75 deg.
OVERLAP_A, OVERLAP_P = float(os.environ.get("OVA", 1.6)), 2.0
OFF_UP, OFF_SIDE = float(os.environ.get("OFFUP", 0.0)), float(os.environ.get("OFFSIDE", 1.0))
def glance(v): return 1.0 - min(0.40, OVERLAP_A * v ** -OVERLAP_P)

_D = np.load(os.path.join(HERE, "out/track.npz")); P, T, K, RIDE = _D["P"], _D["T"], _D["K"], _D["ride"]
FLIGHT = _D["flight"] if "flight" in _D else None; DRIFTC = _D["drift"] if "drift" in _D else None
# round 12 (director: "38초 도약구간 ... 조금 더 위로 향해서 힘차게 올라가면서 ... 지금은 점프가 조오금 짧은 느낌"): a bigger
# jump, DISPLAY (after the last note -- the strikes and the bells are untouched). The solved flight's path in plan is
# stretched by JUMP_SC about the lip (the drift moves with it) and flown over JUMP_D s (was 1.15) on a true-gravity
# parabola (z = z0 + (z1 - z0) u + 4 Hb u (1 - u), Hb = g D^2 / 8): apex ~2.6 m over the lip (was 1.1), launch ~40 deg.
JUMP_D, JUMP_SC = float(os.environ.get("JUMP_D", 1.50)), float(os.environ.get("JUMP_SC", 1.35))
JUMPSTYLE = os.environ.get("JUMPSTYLE", "astra")
if FLIGHT is not None and JUMP_D > 0 and JUMPSTYLE != "astra2":
    _F0 = FLIGHT; _D0 = _F0[-1, 0] - _F0[0, 0]; _u = np.linspace(0.0, 1.0, int(JUMP_D * 1000) + 1)
    _lip = _F0[0, 1:3]; _xy = np.stack([np.interp(_F0[0, 0] + _u * _D0, _F0[:, 0], _F0[:, j]) for j in (1, 2)], 1)
    _xy = _lip + (_xy - _lip) * JUMP_SC; _Hb = 9.81 * JUMP_D ** 2 / 8.0
    _z = _F0[0, 3] + (_F0[-1, 3] - _F0[0, 3]) * _u + 4 * _Hb * _u * (1 - _u); _t = _F0[0, 0] + _u * JUMP_D
    # round 14 (director: "정점 구간에서 0.2초정도 더 길게 느껴졌으면"): a cartoon hang at the apex -- the path is the same,
    # but the clock slows near the top (speed x (1 - HANG exp(-((u - u_apex) / 0.10)^2))), adding JUMP_HANG s
    JUMP_HANG = float(os.environ.get("JUMP_HANG", 0.20))
    if JUMP_HANG > 0:
        _ua = float(_u[int(np.argmax(_z))]); _dtdu = None
        for _c in np.linspace(0.05, 0.95, 181):
            _w = 1 - _c * np.exp(-((_u - _ua) / 0.10) ** 2); _tt = np.concatenate([[0], np.cumsum(0.5 * (1 / _w[1:] + 1 / _w[:-1]) * np.diff(_u))]) * JUMP_D
            if _tt[-1] >= JUMP_D + JUMP_HANG: break
        _t = _F0[0, 0] + _tt * (JUMP_D + JUMP_HANG) / _tt[-1]
    _P3 = np.column_stack([_xy, _z]); _V3 = np.gradient(_P3, _t, axis=0)
    FLIGHT = np.column_stack([_t, _P3, _V3])
    if DRIFTC is not None: DRIFTC = DRIFTC.copy(); DRIFTC[:2] = _lip + (DRIFTC[:2] - _lip) * JUMP_SC
    # round 16 (director: "조금 더 수직방향으로 날아올랐다가 떨어지는 느낌 ... 사인곡선이 아니라 ... 올라가다가 뚝 떨어지는"):
    # JUMPSTYLE "drop" (default) replaces the parabola with an ASYMMETRIC arc: a steep launch (~44 deg) shooting up
    # JUMP_UP s to JUMP_H over the lip, a JUMP_TOP s hang near the top, then a JUMP_DN s drop -- nearly straight down,
    # accelerating ("뚝"). The forward speed leaves the lip at the solved 9.3 m/s and dies away during the rise, so the
    # path in plan is short (~6 m along the solved flight's line); the drift moves to the new landing. DISPLAY.
    if os.environ.get("JUMPSTYLE", "astra") == "drop":
        D1, DH, D2 = (float(os.environ.get(k, d)) for k, d in (("JUMP_UP", 0.85), ("JUMP_TOP", 0.30), ("JUMP_DN", 0.50)))
        JUMP_H = float(os.environ.get("JUMP_H", 3.8)); dt_ = 1e-3; tt = np.arange(0.0, D1 + DH + D2 + dt_ / 2, dt_)
        vh0 = float(np.hypot(*_F0[0, 4:6]))
        def _vh(x):                                   # the forward speed: the lip's, dying away
            if x < D1: return 2.0 + (vh0 - 2.0) * (1 - x / D1) ** 1.5
            if x < D1 + DH: return 2.0 - 0.8 * (x - D1) / DH
            return 1.2 - 0.4 * (x - D1 - DH) / D2
        sh = np.concatenate([[0.0], np.cumsum([_vh(x) * dt_ for x in tt[:-1]])])
        z0, z1 = _F0[0, 3], _F0[-1, 3]; zt = z0 + JUMP_H
        def _zz(x):
            if x < D1: tau = x / D1; return z0 + JUMP_H * (1 - (1 - tau) ** 2)
            if x < D1 + DH: tau = (x - D1) / DH; return zt - 0.06 * tau * tau
            tau = (x - D1 - DH) / D2; return zt - 0.06 - (zt - 0.06 - z1) * tau ** 2.0
        zz = np.array([_zz(x) for x in tt])
        # the plan path: along the solved flight's own line, by distance
        pxy = _F0[:, 1:3]; seg = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pxy, axis=0), axis=1))])
        xy = np.stack([np.interp(sh, seg, pxy[:, j]) for j in (0, 1)], 1)
        P3 = np.column_stack([xy, zz]); t3 = _F0[0, 0] + tt; V3 = np.gradient(P3, t3, axis=0)
        land_old = _F0[-1, 1:3]; FLIGHT = np.column_stack([t3, P3, V3])
        if DRIFTC is not None: DRIFTC = _D["drift"].copy(); DRIFTC[:2] = DRIFTC[:2] + (xy[-1] - land_old)
    # round 17 (director: "이 느낌도 아닌데..."; the 13333 review, 22 of 22: the camera rode the sled, so no arc ever read
    # on screen; and v16's rise slowed as it climbed -- "지수적으로 올라가다가 뚝" asks for the opposite). JUMPSTYLE
    # "rocket" (default): the climb GAINS vertical speed (5 -> 10 m/s over JUMP_UP - 0.2 s) and brakes hard over the last
    # 0.2 s ("ting" at the stop); a JUMP_TOP hang that floats up 5 cm; then a drop that leaves at 4 m/s on its first
    # frame and accelerates (~4 g) into the snow. Forward speed dies fast (a "J" seen side-on), the drift moves there.
    if os.environ.get("JUMPSTYLE", "astra") == "rocket":
        D1, DH, D2 = (float(os.environ.get(k, d)) for k, d in (("JUMP_UP", 0.70), ("JUMP_TOP", 0.40), ("JUMP_DN", 0.42)))
        VZ0, VZ1, BR = 5.0, 10.0, 0.20; JUMP_TAU = float(os.environ.get("JUMP_TAU", 0.60)); dt_ = 1e-3; tt = np.arange(0.0, D1 + DH + D2 + dt_ / 2, dt_)
        vh0 = float(np.hypot(*_F0[0, 4:6])); z0, z1 = _F0[0, 3], _F0[-1, 3]
        def _vz(x):
            if x < D1 - BR: return VZ0 + (VZ1 - VZ0) * (x / (D1 - BR)) ** 1.3
            if x < D1: return VZ1 * (1 - (x - (D1 - BR)) / BR) ** 2
            return 0.0
        zr = z0 + np.concatenate([[0.0], np.cumsum([_vz(x) * dt_ for x in tt[:-1]])]); zt = float(zr[int(round(D1 / dt_))])
        V0D = 4.0; AD = 2 * ((zt + 0.05) - z1 - V0D * D2) / D2 ** 2
        def _zz(x, zr_):
            if x <= D1: return zr_
            if x < D1 + DH: return zt + 0.05 * math.sin(0.5 * math.pi * (x - D1) / DH)
            tau = x - D1 - DH; return zt + 0.05 - V0D * tau - 0.5 * AD * tau * tau
        zz = np.array([_zz(x, zr_) for x, zr_ in zip(tt, zr)])
        def _vh(x):
            if x < D1: return 0.6 + (vh0 - 0.6) * math.exp(-x / JUMP_TAU)
            return 0.6 * max(0.0, 1 - (x - D1) / (DH + D2)) + 0.3
        sh = np.concatenate([[0.0], np.cumsum([_vh(x) * dt_ for x in tt[:-1]])])
        pxy = _F0[:, 1:3]; seg = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pxy, axis=0), axis=1))])
        xy = np.stack([np.interp(sh, seg, pxy[:, j]) for j in (0, 1)], 1)
        P3 = np.column_stack([xy, zz]); t3 = _F0[0, 0] + tt; V3 = np.gradient(P3, t3, axis=0)
        land_old = _F0[-1, 1:3]; FLIGHT = np.column_stack([t3, P3, V3])
        if DRIFTC is not None: DRIFTC = _D["drift"].copy(); DRIFTC[:2] = DRIFTC[:2] + (xy[-1] - land_old)

ASTRA2_CREST, ASTRA2_DROP, ASTRA2_LAND = 24, 31, 49  # frames from the lip at 30 fps


def _astra2_flight(flight):
    # The runners turn up off the kicker, round over, coast 7 cm under the
    # glance, then fall almost plumb. Use the solved snow contact elevation.
    lip, contact = flight[0, 1:4], flight[-1, 1:4]
    heading = flight[0, 4:6] / np.linalg.norm(flight[0, 4:6])
    frames = np.array([0, 12, ASTRA2_CREST, ASTRA2_DROP, ASTRA2_LAND])
    forward = [0.0, 2.35, 2.95, 3.02, 3.20]
    height = [0.0, 2.10, 3.30, 3.30, contact[2] - lip[2]]
    # Hermite tangents in m/s. A zero start and twice the mean speed at
    # contact make the final height segment a gravity-like quadratic.
    speed = [8.0, 3.0, 0.30, 0.30, 0.30]
    fall_duration = (ASTRA2_LAND - ASTRA2_DROP) / 30
    vz = [4.75, 6.0, 0.0, 0.0, 2 * (height[-1] - height[-2]) / fall_duration]
    t = np.arange(ASTRA2_LAND * 32 + 1) / (30 * 32)
    knots = frames / 30.0
    i = np.searchsorted(knots[1:-1], t, side="right")
    dt = knots[i + 1] - knots[i]
    u = (t - knots[i]) / dt

    def hermite(values, slopes):
        a, b = np.asarray(values)[i], np.asarray(values)[i + 1]
        va, vb = np.asarray(slopes)[i], np.asarray(slopes)[i + 1]
        return a + (b - a) * u**2 * (3 - 2 * u) + dt * u * (1 - u) * ((1 - u) * va - u * vb)

    xy = lip[:2] + hermite(forward, speed)[:, None] * heading
    path = np.column_stack((xy, lip[2] + hermite(height, vz)))
    return np.column_stack((flight[0, 0] + t, path, np.gradient(path, t, axis=0, edge_order=2)))


if JUMPSTYLE == "astra2" and FLIGHT is not None:
    solved_contact = FLIGHT[-1, 1:3]
    FLIGHT = _astra2_flight(FLIGHT)
    if DRIFTC is not None:
        DRIFTC = DRIFTC.copy()
        DRIFTC[:2] += FLIGHT[-1, 1:3] - solved_contact

T_LIP = float(RIDE[-1, 0]); T_LAND = float(FLIGHT[-1, 0]) if FLIGHT is not None else 1e9
if JUMPSTYLE == "rocket":            # the stop (the "ting") and the drop's first frame
    T_APEX = T_LIP + float(os.environ.get("JUMP_UP", 0.70)); T_DROP = T_APEX + float(os.environ.get("JUMP_TOP", 0.40))
elif JUMPSTYLE == "astra2" and FLIGHT is not None:
    T_APEX = T_LIP + ASTRA2_CREST / 30
    T_DROP = T_LIP + ASTRA2_DROP / 30
else:
    T_DROP = T_LIP + float(os.environ.get("JUMP_UP", 0.85)) + float(os.environ.get("JUMP_TOP", 0.30)) if JUMPSTYLE == "drop" else T_LAND
    T_APEX = float(FLIGHT[int(np.argmax(FLIGHT[:, 3])), 0]) if FLIGHT is not None else T_LAND
    if JUMPSTYLE == "astra" and FLIGHT is not None:
        # On the rounded v14 arc, the end of the float is when the runners have fallen 5 cm.
        crest = int(np.argmax(FLIGHT[:, 3]))
        T_DROP = float(np.interp(0.05, FLIGHT[crest, 3] - FLIGHT[crest:, 3], FLIGHT[crest:, 0]))
# the ending (DISPLAY; director, 9 Dec: "마지막에 더 깊이 처박혔다가 약간의 pause를 두고 위로 뽁 올라와줘"): the plop
# drives the mochi DIVE m deeper, only the hat's tip out of the snow; a pause; then the head pops out ("뽁") and the
# fairy lights run down the tree from the pop (the payoff after the pause). scene.py and music.py both read these.
DIVE = 0.18                                          # round 10: deeper, and slower ("푸~욱~")
# round 4 (director: "조금 더 pause를 준 다음에 뽁 ... 한 호흡 쉬는거"): one more breath in the snow (1.15 -> 1.75 s); the
# lights wait a beat after the pop (the close-up has to open out first to show the treetop)
# round 6: +0.5 s ("푹 파묻힌 다음에 pause를 조금 더"); round 7: "움찔 한 다음에도 살짝 한템포 더 쉬었다가 뽁 ... 움찔 앞에도
# 한 템포, 나올 때도 한템포" -- plop, 1.55 s still, the twitch (0.3 s), 0.9 s still, pop
T_FALSE = T_LAND + 1.55                              # the hat tip's false start ("헛출발")
T_POP = T_FALSE + 1.20
CASCADE = (T_POP + 0.75, T_POP + 2.65)               # round 8: the lights CLIMB the tree as the camera pulls out, reaching
T_BURST = CASCADE[1] + 0.05                          # the star as it enters the frame; then the star flares and a golden
T_BURST2 = T_BURST + 0.75                            # willow firework showers from it (two bursts)
T_END = T_POP + 5.70                                 # round 8: +1 s for the fireworks
# the opening (director, 9 Dec, round 4: "맨 앞에 0.5~1초 ... 호잇~ 하고 올라타는 애니메이션"): PRE s of story time before
# t = 0 (film frame 0 is t = -PRE). The sled waits at the top; the mochi, perched on the treetop's boughs beside it,
# crouches, hops ("호잇!") over the rim and lands in the seat at T_SEAT; the landing kicks the sled off (0 -> the ride's V0 by t = 0, constant
# push), so from t = 0 on nothing changes (the strikes, the bells, the music's notes all stand).
PRE = 0.78                                           # round 10: the film opens on the crouch (was 0.9: an idle bounce first)
T_TAKEOFF, T_SEAT = -0.62, -0.30
HOP_FROM = np.array([-0.50, 0.80, 0.62])            # perched on the treetop's boughs beside the slide (sled frame)
HOP_H = 0.26                                        # the hop's height over the straight line


def hop_offset(t):
    """the mochi's offset from its seat (sled frame) during the opening hop (scene.hop; camera's framing assist)"""
    if t >= T_SEAT: return np.zeros(3)
    if t < T_TAKEOFF: return HOP_FROM.copy()
    u = (t - T_TAKEOFF) / (T_SEAT - T_TAKEOFF); return HOP_FROM * (1 - u) + np.array([0, 0, 4 * HOP_H * u * (1 - u)])
RJ = json.load(open(os.path.join(HERE, "out/ride.json")))
DS = SV.DS


def at(s):
    if s < 0:                                           # the pre-roll: straight back up the slide's first tangent
        t0 = T[0] / np.linalg.norm(T[0]); return P[0] + t0 * s, t0, K[0].copy()
    x = min(max(s / DS, 0.0), len(P) - 1.001); i = int(x); a = x - i
    p = P[i] * (1 - a) + P[i + 1] * a; t = T[i] * (1 - a) + T[i + 1] * a; k = K[i] * (1 - a) + K[i + 1] * a
    return p, t / np.linalg.norm(t), k


def state(t):
    """s, v at film time t (t = 0 is the film's first frame); beyond the ride's end the sled is held still"""
    if t < 0:                                           # the pre-roll: at rest until the mochi lands, then pushed off --
        # round 14: the push fades to nothing at t = 0 (v = v0 (1 - tau^2), tau = t / T_SEAT), so the camera riding the
        # sled feels no step in acceleration when the solved ride takes over (the camera scan found one at film 0.8 s)
        v0 = float(RIDE[0, 2]); tau = min(max(t, T_SEAT) / T_SEAT, 1.0)
        return v0 * T_SEAT * (tau - tau ** 3 / 3), v0 * (1 - tau * tau)
    t = min(t, RIDE[-1, 0]); return float(np.interp(t, RIDE[:, 0], RIDE[:, 1])), float(np.interp(t, RIDE[:, 0], RIDE[:, 2]))


# DISPLAY (director, 9 Dec: "36초에서 갑자기 영상이 불연속적으로 일어나는게 좀 튀어보임"): the spiral meets the straight
# run-out with a curvature step (0.08 -> 0 /m over 0.6 m), so the sled's lean snapped from 51 deg to level in 2 frames
# and the held cane swung up with it. After the last note the lean now follows the curvature through a sprung lag (a
# sled's roll inertia: ~0.9 Hz, zeta 0.6, ~5 deg overshoot), rejoining the raw curvature before the kicker. Every
# note (s <= 335.2) is untouched, so the strike sim and the bell placement stand.
S_LAG0, S_LAG1, LAG_L, LAG_Z = 335.55, 346.5, 2.2, 0.6
_KL = K.copy()
_i0, _i1 = int(S_LAG0 / DS), min(int(S_LAG1 / DS), len(K) - 1)
_x, _xv = K[_i0].copy(), np.zeros(3)
for _i in range(_i0 + 1, _i1 + 1):
    _xv += ((K[_i] - _x) / LAG_L ** 2 - 2 * LAG_Z * _xv / LAG_L) * DS; _x = _x + _xv * DS
    _w = min(1.0, (_i1 - _i) * DS / 2.0); _KL[_i] = _x * _w + K[_i] * (1 - _w)


def frame(s, v):
    """sled origin (on the trough surface) and its rotation matrix [F, L, U] as columns"""
    p, Tn, k = at(s)
    if S_LAG0 < s < S_LAG1:
        x = s / DS; i = int(x); a = x - i; k = _KL[i] * (1 - a) + _KL[i + 1] * a
    up0 = np.array([0, 0, 1.0]) - Tn[2] * Tn; up0 /= np.linalg.norm(up0)
    g = np.array([0, 0, -SV.G]); g_perp = g - (g @ Tn) * Tn
    N = v * v * k - g_perp; n = N - (N @ Tn) * Tn; n /= np.linalg.norm(n)
    C = p + up0 * RT                                    # the half-pipe's axis
    o = C - n * RT                                      # contact point on the wall
    U = n; L = np.cross(U, Tn); L /= np.linalg.norm(L); F = np.cross(L, U)
    return o, np.stack([F, L, U], 1)


if JUMPSTYLE in ("astra", "astra2"):
    _lip_tangent = at(RIDE[-1, 1])[1]
    _astra_lip_pitch = math.asin(_lip_tangent[2])


def sled_pose(t):
    """the sled's origin and frame [F, L, U] at film time t: on the slide (solve.py), in the air after the kicker's lip
    (the flight, solve.py: gravity + drag; the sled pitches with its velocity), then settled in the snow drift (DISPLAY:
    it sinks 30 cm over 0.12 s, nose down 12 deg)"""
    if FLIGHT is None or t <= T_LIP:
        s, v = state(t); return frame(s, v)
    z = np.array([0, 0, 1.0])
    def fr(F):
        F = F / np.linalg.norm(F); U = z - (z @ F) * F; U /= np.linalg.norm(U); L = np.cross(U, F); return np.stack([F, L, U], 1)
    if t < T_LAND:
        p = np.array([np.interp(t, FLIGHT[:, 0], FLIGHT[:, j]) for j in (1, 2, 3)])
        v = np.array([np.interp(t, FLIGHT[:, 0], FLIGHT[:, j]) for j in (4, 5, 6)])
        h = float(np.hypot(v[0], v[1])); hd = v[:2] / h if h > 1e-6 else FLIGHT[0, 4:6] / np.linalg.norm(FLIGHT[0, 4:6])
        pitch = max(-math.radians(40), min(math.radians(44), math.atan2(v[2], max(h, 1e-6))))   # round 16: the sled's
        if JUMPSTYLE == "rocket": pitch = math.radians(_rocket_pitch(t - T_LIP))
        if JUMPSTYLE == "astra2":
            # Keep the bow below the smile. Level before the look, dip the
            # runners on release, and meet the existing level contact pose.
            if t < T_DROP:
                u = min(1.0, (t - T_LIP) / (T_APEX - T_LIP - 0.10))
                pitch = _astra_lip_pitch * math.cos(0.5 * math.pi * u) ** 2
            else:
                u = (t - T_DROP) / (T_LAND - T_DROP)
                pitch = -math.radians(9) * math.sin(math.pi * u) ** 2
        if JUMPSTYLE == "astra":
            # Carry the kicker's deck angle across the lip. Tip into the fall, then
            # flare the runners level with the snow for the existing impact pose.
            if t <= T_APEX:
                u = (t - T_LIP) / (T_APEX - T_LIP)
                pitch = _astra_lip_pitch * math.cos(0.5 * math.pi * u) ** 2
            else:
                u = (t - T_APEX) / (T_LAND - T_APEX)
                pitch = -math.radians(16) * math.sin(math.pi * u) ** 2
        return p, fr(np.array([hd[0] * math.cos(pitch), hd[1] * math.cos(pitch), math.sin(pitch)]))   # pitch kept sane
    vl = FLIGHT[-1, 4:7].copy(); vl[2] = 0.0; age = t - T_LAND; k = min(1.0, age / 0.12)
    F = fr(vl)[:, 0]; a = math.radians(-12 * k + (ROCKET_PL * (1 - k) if JUMPSTYLE == "rocket" else 0.0))
    Fn = F * math.cos(a) + z * math.sin(a); p = FLIGHT[-1, 1:4] - z * 0.30 * k
    return p, fr(Fn)


# round 17: the rocket's sled pitch is SCRIPTED, not the velocity's (a near-vertical climb stood the sled on end and its
# underside hid the face from the low front camera): it leaves the kicker at its angle, levels out over the climb,
# tips 8 deg nose-down for the hang (the curled bow below the chin) and 20 deg in the drop; the plop eases it to -12
ROCKET_PL = -20.0


def _rocket_pitch(x):
    D1, DH = T_APEX - T_LIP, T_DROP - T_APEX; land = T_LAND - T_LIP
    p0 = math.degrees(math.atan2(FLIGHT[0, 6], math.hypot(*FLIGHT[0, 4:6])))
    ks = [(0.0, p0), (0.30, 10.0), (D1 - 0.08, 0.0), (D1 + 0.10, -8.0), (D1 + DH, -8.0), (land, ROCKET_PL)]
    for (xa, pa), (xb, pb) in zip(ks, ks[1:]):
        if x <= xb: u = min(max((x - xa) / (xb - xa), 0.0), 1.0); return pa + (pb - pa) * u * u * (3 - 2 * u)
    return ROCKET_PL


def to_world(s, v, local):
    o, R = frame(s, v); return o + R @ np.asarray(local)


def bank_deg(s, v):
    p, Tn, k = at(s); up0 = np.array([0, 0, 1.0]) - Tn[2] * Tn; up0 /= np.linalg.norm(up0)
    _, R = frame(s, v); return math.degrees(math.atan2(-(R[:, 2] @ np.cross(up0, Tn)), R[:, 2] @ up0))


# bauble sizes from pitch: a thin glass shell of fixed wall thickness rings at f ~ h / R^2, so R ~ f^-1/2.
# Anchored at 15 cm radius for the lowest note (D5 sounding, a giant bauble for a giant tree); the highest (D6) is 10.6 cm.
F_LOW = S.freq_m(min(n["midi"] for n in S.NOTES))
def bauble_r(m): return 0.150 * (S.freq_m(m) / F_LOW) ** -0.5


# director, 9 Dec: golden BELL ornaments instead of glass baubles ("황금색 종이 다가오다가 충돌하면 반짝"). The bell's
# outline in units of r, z measured from the reference centre c (the crown sits at c + r, as the sphere's top did):
BELL = [(0.00, 1.00), (0.28, 0.95), (0.42, 0.80), (0.48, 0.55), (0.55, 0.20), (0.70, -0.20), (0.92, -0.50),
        (1.08, -0.70), (1.10, -0.78)]
def bell_hull(r, segs=16):
    """the bell's outer surface as points (relative to c), for MuJoCo's convex hull"""
    pts = []
    for rad, z in BELL:
        if rad == 0: pts.append((0.0, 0.0, z * r)); continue
        for k in range(segs):
            a = 2 * math.pi * k / segs; pts.append((rad * r * math.cos(a), rad * r * math.sin(a), z * r))
    return np.array(pts)


PALETTE = {"D": (0.80, 0.05, 0.06), "E": (0.95, 0.55, 0.10), "F#": (0.95, 0.80, 0.25), "G": (0.08, 0.55, 0.22),
           "A": (0.10, 0.35, 0.85), "B": (0.45, 0.15, 0.70), "C": (0.95, 0.40, 0.65), "D'": (0.92, 0.88, 0.80),
           "E'": (0.20, 0.75, 0.80)}


def colour(n):
    key = n["name"][:-1]
    if n["name"] in ("D5", "E5"): key = key + "'"
    return PALETTE[key]


def tip_at(t):
    s, v = state(t); return to_world(s, v, TIP)


def first_contact(c, D, tn):
    """the first time near tn at which the tip's sphere touches a sphere of radius D - R_TIP at c (1 ms grid + linear)"""
    ts = np.arange(tn - 0.08, tn + 0.08, 1e-3); dist = np.array([np.linalg.norm(tip_at(t) - c) for t in ts]) - D
    k = int(np.argmax(dist <= 0)) if (dist <= 0).any() else None
    if not k: return None
    return ts[k - 1] + (ts[k] - ts[k - 1]) * dist[k - 1] / (dist[k - 1] - dist[k])


def baubles():
    """[{i, t, s, v, m, r, c (centre at rest), pivot, col}]. First contact is at the note: the centre sits where the
    tip's path, offset sideways by h = glance(v) (r + R_TIP) toward the tree, is ahead of the tip at the note by
    sqrt(D^2 - h^2), D = r + R_TIP; then slid along the path until the contact on the real (curved) path is on time."""
    cache = os.path.join(HERE, "out/baubles.json")
    if os.path.exists(cache) and os.path.getmtime(cache) > max(os.path.getmtime(__file__), os.path.getmtime(os.path.join(HERE, "out/ride.json"))) \
            and not any(os.environ.get(k) for k in ("OVA", "OFFUP", "OFFSIDE")):
        return json.load(open(cache))
    out = []
    for n, tn, sn, vn in zip(S.NOTES, RJ["t_notes"], RJ["s_notes"], RJ["v_notes"]):
        r = bauble_r(n["midi"]); D = r + R_TIP; h = glance(vn) * D
        tip = to_world(sn, vn, TIP); tip2 = to_world(sn + 1e-3, vn, TIP)
        d = (tip2 - tip) / np.linalg.norm(tip2 - tip)
        _, R = frame(sn, vn); side = R[:, 1] - (R[:, 1] @ d) * d; side[2] = 0.0; side /= np.linalg.norm(side)   # level, toward the tree
        upv = np.array([0, 0, 1.0]) - d[2] * d; upv /= np.linalg.norm(upv)
        # the tip passes BELOW and a little to the tree side of the centre: the hit lifts the bauble forward and up (a
        # swing across the screen from the side camera, director 8 Dec: "흔들림이 충분히 살지 않더라") and knocks the cane down
        off = OFF_UP * upv + OFF_SIDE * side; off /= np.linalg.norm(off)
        c = tip + d * math.sqrt(D * D - h * h) + off * h
        for _ in range(3):
            tc = first_contact(c, D, tn)
            if tc is None: break
            c = c + d * vn * (tn - tc)
        out.append(dict(i=n["i"], t=tn, s=sn, v=vn, m=n["midi"], r=r, c=c.tolist(),
                        pivot=(c + np.array([0, 0, r + RIBBON])).tolist(), col=colour(n), name=n["name"]))
    return out


def placed():
    """the baubles where strike.py hung them (on the real, wobbling cane's path); else the rest-pose placement"""
    f = os.path.join(HERE, f"out/baubles_struck{TAG}.json")
    return json.load(open(f)) if os.path.exists(f) else baubles()


CANE_GAIN = float(os.environ.get("CANE_GAIN", 4.04))   # round 10: 4.25 (between v8 and v9); round 14: -5 %   # 2.5 -> 3.5 -> 5.0 (round 9: "펜싱처럼 찌르는 기분"; clearance.py: OK, the known 1-frame graze 1.2 cm)


def cane_display(q, t, hits):
    """DISPLAY (9 Dec panel): the firm grip (strike.py, 3.5 Hz) peaks ~2 frames after a hit but only ~4-8 deg; the shown
    recoil is the simulated turn x CANE_GAIN, faded to x1 over the 0.10 s before each hit and back in over the 0.03 s
    after it -- so at every contact the shown cane IS the simulated one (it can sit up to 5 deg off rest when hits
    crowd), and between hits it kicks back harder and swings forward into the next strike. q: wxyz, identity = rest."""
    w0 = min(max(q[0], -1.0), 1.0); ang = 2 * math.acos(abs(w0))
    if ang < 1e-9: return np.array([1.0, 0, 0, 0])
    i = int(np.searchsorted(hits, t, side="right"))
    a = (t - hits[i - 1]) / 0.03 if i > 0 else 1.0; b = (hits[i] - t) / 0.10 if i < len(hits) else 1.0
    u = min(max(min(a, b), 0.0), 1.0); u = u * u * (3 - 2 * u)
    g = 1 + (CANE_GAIN - 1) * u
    ax = np.array(q[1:]) * (1 if w0 >= 0 else -1); ax /= np.linalg.norm(ax); h = ang * g / 2
    return np.concatenate([[math.cos(h)], ax * math.sin(h)])


if __name__ == "__main__":
    B = baubles()
    banks = [bank_deg(b["s"], b["v"]) for b in B]
    print(f"{len(B)} baubles, r {min(b['r'] for b in B) * 100:.1f}..{max(b['r'] for b in B) * 100:.1f} cm; bank at the notes {min(banks):.1f}..{max(banks):.1f} deg")
    json.dump(B, open(os.path.join(HERE, "out/baubles.json"), "w"), indent=0)
    err = [(first_contact(np.array(b["c"]), b["r"] + R_TIP, b["t"]) - b["t"]) * 1000 for b in B]
    print(f"first contact on the real path vs note: {min(err):+.2f} .. {max(err):+.2f} ms")


FACE_KNEE, FACE_MAX = 70.0, 95.0


def face_dir(fwd, to_cam, t):
    """DISPLAY: the way the mochi's face looks (world): between the travel direction and the camera (35 / 65 %), but
    never turned back against the motion (director, 9 Dec, 22-23 s: "진행방향과 반대가 될 필요까지는 없겠더라") -- the
    turn from forward eases off past 70 deg and stays under 95 deg (a soft knee, no snap)"""
    fwd = np.asarray(fwd, float); fwd = fwd / np.linalg.norm(fwd)
    F = 0.35 * fwd + 0.65 * np.asarray(to_cam); F /= np.linalg.norm(F)
    th = math.degrees(math.acos(min(max(F @ fwd, -1.0), 1.0)))
    if th <= FACE_KNEE: return F
    th2 = FACE_KNEE + (FACE_MAX - FACE_KNEE) * math.tanh((th - FACE_KNEE) / (FACE_MAX - FACE_KNEE))
    sd = F - (F @ fwd) * fwd; n = np.linalg.norm(sd)
    sd = sd / n if n > 1e-6 else np.array([0, 0, 1.0])
    a = math.radians(th2); return fwd * math.cos(a) + sd * math.sin(a)
