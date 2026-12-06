"""v6: does the striker stay in the lower-right of the frame, and do the flying pots' screen paths ever cross it?
For every POV frame: project the strut, tip piece and hook (sampled along each capsule, with their on-screen radius)
and every airborne pot (centre and screen radius from its size) with timeline.py's camera.
  python proj_check.py [label] -> out/proj_check_<label>.json"""
import sys, json, os, math
import numpy as np
import timeline as T, striker as STK

label = sys.argv[1] if len(sys.argv) > 1 else "now"
SEG = STK.rig_segments()
def rider(ph): return STK.STEM_BOTTOM + np.array([ph[0], -ph[1], ph[2]])
HINGE = T.HINGE if hasattr(T, "HINGE") else None
pts_h = []
for a, b, r, part in SEG:
    for u in np.linspace(0, 1, 12): pts_h.append((a + (b - a) * u, r, part))
xmin_strut = 1e9; ymin_strut = 1e9; worst = []; overlaps = []; n_fr = 0
for f in range(T.N3D):
    c = T.camera(f)
    if c["u"] > 0.001 or f / T.FPS > T.V_LIFT: break              # v9: the performance only (not the lift-off)
    t = T.sim_t(f / T.FPS); Pp, Rm = T.sleigh_frame(t)
    rot = T.hinge_rot(t) if hasattr(T, "hinge_rot") else np.eye(3)
    m_h = STK.H(STK.MOUNT); sp = []
    for ph, r, part in pts_h:
        ph2 = m_h + rot @ (ph - m_h); w = Pp + Rm @ rider(ph2); pr = T.proj(c, w)
        if pr is None: continue
        fy = (T.H / 2) / math.tan(math.radians(c["fov"] / 2)); sp.append((pr[0], pr[1], r * fy / pr[2], part, pr[2]))
    if STK.SPRING and STK.SPRING.get("mochi"):                      # v8: the mochi as an obstacle on screen too
        c_h, _ = STK.mochi_center()
        if getattr(T, "PMOCHI", None) is not None: c_h = c_h + np.array([np.interp(t, T.PT, T.PMOCHI[:, j]) for j in range(3)])   # v11: it moves
        w = Pp + Rm @ rider(c_h); pr = T.proj(c, w)
        if pr is not None:
            fy = (T.H / 2) / math.tan(math.radians(c["fov"] / 2)); sp.append((pr[0], pr[1], STK.SPRING["mochi"]["r"] * fy / pr[2], "mochi", pr[2]))
    n_fr += 1
    xmin_strut = min(xmin_strut, min(p[0] for p in sp)); ymin_strut = min(ymin_strut, min(p[1] for p in sp))
    pos, _ = T.pot_poses(t)
    for n, b in enumerate(T.B):
        th = T.FIRST_HIT[n]
        if th is None or t < th + 0.05: continue          # only once it has left the hook (50 ms after first contact)
        pr = T.proj(c, pos[n])
        if pr is None or not (0 <= pr[0] < T.W and 0 <= pr[1] < T.H): continue
        fy = (T.H / 2) / math.tan(math.radians(c["fov"] / 2)); rp = 0.5 * max(b["D"], b["H"]) * fy / pr[2]
        dmin = max(p_[4] for p_ in sp)
        for grp in (("strut",), ("tip",), ("hook",), ("mochi",)):
            d = min([math.hypot(pr[0] - x, pr[1] - y) - rr for x, y, rr, part, _ in sp if part in grp] or [1e9]) - rp
            if d < 0 and (grp[0] != "hook" or t > th + 0.15):
                air = bool(pos[n][2] - T.TRN_ground(pos[n][0], pos[n][1]) > b["H"] * 0.6 + 0.05)
                overlaps.append(dict(frame=f, pot=n, t_after_ms=round((t - th) * 1e3), depth_px=round(-d), part=grp[0], airborne=air, behind=bool(pr[2] > dmin)))
res = dict(frames=n_fr, strut_min_x_px=round(xmin_strut), strut_min_y_px=round(ymin_strut), centre=(T.W / 2, T.H / 2),
           lower_right=bool(xmin_strut > T.W / 2 and ymin_strut > T.H / 2),
           strut_overlaps=sum(o["part"] == "strut" for o in overlaps), pots_over_strut=sorted({o["pot"] for o in overlaps if o["part"] == "strut"}), tip_overlaps=sum(o["part"] == "tip" for o in overlaps), pots_over_tip=sorted({o["pot"] for o in overlaps if o["part"] == "tip"}),
           airborne_overlaps_strut_tip=sum(o["part"] in ("strut", "tip") and o["airborne"] for o in overlaps),
           airborne_pots_strut_tip=sorted({o["pot"] for o in overlaps if o["part"] in ("strut", "tip") and o["airborne"]}),
           airborne_overlaps_strut_tip_after_100ms=sum(o["part"] in ("strut", "tip") and o["airborne"] and o["t_after_ms"] > 100 for o in overlaps),
           mochi_overlaps=sum(o["part"] == "mochi" for o in overlaps), pots_over_mochi=sorted({o["pot"] for o in overlaps if o["part"] == "mochi"}),
           hook_overlaps_after_150ms=sum(o["part"] == "hook" for o in overlaps), pots_over_hook=sorted({o["pot"] for o in overlaps if o["part"] == "hook"}), overlaps=overlaps[:200])
json.dump(res, open(os.path.join(T.ROOT, f"out/proj_check_{label}.json"), "w"), indent=0)
print({k: v for k, v in res.items() if k != "overlaps"})
