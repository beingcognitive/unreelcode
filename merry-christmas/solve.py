"""Joy to the World v2 (unreel()): the sleigh-speed solve, the track, the bell placement (glancing contact), the bell
swing (a simulated pendulum pushed by the passing mallet), and the checks.

Sleigh (1-D, along the track's arc length s; from rest at t = 0):
    m dv/dt = m g sin(th) - mu N - 1/2 rho CdA v^2,    N = m sqrt((g cos th)^2 + (v^2 kappa)^2)
  The curve is banked for this run (bank = atan(v^2 kappa / (g cos th))), so the runners carry the centripetal load.

The strike (v2): the rider HOLDS the mallet still, out to the right. Its felt head (radius R_HEAD) rides along with the
sleigh on a fixed line in the rider's frame, P_HEAD = (ahead, right, up). Each bell hangs plumb with its rim reaching
DELTA into that line, so the head brushes the bell's near side, tangentially, carried by the sleigh's own motion.
  - Note time = the instant the head first touches the rim: |head_xy - bell_axis_xy| = R_bell(at head height) + R_HEAD.
  - Bell placement: the axis is put so that this first touch happens exactly at t_n on the solved trajectory.
  - Bell response: a damped pendulum about the horizontal track-tangent axis at its crown (outward positive), with the
    passing head as an unyielding moving constraint (small-angle contact geometry: the bell surface at the head's
    height moves out by l sin(theta)). DELTA is chosen per bell (bisection) so that every bell swings about 22 degrees:
    slow passes need a deeper brush, fast ones only a graze.

Checks: an independent forward run (Dormand-Prince 5(4), and MuJoCo) finds each first-touch time; error vs t_n.
  python solve.py -> out/solve.json, out/bells_table.md
"""
import math, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
g = 9.81
P0 = dict(M=160.0, CDA=0.75, RHO=1.30, MU=0.05, TH_DEG=8.0)
BPM = 100.0; BEAT = 60.0 / BPM
T0 = 4.5                       # sim time of the first strike
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def midi(n): return 12 * (int(n[-1]) + 1) + NOTE[n[0]] + (1 if "#" in n else 0)
def freq(n): return 440.0 * 2 ** ((midi(n) - 69) / 12)
# ANTIOCH (Lowell Mason, 1839; public domain), first verse, D major, 2/4. Beats = quarter notes. 19 bars, 57 notes.
BARS = [[("D5", 1), ("C#5", .75), ("B4", .25)], [("A4", 1.5), ("G4", .5)], [("F#4", 1), ("E4", 1)], [("D4", 1.5), ("A4", .5)],
        [("B4", 1.5), ("B4", .5)], [("C#5", 1.5), ("C#5", .5)], [("D5", 1.5), ("D5", .5)],
        [("D5", .5), ("C#5", .5), ("B4", .5), ("A4", .5)], [("A4", .75), ("G4", .25), ("F#4", .5), ("D5", .5)],
        [("D5", .5), ("C#5", .5), ("B4", .5), ("A4", .5)], [("A4", .75), ("G4", .25), ("F#4", .5), ("F#4", .5)],
        [("F#4", .5), ("F#4", .5), ("F#4", .5), ("F#4", .25), ("G4", .25)], [("A4", 1.5), ("G4", .25), ("F#4", .25)],
        [("E4", .5), ("E4", .5), ("E4", .5), ("E4", .25), ("F#4", .25)], [("G4", 1.5), ("F#4", .25), ("E4", .25)],
        [("D4", .5), ("D5", 1), ("B4", .5)], [("A4", .75), ("G4", .25), ("F#4", .5), ("G4", .5)], [("F#4", 1), ("E4", 1)], [("D4", 2)]]
assert all(abs(sum(d for _, d in b) - 2) < 1e-9 for b in BARS)
# v9: SONG 2, straight on: "Deck the Halls" (traditional Welsh "Nos Galan", public domain), D major, 4/4, 126 BPM.
# Lines 1, 2 and 4 share the melody (the simplified common form); line 3 rises. Beats = quarter notes. 16 bars, 68 notes.
_L1 = [[("A4", 1.5), ("G4", .5), ("F#4", 1), ("E4", 1)], [("D4", 1), ("E4", 1), ("F#4", 1), ("D4", 1)],
       [("E4", .5), ("F#4", .5), ("G4", .5), ("E4", .5), ("F#4", 1.5), ("E4", .5)], [("D4", 1), ("C#4", 1), ("D4", 2)]]
_L3 = [[("E4", 1.5), ("F#4", .5), ("G4", 1), ("E4", 1)], [("F#4", 1.5), ("G4", .5), ("A4", 1), ("E4", 1)],
       [("F#4", .5), ("G4", .5), ("A4", 1), ("B4", .5), ("C#5", .5), ("D5", 1)], [("C#5", 1), ("B4", 1), ("A4", 2)]]
BARS2 = _L1 + _L1 + _L3 + _L1
# v13 ending (the director's "mi - sol - high do" ta-da, in the film's key, D major): the last line keeps its first two
# bars "A G F# E | D E F# D" and then sings "B B B B A G | F# (held) | A (held) | D5 (long, ringing)". "R" = a rest: it lengthens the previous pot's
# beat (the time to the next strike) and makes no pot. ENDING=12 restores the v12 melody.
ENDING = os.environ.get("ENDING", "14"); ENDING13 = ENDING in ("13", "14")     # (ENDING13: the v13+ ending code paths)
HOLD = 2 if ENDING == "14" else 4                                                  # v14: mi and sol held 4 eighths (2 beats)
if ENDING == "13":
    BARS2 = _L1 + _L1 + _L3 + _L1[:2] + [[("B4", .5), ("B4", .5), ("B4", .5), ("B4", .5), ("A4", 1.5), ("G4", .5)],
                                          [("F#4", 4)], [("A4", 4)], [("D5", 4)]]   # v13c: the director's exact line
elif ENDING == "14":                     # v14: the director's shorter holds: mi and sol 4 eighths each, high do 2+ ringing
    BARS2 = _L1 + _L1 + _L3 + _L1[:2] + [[("B4", .5), ("B4", .5), ("B4", .5), ("B4", .5), ("A4", 1.5), ("G4", .5)],
                                          [("F#4", 2), ("A4", 2)], [("D5", 4)]]   # D5 written as a bar: it rings into the ending
    # (eighths): B1 B1 B1 B1 A3 G1 | F#8 | A8 | D5 8~ -- the original rhythm up to mi, then mi, sol, high do a full bar each
assert all(abs(sum(d for _, d in b) - 4) < 1e-9 for b in BARS2)


def _merge_rests(bars):
    """flatten bars to (note, beats to the next strike), folding rests into the note before them"""
    out = []
    for b in bars:
        for nm, d in b:
            if nm == "R": out[-1] = (out[-1][0], out[-1][1] + d)
            else: out.append((nm, d))
    return out
BPM2 = 126.0; BEAT2 = 60.0 / BPM2
PICKUP2 = 2                    # beats of song 2's tempo between Joy's last note ending and Deck's first strike
SONG = [n for b in BARS for n in b] + _merge_rests(BARS2)
BAR_OF = [k for k, b in enumerate(BARS) for _ in b] + [len(BARS) + k for k, b in enumerate(BARS2) for nm, _ in b if nm != "R"]
N1 = sum(len(b) for b in BARS)
T2 = T0 + sum(d for b in BARS for _, d in b) * BEAT + PICKUP2 * BEAT2      # sim time of song 2's first strike
def note_beat(i): return BEAT if i < N1 else BEAT2
D5_DIAM = 0.30                 # bell diameter for D5 (display scale); f ~ 1/D for a geometrically scaled family
P_HEAD = (1.55, 1.45, 0.92)    # (v6 tried 0.70 = shorter snowmen: rejected, see NOTES) mallet head centre in the rider frame (ahead, right, up), held still
R_HEAD = 0.045
EYE = (0.0, 0.0, 1.45)
R_TURN = 120.0
S_IN = (2.0, 16.0); S_OUT = (250.0, 275.0); R_LEFT = 150.0; S_LEFT = (285.0, 310.0); S_LEFT_OUT = (430.0, 460.0)   # v9: the left arc ends; then straight
SWING_TARGET = math.radians(22.0); SWING_TAU = 2.5      # target swing amplitude; free-swing decay time (s)
PROF = [(0, .5), (.04, .49), (.1, .44), (.2, .385), (.35, .345), (.5, .325), (.65, .31), (.8, .29), (.9, .25), (.96, .17), (1, 0.0)]
H_STRIKE = 0.06                # the head meets the bell this far above the lip (fraction of bell height): the sound bow


def bell_r(D, zf): return D * float(np.interp(zf, [z for z, _ in PROF], [r for _, r in PROF]))


def smooth(u): u = np.clip(u, 0.0, 1.0); return u * u * (3 - 2 * u)


# v10: the layout follows the music. CURVES are (sim t start, sim t end, signed radius m; + = left) per musical phrase;
# they are converted to arc length with the solved s(t) (iterated, since curvature feeds back into the friction).
# The slope eases from 8 deg to SLOPE2 after Joy so Deck's speed stays watchable (the same ODE decides the speed).
CURVES = [(4.5, 9.3, -60.0), (9.3, 12.9, 120.0), (12.9, 17.7, -80.0), (17.7, 22.5, 140.0), (22.5, 26.9, -100.0),   # Joy
          (27.0, 28.4, 60.0),                                                                          # the turnaround swing
          (28.4, 35.9, -100.0), (35.9, 43.5, 160.0), (43.5, 51.1, -110.0), (51.1, 56.5, 180.0)]        # Deck, by line
# v12: Deck gets one curve per HALF-phrase (2 bars, 3.81 s), alternating right/left, starting right after the left swing
# at the song change (kept); radii chosen for ~2 m/s^2 of lateral acceleration at the solved speed; straight run-out
# to the take-off ramp after 57.9 s
_DB = [28.4 + 3.81 * k for k in range(8)] + [57.9]
_DR = [-105.0, 95.0, -85.0, 80.0, -72.0, 70.0, -66.0, 66.0]
if ENDING13: _DB[8] = 56.5      # v13: the 8th curve is cut to the "B B B B A G" bar, so the held mi (56.82 s) is on the
                                # straight run-out; sol on the drop-in, high do on the kicker (cache/layout13.py)
CURVES = CURVES[:6] + [(_DB[k], _DB[k + 1], _DR[k]) for k in range(8)]
# v12 take-off (track geometry CHOSEN, the ride over it SIMULATED by the same ODE): after the last snowman the slope
# steepens (a drop-in) so the sleigh speeds up, then a concave kicker turns it to KICK_DEG uphill; the lip is where the
# track ends and the ballistic flight begins. The snow then falls away steeply beyond the lip.
DROP_DEG, L_DROP_IN, L_DROP = 20.0, 6.0, 20.0
KICK_DEG, L_KICK = 20.0, 11.0
LAND_DEG, L_LAND = 34.0, 14.0
# v10b: RIGHT turns (toward the striker side) on the busiest phrases -- the camera swings toward the thrown pots -- and
# gentler LEFT turns between them (left turns swing the view away from the pots)
SLOPE2_DEG = 5.0; SLOPE_T = 27.0; SLOPE_RAMP = 40.0
_LAYOUT_PATH = os.path.join(HERE, "out/layout.json")
LAYOUT = json.load(open(_LAYOUT_PATH)) if os.path.exists(_LAYOUT_PATH) else None    # {"segs": [[s0, s1, k]], "s_slope": s}


def kappa(s):
    """plan curvature (1/m), positive = left turn: smooth ramps over the first and last 25 % of each arc"""
    s = np.asarray(s, float); k = np.zeros_like(s)
    if LAYOUT is None:
        right = -(1 / R_TURN) * smooth((s - S_IN[0]) / (S_IN[1] - S_IN[0])) * (1 - smooth((s - S_OUT[0]) / (S_OUT[1] - S_OUT[0])))
        return right
    for s0, s1, kk in LAYOUT["segs"]:
        r = 0.25 * (s1 - s0)
        k = k + kk * smooth((s - s0) / r) * (1 - smooth((s - (s1 - r)) / r))
    return k


def theta(s):
    """slope (rad, + = downhill): 8 deg, easing to SLOPE2 over SLOPE_RAMP m from the arc length where Joy ends.
    v12: then the take-off profile from LAYOUT['s_drop']: drop-in to DROP_DEG, a kicker to -KICK_DEG (uphill) ending at
    the lip, and beyond the lip the snow falling away at LAND_DEG"""
    s = np.asarray(s, float); s2 = LAYOUT["s_slope"] if LAYOUT else 1e9
    th = 8.0 + (SLOPE2_DEG - 8.0) * smooth((s - s2) / SLOPE_RAMP)
    if LAYOUT and "s_drop" in LAYOUT:
        sd = LAYOUT["s_drop"]; sk = sd + L_DROP; sl = sk + L_KICK
        th = th + (DROP_DEG - th) * smooth((s - sd) / L_DROP_IN)
        th = th + (-KICK_DEG - th) * smooth((s - sk) / L_KICK)
        th = np.where(s > sl, LAND_DEG + (8.0 - LAND_DEG) * smooth((s - sl - L_LAND) / 20.0), th)
    return np.radians(th)


def s_lip():
    return LAYOUT["s_drop"] + L_DROP + L_KICK if (LAYOUT and "s_drop" in LAYOUT) else None


def accel(v, s, p):
    th = float(theta(s)) + math.radians(p["TH_DEG"] - 8.0); k = float(kappa(s))
    kv = -float(theta(s + 0.05) - theta(s - 0.05)) / 0.1                  # v12: vertical curvature (concave up > 0)
    N = math.sqrt((g * math.cos(th) + v * v * kv) ** 2 + (v * v * k) ** 2)
    fr = p["MU"] * N                 # tan(th) > mu, so the sleigh moves off from rest at once
    return g * math.sin(th) - fr - 0.5 * p["RHO"] * p["CDA"] * v * v / p["M"]


# ------------------------------------------------------------------------------------------------ the solve (RK4, 1 ms)
def rk4(p, T, dt=1e-3):
    n = int(round(T / dt)) + 1; t = np.arange(n) * dt; s = np.zeros(n); v = np.zeros(n)
    for i in range(1, n):
        s0, v0 = s[i - 1], v[i - 1]
        k1s, k1v = v0, accel(v0, s0, p)
        k2s, k2v = v0 + 0.5 * dt * k1v, accel(v0 + 0.5 * dt * k1v, s0 + 0.5 * dt * k1s, p)
        k3s, k3v = v0 + 0.5 * dt * k2v, accel(v0 + 0.5 * dt * k2v, s0 + 0.5 * dt * k2s, p)
        k4s, k4v = v0 + dt * k3v, accel(v0 + dt * k3v, s0 + dt * k3s, p)
        s[i] = s0 + dt / 6 * (k1s + 2 * k2s + 2 * k3s + k4s); v[i] = v0 + dt / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
    return t, s, v


def hermite(tq, t, s, v):
    """s(tq) by cubic Hermite on the RK4 samples (uses v as ds/dt)"""
    i = int(np.clip(np.searchsorted(t, tq) - 1, 0, len(t) - 2)); h = t[i + 1] - t[i]; u = (tq - t[i]) / h
    h00, h10, h01, h11 = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2
    return h00 * s[i] + h10 * h * v[i] + h01 * s[i + 1] + h11 * h * v[i + 1]


# ------------------------------------------------------------------------------------------------ track geometry
class Track:
    """plan heading psi(s) from kappa, horizontal position from cos(th) ds, z = -s sin(th); bank from the solved v(s)"""
    def __init__(self, th_deg, s_grid_v=None, v_of_s=None, ds=0.01, s0=-40.0, s1=900.0):
        self.S = np.arange(s0, s1 + ds, ds)
        self.TH = theta(self.S) + math.radians(th_deg - 8.0); self.th = float(self.TH[0])
        k = kappa(self.S)
        psi = np.concatenate([[0.0], np.cumsum(0.5 * (k[1:] + k[:-1]) * ds)])
        psi -= np.interp(0.0, self.S, psi)
        self.PSI = psi + math.pi / 2                       # start heading north (+y)
        c = np.cos(self.TH); cm = 0.5 * (c[1:] + c[:-1])
        x = np.concatenate([[0.0], np.cumsum(0.5 * (np.cos(self.PSI[1:]) + np.cos(self.PSI[:-1])) * ds * cm)])
        y = np.concatenate([[0.0], np.cumsum(0.5 * (np.sin(self.PSI[1:]) + np.sin(self.PSI[:-1])) * ds * cm)])
        z = np.concatenate([[0.0], np.cumsum(-0.5 * (np.sin(self.TH[1:]) + np.sin(self.TH[:-1])) * ds)])
        x -= np.interp(0.0, self.S, x); y -= np.interp(0.0, self.S, y); z -= np.interp(0.0, self.S, z)
        self.X, self.Y, self.Z = x, y, z
        self.K = k
        if v_of_s is not None:
            vv = np.interp(self.S, s_grid_v, v_of_s, left=0.0, right=v_of_s[-1])
            self.BANK = np.arctan(vv * vv * (-k) / (g * c))          # positive = right side down (right turn), fully banked
        else:
            self.BANK = np.zeros_like(self.S)

    def at(self, s):
        x = np.interp(s, self.S, self.X); y = np.interp(s, self.S, self.Y); z = np.interp(s, self.S, self.Z)
        psi = np.interp(s, self.S, self.PSI); ph = np.interp(s, self.S, self.BANK)
        return np.array([x, y, z]), psi, ph

    def frame(self, s):
        """origin (track centreline point) and rotation matrix whose columns are forward, right, up (world)"""
        P, psi, ph = self.at(s); th = float(np.interp(s, self.S, self.TH))
        T = np.array([math.cos(th) * math.cos(psi), math.cos(th) * math.sin(psi), -math.sin(th)])
        r0 = np.array([math.sin(psi), -math.cos(psi), 0.0]); u0 = np.cross(r0, T)
        u = math.cos(ph) * u0 + math.sin(ph) * r0; r = math.cos(ph) * r0 - math.sin(ph) * u0
        return P, np.stack([T, r, u], 1)

    def local_to_world(self, s, loc):
        P, Rm = self.frame(s); return P + Rm @ np.asarray(loc, float)


# ------------------------------------------------------------------------------------------------ the strike geometry
def head_xyz(tq, t, s, v, tr):
    return tr.local_to_world(hermite(tq, t, s, v), P_HEAD)


def touch_dist(tq, t, s, v, tr, axis_xy):
    h = head_xyz(tq, t, s, v, tr); return math.hypot(h[0] - axis_xy[0], h[1] - axis_xy[1])


def place(tn, t, s, v, tr, D, delta):
    """bell axis (plan) such that the head first touches the rim at tn, reaching delta into it"""
    Hp = head_xyz(tn, t, s, v, tr); dt = 1e-3
    u = head_xyz(tn + dt, t, s, v, tr) - head_xyz(tn - dt, t, s, v, tr); u[2] = 0; u /= np.linalg.norm(u)
    n = np.array([u[1], -u[0], 0.0])                       # right of the head's motion = outward
    Rc = bell_r(D, H_STRIKE) + R_HEAD
    ax = Hp + u * math.sqrt(Rc ** 2 - (Rc - delta) ** 2) + n * (Rc - delta)
    return ax[:2], Hp, u, n, Rc


def head_path(tq, t, s, v, tr):
    """vectorised head positions (world) at times tq"""
    tq = np.asarray(tq, float); sr = np.interp(tq, t, s)
    i = np.clip(np.searchsorted(t, tq) - 1, 0, len(t) - 2); h = t[i + 1] - t[i]; u = (tq - t[i]) / h
    sr = (2 * u**3 - 3 * u**2 + 1) * s[i] + (u**3 - 2 * u**2 + u) * h * v[i] + (-2 * u**3 + 3 * u**2) * s[i + 1] + (u**3 - u**2) * h * v[i + 1]
    x = np.interp(sr, tr.S, tr.X); y = np.interp(sr, tr.S, tr.Y); z = np.interp(sr, tr.S, tr.Z)
    psi = np.interp(sr, tr.S, tr.PSI); ph = np.interp(sr, tr.S, tr.BANK); th = np.interp(sr, tr.S, tr.TH)
    T = np.stack([np.cos(th) * np.cos(psi), np.cos(th) * np.sin(psi), -np.sin(th)], 1)
    r0 = np.stack([np.sin(psi), -np.cos(psi), np.zeros_like(psi)], 1); u0 = np.cross(r0, T)
    uu = np.cos(ph)[:, None] * u0 + np.sin(ph)[:, None] * r0; rr = np.cos(ph)[:, None] * r0 - np.sin(ph)[:, None] * u0
    a, b_, c = P_HEAD
    return np.stack([x, y, z], 1) + a * T + b_ * rr + c * uu


def swing(tn, t, s, v, tr, axis_xy, Rc, ell, Leff, n_out, T=4.0, dt_c=2e-5, dt_f=1e-3):
    """pendulum about the horizontal tangent axis (theta > 0 = mouth outward), with the passing head as a moving
    unilateral constraint: l*sin(theta) >= penetration(t). Returns times (from tn), theta, and the release state."""
    damp = 1.0 / SWING_TAU
    tc = np.arange(0.0, 0.3, dt_c); hp = head_path(tn + tc, t, s, v, tr)
    pen = Rc - np.hypot(hp[:, 0] - axis_xy[0], hp[:, 1] - axis_xy[1])
    need = np.arcsin(np.clip(pen, 0.0, None).clip(max=ell) / ell)
    th, om = 0.0, 0.0; ts = [0.0]; ths = [0.0]; rel = None; k = 0
    for k in range(1, len(tc)):
        om += (-(g / Leff) * math.sin(th) - 2 * damp * om) * dt_c; th += om * dt_c
        if th < need[k]:
            om = max(om, (need[k] - need[k - 1]) / dt_c); th = need[k]
        if k % 100 == 0: ts.append(tc[k]); ths.append(th)
        if rel is None and pen[k] < 0 and pen[k] < pen[k - 1] and tc[k] > 0.002: rel = (tc[k], th, om)
        if rel is not None and tc[k] > rel[0] + 0.005: break
    tt = tc[k]
    while tt < T:                                             # free swing (semi-implicit Euler, 1 ms)
        om += (-(g / Leff) * math.sin(th) - 2 * damp * om) * dt_f; th += om * dt_f; tt += dt_f
        if tt - ts[-1] >= 2e-3 - 1e-12: ts.append(tt); ths.append(th)
        if T < 1.0 and om < 0: break                          # amplitude only: stop at the turning point
    return np.array(ts), np.array(ths), rel


def amp_for(delta, tn, t, s, v, tr, D, Hb):
    ax, Hp, u, n, Rc = place(tn, t, s, v, tr, D, delta)
    piv_z = (Hp[2] - H_STRIKE * Hb) + Hb + 0.03; ell = piv_z - Hp[2]; Leff = 0.62 * Hb + 0.03
    ts, ths, rel = swing(tn, t, s, v, tr, ax, Rc, ell, Leff, n, T=0.9)
    return float(np.max(ths)), ax, Hp, ell, Leff, Rc, n


# ------------------------------------------------------------------------------------------------ v3: pots as hats
# Pitch from size: the pot's closed end is modelled as a clamped circular plate (Leissa, "Vibration of Plates",
# NASA SP-160, 1969): f01 = (10.2158 / (2 pi a^2)) sqrt(E h^2 / (12 (1 - nu^2) rho)), so f ~ h / D^2.
# Stainless steel E = 200 GPa, rho = 7900 kg/m3, nu = 0.29. Three gauge families keep every pot kitchen-sized.
E_ST, RHO_ST, NU_ST = 200e9, 7900.0, 0.29
# v4: pots about 1.35x larger than v3. f ~ h/D^2, so each gauge is re-derived (x1.82): the stock pots become cast
# aluminium (E 69 GPa, rho 2700, nu 0.33; 3.6 mm, as cast-aluminium stock pots are), saucepans 2.2 mm clad steel,
# the milk pan 1.45 mm enamelled steel.
MAT = {"stockpot": (69e9, 2700.0, 0.33, 0.0036), "saucepan": (200e9, 7900.0, 0.29, 0.0022), "milkpan": (200e9, 7900.0, 0.29, 0.00145)}
GAUGE = {k: v[3] for k, v in MAT.items()}
def family(n): return "stockpot" if midi(n) <= midi("G4") else ("saucepan" if midi(n) <= midi("C#5") else "milkpan")
def pot_diam(n):
    E, rho, nu, h = MAT[family(n)]; c = math.sqrt(E * h * h / (12 * (1 - nu ** 2) * rho))
    a = math.sqrt(10.2158 * c / (2 * math.pi * freq(n))); return 2 * a
POT_HR = {"stockpot": 0.78, "saucepan": 0.58, "milkpan": 0.50}                # height / diameter
R_TIP = 0.030                  # the candy cane's hook (contact sphere radius)
VN_HIT = 5.0                   # target normal approach speed (m/s): the brush depth is chosen so every pot is
                               # clipped about equally hard. depth = Rc/2 (VN_HIT/v)^2: deep at the slow start, a graze at 14 m/s
HIT_FRAC = 0.45                # the hook meets the pot wall this far up from its (downward) rim


# ------------------------------------------------------------------------------------------------ the solve
def solve(p=P0, verbose=True, swings=False):
    t_end = T2 + sum(d for b in BARS2 for _, d in b) * BEAT2 + 12.0
    t, s, v = rk4(p, t_end)
    tr = Track(p["TH_DEG"], s, v)
    pots = []; tn = T0
    for i, (nm, d) in enumerate(SONG):
        if i == N1: tn = T2                                                    # v9: song 2 starts after the pickup
        f = freq(nm); fam = family(nm); D = pot_diam(nm); Hp_ = POT_HR[fam] * D
        sr = hermite(tn, t, s, v); vn = float(np.interp(tn, t, v))
        Rc = D / 2 + R_TIP
        DELTA_POT = 0.0
        Hp = head_xyz(tn, t, s, v, tr); dt = 1e-3
        u = head_xyz(tn + dt, t, s, v, tr) - head_xyz(tn - dt, t, s, v, tr); u[2] = 0; u /= np.linalg.norm(u)
        n = np.array([u[1], -u[0], 0.0])
        # v4 (catch and fling): the pot stands ON the hook's line, just ahead of the scoop; sim_pots.py refines the
        # forward position (mini-sims) so that the scoop's first contact lands exactly on the beat
        import striker as STK
        dzp, latp = STK.placement_pot(i, fam, vn)                              # v5 rigid cane: per family and speed (searched), + per-pot nudges
        ax = Hp + u * (D / 2 + 0.03) + n * latp
        rim_z = Hp[2] + dzp
        pots.append(dict(i=i, note=nm, bar=BAR_OF[i] + 1, song=1 if i < N1 else 2, beat_s=note_beat(i), f=f, midi=midi(nm), beats=d, t=tn, s_rider=float(sr), v=vn,
                         family=fam, gauge=GAUGE[fam], D=D, H=Hp_, axis=[float(ax[0]), float(ax[1])], rim_z=float(rim_z),
                         out=n.tolist(), head=Hp.tolist(), delta=DELTA_POT, Rc=Rc))
        tn += d * note_beat(i)
    for a_, b_ in zip(pots, pots[1:]): a_["gap"] = float(math.dist(a_["axis"], b_["axis"]))
    pots[-1]["gap"] = None
    return dict(t=t, s=s, v=v, track=tr, bells=pots, p=dict(p))


def touch_times(t, s, v, tr, bells, win=0.3):
    """independent check: for each bell, the first time the head's distance to its axis drops to Rc"""
    out = []
    for b in bells:
        ax = b["axis"]; Rc = b["Rc"]
        f = lambda tq: touch_dist(tq, t, s, v, tr, ax) - Rc
        lo, hi = max(b["t"] - win, 0.0), b["t"]
        # step forward to bracket the first crossing (the distance falls through Rc)
        tq = lo; step = 2e-3; flo = f(lo)
        while tq < min(b["t"] + win, t[-1] - 1e-3):
            if f(tq + step) <= 0: hi = tq + step; lo = tq; break
            tq += step
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if f(mid) > 0: lo = mid
            else: hi = mid
        tm = 0.5 * (lo + hi)
        out.append(dict(t=tm, err=tm - b["t"]))
    return out


def dopri(p, T, tol=1e-11, hmax=0.01):
    """adaptive Dormand-Prince 5(4) with dense (Hermite) output samples at every accepted step"""
    c = [0, 1/5, 3/10, 4/5, 8/9, 1, 1]
    A = [[], [1/5], [3/40, 9/40], [44/45, -56/15, 32/9], [19372/6561, -25360/2187, 64448/6561, -212/729],
         [9017/3168, -355/33, 46732/5247, 49/176, -5103/18656], [35/384, 0, 500/1113, 125/192, -2187/6784, 11/84]]
    b5 = [35/384, 0, 500/1113, 125/192, -2187/6784, 11/84, 0]
    b4 = [5179/57600, 0, 7571/16695, 393/640, -92097/339200, 187/2100, 1/40]
    f = lambda y: np.array([y[1], accel(y[1], y[0], p)])
    t = 0.0; y = np.array([0.0, 0.0]); h = 1e-4; ts = [t]; ys = [y.copy()]
    while t < T:
        h = min(h, T - t, hmax); k = []
        for j in range(7):
            yj = y + h * sum(A[j][m] * k[m] for m in range(j)) if j else y
            k.append(f(yj))
        y5 = y + h * sum(b5[j] * k[j] for j in range(7)); y4 = y + h * sum(b4[j] * k[j] for j in range(7))
        err = np.max(np.abs(y5 - y4) / (tol + tol * np.abs(y5)))
        if err <= 1.0:
            t += h; y = y5; ts.append(t); ys.append(y.copy())
        h *= min(5.0, max(0.2, 0.9 * err ** -0.2 if err > 0 else 5.0))
    Y = np.array(ys); return np.array(ts), Y[:, 0], Y[:, 1]


def mujoco_run(p, T, dt=2e-4):
    import mujoco
    xml = f"""<mujoco><option timestep="{dt}" integrator="RK4" gravity="0 0 0"/>
      <worldbody><body name="sleigh"><joint name="s" type="slide" axis="1 0 0"/>
      <geom type="box" size="0.6 0.4 0.3" mass="{p['M']}" contype="0" conaffinity="0"/></body></worldbody></mujoco>"""
    m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
    n = int(round(T / dt)); ts = np.zeros(n + 1); ss = np.zeros(n + 1); vs = np.zeros(n + 1)
    for i in range(n):
        sq, vq = d.qpos[0], d.qvel[0]
        th = float(theta(sq)) + math.radians(p["TH_DEG"] - 8.0)
        k = float(kappa(sq)); N = p["M"] * math.sqrt((g * math.cos(th)) ** 2 + (vq * vq * k) ** 2)
        # v10: the slope varies along s, so gravity's along-track part is applied too (with friction and drag)
        d.qfrc_applied[0] = p["M"] * g * math.sin(th) - p["MU"] * N - 0.5 * p["RHO"] * p["CDA"] * vq * vq
        mujoco.mj_step(m, d)
        ts[i + 1] = d.time; ss[i + 1] = d.qpos[0]; vs[i + 1] = d.qvel[0]
    return ts, ss, vs, mujoco.__version__


def report(S):
    p = S["p"]; B = S["bells"]
    lines = [f"slope {p['TH_DEG']} deg, mu {p['MU']}, CdA {p['CDA']} m2, rho {p['RHO']} kg/m3, mass {p['M']} kg; {BPM:.0f} BPM; "
             f"from rest at t = 0; first strike t = {T0} s; right arc R = {R_TURN} m; head held at {P_HEAD} m (rider frame)"]
    lines.append("| # | Bar | Note | Hz | Beats | Hit t (s) | Speed (m/s) | Arc s (m) | Gap to next (m) | Pot | Gauge (mm) | Diam (cm) |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for b in B:
        gp = f"{b['gap']:.2f}" if b["gap"] is not None else "–"
        lines.append(f"| {b['i']+1} | {b['bar']} | {b['note'].replace('#','♯')} | {b['f']:.1f} | {b['beats']} | {b['t']:.3f} | {b['v']:.2f} | "
                     f"{b['s_rider'] + P_HEAD[0]:.2f} | {gp} | {b['family']} | {b['gauge']*1000:.1f} | {b['D']*100:.1f} |")
    return "\n".join(lines)


def main():
    S = solve(); B = S["bells"]; t, s, v, tr = S["t"], S["s"], S["v"], S["track"]
    tab = report(S); print(tab); res = {}
    T_end = B[-1]["t"] + 1.0
    td, sd, vd = dopri(S["p"], T_end)
    e1 = np.array([c["err"] for c in touch_times(td, sd, vd, tr, B)])
    print(f"check 1 (Dormand-Prince 5(4), {len(td)} steps): worst {np.abs(e1).max()*1e6:.3f} us, RMS {np.sqrt((e1**2).mean())*1e6:.3f} us")
    tm, sm, vm, mjv = mujoco_run(S["p"], T_end)
    e2 = np.array([c["err"] for c in touch_times(tm, sm, vm, tr, B)])
    print(f"check 2 (MuJoCo {mjv}, RK4 0.2 ms): worst {np.abs(e2).max()*1e3:.4f} ms, RMS {np.sqrt((e2**2).mean())*1e3:.4f} ms")
    res["check_dopri"] = dict(worst_us=float(np.abs(e1).max() * 1e6), rms_us=float(np.sqrt((e1**2).mean()) * 1e6), steps=len(td))
    res["check_mujoco"] = dict(worst_ms=float(np.abs(e2).max() * 1e3), rms_ms=float(np.sqrt((e2**2).mean()) * 1e3), version=mjv)
    sens = []
    for name, key, val in [] if "--fast" in sys.argv else [("mu 0.04", "MU", 0.04), ("mu 0.06", "MU", 0.06), ("CdA -10 %", "CDA", 0.675), ("CdA +10 %", "CDA", 0.825),
                           ("slope 7.5 deg", "TH_DEG", 7.5), ("slope 8.5 deg", "TH_DEG", 8.5), ("mass -10 %", "M", 144.0), ("mass +10 %", "M", 176.0)]:
        q = dict(S["p"]); q[key] = val; tq, sq, vq = rk4(q, T_end + 4.0, dt=2e-3)
        e = np.array([c["err"] for c in touch_times(tq, sq, vq, tr, B, win=3.5)]) * 1e3
        sens.append(dict(case=name, first_ms=float(e[0]), last_ms=float(e[-1]), worst_ms=float(e[np.argmax(np.abs(e))])))
        print(f"  sensitivity {name:14s}: first {e[0]:+7.1f} ms, last {e[-1]:+7.1f} ms, worst {e[np.argmax(np.abs(e))]:+7.1f} ms")
    res["sensitivity"] = sens
    eighths = [b for b in B[:-1] if b["beats"] == 0.5]
    res["eighths"] = [dict(pair=f"{b['i']+1}-{b['i']+2}", gap=b["gap"], v0=b["v"], v1=B[b["i"] + 1]["v"],
                           check=0.5 * BEAT * (b["v"] + B[b["i"] + 1]["v"]) / 2) for b in eighths]
    for e in (res["eighths"][0], res["eighths"][-1]): print(f"  eighth {e['pair']}: gap {e['gap']:.3f} m; mean v x 0.5 beat = {e['check']:.3f} m")
    clr = [math.dist(a["axis"], b["axis"]) - a["D"] / 2 - b["D"] / 2 for a, b in zip(B, B[1:])]
    res["min_rim_clearance_m"] = float(min(clr))
    print(f"  min pot-to-pot clearance {min(clr):.3f} m; pots {min(b['D'] for b in B)*100:.1f}-{max(b['D'] for b in B)*100:.1f} cm; "
          f"speed {B[0]['v']:.2f}-{B[-1]['v']:.2f} m/s; arc {B[0]['s_rider']:.1f}-{B[-1]['s_rider']:.1f} m")
    keep = slice(None, None, 10)
    json.dump(dict(p=S["p"], bpm=BPM, beat=BEAT, T0=T0, song=SONG, bars=BARS, bells=B, t=t[keep].tolist(), s=s[keep].tolist(), v=v[keep].tolist(),
                   track=dict(S=tr.S[::10].tolist(), X=tr.X[::10].tolist(), Y=tr.Y[::10].tolist(), Z=tr.Z[::10].tolist(),
                              PSI=tr.PSI[::10].tolist(), BANK=tr.BANK[::10].tolist(), K=tr.K[::10].tolist(), th=tr.th, TH=tr.TH[::10].tolist()),
                   rig=dict(P_HEAD=P_HEAD, R_HEAD=R_HEAD, EYE=EYE, R_TURN=R_TURN), checks=res), open(os.path.join(HERE, "out/solve.json"), "w"))
    open(os.path.join(HERE, "out/bells_table.md"), "w").write(tab + "\n")
    return S, res


if __name__ == "__main__":
    main()
