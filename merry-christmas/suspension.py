"""v8: the sleigh's ride, SIMULATED (replaces v5-v7's display vibration).

The sleigh body (with the rider and the striker's mount) sits on its two runners through four spring-dampers (front and
rear of each runner). The runners follow a snow-roughness profile along the track, so the excitation is the roughness
seen at the solved speed: it grows on its own as the sleigh accelerates. A 3-DOF body (heave, pitch, roll) and a
1-DOF rider head on a soft neck spring (heave relative to the body). Linear, small angles, RK4 at 1 kHz.

CHOSEN (disclosed): the roughness amplitude and spectrum, the suspension and neck parameters (below).
  python suspension.py   -> cache/suspension.npz, out/shake_plot.png
"""
import os, sys, json, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

# -- chosen values ------------------------------------------------------------------------------------------------
GD0, N0, WAVINESS = 8.0e-5, 0.1, 2.0     # displacement PSD Gd(n) = GD0 (n/N0)^-W  [m^3], n in cycles/m (ISO 8608 form,
                                          # v10: back to ISO class C (as v8): airtime first; the shake still builds clearly with speed)
N_LO, N_HI, N_COMP = 0.05, 4.0, 400      # spatial band (wavelengths 0.25-20 m), number of sinusoids per runner
M_BODY, I_PITCH, I_ROLL = 160.0, 60.0, 18.0          # kg, kg m^2 (sleigh + rider + load)
K_CORNER, C_CORNER = 9000.0, 520.0                   # N/m, N s/m per corner: heave ~2.4 Hz, zeta ~0.35
X_RUN, Y_RUN = (0.85, -0.75), (0.45, -0.45)          # corner positions (forward, right), m
M_HEAD, K_NECK, C_NECK = 5.0, 3200.0, 60.0           # head on the neck: ~4 Hz, zeta ~0.24
C_ROT = np.array([0.0, 0.0, 0.55])                   # the body rotates about this rider-frame point
DT = 1e-3; SEED = 11


def profiles():
    """left and right runner roughness r(s) as sums of sinusoids with random phases (partly correlated)"""
    rng = np.random.default_rng(SEED)
    n = np.geomspace(N_LO, N_HI, N_COMP); dn = np.gradient(n)
    amp = np.sqrt(2 * GD0 * (n / N0) ** (-WAVINESS) * dn)
    ph_c = rng.uniform(0, 2 * np.pi, N_COMP); ph_l = rng.uniform(0, 2 * np.pi, N_COMP); ph_r = rng.uniform(0, 2 * np.pi, N_COMP)
    coh = np.exp(-n / 0.4)                                # long waves shared by both runners, short ones independent
    def r(s, side):
        ph = ph_l if side == 0 else ph_r
        a = np.sqrt(coh) * np.sin(2 * np.pi * n[None, :] * s[:, None] + ph_c) + np.sqrt(1 - coh) * np.sin(2 * np.pi * n[None, :] * s[:, None] + ph)
        return a @ amp
    return r


class _TB:
    """the solved sleigh run (same ODE as timeline.py)"""
    def __init__(self):
        import solve as SV
        SJ = json.load(open(os.path.join(HERE, "out/solve.json")))
        self.ST, self.SS, self.SVv = SV.rk4(SJ["p"], 75.0, dt=2e-3); self.T_LIFT = SJ["bells"][-1]["t"] + 1.2


def simulate(t_end=None):
    TB = _TB()
    t_end = t_end or TB.T_LIFT + 0.5
    tq = np.arange(0.0, t_end, DT); s = np.interp(tq, TB.ST, TB.SS)
    r = profiles()
    corners = [(x, y, 0 if y < 0 else 1) for x in X_RUN for y in Y_RUN]     # y < 0: left runner
    rin = np.stack([r(s + x, side) for x, y, side in corners], 1)            # runner heights under each corner
    rin -= rin[:1]                                                            # start level
    rdot = np.gradient(rin, DT, axis=0)
    X = np.array([c[0] for c in corners]); Y = np.array([c[1] for c in corners])
    # state: z, a (pitch, nose up), b (roll, right side down), h (head rel. body) and rates
    def f(q, k):
        z, a, b, h, zd, ad, bd, hd = q
        zb = z + X * a - Y * b; zbd = zd + X * ad - Y * bd
        F = -K_CORNER * (zb - rin[k]) - C_CORNER * (zbd - rdot[k])
        zdd = F.sum() / M_BODY; add = (X * F).sum() / I_PITCH; bdd = -(Y * F).sum() / I_ROLL
        hdd = (-K_NECK * h - C_NECK * hd) / M_HEAD - zdd               # head relative to the accelerating body
        return np.array([zd, ad, bd, hd, zdd, add, bdd, hdd])
    q = np.zeros(8); out = np.zeros((len(tq), 4))
    for k in range(len(tq)):
        out[k] = q[:4]
        k2 = min(k + 1, len(tq) - 1)
        k1 = f(q, k); k2_ = f(q + DT / 2 * k1, k); k3 = f(q + DT / 2 * k2_, k2); k4 = f(q + DT * k3, k2)
        q = q + DT / 6 * (k1 + 2 * k2_ + 2 * k3 + k4)
    return tq, out, rin


_CACHE = os.path.join(HERE, "cache/suspension.npz")
_D = None


def body(t):
    """(heave z m, pitch a rad nose-up, roll b rad right-down, head h m relative to body) at sim times t"""
    global _D
    if _D is None:
        if not os.path.exists(_CACHE): return np.zeros((np.size(t), 4)) if np.ndim(t) else np.zeros(4)
        _D = np.load(_CACHE)
    T_, S_ = _D["t"], _D["state"]
    t = np.asarray(t, float)
    return np.stack([np.interp(t, T_, S_[:, j], right=0.0) for j in range(4)], -1)


def rot_pr(a, b):
    """body rotation in rider coordinates (forward, right, up): pitch a nose-up, then roll b right-side-down"""
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    P = np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]]); R = np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]])
    return P @ R


def apply(Pp, Rm, t):
    """track frame (origin, rider axes) -> the body's frame at sim time t (origin moves with heave and the rotation
    about C_ROT)"""
    z, a, b, h = body(t)
    Rb = rot_pr(a, b)
    o = Pp + Rm @ (C_ROT - Rb @ C_ROT + np.array([0, 0, z]))
    return o, Rm @ Rb, h


if __name__ == "__main__":
    tq, st, rin = simulate()
    np.savez_compressed(_CACHE, t=tq, state=st)
    TB = _TB()
    v = np.interp(tq, TB.ST, TB.SVv)
    # the camera (rider's eye) in the body: vertical motion = heave + pitch/roll lever + head
    eye = np.array([0.0, 0.0, 1.45]) - C_ROT
    cam_z = st[:, 0] + eye[0] * st[:, 1] - eye[1] * st[:, 2] + st[:, 3]
    def rms(x, w=0.5):
        n = int(w / DT); k = np.ones(n) / n; return np.sqrt(np.convolve(x * x, k, mode="same"))
    hp = lambda x: x - np.convolve(x, np.ones(1000) / 1000, mode="same")     # shake = motion above ~1 Hz
    cz = hp(cam_z); pz = hp(st[:, 1]); rz = hp(st[:, 2])
    acc = np.gradient(np.gradient(cam_z, DT), DT)
    res = dict(cam_heave_rms_mm_peak=float(rms(cz).max() * 1e3), pitch_rms_deg_peak=float(np.degrees(rms(pz)).max()),
               roll_rms_deg_peak=float(np.degrees(rms(rz)).max()), cam_acc_rms_peak=float(rms(acc).max()),
               runner_rms_mm=float(rin.std() * 1e3))
    for tt in (5, 10, 15, 20, 25, 35, 45, 55):
        k = int(tt / DT); res[f"at_{tt}s"] = dict(v=round(float(v[k]), 1), heave_rms_mm=round(float(rms(cz)[k] * 1e3), 1),
                                                   pitch_rms_deg=round(float(np.degrees(rms(pz))[k]), 2), acc_rms=round(float(rms(acc)[k]), 2))
    json.dump(res, open(os.path.join(HERE, "out/shake.json"), "w"), indent=1); print(json.dumps(res, indent=1))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(3, 1, figsize=(8, 7), sharex=True)
    ax[0].plot(tq, v, color="#444"); ax[0].set_ylabel("speed (m/s)")
    ax[1].plot(tq, cz * 1e3, color="#9bb", lw=0.5, label="camera heave"); ax[1].plot(tq, rms(cz) * 1e3, color="#06c", label="0.5 s RMS")
    ax[1].set_ylabel("camera heave (mm)"); ax[1].legend(loc="upper left")
    ax[2].plot(tq, np.degrees(pz), color="#c96", lw=0.5, label="pitch shake"); ax[2].plot(tq, np.degrees(rz), color="#9c9", lw=0.5, label="roll shake")
    ax[2].plot(tq, np.degrees(rms(pz)), color="#c30", label="pitch 0.5 s RMS"); ax[2].set_ylabel("deg (above ~1 Hz)"); ax[2].legend(loc="upper left")
    ax[2].set_xlabel("sim time (s); film time = sim time - 4.1 s")
    fig.suptitle("v8 simulated sleigh ride: shake grows with speed (chosen roughness, simulated suspension)")
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "out/shake_plot.png"), dpi=110)
