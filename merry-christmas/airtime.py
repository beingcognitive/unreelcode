"""Frames each pot stays in the picture after its first contact (its centre projects inside the 1080x1920 frame, in
front of the camera), counted until it first leaves the frame or lands. Uses timeline.py's camera and pot poses.
  python airtime.py [label] -> out/airtime_<label>.json"""
import sys, json, os
import numpy as np
import timeline as T

label = sys.argv[1] if len(sys.argv) > 1 else "now"
res = []
for n, b in enumerate(T.B):
    th = T.FIRST_HIT[n]
    if th is None: res.append(dict(pot=n, frames_in_view=0, frames_airborne=0)); continue
    f0 = int(np.ceil((th + T.V0) * T.FPS)); inview = 0; air = 0; landed = False
    for f in range(f0, min(f0 + 120, T.N3D)):
        t = T.sim_t(f / T.FPS)
        if T.camera(f)["u"] > 0.001: break
        pos, _ = T.pot_poses(t); p = pos[n]
        g = T.TRN_ground(p[0], p[1])
        if p[2] - g < T.B[n]["H"] * 0.6 + 0.02 and f > f0 + 3: landed = True
        pr = T.proj(T.camera(f), p)
        vis = pr is not None and 0 <= pr[0] < T.W and 0 <= pr[1] < T.H
        if not vis: break
        inview += 1
        if not landed: air += 1
    res.append(dict(pot=n, v=round(b["v"], 2), frames_in_view=inview, frames_airborne_in_view=air))
json.dump(res, open(os.path.join(T.ROOT, f"out/airtime_{label}.json"), "w"), indent=0)
fi = np.array([r["frames_in_view"] for r in res]); fa = np.array([r.get("frames_airborne_in_view", 0) for r in res])
third = len(res) // 3
for nm, sl in (("early (1-19)", slice(0, third)), ("mid (20-38)", slice(third, 2 * third)), ("late (39-57)", slice(2 * third, None))):
    print(f"{label} {nm}: in view after contact median {np.median(fi[sl]):.0f} frames (min {fi[sl].min()}), airborne in view median {np.median(fa[sl]):.0f}")
print(f"{label} all: median {np.median(fi):.0f}, min {fi.min()}, max {fi.max()} frames")
