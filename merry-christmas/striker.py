"""v6: the small candy-cane striker, shared by sim_pots.py / proto_rigid.py (MuJoCo) and scene.py (drawing).

A "./-" contraption: a small iron mount low on the sleigh's front-right rail (the dot), ONE diagonal candy-cane strut
angling out, forward and a little up ("/"), a short horizontal tip piece at pot height ("-"), and at its very end a
small hook: a short neck dropping to a small crook that curls forward. No upright post, no overhead arm.
Every piece is a collider (MuJoCo capsules of exactly the drawn shape).

Rigid by default: the strut is part of the sleigh. Optional (v6 test): a torsion-spring hinge at the mount, so the
catch loads the strut and the spring sends it back (motion from physics, not choreography). See SPRING below.

Frames: rider/sleigh frame (forward, right, up), origin on the track centreline under the rider. The hook frame is
right-handed (x forward, y LEFT/toward the track, z up) with its origin at the neck's bottom, STEM_BOTTOM."""
import os, json, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_GP = os.path.join(HERE, "out/rigid_grid.json")
_G = json.load(open(_GP)) if os.path.exists(_GP) else None
CANE_R = 0.018                                     # v6: thinner (was 0.022)
STEM_BOTTOM = np.array([1.55, 1.45, 0.92])         # rider frame: the neck bottom (= solve.P_HEAD); v6 tried 0.70 and rejected it
NECK = 0.10                                        # v6: a short neck (v5: a 0.42 m stem under an overhead arm)
TIP_LEN = 0.15                                     # the "-": horizontal, at the neck's top, running INWARD to the strut (so the
                                                   # strut's end sits inside/below the hook on screen, away from the pots' paths)
MOUNT = np.array([0.95, 0.56, 0.66])               # rider frame: low on the front-right rail (the dot)
TIP_DEG = 40.0
RHO, TILT, OUT = (_G["rho"], _G["tilt"], _G["out"]) if _G else (0.06, 12.0, -45.0)
if _G and "neck" in _G: NECK = _G["neck"]
_SP = os.environ.get("SPRING_JSON") or os.path.join(HERE, "out/spring.json")      # v11: env override for probes
SPRING = json.load(open(_SP)) if os.path.exists(_SP) and os.environ.get("RIGID") != "1" else None   # {"axis": [..], "k":, "zeta":} or None


def j_points(rho=None, tip_deg=None, neck=None, n=12):
    rho = RHO if rho is None else rho; neck = NECK if neck is None else neck
    if tip_deg is None: tip_deg = SPRING.get("hook_tip_deg", TIP_DEG) if SPRING else TIP_DEG   # v12: an open "J" crook
    pts = [(0.0, 0.0, neck), (0.0, 0.0, 0.0)]
    for k in range(1, n + 1):
        th = math.radians(180 + (180 + tip_deg) * k / n)
        pts.append((rho + rho * math.cos(th), 0.0, rho * math.sin(th)))
    return pts


def j_rot(tilt=None, out=None):
    if out is None and SPRING and "hook_out_deg" in SPRING: out = SPRING["hook_out_deg"]      # v12 test override
    t = math.radians(TILT if tilt is None else tilt); o = math.radians(OUT if out is None else out)
    ct, st = math.cos(t), math.sin(t); co, so = math.cos(o), math.sin(o)
    Ry = np.array([[ct, 0, -st], [0, 1, 0], [st, 0, ct]]); Rz = np.array([[co, so, 0], [-so, co, 0], [0, 0, 1]])
    return Rz @ Ry


def H(p):
    """rider frame -> hook frame"""
    return np.array([p[0] - STEM_BOTTOM[0], -(p[1] - STEM_BOTTOM[1]), p[2] - STEM_BOTTOM[2]])


def rig_segments(rho=None, tilt=None, out=None):
    """every capsule of the striker in the hook frame: [(a, b, radius, part)]; part in mount/strut/tip/hook"""
    R = j_rot(tilt, out); P = [R @ np.array(p) for p in j_points(rho)]
    neck_top = P[0]; tip0 = neck_top + np.array([-0.03, TIP_LEN, 0.0]); m = H(MOUNT)
    seg = [(m, tip0, CANE_R, "strut"), (tip0, neck_top, CANE_R, "tip")]
    seg += [(a, b, CANE_R, "hook") for a, b in zip(P, P[1:])]
    return seg


def _geom(name, a, b, r, off=np.zeros(3), extra=""):
    a, b = a - off, b - off
    return (f'<geom name="{name}" type="capsule" fromto="{a[0]} {a[1]} {a[2]} {b[0]} {b[1]} {b[2]}" size="{r}" '
            f'contype="2" conaffinity="0" solref="0.002 1" friction="0.5 0.01 0.001"{extra}/>')


def strut_inertia(sp=None, segs=None):
    """the moving stick's inertia about the hinge axis (kg m^2), sampled along its capsules"""
    sp = SPRING if sp is None else sp; segs = rig_segments() if segs is None else segs
    m = H(MOUNT); ax = np.asarray(sp["axis"], float); ax = ax / np.linalg.norm(ax); axh = np.array([ax[0], -ax[1], ax[2]])
    rho = sp.get("density", 1400); I = 0.0
    for a, b, r, _ in segs:
        L = np.linalg.norm(b - a); mseg = rho * math.pi * r * r * L
        for u in np.linspace(0.05, 0.95, 10):
            q = a + (b - a) * u - m; I += mseg / 10 * float(q @ q - (q @ axh) ** 2)
    return I


def mochi_center(sp=None):
    """v8: the mochi bumper's centre in the hook frame: behind the stick at fraction u along the strut, offset along
    the direction a point of the strut moves when the stick recoils (so the recoil squeezes it)"""
    sp = SPRING if sp is None else sp; mo = sp["mochi"]; m = H(MOUNT); a, b = rig_segments()[0][:2]
    p = a + (b - a) * mo["u"]; ax = np.asarray(sp["axis"], float); ax = ax / np.linalg.norm(ax); axh = np.array([ax[0], -ax[1], ax[2]])
    v = sp.get("recoil", -1) * np.cross(axh, p - m)                      # the way a strut point moves when the stick recoils
    n = v / np.linalg.norm(v)
    side = mo.get("side", 0.0)
    if side:                                                             # v9: sit off to one side of the stick as seen from
        eye = H(np.array([0.0, 0.0, 1.45])); dv = p - eye; dv /= np.linalg.norm(dv)   # the camera, so the stick does not cross its face
        sd = (b - a) / np.linalg.norm(b - a); w = np.cross(sd, dv); w /= np.linalg.norm(w)
        n = n + side * w; n /= np.linalg.norm(n)
    return p + n * (mo["r"] + CANE_R + mo.get("gap", 0.004)), n


SADDLE_R, SADDLE_H, POST_L = 0.075, 0.022, 0.11        # v12 seat (DISPLAY sizes): a cushion saddle on a coil-spring post


def seat_anchor(sp=None):
    """v12: the fixed bottom of the seat's coil-spring post (hook frame), straight below the mochi's rest centre"""
    sp = SPRING if sp is None else sp; c, _ = mochi_center(sp); r = sp["mochi"]["r"]
    return np.array([c[0], c[1], c[2] - r - POST_L])


def mochi_compression(theta, sp=None):
    """mochi squash depth (m) for a hinge angle theta (rad): overlap of the rotated strut capsule with the mochi sphere"""
    sp = SPRING if sp is None else sp; mo = sp["mochi"]; c, _ = mochi_center(sp); m = H(MOUNT); a, b = rig_segments()[0][:2]
    ax = np.asarray(sp["axis"], float); ax = ax / np.linalg.norm(ax); k = np.array([ax[0], -ax[1], ax[2]])
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); R = np.eye(3) + math.sin(theta) * K + (1 - math.cos(theta)) * K @ K
    a2, b2 = m + R @ (a - m), m + R @ (b - m); d = b2 - a2; u = np.clip((c - a2) @ d / (d @ d), 0, 1)
    return max(0.0, mo["r"] + CANE_R - float(np.linalg.norm(a2 + d * u - c)))


def _perp_basis(d):
    d = d / np.linalg.norm(d); e1 = np.cross([0.0, 0.0, 1.0], d); e1 /= np.linalg.norm(e1); return e1, np.cross(d, e1)


def mochi_xml(sp, prefix="hook"):
    """the mochi bumper. v8-v10: a soft sphere fixed on the sleigh. v11 ("body"): a soft plush body on its own seat
    spring (three sprung slides, gravity carried by the preloaded seat), so the stick's push and the sleigh's motion
    move it in the same MuJoCo run (two-way: the moved sphere is what the stick meets next)."""
    if not sp.get("mochi"): return ""
    mc, _ = mochi_center(sp); M = sp["mochi"]
    g = (f'<geom name="mochi" type="sphere" size="{M["r"]}" contype="0" conaffinity="2" solref="{-M["K"]} {-M["B"]}" '
         f'solimp="0.95 0.99 0.001" friction="0.3 0.005 0.0001" condim="1" ')
    if not M.get("body"):
        return g + f'pos="{mc[0]} {mc[1]} {mc[2]}" mass="0.05"/>\n'
    mm = M["mass"]; w = 2 * math.pi * M["f"]; kk = mm * w * w; cc = 2 * M["zeta"] * mm * w
    jn = "".join(f'<joint name="mochi_{a}" type="slide" axis="{v}" stiffness="{kk}" damping="{cc}" range="-{M.get("travel", 0.08)} {M.get("travel", 0.08)}" limited="true" solreflimit="0.005 1"/>'
                 for a, v in (("x", "1 0 0"), ("y", "0 1 0"), ("z", "0 0 1")))
    return (f'<body name="mochib" pos="{mc[0]} {mc[1]} {mc[2]}" gravcomp="1">{jn}'
            f'<inertial pos="0 0 0" mass="{mm}" diaginertia="{0.4 * mm * M["r"] ** 2} {0.4 * mm * M["r"] ** 2} {0.4 * mm * M["r"] ** 2}"/>'
            + g + 'pos="0 0 0"/><site name="mochic" pos="0 0 0" size="0.01"/></body>\n')


def hook_xml(prefix="hook", rho=None, tilt=None, out=None, spring="default"):
    """the striker's geoms, to sit inside the mocap body that carries the hook frame. With a spring, they hang on a
    child body hinged at the mount (torsion spring + damper; gravity compensated = a preloaded spring that rests at
    the design pose). v8: optional mochi bumper behind the stick -- a soft sphere on the sleigh (direct stiffness and
    damping contact) that the recoiling stick squeezes. Needs <flag filterparent="disable"/> (STK.OPT).
    v11: "flex" = a bending rod: the strut is a chain of n segments joined by pairs of bending hinges (stiffness EI/l,
    stiffness-proportional damping), the tip piece and hook riding on the last segment; "limit_solref" = a soft stop;
    "tip_mass" = extra mass at the hook."""
    sp = SPRING if spring == "default" else spring
    segs = rig_segments(rho, tilt, out)
    if not sp:
        return "\n".join(_geom(f"{prefix}{k}", a, b, r) for k, (a, b, r, _) in enumerate(segs))
    m = H(MOUNT); rho_ = sp.get("density", 1400); tipc = segs[1][1]
    tm = (f'<geom name="{prefix}_tipmass" type="sphere" size="0.02" pos="{{x}} {{y}} {{z}}" mass="{sp["tip_mass"]}" contype="0" conaffinity="0"/>'
          if sp.get("tip_mass") else "")
    mo = mochi_xml(sp, prefix)
    if sp.get("flex"):
        F = sp["flex"]; n = F["n"]; a0, b0 = segs[0][0], segs[0][1]; L = np.linalg.norm(b0 - a0); l = L / n; dv = (b0 - a0) / L
        e1, e2 = _perp_basis(dv); kj = F["k"] if "k" in F else F["EI"] / l; beta = 2 * F["zeta"] / (2 * math.pi * F.get("f_ref", 3.0))
        sl = f' solreflimit="{F["limit_solref"][0]} {F["limit_solref"][1]}"' if F.get("limit_solref") else ""
        lim = F.get("range", 0.5)
        xml = ""; closers = ""
        for j in range(n):
            pos = (a0 - m) if j == 0 else dv * l
            if j == 0: pos = np.zeros(3)
            jt = "".join(f'<joint name="{prefix}bend{j}{c}" type="hinge" axis="{e[0]} {e[1]} {e[2]}" stiffness="{kj}" damping="{beta * kj}" '
                         f'range="{-math.degrees(lim)} {math.degrees(lim)}" limited="true" armature="0.0005"{sl}/>' for c, e in (("a", e1), ("b", e2)))
            g = _geom(f"{prefix}{0 if j == 0 else 100 + j}", np.zeros(3), dv * l, CANE_R, extra=f' density="{rho_}"')
            base = f'<body name="{prefix}arm{j}" pos="{pos[0]} {pos[1]} {pos[2]}" gravcomp="1">{jt}{g}'
            if j == 0: base = f'<body name="{prefix}arm{j}" pos="{m[0]} {m[1]} {m[2]}" gravcomp="1">{jt}{g}'
            xml += base; closers += "</body>"
        off = a0 + dv * l * (n - 1)                                          # the last body's origin, in the hook frame
        rest = "\n".join(_geom(f"{prefix}{k}", a, b, r, off=off, extra=f' density="{rho_}"') for k, (a, b, r, _) in enumerate(segs) if k >= 1)
        c_ = tipc - off
        site = f'<site name="hooktip" pos="{c_[0]} {c_[1]} {c_[2]}" size="0.01"/>'
        return mo + xml + rest + site + tm.format(x=c_[0], y=c_[1], z=c_[2]) + closers
    ax = np.asarray(sp["axis"], float); ax = ax / np.linalg.norm(ax)
    axh = np.array([ax[0], -ax[1], ax[2]])                               # rider-frame axis -> hook frame
    g = "\n".join(_geom(f"{prefix}{k}", a, b, r, off=m, extra=f' density="{rho_}"') for k, (a, b, r, _) in enumerate(segs))
    I = strut_inertia(sp, segs) + sp.get("tip_mass", 0.0) * float((tipc - m) @ (tipc - m) - ((tipc - m) @ axh) ** 2)
    kk = sp["k"] if "k" in sp else I * (2 * math.pi * sp["f"]) ** 2      # v11: or give the free-ringing frequency
    c = 2 * sp["zeta"] * math.sqrt(kk * I)
    c_ = tipc - m
    lims = f' solreflimit="{sp["limit_solref"][0]} {sp["limit_solref"][1]}"' if sp.get("limit_solref") else ""
    return (mo + f'<body name="{prefix}arm" pos="{m[0]} {m[1]} {m[2]}" gravcomp="1">'
            f'<joint name="{prefix}hinge" type="hinge" axis="{axh[0]} {axh[1]} {axh[2]}" stiffness="{kk}" damping="{c}" '
            f'range="{_rng(sp)[0]} {_rng(sp)[1]}" limited="true" armature="0.001"{lims}/>\n{g}'
            f'<site name="hooktip" pos="{c_[0]} {c_[1]} {c_[2]}" size="0.01"/>{tm.format(x=c_[0], y=c_[1], z=c_[2])}</body>')


def _rng(sp):
    """the hinge range for the MJCF, which reads joint ranges in DEGREES (compiler angle="degree" is MuJoCo's default).
    v11 fix: v8-v10 wrote the radian values straight in, so their 'bump stop' sat at +-0.2..0.6 deg (soft) and acted as
    a second, stiff spring around the rest pose. Old spring files (no "range_units") keep that behaviour exactly."""
    r = sp.get("range", [-0.6, 0.6])
    return (r[0], r[1]) if sp.get("range_units") != "rad" else (math.degrees(r[0]), math.degrees(r[1]))


def dyn_bodies(m):
    """v11: the striker's moving bodies (children of the mocap sleigh frame) with their masses: they get the sleigh
    frame's pseudo-force -m a (MuJoCo moves the mocap parent kinematically, so its children feel no inertia from it)"""
    import mujoco
    out = []
    for b in range(m.nbody):
        nm = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b) or ""
        if (nm.startswith("hookarm") or nm == "mochib") and m.body_dofnum[b] > 0: out.append((b, float(m.body_mass[b])))
    return out


OPT = '<flag filterparent="disable"/>'                                  # lets the stick (child body) touch the mochi (parent body)


def tip_point():
    """the hook's lowest forward point (hook frame), for projections"""
    return rig_segments()[-1][1]


PER_POT_PATH = os.path.join(HERE, "out/rigid_per_pot.json")          # per-pot placement nudges found by the full sim (disclosed)
PER_POT = {int(k): v for k, v in json.load(open(PER_POT_PATH)).items()} if os.path.exists(PER_POT_PATH) else {}


PLACE_PATH = os.path.join(HERE, "out/rigid_place_v6.json")          # v6: per-pot (dz, lat) from the mini-sim airtime search (disclosed)
PLACE = {int(k): v for k, v in json.load(open(PLACE_PATH)).items()} if os.path.exists(PLACE_PATH) else {}


def placement_pot(i, family, v):
    dz, lat = PLACE[i] if i in PLACE else placement(family, v); d = PER_POT.get(i, (0.0, 0.0)); return dz + d[0], lat + d[1]


def placement(family, v):
    """(rim height above the neck bottom, lateral offset of the pot axis outward of the hook line), interpolated by speed"""
    if not _G: return 0.06, 0.0
    vs = sorted(float(k.split("_")[1]) for k in _G["cases"] if k.startswith(family + "_"))
    dz = [_G["cases"][f"{family}_{int(x) if x == int(x) else x}"][1] for x in vs]
    lat = [_G["cases"][f"{family}_{int(x) if x == int(x) else x}"][2] for x in vs]
    return float(np.interp(v, vs, dz)), float(np.interp(v, vs, lat))


def to_hook_frame_quat(Rm):
    """MuJoCo quaternion of the hook body: the sleigh frame (forward, LEFT, up) -- right-handed"""
    import mujoco
    M = np.stack([Rm[:, 0], -Rm[:, 1], Rm[:, 2]], 1); q = np.zeros(4); mujoco.mju_mat2Quat(q, M.ravel()); return q
