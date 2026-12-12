"""Clearance check at every note: the cane's shaft and tip, and every bauble, against the trough wall (a half-pipe of
radius RT, wall WALL_T thick, rims at the axis's height); each bauble against the mochi.

Why: the sled banks up to ~62 deg, and the whole rig turns with it, so a cane held out to the side ends up pointing into
the slide's floor (found 8 Dec: the strikes happened behind the inner wall).

    python clearance.py                       # the current rig
    python clearance.py 0.45,0.05,1.0 [grip]  # try a tip (and grip) in the sled frame (F, L, U)
"""
import sys, os, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
import rig as RG  # noqa: E402

WALL_T = 0.035


def xsec(q, s):
    """world point -> (y toward the tree, z up) relative to the trough's axis at s"""
    p, Tn, _ = RG.at(s); up0 = np.array([0, 0, 1.0]) - Tn[2] * Tn; up0 /= np.linalg.norm(up0); lf = np.cross(up0, Tn)
    d = q - (p + up0 * RG.RT); return d @ lf, d @ up0


def wall_clear(y, z, r):
    """gap between a sphere of radius r at (y, z) and the wall (the lower half annulus RT..RT+WALL_T)"""
    if z <= 0:
        rad = math.hypot(y, z); d = 0.0 if RG.RT <= rad <= RG.RT + WALL_T else min(abs(rad - RG.RT), abs(rad - RG.RT - WALL_T))
    else:
        d = min(math.hypot(abs(y) - min(max(abs(y), RG.RT), RG.RT + WALL_T), z), 9.0)
    return d - r


def run(tip=None, grip=None, verbose=True):
    if tip is not None: RG.TIP = np.asarray(tip, float); os.environ["OVA"] = os.environ.get("OVA", str(RG.OVERLAP_A))
    grip = np.asarray(grip if grip is not None else RG.GRIP, float)
    B = RG.placed() if tip is None else RG.baubles(); w = dict(bauble=(9, None), tip=(9, None), shaft=(9, None), mochi=(9, None))
    for b in B:
        s, v = b["s"], b["v"]; c = np.array(b["c"]); o, R = RG.frame(s, v)
        vals = dict(bauble=wall_clear(*xsec(c, s), b["r"]), tip=wall_clear(*xsec(o + R @ RG.TIP, s), RG.R_TIP),
                    shaft=min(wall_clear(*xsec(o + R @ (grip * (1 - u) + RG.TIP * u), s), 0.022) for u in np.linspace(0, 1, 16)),
                    mochi=np.linalg.norm(c - (o + R @ RG.MOCHI_C)) - b["r"] - 0.21)
        for k, x in vals.items():
            if x < w[k][0]: w[k] = (x, b["i"])
    # the cane as it really moves (strike.py: it recoils and wobbles about the grip), every frame of the ride
    f = os.path.join(HERE, f"out/strike{RG.TAG}.npz")
    if tip is None and os.path.exists(f):
        import mujoco
        Z = np.load(f); fps = float(Z["FPS"]); worst = (9, None); hits = np.sort(Z["t_contact"]); B = RG.placed()
        hook = [np.array(p_) for p_ in RG.hook_points(9)]; through = []
        for k, q in enumerate(Z["cane"]):
            t = k / fps
            if t > RG.RIDE[-1, 0]: break
            q = RG.cane_display(q, t, hits)                    # the cane as SHOWN (the display recoil gain, rig.py)
            s, v = RG.state(t); o, R = RG.frame(s, v); Rq = np.zeros(9); mujoco.mju_quat2Mat(Rq, q); Rq = Rq.reshape(3, 3)
            x = min(wall_clear(*xsec(o + R @ (grip + Rq @ (RG.TIP - grip) * u), s), 0.022) for u in np.linspace(0.2, 1, 9))
            if x < worst[0]: worst = (x, round(t, 2))
            # the shown cane vs the bells (as they swing): a pass-through away from that bell's own hit would show
            pts = np.array([o + R @ (grip + Rq @ (p_ - grip)) for p_ in [grip + (RG.SHAFT_TOP - grip) * u for u in np.linspace(0.3, 1, 6)] + hook])
            for j, b in enumerate(B):
                if abs(t - Z["t_contact"][j]) < 0.05: continue
                Rb = np.zeros(9); mujoco.mju_quat2Mat(Rb, Z["quat"][k, j]); piv = np.array(b["pivot"])
                c = piv + Rb.reshape(3, 3) @ (np.array(b["c"]) - piv)
                d = np.linalg.norm(pts - c, axis=1).min() - b["r"] - 0.022
                if d < -0.01: through.append((j, round(t, 2), round(d * 100, 1)))
        w["cane_moving"] = worst
        print(f"shown cane through a bell (> 1 cm, away from its hit): {len(through)} frames {through[:10]}")
    if verbose:
        print(f"tip {tuple(RG.TIP)} grip {tuple(grip)}: worst clearance " + ", ".join(f"{k} {x * 100:+.1f} cm ({'t' if k == 'cane_moving' else 'note'} {i})" for k, (x, i) in w.items()))
    return min(x for x, _ in w.values())


if __name__ == "__main__":
    tip = [float(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else None
    grip = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else None
    ok = run(tip, grip) > 0.02
    print("OK" if ok else "FAIL (< 2 cm somewhere)")
