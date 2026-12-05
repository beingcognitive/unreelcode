"""The bell curve for the last picture: a normal curve with the measured mean and spread of the piles,
its height fitted to the pile tops; then where it falls in the wide shot.
  python curve.py out/h42_s4.npz        (writes out/curve_fit.json and out/curve_px.json, which assemble.py draws)"""
import numpy as np, json, math, sys, os, subprocess
R = sys.argv[1]
Z = np.load(R, allow_pickle=True); Q = json.loads(str(Z['params'])); P = Z['pos'][-1]; D = float(Z['D'])
a = Q['a'] * D; nb = Q['nb']; zf = Q['z_floor'] * D; gap = Q['gap'] * D
x = P[:, 0]; z = P[:, 2]; idx = np.clip(np.floor(x / a + nb / 2).astype(int), 0, nb - 1)
cnt = np.bincount(idx, minlength=nb); top = np.array([z[idx == k].max() + D / 2 - zf if cnt[k] else 0 for k in range(nb)])
k = np.arange(nb); mu = (cnt * k).sum() / cnt.sum(); sd = math.sqrt((cnt * (k - mu) ** 2).sum() / cnt.sum())
g = np.exp(-(k - mu) ** 2 / (2 * sd * sd)); A = (g * top).sum() / (g * g).sum()
print('counts', cnt.tolist()); print('tops (d)', np.round(top / D, 1).tolist()); print('mu', mu, 'sd', sd, 'A (d)', A / D)
xs = np.linspace(-0.5, nb - 0.5, 240); pts = [[(u + 0.5 - nb / 2) * a, -gap / 2, zf + A * math.exp(-(u - mu) ** 2 / (2 * sd * sd))] for u in xs]
json.dump(pts, open('out/curve_pts.json', 'w')); json.dump(dict(mu=mu, sd=sd, A=A, counts=cnt.tolist(), rows=Q['ROWS'], n=int(cnt.sum())), open('out/curve_fit.json', 'w'))
subprocess.run([os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender"), "-b", "--factory-startup", "--python", "render/scene.py", "--", "--rec", R,
                "--cam", "wide", "--proj", "out/curve_pts.json", "--out", "out/curve_px.json"], capture_output=True)
p = json.load(open('out/curve_px.json')); print(len(p), p[0], p[len(p) // 2], p[-1])
