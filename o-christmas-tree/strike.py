"""The strikes, simulated (MuJoCo), two-way: every bauble is a pendulum on its ribbon (a ball joint at the crook's hook,
a rigid massless ribbon, a thin glass shell), and the cane is a sprung body held at the mochi's paw: the paw follows
the solved ride (a mocap body), the cane hangs on two hinges at the grip with a torsion spring and damper (gravity
compensated, like a held cane), so a hit knocks it back and it wobbles back (as #10's striker). All 107 baubles are in
one model, so a bauble that swings into its neighbour really hits it.

Placement is part of the sim: the cane wobbles after a hit, so bauble n is hung only once the sim has run to just
before its note -- a copy of the state is run ahead to find where the (real, possibly still wobbling) cane will be,
and the bauble is put there so first contact is at the note (glancing; offsets from rig.py). Written to
out/baubles_struck.json (used by scene.py and clearance.py via rig.placed()).

Checks: each bauble's first contact with the cane vs its note; peak swing; re-hits (the cane meeting the same bauble
again after 50 ms) and bauble-bauble knocks are counted and listed.

The ornaments are golden bells (director, 9 Dec): each bell's collision shape is the convex hull of its outline
(rig.BELL), its mass a 0.25 mm shell.

Writes out/strike.npz: FPS, quat[frame, bauble] (wxyz, world; identity at rest), cane[frame] (wxyz, the cane's turn
about the grip in the sled frame), t_contact[bauble], peak[bauble].

    python strike.py
"""
import os, math, time
import numpy as np
import mujoco

HERE = os.path.dirname(os.path.abspath(__file__))
import rig as RG  # noqa: E402
import helpers as HP  # noqa: E402

FPS = 30
DT = 0.0002
WALL, RHO = float(os.environ.get("WALL", 0.00025)), 2500.0     # glass shell 0.25 mm (real glass ornaments: 0.2-0.5 mm)
TAU = 3.0                           # CHOSEN: a swing's amplitude decays e-fold in ~3 s (air + ribbon), via joint damping
FRICTION = 0.15                     # glass on the cane's lacquer
CANE_M = float(os.environ.get("CANE_M", 0.12))                # a big candy cane (sugar, 0.75 m)
CANE_HZ, CANE_ZETA = float(os.environ.get("CANE_HZ", 3.5)), float(os.environ.get("CANE_ZETA", 0.5))   # CHOSEN (9 Dec panel): a firm grip -- the recoil peaks ~2 frames after the hit (1 Hz peaked 5.5 frames late: the "stab")
R_CANE = 0.022
VN = float(os.environ.get("VN", 3.0))                         # CHOSEN: impact speed along the contact normal, m/s
H_M, H_HZ = float(os.environ.get("H_M", 0.04)), 12.0     # CHOSEN: the helpers' katana tip: 40 g on a 12 Hz spring
T_END = float(os.environ.get("T_END", RG.RIDE[-1, 0] + 6.0))


def model(B):
    v = lambda x: " ".join(f"{y:.6f}" for y in x)
    g = RG.GRIP; tp = RG.TIP - g; Lc = float(np.linalg.norm(tp)); dirc = (RG.SHAFT_TOP - g) / np.linalg.norm(RG.SHAFT_TOP - g)
    a1 = np.cross(dirc, [0, 0, 1.0]); a1 /= np.linalg.norm(a1); a2 = np.cross(dirc, a1)        # two hinge axes across the cane
    I = CANE_M * Lc * Lc / 3; k = I * (2 * math.pi * CANE_HZ) ** 2; c = 2 * CANE_ZETA * math.sqrt(k * I)
    hk = RG.hook_points() - g; hook_xml = ""
    for j, (p0, p1) in enumerate(zip(hk, hk[1:])):
        hook_xml += f"""
        <geom name="hook{j}" type="capsule" fromto="{v(p0)} {v(p1)}" size="{R_CANE}" mass="0.002" contype="2" conaffinity="0" friction="{FRICTION} 0.005 0.0001"/>"""
    bodies = []
    for b in B:
        r = b["r"]; l = r + RG.RIBBON; m = 4 * math.pi * r * r * WALL * RHO
        I_piv = 2 / 3 * m * r * r + m * l * l; damp = 2 * I_piv / TAU
        px, py, pz = b["pivot"]
        bodies.append(f"""
    <body name="b{b['i']}" pos="{px:.6f} {py:.6f} {pz:.6f}">
      <joint type="ball" damping="{damp:.6f}"/>
      <geom type="mesh" mesh="bell{b['i']}" pos="0 0 {-l:.6f}" mass="{m:.5f}" contype="1" conaffinity="3" friction="{FRICTION} 0.005 0.0001"/>
    </body>""")
    v = lambda x: " ".join(f"{y:.6f}" for y in x)
    # the helpers' katanas: a light tip on springs behind the hand-animated path (so a hit is a real, limited impulse)
    hk = H_M * (2 * math.pi * H_HZ) ** 2; hc = 2 * 0.5 * math.sqrt(hk * H_M); helper_xml = ""
    for hid in (0, 1):
        helper_xml += f"""
    <body name="h{hid}a" mocap="true" pos="0 0 {-150 - 10 * hid}">
      <body name="h{hid}k" gravcomp="1">
        <joint type="slide" axis="1 0 0" stiffness="{hk:.3f}" damping="{hc:.4f}"/><joint type="slide" axis="0 1 0" stiffness="{hk:.3f}" damping="{hc:.4f}"/>
        <joint type="slide" axis="0 0 1" stiffness="{hk:.3f}" damping="{hc:.4f}"/>
        <geom name="h{hid}" type="sphere" size="0.015" mass="{H_M}" contype="2" conaffinity="0" friction="{FRICTION} 0.005 0.0001"/>
      </body>
    </body>"""
    assets = "".join(f"""
    <mesh name="bell{b['i']}" vertex="{' '.join(f'{x:.5f}' for x in RG.bell_hull(b['r']).ravel())}"/>""" for b in B)
    return f"""<mujoco>
  <option timestep="{DT}" gravity="0 0 -9.81" integrator="implicitfast"/>
  <asset>{assets}
  </asset>
  <default><geom solref="0.002 1" solimp="0.95 0.99 0.001"/></default>
  <worldbody>
    <body name="hand" mocap="true" pos="0 0 -100">
      <body name="cane" gravcomp="1">
        <joint name="c1" type="hinge" axis="{v(a1)}" stiffness="{k:.4f}" damping="{c:.5f}"/>
        <joint name="c2" type="hinge" axis="{v(a2)}" stiffness="{k:.4f}" damping="{c:.5f}"/>
        <geom name="shaft" type="capsule" fromto="0 0 0 {v(RG.SHAFT_TOP - g)}" size="{R_CANE}" mass="{CANE_M}" contype="2" conaffinity="0" friction="{FRICTION} 0.005 0.0001"/>{hook_xml}
        <geom name="tip" type="sphere" pos="{v(tp)}" size="{RG.R_TIP}" mass="0.001" contype="2" conaffinity="0" friction="{FRICTION} 0.005 0.0001"/>
      </body>
    </body>
{helper_xml}{''.join(bodies)}
  </worldbody>
</mujoco>"""


def mat2quat(R):
    q = np.zeros(4); mujoco.mju_mat2Quat(q, np.ascontiguousarray(R).ravel()); return q


def main():
    B = RG.baubles(); nb = len(B)
    m = mujoco.MjModel.from_xml_string(model(B)); d = mujoco.MjData(m)
    HN = HP.helper_notes(); hstrikes = {0: [], 1: []}; helper_geoms = {m.geom("h0").id: 0, m.geom("h1").id: 1}; cane_on_helper = []
    cane_geoms = {m.geom("shaft").id, m.geom("tip").id} | {m.geom(f"hook{j}").id for j in range(len(RG.hook_points()) - 1)}; gid = {m.body(f"b{b['i']}").geomadr[0]: k for k, b in enumerate(B)}
    bid0 = m.body("b0").id; cane_bid = m.body("cane").id
    nf = int(math.ceil(T_END * FPS)) + 1; quat = np.zeros((nf, nb, 4)); quat[..., 0] = 1.0; cane = np.zeros((nf, 4)); cane[:, 0] = 1.0
    t_contact = np.full(nb, np.nan); last = np.full(nb, -9.0); rehits = []; knocks = set()
    B = [dict(b) for b in B]
    # the paw's pose along the ride, sampled at 1 kHz
    ts = np.arange(0.0, RG.RIDE[-1, 0] + 1e-9, 1e-3); P_ = np.zeros((len(ts), 3)); Q_ = np.zeros((len(ts), 4))
    for i, t in enumerate(ts):
        s, v = RG.state(t); o, R = RG.frame(s, v); P_[i] = o + R @ RG.GRIP; Q_[i] = mat2quat(R)
    bids = [m.body(f"b{b['i']}").id for b in B]; tip_gid = m.geom("tip").id
    for k, bi in enumerate(bids): m.body_pos[bi] = [0.0, 0.0, -200.0 - 3 * k]            # parked until placed
    def paw(t):
        x = min(t, ts[-1]) * 1000.0; i = min(int(x), len(ts) - 2); a = x - i
        q = Q_[i] * (1 - a) + Q_[i + 1] * a * (1 if Q_[i] @ Q_[i + 1] >= 0 else -1)
        return P_[i] * (1 - a) + P_[i + 1] * a, q / np.linalg.norm(q)
    d.mocap_pos[0], d.mocap_quat[0] = paw(0.0); mujoco.mj_forward(m, d)
    d2 = mujoco.MjData(m); n_next = 0; LEADP = 0.12
    def set_helpers(dd, t):
        for hid in (0, 1):
            p_ = None
            for hs in hstrikes[hid]:
                ps = HP.pose(t, hs["X"], hs["f"], hs["tr"], hs["tn"])
                if ps is not None and ps["scale"][0] > 0: p_ = ps["tip"]
            dd.mocap_pos[1 + hid] = p_ if p_ is not None else [0, 0, -150 - 10 * hid]     # (mocap 0 = the paw)
    def place(n, t_now):
        """run a copy ahead to just past the note, recording the tip; hang bauble n on that path"""
        b = B[n]; tn = b["t"]; r = b["r"]; D = r + RG.R_TIP; v = b["v"]; gb = m.body(f"b{b['i']}").geomadr[0]
        _, R = RG.frame(b["s"], v)
        if n in HN:                                          # a helper's note: its slash path (helpers.py), deep on the tree side
            Fw = R[:, 0].copy(); Fw[2] = 0; Fw /= np.linalg.norm(Fw); tr = R[:, 1].copy(); tr[2] = 0; tr /= np.linalg.norm(tr)
            X = RG.tip_at(tn) + tr * HP.DEEP + np.array([0, 0, HP.RISE[HN[n]]]); hs = dict(X=X, f=Fw, tr=tr, tn=tn); hstrikes[HN[n]].append(hs)
            b.update(helper=HN[n], hX=X.tolist(), hf=Fw.tolist(), htr=tr.tolist())
            D = r + 0.015; g_rec = m.geom(f"h{HN[n]}").id
        else:
            g_rec = tip_gid
        mujoco.mj_copyData(d2, m, d); path = []
        for k2 in range(int(round((tn + 0.03 - t_now) / DT)) + 1):
            t2 = t_now + k2 * DT
            if t2 >= tn - 0.09: path.append((t2, d2.geom_xpos[g_rec].copy()))
            d2.mocap_pos[0], d2.mocap_quat[0] = paw(t2 + DT); set_helpers(d2, t2 + DT); mujoco.mj_step(m, d2)
        tt = np.array([p_[0] for p_ in path]); pp = np.array([p_[1] for p_ in path])
        i = int(np.argmin(abs(tt - tn))); tip = pp[i]; dv = pp[min(i + 5, len(pp) - 1)] - pp[max(i - 5, 0)]
        v = np.linalg.norm(dv) / (tt[min(i + 5, len(tt) - 1)] - tt[max(i - 5, 0)]); dv /= np.linalg.norm(dv)
        side = R[:, 1] - (R[:, 1] @ dv) * dv; side[2] = 0.0; side /= np.linalg.norm(side)
        upv = np.array([0, 0, 1.0]) - dv[2] * dv; upv /= np.linalg.norm(upv)
        def first_hit(c):
            """run the copy with bauble n at c: (time of the first touch by anything on the cane, the cane point's speed
            along the contact normal just before it)"""
            m.body_pos[bids[n]] = c + np.array([0, 0, r + RG.RIBBON]); mujoco.mj_copyData(d2, m, d)
            xp, Rp = None, None
            for k2 in range(int(round((tn + 0.04 - t_now) / DT)) + 1):
                t2 = t_now + k2 * DT; xp, Rp = d2.xpos[cane_bid].copy(), d2.xmat[cane_bid].reshape(3, 3).copy()
                hp = [d2.mocap_pos[1 + i].copy() for i in (0, 1)]
                d2.mocap_pos[0], d2.mocap_quat[0] = paw(t2 + DT); set_helpers(d2, t2 + DT); mujoco.mj_step(m, d2)
                for cc in d2.contact[:d2.ncon]:
                    other = cc.geom2 if cc.geom1 == gb else cc.geom1 if cc.geom2 == gb else None
                    if other is None or not (other in cane_geoms or other in helper_geoms): continue
                    pnt = cc.pos.copy(); nrm = cc.frame[:3].copy()
                    if other in cane_geoms:
                        R1 = d2.xmat[cane_bid].reshape(3, 3); loc = R1.T @ (pnt - d2.xpos[cane_bid]); prev = xp + Rp @ loc
                    else:
                        prev = pnt - (d2.mocap_pos[1 + helper_geoms[other]] - hp[helper_geoms[other]])
                    return t2 + DT, abs(((pnt - prev) / DT) @ nrm)
            return None, 0.0
        def placed_at(ov):
            h = (1 - ov) * D; c = tip + dv * math.sqrt(D * D - h * h) + off * h
            for _ in range(4):                               # slide along the path until first contact is at the note
                tc, vn = first_hit(c)
                if tc is None: return c, None, 0.0
                if abs(tc - tn) < 0.0003: break
                c = c + dv * v * (tn - tc)
            return c, tc, vn
        if n in HN:
            off = side
        else:
            off = RG.OFF_UP * upv + RG.OFF_SIDE * side; off /= np.linalg.norm(off)
        # CHOSEN: every hit lands with the same impact speed along the contact normal (VN), whatever the sled's speed
        # and wherever the still-wobbling cane is: bisect the overlap until the measured normal speed matches
        lo, hi = (0.3, 0.97) if n in HN else (0.0003, 0.6)   # a helper's downward chop meets the bell's narrow crown: bite deeper
        c, tc, vn = placed_at(0.1 if n not in HN else 0.6)
        for _ in range(9):
            mid = math.sqrt(lo * hi); c, tc, vn = placed_at(mid)
            if tc is None or vn < VN: lo = mid
            else: hi = mid
            if tc is not None and abs(vn - VN) < 0.05 * VN: break
        b["vn"] = vn; b["ov"] = mid
        b["c"] = c.tolist(); b["pivot"] = (c + np.array([0, 0, r + RG.RIBBON])).tolist()
        m.body_pos[bids[n]] = b["pivot"]
    n_steps = int(round(T_END / DT)); f_next = 0; t0 = time.time()
    for k in range(n_steps + 1):
        t = k * DT
        while n_next < nb and t >= B[n_next]["t"] - LEADP: place(n_next, t); n_next += 1
        while f_next < nf and f_next / FPS <= t + 1e-9:
            quat[f_next] = d.xquat[bid0:bid0 + nb]
            qi = np.zeros(4); mujoco.mju_negQuat(qi, d.mocap_quat[0]); qr = np.zeros(4)
            mujoco.mju_mulQuat(qr, qi, d.xquat[cane_bid]); cane[f_next] = qr; f_next += 1
        set_helpers(d, t + DT)
        if t <= ts[-1]:
            d.mocap_pos[0], d.mocap_quat[0] = paw(t + DT)
        else:
            d.mocap_pos[0] = [0, 0, -100]
        mujoco.mj_step(m, d)
        for c in d.contact[:d.ncon]:
            g1, g2 = c.geom1, c.geom2
            if g1 in helper_geoms or g2 in helper_geoms:
                kb = gid.get(g2 if g1 in helper_geoms else g1)
                if kb is not None and np.isnan(t_contact[kb]): t_contact[kb] = t + DT
                continue
            if g1 in cane_geoms or g2 in cane_geoms:
                kb = gid.get(g2 if g1 in cane_geoms else g1)
                if kb is None: continue
                if kb in HN: cane_on_helper.append((kb, round(t, 3))); continue
                if np.isnan(t_contact[kb]): t_contact[kb] = t + DT
                elif t - last[kb] > 0.05: rehits.append((kb, round(t, 3)))
                last[kb] = t
            elif g1 in gid and g2 in gid:
                knocks.add((min(gid[g1], gid[g2]), max(gid[g1], gid[g2])))
    import json
    json.dump(B[:n_next], open(os.path.join(HERE, f"out/baubles_struck{RG.TAG}.json"), "w"), indent=0)
    print(f"simulated {T_END:.1f} s in {time.time() - t0:.0f} s")
    err = (t_contact - np.array([b["t"] for b in B])) * 1000
    ang = np.degrees(2 * np.arccos(np.clip(np.abs(quat[..., 0]), 0, 1))); peak = ang.max(0)
    cang = np.degrees(2 * np.arccos(np.clip(np.abs(cane[:, 0]), 0, 1)))
    print(f"first contact vs note: {np.nanmin(err):+.2f} .. {np.nanmax(err):+.2f} ms; missed {int(np.isnan(err).sum())}")
    print(f"peak swing {peak.min():.1f} .. {peak.max():.1f} deg (median {np.median(peak):.1f}); opening {peak[:8].round(0)}")
    vns = np.array([b.get("vn", np.nan) for b in B[:n_next]]); print(f"impact normal speed: {np.nanmin(vns):.2f} .. {np.nanmax(vns):.2f} m/s (target {VN})")
    print(f"cane recoil: max {cang.max():.1f} deg; first 3 s max {cang[:3 * FPS].max():.1f} deg")
    if HN:
        gap = []                                             # the helper's body (r 0.09) vs its bauble at the hit
        for n, hid in HN.items():
            b = B[n]; ps = HP.pose(b["t"], np.array(b["hX"]), np.array(b["hf"]), np.array(b["htr"]), b["t"])
            gap.append(np.linalg.norm(ps["pos"] - np.array(b["c"])) - b["r"] - 0.11)
        print(f"helpers: notes {sorted(HN)}; the mochi's cane touched a helper's bauble: {cane_on_helper[:6]}; "
              f"helper body (r 0.11) vs its bauble at the hit: min gap {min(gap) * 100:+.1f} cm")
    print(f"re-hits by the cane: {len(rehits)} {rehits[:12]}; bauble-bauble knocks: {len(knocks)} {sorted(knocks)[:12]}")
    # the swings vs the tree: how far toward the tree each bauble's glass reaches (the groove is cut to RG.ARM_Y)
    from clearance import xsec
    reach = np.zeros(nb)
    for k, b in enumerate(B):
        piv = np.array(b["pivot"]); lc = np.array(b["c"]) - piv
        for q in quat[::3, k]:
            Rq = np.zeros(9); mujoco.mju_quat2Mat(Rq, q); reach[k] = max(reach[k], xsec(piv + Rq.reshape(3, 3) @ lc, b["s"])[0] + b["r"])
    print(f"swing reach toward the tree: max {reach.max():.2f} m (groove at {RG.ARM_Y - 0.05:.2f} m)")
    np.savez(os.path.join(HERE, f"out/strike{RG.TAG}.npz"), FPS=FPS, quat=quat, cane=cane, t_contact=t_contact, peak=peak)


if __name__ == "__main__":
    main()
