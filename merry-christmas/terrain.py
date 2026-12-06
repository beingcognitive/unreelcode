"""The snow surface, shared by scene.py (Blender mesh) and sim_pots.py (MuJoCo heightfield), so the pots land on
exactly the ground that is drawn. numpy only. Built from out/solve.json (the track and its bank)."""
import os, json, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SJ = json.load(open(os.path.join(HERE, "out/solve.json"))); TK = SJ["track"]
TS = np.array(TK["S"]); TX = np.array(TK["X"]); TY = np.array(TK["Y"]); TZ = np.array(TK["Z"])
TPSI = np.array(TK["PSI"]); TBANK = np.array(TK["BANK"])


def track_at(s):
    return (np.interp(s, TS, TX), np.interp(s, TS, TY), np.interp(s, TS, TZ), np.interp(s, TS, TPSI), np.interp(s, TS, TBANK))


def lat_profile(l, bank):
    """height offset of the snow at lateral l (m, + = right) from the track centreline (works on arrays)"""
    l = np.asarray(l, float); a = np.abs(l)
    z = -np.tan(bank) * 3.0 * np.tanh(l / 3.0)
    z = z + 0.07 * np.exp(-((a - 1.0) / 0.14) ** 2)                        # the berms either side of the packed track
    z = z + 0.06 * np.maximum(0.0, a - 4.0) + 0.0018 * np.maximum(0.0, a - 4.0) ** 2
    return z


def bumps(x, y):
    return 0.35 * np.sin(0.11 * x + 0.7) * np.sin(0.09 * y + 1.3) + 0.18 * np.sin(0.23 * x - 0.4 * y)


def ground_z(x, y):
    """snow height at world points (nearest track sample, then the lateral profile); scalars or arrays.
    v9: nearest sample found coarse-to-fine (2 m, then 1 cm within +-3 m), so the long two-song track stays cheap."""
    x = np.atleast_1d(np.asarray(x, float)); y = np.atleast_1d(np.asarray(y, float)); out = np.empty(x.shape)
    CO = 200; XC, YC = TX[::CO], TY[::CO]; n = len(TX)
    win = np.arange(-300, 301)
    for k in range(0, x.size, 4096):
        xs, ys = x.flat[k:k + 4096], y.flat[k:k + 4096]
        ic = np.argmin((XC[None, :] - xs[:, None]) ** 2 + (YC[None, :] - ys[:, None]) ** 2, axis=1) * CO
        cand = np.clip(ic[:, None] + win[None, :], 0, n - 1)
        j = np.argmin((TX[cand] - xs[:, None]) ** 2 + (TY[cand] - ys[:, None]) ** 2, axis=1)
        i = cand[np.arange(len(xs)), j]
        px, py, pz, psi, bk = TX[i], TY[i], TZ[i], TPSI[i], TBANK[i]
        l = (xs - px) * np.sin(psi) - (ys - py) * np.cos(psi)
        w = np.clip((np.abs(l) - 6.0) / 6.0, 0.0, 1.0)
        out.flat[k:k + 4096] = pz + lat_profile(l, bk) + w * bumps(xs, ys)
    return out if out.size > 1 else float(out[0])
