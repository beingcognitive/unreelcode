"""The pots' flight: one MuJoCo run with all 57 pots as free rigid bodies.
- Each pot: an inverted steel pot (open rim down) resting on its snowman's head. Collision shape: a solid cylinder
  (radius D/2, height H) plus handle capsules; mass and inertia of the real thin shell (base gauge h, wall 0.8 h)
  plus handles.
- The candy cane's hook: a kinematic (mocap) sphere, r = R_TIP, moved along the solved head path every step. It only
  collides with the pots.
- Snow: a MuJoCo heightfield sampled from terrain.py (the same surface Blender draws), soft and absorbing.
- Snowmen: their three snowballs are static spheres (pots can hit them).
Records: pot poses at 240 Hz, the first hook-pot contact time for each pot (vs its note time), and every new contact
(pot-snow, pot-pot, pot-snowman) with its approach speed, which drives the thuds and clatter in sound.py.
  python sim_pots.py -> cache/pots.npz, out/pots.json
"""
import os, sys, json, math, time
import numpy as np
import mujoco

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import solve as SV, terrain as TRN, catch as CT, striker as STK, suspension as SUSP  # noqa: E402

SJ = TRN.SJ; P = SJ["p"]; POTS = SJ["bells"]; SM = json.load(open(os.path.join(HERE, "out/snowmen.json")))
_t, _s, _v = np.array(SJ["t"]), np.array(SJ["s"]), np.array(SJ["v"])
TR = SV.Track(P["TH_DEG"], _s, _v)
DT = 2e-4; REC_HZ = 240
T_END = POTS[-1]["t"] + 5.6                       # v14: the post-lip part is 5.2 s (lip 0.12 s after the last strike)
RES = 0.25


def pot_mass(p):
    R, H, h = p["D"] / 2, p["H"], p["gauge"]; hw = 0.8 * h; rho = SV.MAT[p["family"]][1]
    m_base = rho * math.pi * R * R * h; m_wall = rho * 2 * math.pi * R * H * hw
    m_h = 0.06 if p["family"] == "stockpot" else 0.09
    m = m_base + m_wall + m_h
    # inertia about the centre (z = axis): base disc at z = +H/2 (closed end up), wall as a thin tube
    zc = (m_base * H / 2) / m                                   # centre of mass above the geometric centre
    Izz = m_base * R * R / 2 + m_wall * R * R + m_h * (R + 0.06) ** 2
    Ixx = m_base * (R * R / 4 + (H / 2 - zc) ** 2) + m_wall * (R * R / 2 + H * H / 12 + zc * zc) + m_h * ((R + 0.06) ** 2 / 2 + (H / 2) ** 2)
    return m, zc, Ixx, Izz


def build_xml():
    A = np.array([s["axis"] for s in SM]); lo = A.min(0) - 25; hi = A.max(0) + 25
    nx = int((hi[0] - lo[0]) / RES) + 1; ny = int((hi[1] - lo[1]) / RES) + 1
    xs = lo[0] + np.arange(nx) * RES; ys = lo[1] + np.arange(ny) * RES
    X, Y = np.meshgrid(xs, ys)
    t0 = time.time(); Z = TRN.ground_z(X.ravel(), Y.ravel()).reshape(ny, nx); print(f"heightfield {nx}x{ny} in {time.time()-t0:.0f} s", flush=True)
    zmin, zmax = float(Z.min()) - 1.0, float(Z.max())
    cx, cy = (lo[0] + xs[-1]) / 2, (lo[1] + ys[-1]) / 2; rx, ry = (xs[-1] - lo[0]) / 2, (ys[-1] - lo[1]) / 2
    parts = [f'''<mujoco model="pots"><option timestep="{DT}" gravity="0 0 -9.81" integrator="implicitfast" cone="elliptic">{STK.OPT}</option>
<default><geom solref="0.004 0.6" friction="0.45 0.01 0.001" condim="4"/></default>
<asset><hfield name="snow" nrow="{ny}" ncol="{nx}" size="{rx} {ry} {zmax - zmin} 0.5"/></asset>
<worldbody>
<geom name="snow" type="hfield" hfield="snow" pos="{cx} {cy} {zmin}" priority="2" solref="0.03 1.0" friction="1.3 0.08 0.10" condim="6" contype="1" conaffinity="1"/>   <!-- v4b: snow resists rolling (a pot ploughs in) -->
<body name="hook" mocap="true" pos="0 0 -50">{STK.hook_xml()}</body>''']
    for s in SM:
        for j, (r, z) in enumerate(zip(s["r"], s["z"])):
            parts.append(f'<geom name="sm{s["i"]}_{j}" type="sphere" size="{r}" pos="{s["axis"][0]} {s["axis"][1]} {z}" priority="1" solref="0.02 1.0" friction="0.8 0.01 0.001" contype="1" conaffinity="1"/>')
    for p in POTS:
        m, zc, Ixx, Izz = pot_mass(p); R, H = p["D"] / 2, p["H"]
        o = np.array(p["out"][:2]); yaw = math.atan2(o[1], o[0])                 # v4: handles point out, away from the ladle
        q = [math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)]
        z0 = p["rim_z"] + H / 2
        hz = -H / 2 + 0.03
        if p["family"] == "stockpot":
            hd = "".join(f'<geom type="capsule" fromto="{sx*(R+0.005)} 0 {hz} {sx*(R+0.045)} 0 {hz}" size="0.008" contype="1" conaffinity="3" mass="0"/>' for sx in (-1, 1))
        else:
            L = 0.17 if p["family"] == "saucepan" else 0.12
            hd = f'<geom type="capsule" fromto="{R+0.005} 0 {hz} {R+L} 0.0 {hz+0.02}" size="0.009" contype="1" conaffinity="3" mass="0"/>'
        parts.append(f'''<body name="pot{p["i"]}" pos="{p["axis"][0]} {p["axis"][1]} {z0}" quat="{q[0]} {q[1]} {q[2]} {q[3]}"><freejoint/>
<inertial pos="0 0 {zc}" mass="{m}" diaginertia="{Ixx} {Ixx} {Izz}"/>
<geom name="potg{p["i"]}" type="cylinder" size="{R} {H/2}" contype="1" conaffinity="3" mass="0"/>{hd}</body>''')
    parts.append("</worldbody></mujoco>")
    return "\n".join(parts), Z, zmin, zmax


CH = CT.Choreo(POTS)


def frames_at(tq):
    """vectorised rider frames (forward, right, up) at times tq"""
    tq = np.asarray(tq, float)
    i = np.clip(np.searchsorted(_t, tq) - 1, 0, len(_t) - 2); h = _t[i + 1] - _t[i]; u = (tq - _t[i]) / h
    sr = (2 * u**3 - 3 * u**2 + 1) * _s[i] + (u**3 - 2 * u**2 + u) * h * _v[i] + (-2 * u**3 + 3 * u**2) * _s[i + 1] + (u**3 - u**2) * h * _v[i + 1]
    psi = np.interp(sr, TR.S, TR.PSI); ph = np.interp(sr, TR.S, TR.BANK); th = np.interp(sr, TR.S, TR.TH)     # v10: slope varies
    T = np.stack([np.cos(th) * np.cos(psi), np.cos(th) * np.sin(psi), -np.sin(th)], 1)
    r0 = np.stack([np.sin(psi), -np.cos(psi), np.zeros_like(psi)], 1); u0 = np.cross(r0, T)
    uu = np.cos(ph)[:, None] * u0 + np.sin(ph)[:, None] * r0; rr = np.cos(ph)[:, None] * r0 - np.sin(ph)[:, None] * u0
    return T, rr, uu


def hook_states(tq):
    """v5: the rigid cane's hook frame (origin = stem bottom) at times tq: the sleigh's own pose, nothing else"""
    tq = np.asarray(tq, float)
    base = SV.head_path(tq, _t, _s, _v, TR); T, rr, uu = frames_at(tq)
    quat = np.empty((len(tq), 4)); PH = np.array(SV.P_HEAD)
    BD = SUSP.body(tq)                                              # v8: the simulated ride (heave, pitch, roll) of the body
    for k in range(len(tq)):
        Rm = np.stack([T[k], rr[k], uu[k]], 1); Pp = base[k] - Rm @ PH
        Rb = SUSP.rot_pr(BD[k, 1], BD[k, 2]); o = Pp + Rm @ (SUSP.C_ROT - Rb @ SUSP.C_ROT + np.array([0, 0, BD[k, 0]]))
        base[k] = o + Rm @ Rb @ PH; quat[k] = STK.to_hook_frame_quat(Rm @ Rb)
    if SV.s_lip() is not None and FOLLOW_FLIGHT and np.any(tq > SV_T_FL0()):
        # v13: past the lip the sleigh flies (timeline.sleigh_frame: the simulated ballistic arc, then the display climb;
        # the ride fades out as in the film), so the hook follows the sleigh there, not the track that drops away. This
        # replaces v12's separate striker-only tail re-simulation (cache/tail12.py): one run, pots included.
        import timeline as TLN
        for k in np.where(tq > TLN.T_FL0)[0]:
            o, R = TLN.sleigh_frame(float(tq[k])); base[k] = o + R @ PH; quat[k] = STK.to_hook_frame_quat(R)
    return base, quat


FOLLOW_FLIGHT = os.environ.get("FOLLOW_FLIGHT", "1") == "1"
FALLBACK = os.environ.get("FALLBACK", "1") == "1"; BACKTRACK = os.environ.get("BACKTRACK", "1") == "1"; LS_MIN = 2.0; DBG = int(os.environ.get("DEBUG_POT", "-1")); STOP_AFTER = int(os.environ["STOP_AFTER"]) if os.environ.get("STOP_AFTER") else None


def SV_T_FL0():
    """sim time the flight starts (timeline.T_FL0, 5 cm before the lip), from the same ODE without importing timeline"""
    t, s, _ = SV.rk4(P, 75.0, dt=2e-3) if "_TF" not in globals() else (None, None, None)
    if "_TF" not in globals(): globals()["_TF"] = float(np.interp(SV.s_lip() - 0.05, s, t))
    return _TF


def quat_mats(Q):
    """(n,4) wxyz -> (n,3,3)"""
    w, x, y, z = Q[:, 0], Q[:, 1], Q[:, 2], Q[:, 3]
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], 1)


def rest_points(m, dyn):
    """the moving striker bodies' centres of mass in the hook frame, at rest"""
    d = mujoco.MjData(m); d.mocap_pos[0] = 0; d.mocap_quat[0] = [1, 0, 0, 0]; mujoco.mj_forward(m, d)
    return np.array([d.xipos[b].copy() for b, _ in dyn]).reshape(-1, 3)


def pseudo_forces(HP, HQ, R0, masses, smooth=0.004):
    """v11: MuJoCo moves the mocap sleigh frame kinematically, so its sprung children feel no inertia from it. Give each
    one the frame's pseudo-force -m a, with a = the world acceleration of its rest point (sleigh, ride, curves; the
    point's own rotation terms included because a is taken of HP + R r). Returns (n, nb, 3) forces."""
    if len(R0) == 0: return np.zeros((len(HP), 0, 3))
    Rm = quat_mats(HQ); P = HP[:, None, :] + np.einsum("kij,bj->kbi", Rm, R0)
    a = np.gradient(np.gradient(P, DT, axis=0), DT, axis=0)
    k = max(1, int(smooth / DT)); kern = np.ones(k) / k
    a = np.apply_along_axis(lambda x: np.convolve(x, kern, "same"), 0, a)
    return -a * np.asarray(masses)[None, :, None]


def striker_joints(m):
    """v11: the striker's own joints (stick hinge, mochi seat slides): (names, qpos adrs, dof adrs)"""
    nm = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) or "" for j in range(m.njnt)]
    js = [j for j, n in enumerate(nm) if n.startswith(("hookhinge", "hookbend", "mochi_"))]
    return [nm[j] for j in js], [int(m.jnt_qposadr[j]) for j in js], [int(m.jnt_dofadr[j]) for j in js]


def main():
    xml, Z, zmin, zmax = build_xml()
    m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
    m.hfield_data[:] = ((Z - zmin) / (zmax - zmin)).ravel().astype(np.float32)
    NP = len(POTS); pot_body = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, f"pot{i}") for i in range(NP)]
    gb = m.geom_bodyid; body_pot = {b: i for i, b in enumerate(pot_body)}
    g_snow = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "snow"); g_hook = -1; HOOKG = {g for g in range(m.ngeom) if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "").startswith(("bowl", "hook"))}
    sm_of = {}
    for s in SM:
        for j in range(3): sm_of[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, f"sm{s['i']}_{j}")] = (s["i"], j)
    nsteps = int(T_END / DT); tq = np.arange(nsteps + 1) * DT
    t0 = time.time(); HP, HQ = hook_states(tq); print(f"hook path {time.time()-t0:.1f} s", flush=True)
    dyn = STK.dyn_bodies(m); DB = [b for b, _ in dyn]; PF = pseudo_forces(HP, HQ, rest_points(m, dyn), [mb for _, mb in dyn])
    SJN, SJQ, SJV = striker_joints(m); SQ = []; SV_ = []; MPEN = []; mpen = 0.0
    g_mochi = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "mochi")
    rec_every = int(round(1 / (REC_HZ * DT))); POS = []; QUAT = []; TREC = []; HINGE = []
    jq = m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "hookhinge")] if STK.SPRING else None   # v6 sprung variant
    first_hit = [None] * NP; hit_info = [None] * NP; last_seen = {}; events = []; rehits = []
    mujoco.mj_forward(m, d)
    t0 = time.time()
    ONLINE = "online" in sys.argv; nxt = 0; PLACED = {}
    if ONLINE:
        TPL = [max(p["t"] - 0.25, (POTS[i - 1]["t"] + 0.05) if i else -9.0) for i, p in enumerate(POTS)]
        pot_geoms = [set(np.where(gb == pb)[0].tolist()) for pb in pot_body]
        sm_geoms = {s["i"]: [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, f"sm{s['i']}_{j}") for j in range(3)] for s in SM}
        SMG = set(g for v in sm_geoms.values() for g in v); POTG = {g: i for i in range(NP) for g in pot_geoms[i]}
        c_h, _ = STK.mochi_center(); MCR = STK.STEM_BOTTOM + np.array([c_h[0], -c_h[1], c_h[2]]); MRR = STK.SPRING["mochi"]["r"] if STK.SPRING.get("mochi") else 0.0
        BLO, BHI = np.array([-1.6, -0.7, 0.0]), np.array([1.1, 0.7, 1.6]); EYE = np.array([0.0, 0.0, 1.45])
        d2 = mujoco.MjData(m)

        def roll_contact(k, n, t_lim):
            """from the state in d2 at step k: step until the striker first touches pot n; returns (time, step)"""
            j = k
            while j < nsteps and d2.time < t_lim:
                d2.mocap_pos[0] = HP[j]; d2.mocap_quat[0] = HQ[j]
                if DB: d2.xfrc_applied[DB, :3] = PF[j]
                mujoco.mj_step(m, d2); j += 1
                for c in d2.contact[:d2.ncon]:
                    if (c.geom1 in HOOKG and c.geom2 in pot_geoms[n]) or (c.geom2 in HOOKG and c.geom1 in pot_geoms[n]): return d2.time - DT, j
            return None, j

        import timeline as TLN                                           # v11 Step B: the film camera, for screen crossings
        STICKG = sorted(g for g in HOOKG if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_CAPSULE)
        PART = {g: ("hook" if int((mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "hook99")[4:] or 99) >= 2 else ("strut" if int((mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "hook99")[4:] or 99) == 0 else "tip")) for g in STICKG}

        def crossings(t, n):
            """screen overlap of pot n with the stick (strut/tip after 100 ms, hook after 150 ms) and the mochi, as proj_check"""
            pos, f, up = TLN.pov(t); fov = TLN.FOV_V_POV + 4.0 * min(1.0, TLN.v_at(t) / 14.8); fy = (TLN.H / 2) / math.tan(math.radians(fov / 2))
            pr = TLN.proj_pose(pos, f, up, fov, d2.xpos[pot_body[n]])
            if pr is None or not (0 <= pr[0] < TLN.W and 0 <= pr[1] < TLN.H): return 0
            rp = 0.5 * max(POTS[n]["D"], POTS[n]["H"]) * fy / pr[2]; hit = 0
            if g_mochi >= 0:
                q = TLN.proj_pose(pos, f, up, fov, d2.geom_xpos[g_mochi])
                if q is not None and math.hypot(pr[0] - q[0], pr[1] - q[1]) < rp + MRR * fy / q[2]: hit += 1
            for g in STICKG:
                c0 = d2.geom_xpos[g]; ax_ = d2.geom_xmat[g].reshape(3, 3)[:, 2] * m.geom_size[g][1]; rr = m.geom_size[g][0]
                for u in (-1.0, -0.5, 0.0, 0.5, 1.0):
                    q = TLN.proj_pose(pos, f, up, fov, c0 + ax_ * u)
                    if q is not None and math.hypot(pr[0] - q[0], pr[1] - q[1]) < rp + rr * fy / q[2]: return hit + 1
            return hit

        def roll_check(j, n, tc, span=2.2):
            """continue d2 for span s after the catch: clearance of pot n to the sleigh box / camera / mochi (rider frame,
            margins as clearance.py), and no snowman hit, no knocking a waiting pot, no second stick contact"""
            clr = 9.0; flags = set(); j0 = j; xs = 0; every = int(round(1 / 30 / DT))
            while j < nsteps and d2.time < tc + span:
                d2.mocap_pos[0] = HP[j]; d2.mocap_quat[0] = HQ[j]
                if DB: d2.xfrc_applied[DB, :3] = PF[j]
                mujoco.mj_step(m, d2); j += 1
                for c in d2.contact[:d2.ncon]:
                    g1, g2 = c.geom1, c.geom2
                    if g1 in pot_geoms[n] or g2 in pot_geoms[n]:
                        o = g2 if g1 in pot_geoms[n] else g1
                        if o in SMG and d2.time > tc + 0.02: flags.add("snowman")
                        elif o in POTG and first_hit[POTG[o]] is None and POTG[o] != n: flags.add("pot")
                        elif o in HOOKG and d2.time > tc + 0.2: flags.add("rehit")
                if (j - j0) % every == 0 and d2.time > tc + 0.1: xs += crossings(d2.time, n)
                if (j - j0) % 40 == 0:
                    Rm = quat_mats(HQ[j:j + 1])[0]; qh = Rm.T @ (d2.xpos[pot_body[n]] - HP[j]); q = np.array([qh[0], -qh[1], qh[2]]) + STK.STEM_BOTTOM
                    rp = 0.5 * max(POTS[n]["D"], POTS[n]["H"])
                    clr = min(clr, float(np.linalg.norm(np.maximum(0, np.maximum(BLO - q, q - BHI)))) - rp - 0.05,
                              float(np.linalg.norm(q - EYE)) - rp - 1.0, float(np.linalg.norm(q - MCR)) - rp - MRR - 0.05)
            return clr, flags, xs

        def online_place(k, n, skip=(), fallback_ok=True):
            """v11: place pot n NOW, from the exact current state of the whole run (the ringing stick, the mochi, the pots
            in flight): slide it along the track until the stick's first contact is on its note (to one step), and step
            it outward (5 cm at a time) until its flight clears the sleigh, camera and mochi. Its snowman moves with it."""
            p = POTS[n]; tn = p["t"]; o = np.array(p["out"][:2]); o = o / np.linalg.norm(o); u = np.array([-o[1], o[0]])
            qa = m.jnt_qposadr[m.body_jntadr[pot_body[n]]]; xy0 = d.qpos[qa:qa + 2].copy(); sg = sm_geoms[n]; sxy0 = m.geom_pos[sg, :2].copy()
            best = None
            for lat in (0.0, 0.05, 0.10, 0.15, -0.05):
                if lat in skip: continue                                    # v13: backtracking asked for another option
                along = 0.0; tc = None
                for it in range(10):
                    mujoco.mj_copyData(d2, m, d); xy = xy0 + o * lat + u * along
                    d2.qpos[qa:qa + 2] = xy; m.geom_pos[sg, :2] = sxy0 + (xy - xy0); mujoco.mj_forward(m, d2)
                    tc, j = roll_contact(k, n, tn + 0.06)
                    if tc is None: along -= 0.03; continue
                    err = tc - tn
                    if DBG == n: print(f"    dbg pot {n} lat {lat:+.2f} it {it} along {along:+.4f} err {err*1e3:+.3f} ms", flush=True)
                    if abs(err) < DT * 0.75: break
                    along += -err * p["v"]
                if DBG == n and tc is None: print(f"    dbg pot {n} lat {lat:+.2f}: no contact (along {along:+.3f})", flush=True)
                if tc is None or abs(tc - tn) > 1e-3: continue
                clr, flags, xs = roll_check(j, n, tc)
                ok = clr >= 0 and not flags
                sc = (10.0 if ok else min(clr, 0.0) - (1.0 if flags else 0.0)) - 0.05 * xs   # clean first, then fewest crossings
                cand = (sc, lat, along, xy.copy(), tc - tn, clr, sorted(flags), xs)
                if best is None or sc > best[0]: best = cand
                if ok and xs == 0: break
            approx = False
            if best is None and FALLBACK and fallback_ok:
                # v13: nothing met the note to 1 ms (the stick still swinging from the last hit can make first contact
                # happen only in a narrow band, always early). Scan along x lateral finely; keep the contacts closest to
                # the note; take the clean one closest to the beat. Its error is recorded and reported, not hidden.
                scan = []
                for lat in (0.0, 0.05, -0.05, 0.10, -0.10, 0.15):
                    for along in np.arange(-0.14, 0.0801, 0.004):
                        mujoco.mj_copyData(d2, m, d); xy = xy0 + o * lat + u * along
                        d2.qpos[qa:qa + 2] = xy; m.geom_pos[sg, :2] = sxy0 + (xy - xy0); mujoco.mj_forward(m, d2)
                        tc, j = roll_contact(k, n, tn + 0.06)
                        if tc is None: continue
                        jj = j                                              # 30 ms on: how hard was it hit (a graze
                        while jj < nsteps and d2.time < tc + 0.03:          # barely moves the pot and clangs softly)
                            d2.mocap_pos[0] = HP[jj]; d2.mocap_quat[0] = HQ[jj]
                            if DB: d2.xfrc_applied[DB, :3] = PF[jj]
                            mujoco.mj_step(m, d2); jj += 1
                        vi = np.zeros(6); mujoco.mj_objectVelocity(m, d2, mujoco.mjtObj.mjOBJ_BODY, pot_body[n], vi, 0)
                        scan.append((abs(tc - tn), lat, float(along), float(np.linalg.norm(vi[3:]))))
                scan.sort()
                strong = [c for c in scan if c[3] >= LS_MIN and c[0] <= 4.0e-3]
                print(f"  pot {n}: fallback scan, {len(scan)} contacts ({len(strong)} solid within 4 ms); closest {[(round(e*1e3, 2), la, round(al, 3), round(ls, 2)) for e, la, al, ls in scan[:4]]}; "
                      f"closest solid {[(round(e*1e3, 2), la, round(al, 3), round(ls, 2)) for e, la, al, ls in strong[:4]]}", flush=True)
                for e_, lat, along, _ls in (strong[:12] or scan[:8]):
                    mujoco.mj_copyData(d2, m, d); xy = xy0 + o * lat + u * along
                    d2.qpos[qa:qa + 2] = xy; m.geom_pos[sg, :2] = sxy0 + (xy - xy0); mujoco.mj_forward(m, d2)
                    tc, j = roll_contact(k, n, tn + 0.06); clr, flags, xs = roll_check(j, n, tc); ok = clr >= 0 and not flags
                    sc = (10.0 if ok else min(clr, 0.0) - (1.0 if flags else 0.0)) - 0.05 * xs - 1.0 * abs(tc - tn) * 1e3
                    cand = (sc, lat, along, xy.copy(), tc - tn, clr, sorted(flags), xs)
                    if best is None or sc > best[0]: best = cand
                approx = best is not None
            if best is None:                                                # nothing met the note: leave it where it is
                m.geom_pos[sg, :2] = sxy0; PLACED[n] = dict(ok=False); return
            _, lat, along, xy, err, clr, flags, xs = best
            d.qpos[qa:qa + 2] = xy; m.geom_pos[sg, :2] = sxy0 + (xy - xy0); mujoco.mj_forward(m, d)
            PLACED[n] = dict(ok=clr >= 0 and not flags, lat=lat, along=float(along), dxy=(xy - xy0).tolist(), err_ms=err * 1e3, clr=clr, flags=flags, crossings=xs, approx=approx)
            print(f"  pot {n}: lat {lat:+.2f} along {along:+.3f} err {err*1e3:+.2f} ms clr {clr:+.2f} {flags} x{xs}", flush=True)
    # v13 backtracking: if a pot can only be reached by the fallback (no contact on its note to 1 ms -- the stick is still
    # ringing from the previous hit), rewind the whole run to the previous pot's placement, re-place that pot with its
    # next clean option (another lateral step), and go on. At most 3 retries per pot; every retry is logged.
    snaps = {}; skips = {}; tries = {}; k = 0
    def snapshot(k):
        ds = mujoco.MjData(m); mujoco.mj_copyData(ds, m, d)
        return dict(k=k, d=ds, gp=m.geom_pos.copy(), L=len(TREC), E=len(events), R=len(rehits), fh=list(first_hit), hi=list(hit_info),
                    ls=dict(last_seen), mpen=mpen, placed=dict(PLACED))
    while k < nsteps:
        if ONLINE and nxt < NP and k * DT >= TPL[nxt]:
            n = nxt; snaps[n] = snapshot(k); snaps.pop(n - 2, None)
            can_bt = BACKTRACK and n > 0 and (n - 1) in snaps and tries.get(n, 0) < 3 and PLACED.get(n - 1, {}).get("lat") is not None
            online_place(k, n, skips.get(n, ()), fallback_ok=not can_bt); nxt += 1
            bad = PLACED[n].get("lat") is None or PLACED[n].get("approx")
            if bad and can_bt:
                tries[n] = tries.get(n, 0) + 1; prev = n - 1
                skips[prev] = tuple(skips.get(prev, ())) + (PLACED[prev]["lat"],)
                print(f"  backtrack {tries[n]}: pot {n} needed the fallback; re-placing pot {prev} without lat {skips[prev]}", flush=True)
                S_ = snaps[prev]; mujoco.mj_copyData(d, m, S_["d"]); m.geom_pos[:] = S_["gp"]
                for lst in (TREC, POS, QUAT, HINGE, SQ, SV_, MPEN): del lst[S_["L"]:]
                del events[S_["E"]:]; del rehits[S_["R"]:]; first_hit[:] = S_["fh"]; hit_info[:] = S_["hi"]
                last_seen.clear(); last_seen.update(S_["ls"]); mpen = S_["mpen"]; PLACED.clear(); PLACED.update(S_["placed"])
                nxt = prev; k = S_["k"]; continue
            if STOP_AFTER is not None and nxt > STOP_AFTER: print("debug stop (nothing written)", flush=True); os._exit(0)
        d.mocap_pos[0] = HP[k]; d.mocap_quat[0] = HQ[k]
        if DB: d.xfrc_applied[DB, :3] = PF[k]
        mujoco.mj_step(m, d)
        tk = d.time
        for c in d.contact[:d.ncon]:
            g1, g2 = c.geom1, c.geom2
            if g_mochi >= 0 and g_mochi in (g1, g2) and (g1 in HOOKG or g2 in HOOKG): mpen = max(mpen, -float(c.dist))   # v11: the squash
            b1, b2 = gb[g1], gb[g2]
            key = (min(g1, g2), max(g1, g2))
            new = key not in last_seen or tk - last_seen[key] > 0.03
            last_seen[key] = tk
            if not new: continue
            p1, p2 = body_pot.get(b1), body_pot.get(b2)
            if g1 in HOOKG or g2 in HOOKG:
                i = p1 if p1 is not None else p2
                if i is not None and first_hit[i] is None: first_hit[i] = tk - DT     # the step whose collision found it
                elif i is not None and tk - first_hit[i] > 0.2: rehits.append((int(i), float(tk)))   # the ladle meeting a pot again
                continue
            if p1 is None and p2 is None: continue
            i = p1 if p1 is not None else p2; other = p2 if p1 is not None else p1
            vi = np.zeros(6); mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_BODY, pot_body[i], vi, 0)
            if other is not None:
                vo = np.zeros(6); mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_BODY, pot_body[other], vo, 0)
                vrel = float(abs((vi[3:] - vo[3:]) @ c.frame[:3])); kind = "pot"
            else:
                vrel = float(abs(vi[3:] @ c.frame[:3]))
                g_oth = g2 if p1 is not None else g1
                kind = "snow" if g_oth == g_snow else ("snowman" if g_oth in sm_of else "other")
                if kind == "snowman" and sm_of[g_oth][0] == i and first_hit[i] is None: continue     # its own head, at rest
            if first_hit[i] is None and other is None: continue
            if vrel < 0.25: continue
            events.append(dict(t=float(tk), kind=kind, pot=int(i), other=None if other is None else int(other),
                               snowman=sm_of.get(g2 if p1 is not None else g1, (None,))[0] if kind == "snowman" else None,
                               v=vrel, pos=[float(x) for x in c.pos]))
        for i in range(NP):
            if first_hit[i] is not None and hit_info[i] is None and tk >= first_hit[i] + 0.03:
                vi = np.zeros(6); mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_BODY, pot_body[i], vi, 0)
                hit_info[i] = dict(launch_speed=float(np.linalg.norm(vi[3:])), spin=float(np.linalg.norm(vi[:3])))
        if k % rec_every == 0:
            TREC.append(tk); POS.append(d.xpos[pot_body].copy()); QUAT.append(d.xquat[pot_body].copy())
            HINGE.append(float(d.qpos[jq]) if jq is not None else 0.0)
            SQ.append(d.qpos[SJQ].copy()); SV_.append(d.qvel[SJV].copy()); MPEN.append(mpen); mpen = 0.0
        if k % 20000 == 0: print(f"  t = {tk:.1f} s ({time.time()-t0:.0f} s)", flush=True)
        k += 1
    POS = np.array(POS); QUAT = np.array(QUAT); TREC = np.array(TREC)
    np.savez_compressed(os.path.join(HERE, "cache/pots.npz"), t=TREC, pos=POS, quat=QUAT, hinge=np.array(HINGE),
                        sq=np.array(SQ), sqv=np.array(SV_), sjn=np.array(SJN), mpen=np.array(MPEN))
    err = np.array([(fh - p["t"]) if fh is not None else np.nan for fh, p in zip(first_hit, POTS)])
    end = POS[-1]; start = POS[0]
    flown = np.linalg.norm(end[:, :2] - start[:, :2], axis=1); off = end[:, 2] < np.array([p["rim_z"] for p in POTS]) - 0.2
    res = dict(first_hit=first_hit, err_ms=(err * 1e3).tolist(), worst_err_ms=float(np.nanmax(np.abs(err)) * 1e3),
               rms_err_ms=float(np.sqrt(np.nanmean(err ** 2)) * 1e3), missed=int(np.sum(np.isnan(err))), knocked_off=int(off.sum()),
               flown_m=flown.tolist(), hit=hit_info, events=events, dt=DT, rec_hz=REC_HZ, rehits=rehits,
               spring=STK.SPRING, hinge_max_deg=float(np.degrees(np.max(np.abs(HINGE)))) if HINGE else 0.0,
               counts={k: sum(e["kind"] == k for e in events) for k in ("snow", "pot", "snowman", "other")})
    if ONLINE:
        res["online"] = {int(k): v for k, v in PLACED.items()}
        SJr = json.load(open(os.path.join(HERE, "out/solve.json")))
        for n, v in PLACED.items():
            if v.get("dxy"):
                b = SJr["bells"][n]; b["axis"] = [b["axis"][0] + v["dxy"][0], b["axis"][1] + v["dxy"][1]]; b["place_err_ms"] = v["err_ms"]
                SM[n]["axis"] = [SM[n]["axis"][0] + v["dxy"][0], SM[n]["axis"][1] + v["dxy"][1]]
        for a_, b_ in zip(SJr["bells"], SJr["bells"][1:]): a_["gap"] = float(math.dist(a_["axis"], b_["axis"]))
        json.dump(SJr, open(os.path.join(HERE, "out/solve.json"), "w")); json.dump(SM, open(os.path.join(HERE, "out/snowmen.json"), "w"))
        json.dump(res["online"], open(os.path.join(HERE, "out/online_place.json"), "w"))
        print("online placement: not clean", [n for n, v in PLACED.items() if not v.get("ok")])
    json.dump(res, open(os.path.join(HERE, "out/pots.json"), "w"))
    ls = [h["launch_speed"] for h in hit_info if h]
    print(f"first contact vs note time: worst {res['worst_err_ms']:.3f} ms, RMS {res['rms_err_ms']:.3f} ms, missed {res['missed']}")
    print(f"knocked off {res['knocked_off']}/{NP}; launch speed {min(ls):.2f}-{max(ls):.2f} m/s; flown {flown.min():.2f}-{flown.max():.2f} m (median {np.median(flown):.2f})")
    print("events", res["counts"], f"sim {time.time()-t0:.0f} s")


HSTATE = None
PADN = 100
PADDED = None


def hook_states_pad(tq):
    """hook_states for tq, also keeping a padded copy (PADN steps each side) for the pseudo-force derivatives"""
    global PADDED
    tp = np.concatenate([tq[0] - DT * np.arange(PADN, 0, -1), tq, tq[-1] + DT * np.arange(1, PADN + 1)])
    HPx, HQx = hook_states(tp); PADDED = (HPx, HQx); return HPx[PADN:-PADN], HQx[PADN:-PADN]


def set_state(m, d, t0):
    """start the striker's joints from the last full run's state at t0 (if there is one)"""
    if HSTATE is None: return
    nm = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) or "" for j in range(m.njnt)]
    for c, n in enumerate(HSTATE[3]):
        if n in nm:
            j = nm.index(n); d.qpos[m.jnt_qposadr[j]] = np.interp(t0, HSTATE[0], HSTATE[1][:, c]); d.qvel[m.jnt_dofadr[j]] = np.interp(t0, HSTATE[0], HSTATE[2][:, c])
    mujoco.mj_forward(m, d)


def load_hstate():
    global HSTATE
    zp = os.path.join(HERE, "cache/pots.npz"); HSTATE = None
    if STK.SPRING and os.path.exists(zp):
        Z = np.load(zp)
        if "sq" in Z.files: HSTATE = (Z["t"], Z["sq"], Z["sqv"], [str(x) for x in Z["sjn"]])
    return HSTATE


def place():
    """per pot: a one-pot sim around its note time; move the pot along the track until the bowl's first contact is on
    the beat (to one 0.2 ms step). Writes the refined axes into out/solve.json."""
    SJr = json.load(open(os.path.join(HERE, "out/solve.json"))); PB = SJr["bells"]; worst = 0.0
    global HSTATE
    HSTATE = None
    zp = os.path.join(HERE, "cache/pots.npz")
    if STK.SPRING and os.path.exists(zp):
        Z = np.load(zp)
        if "sq" in Z.files: HSTATE = (Z["t"], Z["sq"], Z["sqv"], [str(x) for x in Z["sjn"]])          # v11: every striker joint
        elif "hinge" in Z.files and np.any(Z["hinge"] != 0): HSTATE = (Z["t"], Z["hinge"][:, None], np.gradient(Z["hinge"], Z["t"])[:, None], ["hookhinge"])
    for p in PB:
        R, H = p["D"] / 2, p["H"]; m_, zc, Ixx, Izz = pot_mass(p); tn = p["t"]
        o = np.array(p["out"][:2]); yaw = math.atan2(o[1], o[0]); q = [math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)]
        uvec = np.array([-o[1], o[0], 0.0])                                    # travel direction (plan)
        tprev = PB[p["i"] - 1]["t"] if p["i"] > 0 else -9.0                 # v11: start after the previous pot's hit, so the
        t_start = max(tn - 0.25, tprev + 0.6 * (tn - tprev)) if HSTATE is not None else tn - 0.25   # stick state includes it
        tq = np.arange(t_start, tn + 0.03, DT); HPp, HQp = hook_states_pad(tq)
        ax = np.array(p["axis"] + [0.0], float); tc = None
        for it in range(8):
            xml = f"""<mujoco><option timestep="{DT}" integrator="implicitfast" cone="elliptic">{STK.OPT}</option>
<default><geom solref="0.004 0.6" friction="0.45 0.01 0.001" condim="4"/></default><worldbody>
<geom type="sphere" size="0.14" pos="{ax[0]} {ax[1]} {p['rim_z'] - 0.142}" solref="0.02 1"/>
<body name="hook" mocap="true" pos="0 0 -50">{STK.hook_xml()}</body>
<body name="pot" pos="{ax[0]} {ax[1]} {p['rim_z'] + H / 2}" quat="{q[0]} {q[1]} {q[2]} {q[3]}"><freejoint/>
<inertial pos="0 0 {zc}" mass="{m_}" diaginertia="{Ixx} {Ixx} {Izz}"/><geom type="cylinder" size="{R} {H / 2}" contype="1" conaffinity="3"/></body>
</worldbody></mujoco>"""
            m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m); tc = None
            set_state(m, d, tq[0])                                            # v8/v11: start the striker in its REAL state (still
            dyn = STK.dyn_bodies(m); DB = [b for b, _ in dyn]                 # ringing from earlier hits), from the last full run
            PF = pseudo_forces(*PADDED, rest_points(m, dyn), [mb for _, mb in dyn])[PADN:-PADN]
            HG = {g for g in range(m.ngeom) if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "").startswith(("bowl", "hook"))}
            MG = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "mochi")          # v8: the stick touching its mochi is not a catch
            for k in range(len(tq)):
                d.mocap_pos[0] = HPp[k]; d.mocap_quat[0] = HQp[k]
                if DB: d.xfrc_applied[DB, :3] = PF[k]
                mujoco.mj_step(m, d)
                if any((c.geom1 in HG or c.geom2 in HG) and MG not in (c.geom1, c.geom2) for c in d.contact[:d.ncon]): tc = tq[k]; break
            if tc is None: ax = ax - uvec * 0.03; continue                     # no contact in the window: bring the pot back
            err = tc - tn
            if abs(err) < DT * 0.75: break
            ax = ax + uvec * (-err) * p["v"]                                   # contact early -> move the pot forward
        p["axis"] = [float(ax[0]), float(ax[1])]; p["place_err_ms"] = None if tc is None else (tc - tn) * 1e3
        worst = max(worst, abs(p["place_err_ms"]) if p["place_err_ms"] is not None else 99.0)
    for a_, b_ in zip(PB, PB[1:]): a_["gap"] = float(math.dist(a_["axis"], b_["axis"]))
    json.dump(SJr, open(os.path.join(HERE, "out/solve.json"), "w"))
    print(f"placed {len(PB)} pots; worst mini-sim contact error {worst:.3f} ms")


if __name__ == "__main__":
    if "place" in sys.argv: place()
    else: main()

