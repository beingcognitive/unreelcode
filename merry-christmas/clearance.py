"""v6: closest approach of every pot (after its catch) to the camera eye and to a generous box around the sleigh
body and rider (rider frame x -1.6..1.1, |y| <= 0.7, z 0..1.6), from the MuJoCo record.
v13: the decorations (DISPLAY, not colliders) get their own boxes -- the holly garland and string lights along the
right rail (inside the body box) and across the dash, which sticks out ahead of the body box -- and the mochi's Santa
hat its own sphere; the check runs through the take-off and flight (the sleigh frame follows the flight), and the
camera clearance is measured from the camera's ACTUAL position every video frame (it lifts out of the sleigh after
the lip). Margins as before: 1.0 m to the camera, 0.05 m to the boxes, the mochi and the hat.
  python clearance.py [label] -> out/clearance_<label>.json"""
import sys, json, os
import numpy as np
import timeline as T
label = sys.argv[1] if len(sys.argv) > 1 else "now"
lo, hi = np.array([-1.6, -0.7, 0.0]), np.array([1.1, 0.7, 1.6])
DECO = dict(rail=(np.array([-0.70, 0.40, 0.55]), np.array([0.78, 0.62, 0.80])),      # rider frame (+y = right)
            dash=(np.array([1.10, -0.55, 0.52]), np.array([1.27, 0.45, 0.76])),
            lantern=(np.array([0.96, 0.39, 0.66]), np.array([1.08, 0.51, 1.00])))      # v14 dash lantern (inside the body box)
cam = 9.0; box = 9.0; worst = {}; bad = set(); moc = 9.0; hatc = 9.0; deco = {k: 9.0 for k in DECO}
import striker as STK
MC = None
if STK.SPRING and STK.SPRING.get("mochi"):
    c_h, _ = STK.mochi_center(); MC = STK.STEM_BOTTOM + np.array([c_h[0], -c_h[1], c_h[2]]); MR = STK.SPRING["mochi"]["r"]
HAT_OFF, HAT_R = np.array([0.18, 0.22, 1.0]) / np.linalg.norm([0.18, 0.22, 1.0]) * 1.45 * MR, 0.70 * MR   # cone + pompom, generous
T_END = T.sim_t(T.N3D / T.FPS)
def bdist(q, a, b): return float(np.linalg.norm(np.maximum(0, np.maximum(a - q, q - b))))
for k in range(0, len(T.PT), 2):
    t = T.PT[k]
    if t > T_END: break
    Pp, Rm = T.sleigh_frame(t)
    for n, b in enumerate(T.B):
        th = T.FIRST_HIT[n]
        if th is None or t < th: continue
        q = Rm.T @ (T.PPOS[k][n] - Pp); r = 0.5 * max(b["D"], b["H"])
        db = bdist(q, lo, hi) - r
        for nm, (a_, b_) in DECO.items():
            dd = bdist(q, a_, b_) - r
            if dd < deco[nm]: deco[nm] = dd; worst["deco_" + nm] = (n, round(float(t - th), 2))
            if dd < 0.05: bad.add(n)
        if MC is not None:
            mo = T.PMOCHI[k] if getattr(T, "PMOCHI", None) is not None else np.zeros(3)      # v11: the mochi moves (hook frame)
            mc = MC + np.array([mo[0], -mo[1], mo[2]])
            dm = float(np.linalg.norm(q - mc)) - r - MR; dh = float(np.linalg.norm(q - (mc + HAT_OFF))) - r - HAT_R
            if dm < moc: moc = dm; worst["mochi"] = (n, round(float(t - th), 2))
            if dh < hatc: hatc = dh; worst["hat"] = (n, round(float(t - th), 2))
            if dm < 0.05 or dh < 0.05: bad.add(n)
        if db < 0.05: bad.add(n)
        if db < box: box = db; worst["box"] = (n, round(float(t - th), 2))
for f in range(T.N3D):                                    # the camera where it really is (rider eye, then the lift-out)
    t = T.sim_t(f / T.FPS); c = np.array(T.camera(f)["pos"]); pos, _ = T.pot_poses(t)
    for n, b in enumerate(T.B):
        th = T.FIRST_HIT[n]
        if th is None or t < th: continue
        dc = float(np.linalg.norm(pos[n] - c)) - 0.5 * max(b["D"], b["H"])
        if dc < cam: cam = dc; worst["cam"] = (n, round(float(t - th), 2), f)
        if dc < 1.0: bad.add(n)
lip = [n for n in range(len(T.B)) if T.FIRST_HIT[n] is not None and T.FIRST_HIT[n] > T.T_LIFT - 2.5]
res = dict(mochi_min_m=round(moc, 3), mochi_hat_min_m=round(hatc, 3), camera_min_m=round(cam, 2), sleigh_box_min_m=round(box, 3),
           deco_min_m={k: round(v, 3) for k, v in deco.items()}, worst=worst, offenders=sorted(bad),
           checked_until_sim_s=round(float(T_END), 2), lift_sim_s=round(float(T.T_LIFT), 3), pots_near_takeoff=lip)
json.dump(res, open(os.path.join(T.ROOT, f"out/clearance_{label}.json"), "w")); print(res)
