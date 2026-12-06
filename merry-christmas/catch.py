"""v4 catch-and-fling: the rider's wrist choreography, shared by sim_pots.py (MuJoCo) and timeline.py (drawing).
The catcher is a peppermint disc on the end of the candy cane (radius DISC_R). For each pot the rider sets the disc's
tilt (back from vertical, so it scoops up), a small outward yaw (so the pot slides off outward), and a wrist flick
upward that starts at the moment of first contact. The values come from a search (cache/grid.py ->
out/catch_grid.json) on a one-pot MuJoCo test, by pot family and sleigh speed: forward carry close to the sleigh's
speed, a clear arc, a landing alongside. The launch itself comes out of the contact in the full simulation.
All offsets are in the rider frame (forward, right, up), relative to the cane's nominal point P_HEAD."""
import os, json, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BOWL_MODE = os.environ.get("BOWL") == "1"                               # v5 concave-bowl test (superseded by the rigid cane)
DISC_R, DISC_HT = 0.15, 0.008          # the peppermint: radius, half-thickness
DISC_DZ = 0.055                        # disc centre above the nominal cane point (the pots' rims sit 2 cm below it)
OUT_EXTRA = 0.0 if BOWL_MODE else 8.0                        # v4b: 8 deg more outward than the one-pot search (the line curves into a straight-flying pot)
FLICK_T = 0.08                         # the flick's rise time (s)
_GP = os.path.join(HERE, "out/catch_grid_v5.json" if BOWL_MODE else "out/catch_grid.json")
_G = json.load(open(_GP)) if os.path.exists(_GP) else {}


def setting(family, v):
    """(tilt deg, flick m, outward deg) for a pot family at sleigh speed v, interpolated from the grid"""
    keys = sorted((float(k.split("_")[1]), k) for k in _G if k.startswith(family + "_"))
    vs = [a for a, _ in keys]; T_ = [_G[k][1] for _, k in keys]; F = [_G[k][2] for _, k in keys]; O = [_G[k][3] for _, k in keys]
    return float(np.interp(v, vs, T_)), float(np.interp(v, vs, F)), float(np.interp(v, vs, O)) + OUT_EXTRA


PER_POT_OUT = {}                # v4b: extra outward degrees for single pots (0-based), found by the full sim:
                                       # pot 29 otherwise strikes pot 30 in the air and knocks it back onto the track


class Choreo:
    def __init__(self, pots):
        self.t = np.array([p["t"] for p in pots]); self.set = []
        for i, p in enumerate(pots):
            a = setting(p["family"], p["v"]); self.set.append((a[0], a[1], a[2] + PER_POT_OUT.get(i, 0.0)))

    def _angles(self, t):
        """tilt and outward yaw (radians) at time t: hold each pot's setting at its contact, blend between"""
        tn = self.t; k = int(np.searchsorted(tn, t))                          # next pot index
        if k == 0: a = self.set[0]; return math.radians(a[0]), math.radians(a[2])
        if k >= len(tn): a = self.set[-1]; return math.radians(a[0]), math.radians(a[2])
        a0, a1 = self.set[k - 1], self.set[k]
        t0 = tn[k - 1] + FLICK_T; t1 = tn[k] - 0.03
        u = 1.0 if t1 <= t0 else min(max((t - t0) / (t1 - t0), 0.0), 1.0); u = u * u * (3 - 2 * u)
        return math.radians(a0[0] + (a1[0] - a0[0]) * u), math.radians(a0[2] + (a1[2] - a0[2]) * u)

    def flick(self, t):
        """(up, out) offset of the wrist flick: rises from each contact, back to zero 30 ms before the next"""
        tn = self.t; k = int(np.searchsorted(tn, t, side="right")) - 1
        if k < 0: return 0.0, 0.0
        tau = t - tn[k]; amp = self.set[k][1]; o_amp = 0.05 * self.set[k][2] / 12.0
        nxt = tn[k + 1] if k + 1 < len(tn) else tn[k] + 1.0
        T_ret = float(np.clip(nxt - tn[k] - FLICK_T - 0.03, 0.03, 0.30))
        if tau <= FLICK_T: w = (1 - math.cos(math.pi * tau / FLICK_T)) / 2
        elif tau <= FLICK_T + T_ret: w = (1 + math.cos(math.pi * (tau - FLICK_T) / T_ret)) / 2
        else: w = 0.0
        return amp * w, o_amp * w

    def disc_local(self, t):
        """disc centre offset (forward, right, up) and its normal, in the rider frame"""
        up, out = self.flick(t); tilt, oy = self._angles(t)
        n = np.array([math.cos(tilt) * math.cos(oy), math.cos(tilt) * math.sin(oy), math.sin(tilt)])   # forward, outward(right), up
        return np.array([0.0, out, DISC_DZ + up]), n


# ------------------------------------------------------------------------------------------------ v5: the concave ladle bowl
BOWL_R, BOWL_DEPTH, BOWL_BASE_R, BOWL_T = 0.16, 0.085, 0.085, 0.006     # mouth radius, depth, flat base radius, wall
N_WALL = 16


def bowl_geoms_xml(prefix="bowl", contype=2, extra='solref="0.002 1" friction="0.8 0.02 0.002"'):
    """the bowl as a real cup for MuJoCo, in a body frame whose +Z is the mouth's normal and whose origin is the
    mouth's centre: a flat base disc plus N_WALL sloped plates from the base rim up to the mouth rim"""
    import math as _m
    out = [f'<geom name="{prefix}_base" type="cylinder" size="{BOWL_BASE_R} {BOWL_T / 2}" pos="0 0 {-BOWL_DEPTH}" contype="{contype}" conaffinity="0" {extra}/>']
    dr, dz = BOWL_R - BOWL_BASE_R, BOWL_DEPTH; L = _m.hypot(dr, dz); slope = _m.atan2(dz, dr)
    rm, zm = (BOWL_R + BOWL_BASE_R) / 2, -BOWL_DEPTH / 2; w = 2 * _m.pi * rm / N_WALL * 0.55
    for k in range(N_WALL):
        ph = 2 * _m.pi * k / N_WALL
        # box local x along the slope (radially out and up), y tangential, z its thickness; rotate: about z by ph, then tilt up by slope
        cy, sy = _m.cos(ph / 2), _m.sin(ph / 2); cp, sp = _m.cos(-slope / 2), _m.sin(-slope / 2)
        q = (cy * cp, -sy * sp, cy * sp, sy * cp)                          # q_z(ph) * q_y(-slope)
        out.append(f'<geom name="{prefix}_w{k}" type="box" size="{L / 2} {w} {BOWL_T / 2}" pos="{rm * _m.cos(ph)} {rm * _m.sin(ph)} {zm}" '
                   f'quat="{q[0]} {q[1]} {q[2]} {q[3]}" contype="{contype}" conaffinity="0" {extra}/>')
    return "\n".join(out)



def disc_geom_xml():
    """v4 catcher (the default while the striker is being decided): a disc 30 cm across, 6 cm thick"""
    return f'<geom name="bowl_disc" type="cylinder" size="{DISC_R} 0.03" contype="2" conaffinity="0" solref="0.002 1" friction="0.8 0.02 0.002"/>'
