"""57 snowmen, one under each pot (original designs; no known character). Deterministic. Each snowman's head top is
exactly the pot's rim height from the solve, and its head is centred under the pot's axis, so the pot sits on it.
  python snowmen.py -> out/snowmen.json"""
import os, json, math
import numpy as np
import terrain as TRN

HERE = os.path.dirname(os.path.abspath(__file__))
SCARVES = [(0.70, 0.06, 0.05), (0.05, 0.38, 0.16), (0.08, 0.22, 0.62), (0.95, 0.72, 0.10), (0.42, 0.12, 0.55),
           (0.95, 0.42, 0.08), (0.05, 0.50, 0.52), (0.85, 0.85, 0.82)]
NOSES = ["carrot"] * 7 + ["berry", "berry", "pinecone"]
PROPS = [None] * 12 + ["spoon", "spoon", "holly", "holly", "broom", "whisk"]


def build():
    B = TRN.SJ["bells"]; rng = np.random.default_rng(2026); out = []
    for k, p in enumerate(B):
        ax = np.array(p["axis"]); out_n = np.array(p["out"][:2]); u = np.array([-out_n[1], out_n[0]])    # travel direction (plan)
        gaps = [math.dist(ax, B[j]["axis"]) for j in (k - 1, k + 1) if 0 <= j < len(B)]
        rmax = 0.44 * min(gaps)
        g = TRN.ground_z(ax[0], ax[1])
        r_h = rng.uniform(0.12, 0.155); r_m = rng.uniform(0.17, 0.23); r_b = rng.uniform(0.25, 0.34)
        s = min(1.0, rmax / r_b); r_b *= s; r_m *= max(s, 0.8); r_h *= max(s, 0.85)
        c_h = p["rim_z"] - r_h - 0.002                                    # the pot's rim rests on the head's top
        for _ in range(40):                                               # fit the stack between the snow and the head
            c_b = g + 0.88 * r_b
            k_ov = (c_h - c_b) / (r_b + 2 * r_m + r_h)
            if k_ov > 0.92: r_b *= 1.04; r_m *= 1.03
            elif k_ov < 0.70: r_b *= 0.96; r_m *= 0.97
            else: break
        r_b = min(r_b, max(rmax, 0.2))
        c_b = g + 0.88 * r_b; k_ov = (c_h - c_b) / (r_b + 2 * r_m + r_h); c_m = c_b + (r_b + r_m) * k_ov
        face = -out_n * 0.75 - u * 0.66; face /= np.linalg.norm(face)          # looks at the oncoming sleigh
        scarf = SCARVES[(k * 3 + rng.integers(0, 2)) % len(SCARVES)]
        arms = [dict(side=sd, up=float(rng.uniform(-0.35, 0.45)), len=float(rng.uniform(0.34, 0.48)),
                     fwd=float(rng.uniform(-0.3, 0.3)), mitten=bool(rng.random() < 0.18)) for sd in (-1, 1)]
        out.append(dict(i=k, axis=ax.tolist(), ground=float(g), r=[float(r_b), float(r_m), float(r_h)],
                        z=[float(c_b), float(c_m), float(c_h)], overlap=float(k_ov), face=face.tolist(), u=u.tolist(),
                        out=out_n.tolist(), scarf=scarf, nose=NOSES[rng.integers(0, len(NOSES))],
                        prop=PROPS[rng.integers(0, len(PROPS))], arms=arms, buttons=int(rng.integers(2, 4))))
    return out


if __name__ == "__main__":
    S = build()
    json.dump(S, open(os.path.join(HERE, "out/snowmen.json"), "w"))
    ov = [s["overlap"] for s in S]; rb = [s["r"][0] for s in S]; h = [s["z"][2] + s["r"][2] - s["ground"] for s in S]
    print(f"{len(S)} snowmen; stack overlap {min(ov):.2f}-{max(ov):.2f}; bottom radius {min(rb):.2f}-{max(rb):.2f} m; height {min(h):.2f}-{max(h):.2f} m")
    print("noses", {n: sum(s['nose'] == n for s in S) for n in set(s['nose'] for s in S)}, "props", {str(n): sum(s['prop'] == n for s in S) for n in set(s['prop'] for s in S)})
