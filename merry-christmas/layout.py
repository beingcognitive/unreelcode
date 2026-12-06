"""v13: as layout10 (the musical CURVES -> arc-length segments with the solved s(t), iterated), but the take-off ramp is
placed from the new ending: the lip is reached LIP_AFTER s after the high do's strike (the take-off happens while the
high do rings). The ramp geometry (drop-in, kicker) is v12's; only its position along the track is solved.
Writes out/layout.json; starts from the out/layout.json already there and iterates until it stops changing."""
import sys, os, json, importlib
J = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, J); os.chdir(J)
import numpy as np
LIP_AFTER = 0.12
s_drop = None
for it in range(12):
    import solve as SV; importlib.reload(SV)
    t, s, v = SV.rk4(SV.P0, 75.0, dt=2e-3)
    segs = [[float(np.interp(a, t, s)), float(np.interp(b, t, s)), 1.0 / R] for a, b, R in SV.CURVES]
    T_LAST = SV.T2 + sum(d for b in SV.BARS2 for _, d in b) * SV.BEAT2 - SV.BARS2[-1][-1][1] * SV.BEAT2   # the high do
    sl_want = None
    if s_drop is None: s_drop = float(np.interp(T_LAST, t, s)) - 25.0
    else:                                                   # move the lip so it is reached at T_LAST + LIP_AFTER
        sl = s_drop + SV.L_DROP + SV.L_KICK; tl = float(np.interp(sl, s, t)); s_drop += (T_LAST + LIP_AFTER - tl) * float(np.interp(tl, t, v))
    lay = dict(segs=segs, s_slope=float(np.interp(SV.SLOPE_T, t, s)), s_drop=float(s_drop), t_last=T_LAST, lip_after=LIP_AFTER)
    old = json.load(open('out/layout.json'))
    json.dump(lay, open('out/layout.json', 'w'), indent=1)
    importlib.reload(SV); t, s, v = SV.rk4(SV.P0, 75.0, dt=2e-3)
    sl = s_drop + SV.L_DROP + SV.L_KICK; tl = float(np.interp(sl, s, t))
    d = max(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(segs, old["segs"])) if len(old["segs"]) == len(segs) else 99
    print(it, 'segs change m', round(d, 4), 's_drop', round(s_drop, 3), 'lip t', round(tl, 4), 'lip - do', round(tl - T_LAST, 4), 'v lip', round(float(np.interp(tl, t, v)), 2), flush=True)
    if d < 0.005 and abs(tl - T_LAST - LIP_AFTER) < 2e-4: break
# where the ending's strikes fall on the ramp (the rider's arc length + the hook's 1.55 m lead)
notes = SV.SONG[SV.N1:]; tn = SV.T2; times = []
for nm, dd in notes: times.append((nm, tn)); tn += dd * SV.BEAT2
for nm, tq in times[-3:]:
    sh = float(np.interp(tq, t, s)) + SV.P_HEAD[0]
    print(f"{nm}: t {tq:.3f} (video {tq - 4.1:.2f}), v {np.interp(tq, t, v):.2f} m/s, hook at s {sh:.2f} = drop-in start {sh - s_drop:+.2f} m, "
          f"lip {sh - sl:+.2f} m; slope there {np.degrees(float(SV.theta(sh))):+.1f} deg (+ = down), curvature {float(SV.kappa(sh)):.5f} 1/m")
print('last Deck curve ends at s', round(segs[-1][1], 2))
