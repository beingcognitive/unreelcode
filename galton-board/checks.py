"""The numbers quoted in the README, measured again.
  python checks.py bounce                 the restitution of the film's contact model: a 25 mm steel ball dropped on a fixed block
  python checks.py pile out/h42_s4.npz    one recording: bin counts against the binomial, spread, skew, voids in the pile, the brass ball
  python checks.py seeds out/recordings_summary.json     the same comparison for every recording that was made
"""
import sys, json, math
import numpy as np


def binom(rows, extra, nb, n):
    return np.array([math.comb(rows, k - extra) if 0 <= k - extra <= rows else 0 for k in range(nb)]) / 2 ** rows * n


def chi2(counts, ideal):
    """chi-square against the binomial, with the thin tails pooled inwards until every cell expects at least 5 balls"""
    c = list(map(float, counts)); e = list(map(float, ideal))
    while e[0] < 5: c[1] += c[0]; e[1] += e[0]; c.pop(0); e.pop(0)
    while e[-1] < 5: c[-2] += c[-1]; e[-2] += e[-1]; c.pop(); e.pop()
    return sum((a - b) ** 2 / b for a, b in zip(c, e)), len(c)


def stats(counts, rows, extra):
    h = np.array(counts, float); nb = len(h); k = np.arange(nb); n = h.sum()
    mu = (h * k).sum() / n; sd = math.sqrt((h * (k - mu) ** 2).sum() / n); skew = (h * (k - mu) ** 3).sum() / n / sd ** 3
    x2, cells = chi2(h, binom(rows, extra, nb, n))
    return dict(n=int(n), mean=mu - (nb - 1) / 2, sd=sd, skew=skew, chi2=x2, cells=cells)


if sys.argv[1] == "bounce":
    import mujoco
    D = 0.025; TS = math.sqrt(D / 0.012); DT = 1e-4 * TS; TC = 5e-4 * TS; ZETA = 0.4          # as in board.py
    for v in (0.25, 0.5, 1.0, 2.0, 3.0):
        h = v * v / (2 * 9.81)
        xml = f"""<mujoco><option timestep="{DT}" cone="pyramidal" solver="CG" iterations="50" tolerance="1e-8"/>
        <default><geom solref="{TC} {ZETA}" solimp="0.99 0.999 {0.02*D}"/></default><worldbody>
        <geom type="box" size="0.2 0.2 0.05" pos="0 0 -0.05"/>
        <body pos="0 0 {D/2+h}"><freejoint/><geom type="sphere" size="{D/2}" density="7800"/></body></worldbody></mujoco>"""
        m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m); vin = vout = 0.0; hit = False; pen = 0.0
        for _ in range(int(2.0 / DT)):
            mujoco.mj_step(m, d)
            if d.ncon: hit = True; pen = max(pen, float(-d.contact.dist[:d.ncon].min()))
            if not hit: vin = -d.qvel[2]
            if hit and d.ncon == 0: vout = d.qvel[2]; break
        print(f"impact {vin:.2f} m/s  restitution {vout / vin:.3f}  deepest overlap {pen / D * 100:.2f} % of a diameter")

elif sys.argv[1] == "pile":
    Z = np.load(sys.argv[2], allow_pickle=True); Q = json.loads(str(Z["params"])); D = float(Z["D"]); p = Z["pos"][-1] / D; hz = float(Z["hz"])
    sel = p[:, 2] < Q["z_bins"]; idx = np.clip(np.floor(p[sel, 0] / Q["a"] + Q["nb"] / 2).astype(int), 0, Q["nb"] - 1); z = p[sel, 2]
    h = np.bincount(idx, minlength=Q["nb"]); s = stats(h, Q["ROWS"], Q["EXTRA"]); holes = 0; top = 0.0
    for j in range(Q["nb"]):                # a void: within a bin, two neighbours in height more than 0.75 d apart (a clean zigzag steps 0.44 d)
        zz = np.sort(z[idx == j])
        if len(zz): holes += int((np.diff(np.r_[Q["z_floor"] + 0.5, zz]) > 0.75).sum()); top = max(top, zz[-1] - Q["z_floor"] + 0.5)
    print("bins    ", h.tolist()); print("binomial", np.round(binom(Q["ROWS"], Q["EXTRA"], Q["nb"], h.sum()), 1).tolist())
    print(f"binned {s['n']}/{len(p)}  mean {s['mean']:+.3f} bins from the centre  spread {s['sd']:.3f} bins (binomial {math.sqrt(Q['ROWS']) / 2:.3f})  skew {s['skew']:+.3f}")
    print(f"chi-square {s['chi2']:.1f} over {s['cells']} cells  voids {holes}  highest pile {top:.1f} d of {Q['HBIN']:.0f}  deepest overlap {Q['maxpen'] * 100:.2f} % of a diameter")
    L = Z["landed"]; first = int(np.nanargmin(L)); zb = Q["z_bins"] * D
    cross = np.array([np.argmax(Z["pos"][:, i, 2] < zb) / hz for i in range(len(p))])          # when each ball passes the top of the bins, to 1/480 s
    print(f"first ball: number {first}, into the bins at {cross[first]:.2f} s, bin {int(Z['landbin'][first]) - (Q['nb'] - 1) // 2:+d} from the centre; last ball in at {cross.max():.2f} s")
    V = np.diff(Z["pos"], axis=0) * hz; sp = np.linalg.norm(V, axis=2); zz_ = Z["pos"][1:, :, 2]; among = (zz_ < 0) & (zz_ > zb)
    print(f"speed among the pins: median {np.median(sp[among]):.2f} m/s, 99th percentile {np.percentile(sp[among], 99):.2f} m/s")
    print(f"time among the pins per ball: median {np.median(among.sum(0)) / hz:.2f} s")
    hop = (Z["pos"][:, :, 2] > Q["zw"] * D).sum(1); t_out = np.array([np.argmax(hop <= len(p) - k) / hz for k in (1, 10, 100, 220, 430, 440)])
    print("balls past the wheel: 1, 10, 100, 220, 430, 440 at", np.round(t_out, 1).tolist(), "s")

elif sys.argv[1] == "seeds":
    S = json.load(open(sys.argv[2]))
    for name, v in S.items():
        q = v["params"]; s = stats(v["counts"], q["ROWS"], q["EXTRA"])
        print(f"{name:14s} rows {q['ROWS']:2d} bins {q['nb']:2d} bin height {q['HBIN']:.0f} seed {q['SEED']}  balls {s['n']}  mean {s['mean']:+.2f}  "
              f"spread {s['sd']:.2f} ({math.sqrt(q['ROWS']) / 2:.2f})  skew {s['skew']:+.2f}  chi-square {s['chi2']:.1f} / {s['cells']} cells")
