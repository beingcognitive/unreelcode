"""The ride: a sled slides down a spiral trough wound round a giant tree, and its speed is one equation along the track.

The trough is a half-pipe, so the sled rides up its wall until the wall's push balances gravity and the turn (a point
mass in a trough: it banks itself). Along the track:

    dv/dt = g.T  -  mu |N| / m  -  (rho Cd A / 2m) v^2,     N / m = v^2 kappa  -  g_perp

T the unit tangent, kappa the curvature vector of the 3-D centreline, g_perp the part of gravity across the track.
Solved with RK4 (dt 1 ms). The tree is a cone: the spiral's radius grows linearly as it descends (R_TOP at the star to
R_BOT at the ground), at a constant grade. Its tightening near the top is what keeps the start slow; the widening lower
down lets the sled run faster: faster sled, same beat.

Every bauble is then placed from this solution (bauble.py): where the sled will be at its note.

    python solve.py           -> out/track.npz (the centreline), out/ride.json (t, s, v and the notes' s)
"""
import os, json, math
import numpy as np
import score as S

HERE = os.path.dirname(os.path.abspath(__file__))
G = 9.81
M = 6.0                       # sled + mochi, kg
MU = 0.05                     # waxed wood on the sled's waxed runners
CDA = 0.06                    # drag area, m^2 (the mochi and the sled, seen from the front)
RHO = 1.25
KD = 0.5 * RHO * CDA / M
GRADE = math.radians(float(os.environ.get("GRADE", 8.0)))       # verse 1 and the chorus
GRADE2 = math.radians(float(os.environ.get("GRADE2", 15.0)))    # verse 2: the slide steepens (director: a faster verse 2)
RAMP = 12.0                   # m over which the grade steepens
R_TOP, R_BOT = 3.0, 12.5      # spiral radius at the star and at the ground (m)
Z_BOT = 1.2                   # the spiral reaches the ground here
ARC = 8.0                     # m of level curve at the ground, then a straight level run-out
RUNOUT = 12.0                 # m of level straight before the kicker (director, 9 Dec: "붕~ 날아올랐다가 눈 위로 푹")
KICK_R, KICK_DEG = 3.0, 28.0  # the kicker: a circular arc curving up to a 28 deg lip; the sled launches off its end
DRIFT = (1.6, 1.6, 0.55)      # the snow drift it lands in (radii x, y, height); centred just past the flat-ground landing
V0 = float(os.environ.get("V0", 3.0))   # the sled is already moving when the film starts (pushed off the star)
LEAD = 0.5                    # s from the film's start to the first note
DS = 0.02


def grade(s, sch):
    """sch = (s_a, s_c, s_d): GRADE until s_a, steepen to GRADE2 over RAMP, hold to s_c, ease to level at s_d"""
    s_a, s_c, s_d = sch
    if s < s_a: return GRADE
    if s < s_a + RAMP: u = (s - s_a) / RAMP; return GRADE + (GRADE2 - GRADE) * (u * u * (3 - 2 * u))
    if s < s_c: return GRADE2
    if s < s_d: return GRADE2 * 0.5 * (1 + math.cos(math.pi * (s - s_c) / (s_d - s_c)))
    return 0.0


def build(sch):
    """centreline samples (N,3), every DS metres: the spiral descends on the grade schedule to Z_BOT at s_d, curves on
    level for ARC, then runs straight on the tangent for RUNOUT"""
    s_d = sch[2]; n = int((s_d + ARC) / DS) + 1
    drop = np.array([math.sin(grade(i * DS, sch)) * DS for i in range(n)])
    zs = Z_BOT + np.concatenate([np.cumsum(drop[::-1])[::-1][1:], [0.0]])     # height above the end, per sample
    z_top = float(zs[0]); k_R = (R_BOT - R_TOP) / (z_top - Z_BOT)
    P = np.zeros((n, 3)); phi = 0.0
    for i in range(n):
        z = zs[i]; R = R_TOP + k_R * (z_top - z)
        P[i] = (R * math.cos(phi), R * math.sin(phi), z)
        if i + 1 < n:
            dz = zs[i + 1] - z; dR = -k_R * dz
            phi += math.sqrt(max(0.0, DS * DS - dz * dz - dR * dR)) / R   # anticlockwise from above: the tree on the left
    t_end = P[-1] - P[-2]; t_end[2] = 0; t_end /= np.linalg.norm(t_end)
    run = P[-1] + np.outer(np.arange(1, int(RUNOUT / DS) + 1) * DS, t_end); run[:, 2] = P[-1, 2]
    n_k = int(KICK_R * math.radians(KICK_DEG) / DS); a = np.arange(1, n_k + 1) * DS / KICK_R     # the kicker's arc
    kick = run[-1] + np.outer(KICK_R * np.sin(a), t_end) + np.outer(KICK_R * (1 - np.cos(a)), [0, 0, 1.0])
    return np.vstack([P, run, kick]), z_top


def drift_z(x, y, c):
    """the snow drift's surface height (a smooth mound on flat ground at z = 0)"""
    rx, ry, h = DRIFT; q = ((x - c[0]) / rx) ** 2 + ((y - c[1]) / ry) ** 2
    return h * max(0.0, 1 - q) ** 1.5


def flight(p0, v0, c, dt=1e-3):
    """off the lip: a point mass with gravity and drag (RK4) until it meets the snow (ground + drift)"""
    def f(y):
        v = y[3:]; return np.concatenate([v, np.array([0, 0, -G]) - KD * np.linalg.norm(v) * v])
    y = np.concatenate([p0, v0]); t = 0.0; out = [(t, *y)]
    while y[2] > drift_z(y[0], y[1], c) and t < 5.0:
        k1 = f(y); k2 = f(y + dt / 2 * k1); k3 = f(y + dt / 2 * k2); k4 = f(y + dt * k3)
        y = y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4); t += dt; out.append((t, *y))
    return np.array(out)


def launch(P, T, R):
    """the flight from the lip; the drift is centred 0.4 m past where it would land on flat ground (3 passes)"""
    p0 = P[-1]; v0 = T[-1] * R[-1, 2]; c = np.array([1e6, 1e6])
    for _ in range(3):
        F = flight(p0, v0, c); hit = F[-1, 1:3]; d = F[-1, 4:6] / np.linalg.norm(F[-1, 4:6]); c = hit + d * 0.4
    F = flight(p0, v0, c); F[:, 0] += R[-1, 0]
    return F, c


def frames(P):
    """unit tangent and curvature vector at every sample (central differences, lightly smoothed)"""
    d1 = np.gradient(P, DS, axis=0); T = d1 / np.linalg.norm(d1, axis=1)[:, None]
    K = np.gradient(T, DS, axis=0)
    k = 25; ker = np.ones(k) / k
    K = np.stack([np.convolve(K[:, j], ker, mode="same") for j in range(3)], 1)
    return T, K


def accel(v, i, T, K):
    g = np.array([0, 0, -G]); gT = g @ T[i]; g_perp = g - gT * T[i]
    N = v * v * K[i] - g_perp
    return gT - MU * np.linalg.norm(N) - KD * v * v, N


def ride(P, T, K, t_max, dt=1e-3):
    """RK4 on (s, v); the track quantities are interpolated linearly between samples"""
    def f(s, v):
        x = s / DS; i = int(x); a = x - i
        if i + 1 >= len(P): return v, 0.0
        a0, _ = accel(v, i, T, K); a1, _ = accel(v, i + 1, T, K)
        return v, (1 - a) * a0 + a * a1
    t, s, v = 0.0, 0.0, V0; out = [(t, s, v)]
    while t < t_max and s < (len(P) - 1) * DS - 1e-9 and v > 0.05:
        k1 = f(s, v); k2 = f(s + dt / 2 * k1[0], v + dt / 2 * k1[1])
        k3 = f(s + dt / 2 * k2[0], v + dt / 2 * k2[1]); k4 = f(s + dt * k3[0], v + dt * k3[1])
        s += dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]); v += dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        t += dt; out.append((t, s, v))
    return np.array(out)


def note_index(beat): return next(n["i"] for n in S.NOTES if abs(n["beat"] - beat) < 1e-6)


def solve():
    t_notes = np.array([LEAD + n["t"] for n in S.NOTES])
    t_a = LEAD + S.t_of_beat(S.STEEPEN_BEAT)                      # verse 1's last held note: the slide steepens
    t_c = LEAD + S.t_of_beat(S.RIT_START)                         # the last line: it starts to level out
    t_d = t_notes[note_index(S.LEVEL_END_BEAT)]                   # level; the last note is struck on the level
    sch = (150.0, 230.0, 270.0)
    for it in range(30):
        P, z_top = build(sch); T, K = frames(P)
        R = ride(P, T, K, t_notes[-1] + 30.0)
        new = tuple(float(np.interp(t, R[:, 0], R[:, 1])) for t in (t_a, t_c, t_d))
        err = max(abs(x - y) for x, y in zip(new, sch))
        print(f"iter {it}: schedule {', '.join(f'{x:.2f}' for x in sch)} -> top {z_top:.1f} m, change {err:.3f} m", flush=True)
        if err < 0.01: break
        sch = new
    s_n = np.interp(t_notes, R[:, 0], R[:, 1]); v_n = np.interp(t_notes, R[:, 0], R[:, 2])
    return P, T, K, R, z_top, sch, t_notes, s_n, v_n


if __name__ == "__main__":
    P, T, K, R, z_top, sch, tn, sn, vn = solve(); L = sch[2]
    _, Nn = zip(*[accel(v, int(s / DS), T, K) for s, v in zip(sn, vn)])
    gload = [np.linalg.norm(x) / G for x in Nn]
    turns = (np.unwrap(np.arctan2(P[:, 1], P[:, 0]))[int(L / DS)]) / (2 * math.pi)
    print(f"tree: spiral from {z_top:.1f} m to {Z_BOT} m, {turns:.2f} turns, {L:.1f} m of spiral; R {R_TOP}..{R_BOT} m")
    marks = [("verse 1", 1), ("B (v1)", next(n["i"] for n in S.NOTES if n["part"] == 2)),
             ("verse 2", next(n["i"] for n in S.NOTES if n["sec"] == "v2")), ("last line", note_index(S.RIT_START)), ("last", len(S.NOTES) - 1)]
    for nm, k in marks:
        print(f"  {nm:9s} note {k:2d}: t {tn[k]:6.2f} s, s {sn[k]:6.1f} m, v {vn[k]:5.2f} m/s")
    print(f"notes: v {vn.min():.2f}..{vn.max():.2f} m/s, spacing at eighths {0.25 * vn.min():.2f}..{0.25 * vn.max():.2f} m, "
          f"trough load {min(gload):.2f}..{max(gload):.2f} g")
    stop = R[-1]
    print(f"after the last note: the sled stops at t {stop[0]:.1f} s, s {stop[1]:.1f} m (v {stop[2]:.2f})")
    for k in (0, 1, 10, 30, 52, 60, len(S.NOTES) - 1): print(f"  note {k:2d} t {tn[k]:6.3f} s {sn[k]:7.2f} v {vn[k]:5.2f}")
    FL, dc = launch(P, T, R)
    top = FL[np.argmax(FL[:, 3])]
    print(f"launch: t {FL[0, 0]:.2f} s at {R[-1, 2]:.2f} m/s, lip {math.degrees(math.asin(T[-1][2])):.0f} deg; apex {top[3] - P[-1, 2]:.2f} m above the lip "
          f"at t {top[0]:.2f}; lands t {FL[-1, 0]:.2f} s, {np.linalg.norm(FL[-1, 1:3] - P[-1, :2]):.1f} m out, at {np.linalg.norm(FL[-1, 4:7]):.1f} m/s")
    np.savez_compressed(os.path.join(HERE, "out/track.npz"), P=P, T=T, K=K, ride=R, flight=FL, drift=np.array([*dc, *DRIFT]))
    json.dump(dict(z_top=z_top, L_spiral=L, schedule=list(sch), t_notes=tn.tolist(), s_notes=sn.tolist(), v_notes=vn.tolist(),
                   grade_deg=math.degrees(GRADE), R_top=R_TOP, R_bot=R_BOT, V0=V0, LEAD=LEAD, MU=MU, CDA=CDA, M=M),
              open(os.path.join(HERE, "out/ride.json"), "w"), indent=1)
