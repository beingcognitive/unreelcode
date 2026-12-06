"""Blender 5.1 Cycles scene for Joy to the World. Everything procedural (no image textures, no assets).
Track and bells from out/solve.json (solved); camera, sleigh, arm and mallet, bell swing/glow from out/timeline.json (display).

  Blender -b --factory-startup --python scene.py -- still 0 135 264 --res 0.4 --samples 24 --dir out/look1
  Blender -b --factory-startup --python scene.py -- frames --a 0 --b 48 --res 0.5 --samples 12 --dir cache/prev
"""
import sys, os, math, json, time
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bl_util as U  # noqa: E402  (Blender mesh/material helpers)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None, cast=str): return cast(ARGS[ARGS.index(name) + 1]) if name in ARGS else default

SJ = json.load(open(os.path.join(HERE, "out/solve.json"))); BELLS = SJ["bells"]; TK = SJ["track"]
TL = json.load(open(os.environ.get("TL_JSON", os.path.join(HERE, "out/timeline.json")))); FR = TL["frames"]
TS = np.array(TK["S"]); TX = np.array(TK["X"]); TY = np.array(TK["Y"]); TZ = np.array(TK["Z"]); TPSI = np.array(TK["PSI"]); TBANK = np.array(TK["BANK"])
TH = TK["th"]
RNG = np.random.default_rng(7)
HAZE = arg("--haze", 0, int) == 1                                     # v6: 1 = the v5 pot look (emissive rim band, brighter steel)


# ------------------------------------------------------------------------------------------------ terrain
from terrain import track_at, lat_profile, bumps, ground_z  # noqa: E402  (v3: the same snow the MuJoCo pots land on)
SMEN = json.load(open(os.path.join(HERE, "out/snowmen.json")))


def build_terrain(mats):
    S = np.arange(-45.0, float(TS[-1]) - 5.0, 0.5)                    # v9: the whole two-song track (was 470 m)
    L = np.concatenate([-np.geomspace(0.25, 110, 30)[::-1], [-0.12, 0.0, 0.12], np.geomspace(0.25, 95, 29)])
    L = np.unique(np.round(np.concatenate([L, [-1.25, -1.0, -0.85, 0.85, 1.0, 1.25]]), 3))
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); grid = []
    for s in S:
        x, y, z, psi, bk = track_at(s); row = []
        for l in L:
            px = x + l * math.sin(psi); py = y - l * math.cos(psi)
            w = min(1.0, max(0.0, (abs(l) - 6.0) / 6.0))
            row.append(bm.verts.new((px, py, z + lat_profile(l, bk) + w * bumps(px, py))))
        grid.append(row)
    for i in range(len(S) - 1):
        for j in range(len(L) - 1):
            f = bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
            for lp, (a, b) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                lp[uvl].uv = (L[b], S[a])
    U.obj_from_bm("terrain", bm, mats=[mats["snow"]], smooth=True)
    # far hills: a ring of low dark mounds for the horizon
    bm = bmesh.new()
    for k in range(28):
        a = 2 * math.pi * k / 28; r = 420 + 60 * math.sin(3 * a); h = 50 + 35 * abs(math.sin(5 * a + 1))
        cx, cy = 40 + r * math.cos(a), 60 + r * math.sin(a)
        if np.hypot(TX[::200] - cx, TY[::200] - cy).min() < 230.0: continue   # v10: drop horizon mounds near the long track
                                                                           # (they would shadow or swallow it)
        U.sphere(bm, (cx, cy, -40), (110, 110, h), segs=(16, 8))
    U.obj_from_bm("hills", bm, mats=[mats["hill"]], smooth=True)


def build_trees(mats):
    bm_f = bmesh.new(); bm_s = bmesh.new(); bm_t = bmesh.new()
    n = 0
    for s in np.arange(-40, float(TS[-1]) - 10, 1.6):                  # v9: trees along the whole two-song track
        for side in (-1, 1):
            if RNG.random() < 0.45: continue
            l = side * ((RNG.uniform(5.0, 12.0) if side < 0 else RNG.uniform(13.0, 17.0)) if RNG.random() < 0.45 else RNG.uniform(17.0, 85.0))   # v3: a clear meadow outside the snowmen
            x, y, z, psi, bk = track_at(s + RNG.uniform(-0.8, 0.8))
            px = x + l * math.sin(psi); py = y - l * math.cos(psi); pz = ground_z(px, py)
            h = RNG.uniform(3.0, 8.5) * (1.3 if abs(l) > 15 else 1.0)
            # v2b: no tree within reach of the flying camera (it must never skim a tree top)
            dxy = np.hypot(CAM_FLY[:, 0] - px, CAM_FLY[:, 1] - py)
            if np.any((dxy < 7.0) & (CAM_FLY[:, 2] - (pz + h) < 4.0)): continue
            U.cyl(bm_t, (px, py, pz + 0.3 * h * 0.5), 0.05 * h ** 0.5, 0.04 * h ** 0.5, 0.3 * h, segs=8)
            for j, (r0, z0, hh) in enumerate(((0.36, 0.18, 0.42), (0.29, 0.42, 0.36), (0.21, 0.63, 0.30), (0.12, 0.82, 0.22))):
                U.cyl(bm_f, (px, py, pz + h * (z0 + hh / 2)), r0 * h, 0.01, h * hh, segs=10)
                U.cyl(bm_s, (px, py, pz + h * (z0 + hh * 0.86)), r0 * h * 0.30, 0.004, h * hh * 0.30, segs=10)
            n += 1
    U.obj_from_bm("trunks", bm_t, mats=[mats["wood"]]); U.obj_from_bm("pines", bm_f, mats=[mats["pine"]])
    U.obj_from_bm("pine_snow", bm_s, mats=[mats["snowcap"]])
    print("trees", n)


def build_flakes(mats):
    """static snowflakes (tiny octahedra) in a corridor along the run: they stream past as the sleigh moves (display)"""
    n = int(arg("--flakes", 6000, int))                                 # v8 daylight: sparse "diamond dust" (display)
    s = RNG.uniform(-5, float(TS[-1]) - 20, n); l = RNG.uniform(-7, 9, n); h = RNG.uniform(0.25, 5.5, n)
    n2 = int(arg("--nearflakes", 60000, int))                           # v13 item 1: dense near the eye -> real motion-blur streaks
    s = np.concatenate([s, RNG.uniform(-5, float(TS[-1]) - 20, n2)]); l = np.concatenate([l, RNG.uniform(-3.5, 5.0, n2)])
    h = np.concatenate([h, RNG.uniform(0.9, 3.6, n2)])
    keep = ~((np.abs(l - 1.5) < 1.1) & (h < 2.4)) & ~((np.abs(l) < 0.9) & (np.abs(h - 1.45) < 0.8)); s, l, h = s[keep], l[keep], h[keep]
    x = np.interp(s, TS, TX); y = np.interp(s, TS, TY); z = np.interp(s, TS, TZ); psi = np.interp(s, TS, TPSI)
    c = np.stack([x + l * np.sin(psi), y - l * np.cos(psi), z + h], 1); r = RNG.uniform(0.006, 0.014, len(c))[:, None]
    r[n:] = RNG.uniform(0.010, 0.022, len(c) - n)[:, None] if len(c) > n else r[n:]       # v13: the near flakes a little bigger
    o = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    verts = (c[:, None, :] + r[:, :, None] * o[None]).reshape(-1, 3)
    fo = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    faces = [tuple(6 * k + v for v in f) for k in range(len(c)) for f in fo]
    me = bpy.data.meshes.new("flakes"); me.from_pydata(verts.tolist(), [], faces); me.materials.append(mats["flake"])
    ob = bpy.data.objects.new("flakes", me); U.collection().objects.link(ob)


# ------------------------------------------------------------------------------------------------ bells and posts
BELL_PROF = [(0, .5), (.04, .49), (.1, .44), (.2, .385), (.35, .345), (.5, .325), (.65, .31), (.8, .29), (.9, .25), (.96, .17), (1, 0.0)]
LANTERNS = []; MATS = {}
CAM_FLY = np.array([fr["pos"] for fr in FR if fr.get("u", 0) > 0])
_CF0 = os.path.join(HERE, "cache/camfly_v6a.npy")                    # v6: keep the tree cull of the first preview pass (same trees in every chunk)
CAM_FLY = CAM_FLY.reshape(-1, 3)                                      # v9: no camera flights (no payoff/replay)


def bell_mesh(name, D, Hb, mat):
    n = 64; th = 0.035 * D
    outer = [(r * D, z * Hb) for z, r in BELL_PROF]
    inner = [(max(r * D - th * (1.6 if z < 0.06 else 1.0), 0.001), z * Hb + th * 0.6) for z, r in BELL_PROF[:-1]]
    inner = [(rr, min(zz, Hb - th * 1.5)) for rr, zz in inner]
    prof = outer[::-1] + [(outer[0][0] - th * 0.5, -th * 0.15)] + inner
    bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z - Hb - 0.03)) for i in range(n)])
    for j in range(len(rings) - 1):
        for i in range(n):
            try: bm.faces.new((rings[j][i], rings[j][(i + 1) % n], rings[j + 1][(i + 1) % n], rings[j + 1][i]))
            except ValueError: pass
    # close the inner top
    c = bm.verts.new((0, 0, prof[-1][1] - Hb - 0.03))
    for i in range(n):
        try: bm.faces.new((rings[-1][(i + 1) % n], rings[-1][i], c))
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # the crown loop and a short hanger (the pivot is the object origin)
    U.cyl(bm, (0, 0, -0.03), 0.018, 0.018, 0.06, segs=12)
    return U.obj_from_bm(name, bm, mats=[mat], smooth=True, sharp_angle=60)


OBJ_POTS = []; MOUTHS = []                    # (smile, o) per snowman


def V3(a): return Vector((float(a[0]), float(a[1]), float(a[2])))


def snowman_frame(sm):
    F = Vector((sm["face"][0], sm["face"][1], 0.0)).normalized(); Up = Vector((0, 0, 1)); Sd = Up.cross(F).normalized()
    return F, Sd, Up


def on_ball(c, r, d, out=0.0):
    d = d.normalized(); return c + d * (r + out)


def twig(bm, a, b, r0, r1):
    d = b - a; U.cyl(bm, tuple((a + b) / 2), r0, r1, d.length, segs=6, rot=d.to_track_quat("Z", "Y").to_matrix())


def build_snowmen(mats):
    ACC = {k: ([], []) for k in ("snow", "coal", "twig", "carrot", "berry", "cone", "mitt", "wood", "leaf", "iron", "straw")}; SACC = {}
    def flush(bm_, acc):
        V, Fc = acc; off = len(V); V.extend(tuple(v.co) for v in bm_.verts); bm_.verts.index_update()
        Fc.extend(tuple(off + v.index for v in f_.verts) for f_ in bm_.faces); bm_.free()
    for sm in SMEN:
        bm_snow, bm_coal, bm_twig, bm_carrot, bm_berry, bm_cone, bm_mitt, bm_wood, bm_leaf, bm_iron, bm_straw = (bmesh.new() for _ in range(11))
        ax = sm["axis"]; F, Sd, Up = snowman_frame(sm); rb, rm, rh = sm["r"]; zb, zm, zh = sm["z"]
        cb, cm, ch = Vector((ax[0], ax[1], zb)), Vector((ax[0], ax[1], zm)), Vector((ax[0], ax[1], zh))
        for c, r in ((cb, rb), (cm, rm), (ch, rh)): U.sphere(bm_snow, tuple(c), (r, r, r * 0.97), segs=(28, 16))
        for sx in (-1, 1): U.sphere(bm_coal, tuple(on_ball(ch, rh, F * 0.86 + Sd * sx * 0.36 + Up * 0.27)), (0.017, 0.017, 0.019), segs=(10, 6))
        nb = on_ball(ch, rh, F + Up * 0.03, -0.01)
        if sm["nose"] == "carrot":
            L = 0.10 + 0.05 * ((sm["i"] * 7) % 5) / 4; d = (F + Up * -0.05).normalized()
            U.cyl(bm_carrot, tuple(nb + d * L / 2), 0.022, 0.002, L, segs=10, rot=d.to_track_quat("Z", "Y").to_matrix())
        elif sm["nose"] == "berry":
            U.sphere(bm_berry, tuple(on_ball(ch, rh, F + Up * 0.03, 0.012)), (0.026, 0.026, 0.026), segs=(12, 8))
        else:
            U.sphere(bm_cone, tuple(on_ball(ch, rh, F + Up * 0.03, 0.025)), (0.024, 0.024, 0.04), segs=(10, 8), rot=(F).to_track_quat("Z", "Y").to_matrix())
        # mouths: a smile (5 coal dots), and the "o" it becomes once the hat has gone (display gag)
        bm_s = bmesh.new()
        for th in np.linspace(-0.55, 0.55, 5):
            U.sphere(bm_s, tuple(on_ball(ch, rh, F * math.cos(th) + Sd * math.sin(th) * 0.9 + Up * (-0.42 + 0.22 * th * th))), (0.011,) * 3, segs=(8, 5))
        bm_o = bmesh.new()
        for k in range(8):
            a_ = 2 * math.pi * k / 8
            U.sphere(bm_o, tuple(on_ball(ch, rh, F + Sd * 0.16 * math.cos(a_) + Up * (-0.40 + 0.16 * math.sin(a_)))), (0.010,) * 3, segs=(8, 5))
        o1 = U.obj_from_bm(f"smile{sm['i']}", bm_s, mats=[mats["coal"]], smooth=True); o2 = U.obj_from_bm(f"oh{sm['i']}", bm_o, mats=[mats["coal"]], smooth=True)
        MOUTHS.append((o1, o2))
        for k in range(sm["buttons"]):
            U.sphere(bm_coal, tuple(on_ball(cm, rm, F + Up * (0.45 - 0.42 * k))), (0.02, 0.02, 0.02), segs=(10, 6))
        # scarf: a ring at the neck and a hanging tail
        key = tuple(sm["scarf"]); bs = bmesh.new()
        zn = zh - rh * 0.72; rn = math.sqrt(max(rh * rh - (rh * 0.72) ** 2, 0.0)) + 0.02
        bmesh.ops.create_cone(bs, cap_ends=False, segments=24, radius1=rn + 0.035, radius2=rn + 0.01, depth=0.07, matrix=Matrix.Translation((ax[0], ax[1], zn)))
        tail0 = Vector((ax[0], ax[1], zn)) + (F * 0.7 + Sd * 0.55).normalized() * (rn + 0.02)
        U.box(bs, tuple(tail0 + Vector((0, 0, -0.13))), (0.012, 0.075, 0.24), rot=(F * 0.7 + Sd * 0.55).to_track_quat("X", "Z").to_matrix() @ Matrix.Rotation(0.15, 3, "X"))
        # twig arms (and the odd mitten or prop)
        for arm in sm["arms"]:
            sd = arm["side"]; a0 = on_ball(cm, rm, Sd * sd + Up * 0.15, -0.03)
            d = (Sd * sd * math.cos(arm["up"]) + Up * math.sin(arm["up"]) + F * arm["fwd"]).normalized(); a1 = a0 + d * arm["len"]
            twig(bm_twig, a0, a1, 0.012, 0.006)
            for fa in (-0.5, 0.5):
                dd = (Matrix.Rotation(fa, 3, F) @ d).normalized(); twig(bm_twig, a0 + d * arm["len"] * 0.72, a0 + d * arm["len"] * 0.72 + dd * 0.08, 0.006, 0.003)
            if arm["mitten"]: U.sphere(bm_mitt, tuple(a1), (0.035, 0.035, 0.04), segs=(10, 6))
            if sd == 1 and sm["prop"] in ("spoon", "whisk", "broom"):
                h0 = a1; hd = (Up * 0.9 + F * 0.3).normalized()
                if sm["prop"] == "spoon":
                    twig(bm_wood, h0 - hd * 0.06, h0 + hd * 0.22, 0.008, 0.008); U.sphere(bm_wood, tuple(h0 + hd * 0.27), (0.035, 0.012, 0.05), segs=(12, 6), rot=hd.to_track_quat("Z", "Y").to_matrix())
                elif sm["prop"] == "whisk":
                    twig(bm_iron, h0 - hd * 0.05, h0 + hd * 0.12, 0.010, 0.010)
                    for k in range(4):
                        rot = hd.to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(math.pi * k / 4, 3, "Z")
                        bmesh.ops.create_circle(bm_iron, cap_ends=False, segments=16, radius=0.04, matrix=Matrix.Translation(tuple(h0 + hd * 0.17)) @ rot.to_4x4() @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Diagonal((0.6, 1.0, 1.0, 1.0)))
                else:
                    twig(bm_wood, h0 - hd * 0.3, h0 + hd * 0.35, 0.010, 0.010)
                    U.cyl(bm_straw, tuple(h0 - hd * 0.38), 0.07, 0.025, 0.16, segs=10, rot=(-hd).to_track_quat("Z", "Y").to_matrix())
        if sm["prop"] == "holly":
            hp = Vector((ax[0], ax[1], zn)) + (F * 0.8 - Sd * 0.5).normalized() * (rn + 0.045)
            for sx in (-1, 1): U.sphere(bm_leaf, tuple(hp + Sd * sx * 0.03), (0.035, 0.012, 0.018), segs=(10, 6), rot=Matrix.Rotation(sx * 0.6, 3, F))
            for k in range(3): U.sphere(bm_berry, tuple(hp + Up * 0.012 + Sd * (k - 1) * 0.012), (0.011,) * 3, segs=(8, 5))
        for bm_, k in ((bm_snow, "snow"), (bm_coal, "coal"), (bm_twig, "twig"), (bm_carrot, "carrot"), (bm_berry, "berry"), (bm_cone, "cone"),
                       (bm_mitt, "mitt"), (bm_wood, "wood"), (bm_leaf, "leaf"), (bm_iron, "iron"), (bm_straw, "straw")): flush(bm_, ACC[k])
        flush(bs, SACC.setdefault(key, ([], [])))
    def mk(nm, acc, mat):
        V, Fc = acc
        if not V: return
        me = bpy.data.meshes.new(nm); me.from_pydata(V, [], Fc); me.materials.append(mat); me.shade_smooth()
        ob = bpy.data.objects.new(nm, me); U.collection().objects.link(ob)
    for nm, k, mat in (("snowmen", "snow", "snowball"), ("coal", "coal", "coal"), ("twigs", "twig", "twig"), ("carrots", "carrot", "carrot"),
                       ("berries", "berry", "berry"), ("cones", "cone", "pinecone"), ("mittens", "mitt", "red"), ("wood", "wood", "spoonwood"),
                       ("leaves", "leaf", "holly"), ("iron", "iron", "steel"), ("straw", "straw", "straw")):
        mk(nm, ACC[k], mats[mat])
    for key, acc in SACC.items():
        mk("scarf", acc, U.principled(f"scarf{key}", base=key, rough=0.95, sss=0.05))


def pot_mesh(name, p, mats):
    """an inverted pot in its MuJoCo body frame (axis z, open rim down at z = -H/2); drawn 2.5 cm lower than the
    collision cylinder so the snowman's head sits inside the rim (display)"""
    R, H = p["D"] / 2, p["H"]; fam = p["family"]; dz = -0.025; n = 48; t = 0.004
    body = {"stockpot": "enamelred", "saucepan": "copper", "milkpan": "enamelteal"}[fam]    # v8: coloured exterior enamel (display; pitch from the bare metal)
    bm = bmesh.new(); rings = []
    prof = [(R, -H / 2), (R, H / 2 - 0.012), (R - 0.006, H / 2), (0.0, H / 2 + 0.004)]                # outer: wall, rounded base, domed top
    inner = [(R * 0.35, H / 2 - t), (R - t - 0.004, H / 2 - t - 0.004), (R - t, -H / 2 + 0.006)]
    lipr = [(R + 0.004, -H / 2 - 0.002)]
    pts = inner + lipr + prof
    for r, z in pts:
        rings.append([bm.verts.new((max(r, 1e-4) * math.cos(2 * math.pi * i / n), max(r, 1e-4) * math.sin(2 * math.pi * i / n), z + dz)) for i in range(n)])
    for j in range(len(rings) - 1):
        for i in range(n):
            try: bm.faces.new((rings[j][i], rings[j][(i + 1) % n], rings[j + 1][(i + 1) % n], rings[j + 1][i]))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f_ in bm.faces: f_.material_index = 0
    bm2 = bmesh.new(); hz = -H / 2 + 0.03 + dz
    if fam == "stockpot":
        for sx in (-1, 1):
            bmesh.ops.create_cone(bm2, cap_ends=True, segments=10, radius1=0.008, radius2=0.008, depth=0.05,
                                  matrix=Matrix.Translation((sx * (R + 0.025), 0, hz)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
            U.box(bm2, (sx * (R + 0.045), 0, hz), (0.012, 0.07, 0.014))
        hmat = "steelpot"
    else:
        L = 0.17 if fam == "saucepan" else 0.12
        d = Vector((L, 0.0, 0.02)); U.cyl(bm2, tuple(Vector((R + 0.005, 0, hz)) + d / 2), 0.011, 0.009, d.length, segs=12, rot=d.to_track_quat("Z", "Y").to_matrix())
        hmat = "bakelite"
    if fam == "milkpan":                                               # a blue enamel rim stripe
        bm3 = bmesh.new(); bmesh.ops.create_cone(bm3, cap_ends=False, segments=n, radius1=R + 0.0012, radius2=R + 0.0012, depth=0.012, matrix=Matrix.Translation((0, 0, -H / 2 + 0.01 + dz)))
        stripe = U.obj_from_bm(name + "_rim", bm3, mats=[mats["enamelblue"]], smooth=True)
    else: stripe = None
    ob = U.obj_from_bm(name, bm, mats=[mats[body]], smooth=True, sharp_angle=60)
    if HAZE:                                                           # v5 look (kept only for the before/after still): an emissive rim band
        bm4 = bmesh.new(); bmesh.ops.create_cone(bm4, cap_ends=False, segments=n, radius1=R + 0.0055, radius2=R + 0.0055, depth=0.006, matrix=Matrix.Translation((0, 0, -H / 2 + dz)))
        shine = U.obj_from_bm(name + "_shine", bm4, mats=[mats["rimshine"]], smooth=True); shine.parent = ob
    hob = U.obj_from_bm(name + "_handle", bm2, mats=[mats[hmat]], smooth=True); hob.parent = ob
    if stripe: stripe.parent = ob
    ob.rotation_mode = "QUATERNION"
    return ob


def build_pots(mats):
    for p in SJ["bells"]:
        OBJ_POTS.append(pot_mesh(f"pot{p['i']}", p, mats))


# ------------------------------------------------------------------------------------------------ sleigh, rider, arm
def build_sleigh(mats):
    """local frame: X forward, Y left, Z up; origin on the track centreline under the rider"""
    root = bpy.data.objects.new("sleigh", None); U.collection().objects.link(root); root.rotation_mode = "QUATERNION"
    santa = []
    def part(name, bm, mat, smooth=True, santa_only=False):
        ob = U.obj_from_bm(name, bm, mats=[mats[mat]], smooth=smooth, sharp_angle=50 if smooth else None); ob.parent = root
        if santa_only: santa.append(ob)
        return ob
    # the tub: floor, sides, back, a curved dash in front
    bm = bmesh.new(); U.box(bm, (0.1, 0, 0.30), (1.7, 0.95, 0.06)); part("floor", bm, "red")
    for sd in (-1, 1):
        bm = bmesh.new()
        for i in range(18):
            x0 = -0.75 + 1.6 * i / 17; hz = 0.30 + 0.06 * math.sin(math.pi * i / 17)
            U.box(bm, (x0, sd * 0.50, 0.30 + hz / 2), (0.105, 0.05, hz))
        U.bevel_all(bm, 0.008, segs=1); part("side", bm, "red")
        bm = bmesh.new()
        for i in range(18):
            x0 = -0.75 + 1.6 * i / 17; hz = 0.30 + 0.06 * math.sin(math.pi * i / 17)
            U.cyl(bm, (x0, sd * 0.50, 0.30 + hz + 0.012), 0.022, 0.022, 0.105, segs=8, rot=Euler((0, math.pi / 2, 0)).to_matrix())
        part("rail", bm, "gold")
    # dash: a curled panel ahead of the knees
    bm = bmesh.new()
    for i in range(14):
        a = math.radians(-10 + 95 * i / 13); r = 0.22
        cx = 0.95 + r * math.sin(a); cz = 0.30 + r * (1 - math.cos(a)) * 0.9 + 0.08 * i / 13
        U.box(bm, (cx, 0, cz), (0.05, 1.0, 0.07), rot=Euler((0, -a, 0)).to_matrix())
    part("dash", bm, "red")
    bm = bmesh.new(); U.cyl(bm, (1.18, 0, 0.58), 0.026, 0.026, 1.02, segs=12, rot=Euler((math.pi / 2, 0, 0)).to_matrix()); part("dash_trim", bm, "gold")
    bm = bmesh.new(); U.box(bm, (-0.72, 0, 0.75), (0.12, 0.95, 0.80)); U.bevel_all(bm, 0.03, segs=2); part("back", bm, "red")
    # runners with curled tips
    for sd in (-1, 1):
        bm = bmesh.new()
        pts = [(x, 0.03) for x in np.linspace(-0.9, 1.2, 12)]
        for i in range(1, 16):
            a = math.pi * 1.4 * i / 15; r = 0.32 * (1 - 0.45 * i / 15)
            pts.append((1.2 + r * math.sin(a), 0.03 + 0.32 - r * math.cos(a) + 0.12 * i / 15))
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            d = Vector((x1 - x0, 0, z1 - z0)); U.cyl(bm, ((x0 + x1) / 2, sd * 0.42, (z0 + z1) / 2), 0.022, 0.022, d.length + 0.01, segs=8, rot=d.to_track_quat("Z", "Y").to_matrix())
        for x0 in (-0.5, 0.2, 0.9):
            U.cyl(bm, (x0, sd * 0.45, 0.17), 0.018, 0.018, 0.27, segs=8)
        part("runner", bm, "gold")
    # lap blanket and boots (visible at the bottom of the POV)
    bm = bmesh.new(); U.box(bm, (0.38, 0, 0.42), (0.62, 0.78, 0.12)); U.bevel_all(bm, 0.07, segs=3); part("blanket", bm, "tartan")
    bm = bmesh.new(); U.box(bm, (0.69, 0, 0.40), (0.08, 0.80, 0.18)); U.bevel_all(bm, 0.03, segs=2); part("blanket_fold", bm, "tartan")
    # a lamp on a hook at the front LEFT (v12: moved from the right, where it sat over the mochi and shadowed its head)
    bm = bmesh.new(); U.cyl(bm, (0.92, 0.52, 0.70), 0.012, 0.012, 0.22, segs=8); part("lamp_pole", bm, "iron")
    bm = bmesh.new(); U.box(bm, (0.92, 0.52, 0.86), (0.06, 0.06, 0.08)); part("lamp_glass", bm, "lamp")
    L = bpy.data.lights.new("sleigh_lamp", "POINT"); L.energy = float(arg("--lamp", 4.0, float)); L.color = (1.0, 0.74, 0.45); L.shadow_soft_size = 0.06
    lo = bpy.data.objects.new("sleigh_lamp", L); U.collection().objects.link(lo); lo.parent = root; lo.location = (0.92, 0.52, 0.86)
    # Santa (generic folklore): only shown once the camera has left the rider's eyes
    bm = bmesh.new(); U.cyl(bm, (-0.05, 0, 0.98), 0.27, 0.22, 0.55, segs=24); part("coat", bm, "red", santa_only=True)
    bm = bmesh.new(); U.cyl(bm, (-0.05, 0, 0.82), 0.275, 0.275, 0.06, segs=24); part("belt", bm, "dark", santa_only=True)
    bm = bmesh.new(); U.sphere(bm, (0.0, 0, 1.40), (0.13, 0.13, 0.14), segs=(20, 10)); part("head", bm, "skin", santa_only=True)
    bm = bmesh.new(); U.sphere(bm, (0.07, 0, 1.31), (0.10, 0.14, 0.14), segs=(20, 10)); part("beard", bm, "fur", santa_only=True)
    bm = bmesh.new(); U.cyl(bm, (-0.03, 0, 1.60), 0.14, 0.02, 0.28, segs=20, rot=Euler((0, -0.4, 0)).to_matrix()); part("hat", bm, "red", santa_only=True)
    bm = bmesh.new(); U.cyl(bm, (0.0, 0, 1.47), 0.145, 0.145, 0.05, segs=20); part("hatband", bm, "fur", santa_only=True)
    bm = bmesh.new(); U.sphere(bm, (-0.12, 0, 1.72), (0.045, 0.045, 0.045), segs=(12, 8)); part("pompom", bm, "fur", santa_only=True)
    bm = bmesh.new(); U.sphere(bm, (-0.55, 0, 1.02), (0.22, 0.30, 0.28), segs=(16, 10)); part("sack", bm, "sack", santa_only=True)
    return root, santa


def build_arm(mats, side="r"):
    """segments as unit-length objects along local Z (scaled per frame)"""
    parts = {}
    def seg(name, r0, r1, mat):
        bm = bmesh.new(); U.cyl(bm, (0, 0, 0.5), r0, r1, 1.0, segs=16)
        ob = U.obj_from_bm(name, bm, mats=[mats[mat]], smooth=True); ob.rotation_mode = "QUATERNION"; return ob
    parts["upper"] = seg(f"upper_{side}", 0.058, 0.050, "red")         # v2b: a slimmer sleeve
    parts["fore"] = seg(f"fore_{side}", 0.050, 0.042, "red")
    bm = bmesh.new(); U.sphere(bm, (0, 0, 0), (0.062, 0.062, 0.062), segs=(16, 8)); parts["shoulder"] = U.obj_from_bm(f"shoulder_{side}", bm, mats=[mats["red"]], smooth=True)
    bm = bmesh.new(); U.sphere(bm, (0, 0, 0), (0.052, 0.052, 0.052), segs=(16, 8)); parts["elbow"] = U.obj_from_bm(f"elbow_{side}", bm, mats=[mats["red"]], smooth=True)
    # fur cuff + mitten, built around local Z (pointing along the forearm / mallet)
    bm = bmesh.new(); U.cyl(bm, (0, 0, -0.06), 0.060, 0.060, 0.06, segs=16); parts["cuff"] = U.obj_from_bm(f"cuff_{side}", bm, mats=[mats["fur"]], smooth=True)
    parts["cuff"].rotation_mode = "QUATERNION"
    bm = bmesh.new(); U.sphere(bm, (0, 0, 0.0), (0.058, 0.050, 0.075), segs=(16, 10)); U.sphere(bm, (0.035, 0.03, 0.02), (0.022, 0.022, 0.035), segs=(10, 6))
    parts["glove"] = U.obj_from_bm(f"glove_{side}", bm, mats=[mats["glove"]], smooth=True); parts["glove"].rotation_mode = "QUATERNION"
    if side == "r":
        # the candy cane: a unit-length shaft (scaled to length per frame) and a hook at its end (local X = curl side)
        bm = bmesh.new(); U.cyl(bm, (0, 0, 0.5), 0.018, 0.018, 1.0, segs=16)
        parts["shaft"] = U.obj_from_bm("cane_shaft", bm, mats=[mats["cane"]], smooth=True); parts["shaft"].rotation_mode = "QUATERNION"
        bm = bmesh.new(); rh = 0.045; pts = [(rh - rh * math.cos(ph), rh * math.sin(ph)) for ph in np.linspace(0, math.pi * 1.15, 22)]
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            d = Vector((x1 - x0, 0, z1 - z0)); U.cyl(bm, ((x0 + x1) / 2, 0, (z0 + z1) / 2), 0.018, 0.018, d.length + 0.003, segs=14, rot=d.to_track_quat("Z", "Y").to_matrix())
        U.sphere(bm, (pts[-1][0], 0, pts[-1][1]), (0.018, 0.018, 0.018), segs=(12, 6))
        parts["hook"] = U.obj_from_bm("cane_hook", bm, mats=[mats["cane"]], smooth=True); parts["hook"].rotation_mode = "QUATERNION"
    return parts


def build_ladle(mats):
    """v5: a real ladle. The bowl follows the same profile MuJoCo collides with (flat base, sloped wall, mouth radius
    16 cm, depth 8.5 cm) with its open side along local +Z; a flat handle with a hanging hole; a neck; a mitten, a fur
    cuff and a slim red sleeve that runs off the right edge of the frame."""
    import catch as CTB
    P = {}; n = 48; R0, R1, D, t = CTB.BOWL_BASE_R, CTB.BOWL_R, CTB.BOWL_DEPTH, 0.004
    prof_o = [(r, -D + (D * (r - 0.0) / R1) ** 1.0 * 0.0) for r in []]
    outer = [(0.0, -D - t)] + [(R0 * k / 3, -D - t) for k in range(1, 4)] + [(R0 + (R1 - R0) * k / 8, -D + D * k / 8 - t * (1 - k / 8)) for k in range(1, 9)]
    inner = [(R1 - (R1 - R0) * k / 8 - t * 0.5, -D * k / 8) for k in range(0, 9)] + [(R0 * (3 - k) / 3, -D) for k in range(1, 4)]
    bm = bmesh.new(); rings = []
    for r, z in outer + [(R1 + 0.006, 0.003)] + inner:
        rings.append([bm.verts.new((max(r, 1e-4) * math.cos(2 * math.pi * i / n), max(r, 1e-4) * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for j in range(len(rings) - 1):
        for i in range(n):
            try: bm.faces.new((rings[j][i], rings[j][(i + 1) % n], rings[j + 1][(i + 1) % n], rings[j + 1][i]))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    P["bowl"] = U.obj_from_bm("ladle_bowl", bm, mats=[mats["ladle"]], smooth=True, sharp_angle=70); P["bowl"].rotation_mode = "QUATERNION"
    bm = bmesh.new(); U.box(bm, (0, 0, 0.5), (0.034, 0.009, 1.0)); U.bevel_all(bm, 0.003, segs=2)
    P["handle"] = U.obj_from_bm("ladle_handle", bm, mats=[mats["ladle"]], smooth=True, sharp_angle=50); P["handle"].rotation_mode = "QUATERNION"
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=20, radius1=0.016, radius2=0.016, depth=0.012); 
    P["hole"] = U.obj_from_bm("ladle_hole", bm, mats=[mats["ladle"]], smooth=True); P["hole"].rotation_mode = "QUATERNION"
    bm = bmesh.new(); U.cyl(bm, (0, 0, 0.5), 0.011, 0.013, 1.0, segs=14)
    P["neck"] = U.obj_from_bm("ladle_neck", bm, mats=[mats["ladle"]], smooth=True); P["neck"].rotation_mode = "QUATERNION"
    bm = bmesh.new(); U.sphere(bm, (0, 0.0, 0.0), (0.052, 0.045, 0.07), segs=(18, 10)); U.sphere(bm, (0.04, 0.02, 0.02), (0.021, 0.021, 0.038), segs=(10, 6))
    P["mitten"] = U.obj_from_bm("mitten", bm, mats=[mats["mittenknit"]], smooth=True); P["mitten"].rotation_mode = "QUATERNION"
    bm = bmesh.new(); U.cyl(bm, (0, 0, 0.5), 0.042, 0.050, 1.0, segs=18)
    P["sleeve"] = U.obj_from_bm("sleeve", bm, mats=[mats["red"]], smooth=True); P["sleeve"].rotation_mode = "QUATERNION"
    bm = bmesh.new(); U.cyl(bm, (0, 0, 0.03), 0.054, 0.054, 0.06, segs=18)
    P["cuff"] = U.obj_from_bm("cuff", bm, mats=[mats["fur"]], smooth=True); P["cuff"].rotation_mode = "QUATERNION"
    return P


def build_poles(mats):
    """v5: plain wooden snow poles with an orange reflector cap, every 3 m along the left edge of the track (a speed cue
    that is not on the beat)"""
    for k, p in enumerate(TL.get("poles", [])):
        g = ground_z(p[0], p[1])
        bm = bmesh.new(); U.cyl(bm, (0, 0, 0.40), 0.024, 0.020, 0.80, segs=10)
        ob = U.obj_from_bm(f"pole{k}", bm, mats=[mats["wood"]], smooth=True); ob.location = (p[0], p[1], g - 0.05)
        bm = bmesh.new(); U.cyl(bm, (0, 0, 0.74), 0.026, 0.026, 0.09, segs=10)
        cap = U.obj_from_bm(f"polecap{k}", bm, mats=[mats["reflector"]], smooth=True); cap.location = (p[0], p[1], g - 0.05)


def build_cane_rig(mats, root):
    """v7: one straight candy-cane stick (v6: the small striker, parented to the sleigh (local X forward, Y left, Z up) through a pivot at the mount (it
    turns only if the sprung variant is used; then the hinge angle comes from the MuJoCo run). Built from exactly the
    capsules MuJoCo collides with: one diagonal strut, a short tip piece, a small hook. White cane with thin red bands."""
    import striker as STK
    mt = Vector((float(STK.MOUNT[0]), -float(STK.MOUNT[1]), float(STK.MOUNT[2])))
    sb = Vector((float(STK.STEM_BOTTOM[0]), -float(STK.STEM_BOTTOM[1]), float(STK.STEM_BOTTOM[2])))
    piv = bpy.data.objects.new("cane_pivot", None); U.collection().objects.link(piv); piv.parent = root; piv.location = mt
    piv.rotation_mode = "QUATERNION"
    bm_w, bm_r = bmesh.new(), bmesh.new(); r = STK.CANE_R; acc = 0.0
    for a, b, _, part in STK.rig_segments():
        a = sb + Vector(tuple(map(float, a))) - mt; b = sb + Vector(tuple(map(float, b))) - mt; d = b - a; L = d.length
        U.cyl(bm_w, tuple((a + b) / 2), r, r, L + 0.001, segs=16, rot=d.to_track_quat("Z", "Y").to_matrix())
        U.sphere(bm_w, tuple(b), (r, r, r), segs=(16, 8))
        u = (0.05 - acc % 0.05) if acc > 0 else 0.02                 # thin red bands every 5 cm along the whole cane
        while u < L:
            c = a + d * (u / L); U.cyl(bm_r, tuple(c), r * 1.06, r * 1.06, 0.011, segs=16, rot=d.to_track_quat("Z", "Y").to_matrix()); u += 0.05
        acc += L
    if getattr(STK, "END_BALL", 0.0) > STK.CANE_R:                   # v7: the rounded end cap (a collider too)
        e = sb + Vector(tuple(map(float, STK.stick_end_hook()))) - mt; U.sphere(bm_w, tuple(e), (STK.END_BALL,) * 3, segs=(20, 10))
    for nm, bm_, mat in (("cane_white", bm_w, "canewhite"), ("cane_red", bm_r, "canered")):
        ob = U.obj_from_bm(nm, bm_, mats=[mats[mat]], smooth=True); ob.parent = piv
    # the mount (the dot): a small iron plate on the rail, two bolts, and a hinge barrel
    bm = bmesh.new()
    U.box(bm, tuple(mt + Vector((0, 0.03, -0.01))), (0.10, 0.012, 0.07))
    for dx in (-0.03, 0.03): U.cyl(bm, tuple(mt + Vector((dx, 0.039, -0.01))), 0.008, 0.008, 0.01, segs=8, rot=Euler((math.pi / 2, 0, 0)).to_matrix())
    U.sphere(bm, tuple(mt), (0.032, 0.032, 0.032), segs=(16, 8))
    ob = U.obj_from_bm("cane_mount", bm, mats=[mats["iron"]], smooth=True); ob.parent = root
    PIVOT.append(piv)


MOCHI = {}


def build_mochi(mats, root):
    """v8: the mochi bumper (an original character: a pastel rice-cake blob with a minimal face). It sits on a small
    iron perch bolted to the striker's mount, right where the recoiling stick meets it (the MuJoCo soft sphere, same
    centre and radius). Its squash comes from the simulated compression; its face (neutral / wince / happy) is a
    display choice driven by that compression."""
    import striker as STK
    if not (STK.SPRING and STK.SPRING.get("mochi")): return
    mo = STK.SPRING["mochi"]; r = mo["r"]
    sb = Vector((float(STK.STEM_BOTTOM[0]), -float(STK.STEM_BOTTOM[1]), float(STK.STEM_BOTTOM[2])))
    c_h, n_h = STK.mochi_center(); c = sb + Vector(tuple(map(float, c_h))); n = Vector(tuple(map(float, n_h)))   # hook frame = sleigh local
    mt = Vector((float(STK.MOUNT[0]), -float(STK.MOUNT[1]), float(STK.MOUNT[2])))
    if STK.SPRING["mochi"].get("seat") == "saddle":
        # v12 seat: a small cushion saddle on a coil-spring post, the post on an iron bracket from the mount. The mochi
        # and its saddle are one sprung body in MuJoCo, so they move together; the coil stretches with the motion.
        _TL = STK                                                      # sizes live in striker.py (shared with timeline)
        anc = sb + Vector(tuple(map(float, STK.seat_anchor())))
        bm = bmesh.new(); knee = Vector((mt.x, mt.y, anc.z))                # down from the mount, then out under the saddle
        for a_, b_ in ((mt + Vector((0.0, 0.0, -0.02)), knee), (knee, anc)):
            d = b_ - a_; U.cyl(bm, tuple((a_ + b_) / 2), 0.011, 0.011, d.length + 0.012, segs=10, rot=d.to_track_quat("Z", "Y").to_matrix())
        U.cyl(bm, tuple(anc - Vector((0, 0, 0.006))), 0.03, 0.03, 0.012, segs=20)
        ob = U.obj_from_bm("mochi_bracket", bm, mats=[mats["seat"]], smooth=True); ob.parent = root
        bm = bmesh.new()                                               # the saddle: a squat cushion with a brass rim
        U.cyl(bm, (0, 0, -_TL.SADDLE_H / 2), _TL.SADDLE_R, _TL.SADDLE_R * 0.92, _TL.SADDLE_H, segs=36)
        sad = U.obj_from_bm("mochi_saddle", bm, mats=[mats["saddle"]], smooth=True); sad.parent = root
        bm = bmesh.new(); U.cyl(bm, (0, 0, -_TL.SADDLE_H - 0.004), _TL.SADDLE_R * 0.95, _TL.SADDLE_R * 0.95, 0.008, segs=36)
        rim = U.obj_from_bm("mochi_saddle_rim", bm, mats=[mats["gold"]], smooth=True); rim.parent = sad
        bm = bmesh.new(); turns = 6; N_ = 160; pts = []                 # unit-length coil along +Z (scaled per frame)
        for k in range(N_ + 1):
            a = 2 * math.pi * turns * k / N_; pts.append(Vector((0.022 * math.cos(a), 0.022 * math.sin(a), k / N_)))
        for a_, b_ in zip(pts, pts[1:]):
            d = b_ - a_; U.cyl(bm, tuple((a_ + b_) / 2), 0.0045, 0.0045, d.length + 0.002, segs=6, rot=d.to_track_quat("Z", "Y").to_matrix())
        coil = U.obj_from_bm("mochi_coil", bm, mats=[mats["iron"]], smooth=True); coil.parent = root; coil.rotation_mode = "QUATERNION"
        arms = []
        for k in range(2):                                             # stubby arms + paws (DISPLAY), per-frame
            bm = bmesh.new(); U.cyl(bm, (0, 0, 0.5), 0.022, 0.022, 1.0, segs=14)
            arm = U.obj_from_bm(f"mochi_arm{k}", bm, mats=[mats["mochi"]], smooth=True); arm.parent = root; arm.rotation_mode = "QUATERNION"
            bm = bmesh.new(); U.sphere(bm, (0, 0, 0), (0.028, 0.028, 0.028), segs=(16, 8))
            paw = U.obj_from_bm(f"mochi_paw{k}", bm, mats=[mats["mochi"]], smooth=True); paw.parent = root
            arms.append((arm, paw))
        MOCHI["saddle"] = sad; MOCHI["coil"] = coil; MOCHI["arms"] = arms; MOCHI["sb"] = sb
    else:
        # v10 seat: an iron cup the mochi sits in (a rod from the mount plate, a bracket, a shallow bowl), so it visibly
        # belongs to the rig; it rests in the cup and wobbles in it
        bm = bmesh.new(); cup_c = c - Vector((0, 0, r * 0.62)); knee = Vector((cup_c.x, mt.y + 0.005, mt.z - 0.005))
        for a_, b_ in ((mt + Vector((0.0, 0.0, -0.01)), knee), (knee, cup_c - Vector((0, 0, 0.02)))):
            d = b_ - a_; U.cyl(bm, tuple((a_ + b_) / 2), 0.010, 0.010, d.length + 0.01, segs=10, rot=d.to_track_quat("Z", "Y").to_matrix())
        ob = U.obj_from_bm("mochi_seat_arm", bm, mats=[mats["seat"]], smooth=True); ob.parent = root
        bm = bmesh.new()                                                   # a brass bowl, rim at the mochi's lower third
        bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=r * 0.55, radius2=r * 0.98, depth=r * 0.42,
                              matrix=Matrix.Translation(tuple(c - Vector((0, 0, r * 0.62)))))
        U.cyl(bm, tuple(c - Vector((0, 0, r * 0.62 - r * 0.21))), r * 1.0, r * 1.0, 0.010, segs=40)    # rolled rim
        ob = U.obj_from_bm("mochi_seat", bm, mats=[mats["gold"]], smooth=True); ob.parent = root
    # squash frame: local Z along the compression direction n (the stick pushes along -n into the mochi's near side)
    sq = bpy.data.objects.new("mochi_sq", None); U.collection().objects.link(sq); sq.parent = root; sq.location = c
    sq.rotation_mode = "QUATERNION"; sq.rotation_quaternion = (-n).to_track_quat("Z", "Y")
    if STK.SPRING["mochi"].get("seat") == "saddle":                    # v12: the squash axis follows the contact normal
        inner = bpy.data.objects.new("mochi_inner", None); U.collection().objects.link(inner); inner.parent = sq
        inner.rotation_mode = "QUATERNION"; MOCHI["inner"] = inner; MOCHI["q0"] = sq.rotation_quaternion.copy()
    else:
        inner = sq
    body = bmesh.new(); U.sphere(body, (0, 0, 0), (r, r, r), segs=(40, 20))
    bo = U.obj_from_bm("mochi_body", body, mats=[mats["mochi"]], smooth=True); bo.parent = inner
    # face toward the film camera (rider eye at (0, 0, 1.45) in the rider frame -> local (0, 0, 1.45))
    F = (Vector((0.0, 0.0, 1.45)) - c).normalized(); Up = (Vector((0, 0, 1)) - F * F.z).normalized(); Rt = Up.cross(F)
    Minv = sq.rotation_quaternion.to_matrix().inverted()
    k9 = r / 0.09                                              # face features drawn for r = 9 cm, scaled to the mochi
    def on(x, y, out=0.0):                                     # a point on the sphere, in the squash frame
        p = (F * r + Rt * (x * k9) + Up * (y * k9)).normalized() * (r + out); return tuple(Minv @ p)
    # v12b: flat "sticker" features lying on the skin (cartoon decals, no relief) -- display
    def disc(bm_, x, y, rx, ry=None, out=0.0012, n_=24):
        ry = rx if ry is None else ry
        cv = bm_.verts.new(on(x, y, out))
        ring = [bm_.verts.new(on(x + rx * math.cos(2 * math.pi * k / n_), y + ry * math.sin(2 * math.pi * k / n_), out)) for k in range(n_)]
        for k in range(n_): bm_.faces.new([cv, ring[k], ring[(k + 1) % n_]])
    def dot(bm_, x, y, rr): disc(bm_, x, y, rr)
    def stroke(bm_, pts, rr=0.0035, out=0.0012):
        dense = [pts[0]]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            m_ = max(1, int(math.hypot(x2 - x1, y2 - y1) / 0.0015))
            dense += [(x1 + (x2 - x1) * i / m_, y1 + (y2 - y1) * i / m_) for i in range(1, m_ + 1)]
        L_, R_ = [], []
        for i, (x, y) in enumerate(dense):
            xa, ya = dense[max(0, i - 1)]; xb, yb = dense[min(len(dense) - 1, i + 1)]
            tl = math.hypot(xb - xa, yb - ya) or 1.0; nx, ny = -(yb - ya) / tl, (xb - xa) / tl
            L_.append(bm_.verts.new(on(x + nx * rr, y + ny * rr, out))); R_.append(bm_.verts.new(on(x - nx * rr, y - ny * rr, out)))
        for i in range(len(dense) - 1): bm_.faces.new([L_[i], L_[i + 1], R_[i + 1], R_[i]])
        for (x, y) in pts: disc(bm_, x, y, rr, out=out, n_=12)             # round caps and joints
    ex, ey = 0.034, 0.016                                    # v9: bigger, bolder features (read on a phone)
    W_ = 0.0075
    faces = {}
    bm = bmesh.new(); dot(bm, -ex, ey, 0.011); dot(bm, ex, ey, 0.011)                         # 0: the idle small, gentle smile
    stroke(bm, [(-0.016, -0.016), (-0.006, -0.022), (0.006, -0.022), (0.016, -0.016)], W_); faces[0] = bm
    bm = bmesh.new()                                                                           # 1: the BIG laugh: soft ^ ^ arcs up high
    for sx in (-1, 1):                                                                         # v12b: rounded arcs, not sharp chevrons
        stroke(bm, [(sx * ex + 0.013 * math.cos(math.pi * k / 8), ey + 0.003 + 0.011 * math.sin(math.pi * k / 8)) for k in range(9)], W_ * 0.8)
    mo_ = bmesh.new()                                                                          # v12b: a smooth, dark open "D" mouth
    NX, NY = 16, 6                                                                             # (one surface patch, no tongue -- the
    vv = [[mo_.verts.new(on(-0.032 * (1 - 0.06 * j / NY) + 0.064 * (1 - 0.06 * j / NY) * i / NX,  # v12a tongue read as "bleh")
                            -0.010 - 0.034 * math.sin(math.pi * i / NX) * j / NY, 0.0008)) for i in range(NX + 1)] for j in range(NY + 1)]
    for j in range(NY):
        for i in range(NX):
            q = [vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]]
            if len({id(v) for v in q}) == 4: mo_.faces.new(q)
    bmesh.ops.remove_doubles(mo_, verts=mo_.verts, dist=1e-6)
    stroke(bm, [(-0.034, -0.008), (0.034, -0.008)], W_ * 0.7)
    stroke(bm, [(-0.034 + 0.068 * k / 10, -0.010 - 0.036 * math.sin(math.pi * k / 10)) for k in range(11)], W_ * 0.7)
    faces[1] = bm; MOUTH = (mo_,)
    bm = bmesh.new()                                                                           # 2: easing back -- ^ ^ and a wide smile
    stroke(bm, [(-ex - 0.014, ey - 0.005), (-ex, ey + 0.009), (-ex + 0.014, ey - 0.005)], W_)
    stroke(bm, [(ex - 0.014, ey - 0.005), (ex, ey + 0.009), (ex + 0.014, ey - 0.005)], W_)
    stroke(bm, [(-0.026, -0.012), (-0.012, -0.026), (0.012, -0.026), (0.026, -0.012)], W_); faces[2] = bm
    fc = Vector(on(0.0, -0.004))                                    # v12: face objects pivot at the face centre (for the pop)
    def face_obj(nm, bm_, mat):
        bmesh.ops.translate(bm_, verts=bm_.verts, vec=-fc); o_ = U.obj_from_bm(nm, bm_, mats=[mats[mat]], smooth=True)
        o_.parent = inner; o_.location = fc; MOCHI.setdefault("facepop", []).append(o_); return o_
    for k, bm_ in faces.items():
        MOCHI[k] = face_obj(f"mochi_face{k}", bm_, "mochiface")
    for nm, bm_, mat in (("mochi_mouth", MOUTH[0], "mochi"),):                                          # parts of face 1
        MOCHI.setdefault("f1", []).append(face_obj(nm, bm_, mat))
    bm = bmesh.new()                                                                           # blush (always, soft)
    for sx in (-1, 1): disc(bm, sx * 0.058, -0.008, 0.016, 0.012, out=0.0006)             # v12b: flat blush stickers
    MOCHI["blush"] = face_obj("mochi_blush", bm, "mochiblush")
    MOCHI["sq"] = sq; MOCHI["c"] = c; MOCHI["n"] = n; MOCHI["r"] = r


PIVOT = []


PUFFS = []


def build_puffs(mats):
    """v4: a little snow puff at each pot landing (positions and times from the sim's pot-snow contacts; display)"""
    rng = np.random.default_rng(11)
    for k, pf in enumerate(TL.get("puffs", [])):
        bm = bmesh.new(); sz = 0.6 + 0.4 * min(1.0, pf["v"] / 3.0)
        for j in range(9):
            d = rng.normal(size=3); d[2] = abs(d[2]) * 0.8 + 0.2; d /= np.linalg.norm(d); r = rng.uniform(0.05, 0.10) * sz
            U.sphere(bm, tuple(d * 0.12 * sz), (r, r, r * 0.8), segs=(8, 5))
        ob = U.obj_from_bm(f"puff{k}", bm, mats=[mats["puff"]], smooth=True); ob.location = pf["pos"]; ob.scale = (0, 0, 0)
        PUFFS.append((ob, pf["t"]))                                    # v8: sim time (so the replay shows them again)


def build_world(mats):
    """v8: a sunny morning. Sky: a blue gradient (zenith deep blue, pale near the horizon); a warm sun 28 deg up,
    front-left of the run's middle heading, with a small disc angle for crisp shadows. All chosen (display)."""
    w = bpy.data.worlds.new("day"); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.40, 0.60, 0.95, 1); ramp.color_ramp.elements[1].color = (0.03, 0.16, 0.70, 1)
    ramp.color_ramp.elements[0].position = 0.50; ramp.color_ramp.elements[1].position = 0.72
    if arg("--sky12", 1, int):                                                  # v12: a longer, softer gradient (the take-off
        ramp.color_ramp.elements[1].position = 0.97                             # looks up; the old 0.72 edge read as a band)
        mid = ramp.color_ramp.elements.new(0.72); mid.color = (0.12, 0.30, 0.82, 1)
    nt.links.new(sep.outputs["Z"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(arg("--sky", 0.7, float))
    nt.links.new(bg.outputs[0], out.inputs[0])
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = float(arg("--sun", 5.0, float)); sun.color = (1.0, 0.93, 0.80); sun.angle = math.radians(1.2)
    so = bpy.data.objects.new("sun", sun); U.collection().objects.link(so)
    alpha = math.radians(100.0); el = math.radians(28.0)                      # direction TO the sun: azimuth 100 deg (map), 28 deg up
    so.rotation_euler = Euler((math.pi / 2 - el, 0, alpha + math.pi / 2))
    WORLDX.update(ramp=ramp, bg=bg, sun=sun, so=so, alpha=alpha)


WORLDX = {}
SKYX = {}
DAY = dict(el=28.0, sun_e=5.0, sun_c=(1.0, 0.93, 0.80), hor=(0.40, 0.60, 0.95), mid=(0.12, 0.30, 0.82), zen=(0.03, 0.16, 0.70), sky=0.7, exp=0.75)
DUSK = dict(el=8.0, sun_e=1.25, sun_c=(1.0, 0.50, 0.26), hor=(0.50, 0.34, 0.52), mid=(0.05, 0.07, 0.27), zen=(0.008, 0.016, 0.09), sky=0.48, exp=0.50)


def lerp3(a, b, u): return tuple(a[i] + (b[i] - a[i]) * u for i in range(len(a)))


def apply_grade(f, gr, sc):
    """v13 DISPLAY/CHOSEN lighting per frame: day -> blue-hour dusk at song 2 (lower, warmer, weaker sun = longer
    shadows; cooler, darker sky; the lamp and string lights on), back to day light over the ending"""
    d = gr["dusk"]; W_ = WORLDX
    el = math.radians(DAY["el"] + (DUSK["el"] - DAY["el"]) * d)
    W_["so"].rotation_euler = Euler((math.pi / 2 - el, 0, W_["alpha"] + math.pi / 2)); W_["so"].keyframe_insert("rotation_euler", frame=f)
    W_["sun"].energy = DAY["sun_e"] + (DUSK["sun_e"] - DAY["sun_e"]) * d; W_["sun"].keyframe_insert("energy", frame=f)
    W_["sun"].color = lerp3(DAY["sun_c"], DUSK["sun_c"], d); W_["sun"].keyframe_insert("color", frame=f)
    els = W_["ramp"].color_ramp.elements
    for el_, key in zip(sorted(els, key=lambda e: e.position), ("hor", "mid", "zen")):
        el_.color = lerp3(DAY[key], DUSK[key], d) + (1.0,); el_.keyframe_insert("color", frame=f)
    W_["bg"].inputs[1].default_value = DAY["sky"] + (DUSK["sky"] - DAY["sky"]) * d; W_["bg"].inputs[1].keyframe_insert("default_value", frame=f)
    sc.view_settings.exposure = DAY["exp"] + (DUSK["exp"] - DAY["exp"]) * d; sc.view_settings.keyframe_insert("exposure", frame=f)
    if SKYX.get("sun"):
        al = W_["alpha"]; SKYX["dir"] = Vector((math.cos(el) * math.cos(al), math.cos(el) * math.sin(al), math.sin(el)))
        em = SKYX["mat"].node_tree.nodes["Emission"]; em.inputs["Color"].default_value = lerp3((1.0, 0.95, 0.82), (1.0, 0.62, 0.36), d) + (1.0,)
        em.inputs["Color"].keyframe_insert("default_value", frame=f)
    lp = MATS["lamp"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; lp.default_value = LAMP_EMIT * d; lp.keyframe_insert("default_value", frame=f)
    if POTFILL: POTFILL["L"].energy = POTFILL_E * d; POTFILL["L"].keyframe_insert("energy", frame=f)   # v16b: pots only, at dusk
    L = bpy.data.lights.get("sleigh_lamp")
    if L: L.energy = LAMP_W * d; L.keyframe_insert("energy", frame=f)
    if DECO.get("fill"):                                             # v14: the dash lantern's warm spot on the mochi's face
        p_ = min(1.0, max(0.0, gr["deco"])); DECO["fill"].energy = FILL_W * d * p_; DECO["fill"].keyframe_insert("energy", frame=f)
        lm = DECO["lantern_mat"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; lm.default_value = 0.45 * LAMP_EMIT * d * p_; lm.keyframe_insert("default_value", frame=f)   # v14b: glows orange, not white
    if DECO:
        p_ = gr["deco"]; pop = 0.0 if p_ <= 0 else (1.0 + 0.18 * math.sin(math.pi * min(1.0, p_)) if p_ < 1 else 1.0)
        for ob in DECO["pop"]:
            ob.scale = (pop,) * 3; ob.keyframe_insert("scale", frame=f)
        for ob in DECO.get("hide", []):
            ob.hide_render = p_ <= 0.2; ob.keyframe_insert("hide_render", frame=f)
        for k, m in enumerate(DECO["bulbs"]):
            on = 1.0 if p_ >= 0.25 + 0.2 * k else 0.0
            n_ = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; n_.default_value = on * (BULB0 + BULB_D * d); n_.keyframe_insert("default_value", frame=f)


DECO = {}
# v14 (director: "much brighter, cozy sleigh lights; the mochi's face reads too dark at dusk") -- DISPLAY/CHOSEN values;
# exposure and the dusk sky are unchanged. v13: lamp glass 6 x dusk, lamp 28 W, bulbs 3 + 14 x dusk.
V14L = os.environ.get("V14LIGHTS", "1") == "1"
LAMP_EMIT, LAMP_W, BULB0, BULB_D, FILL_W = (5.0, 70.0, 5.0, 26.0, 60.0) if V14L else (6.0, 28.0, 3.0, 14.0, 0.0)
FILL_W = float(os.environ.get("FILLW", FILL_W))                    # test override (default unchanged)
LAMP_W = float(os.environ.get("LAMPW", LAMP_W))                    # test override (default unchanged)   # (v14b: glass and bulbs kept below clipping so they glow warm, not white)


def build_deco(mats, root):
    """v13 item 6 (DISPLAY): 'Deck the sleigh' -- a holly garland along the right rail and the dash, warm string
    lights over it, and a little Santa hat for the mochi; they pop on at the song change. All on the sleigh body (no
    collider; nothing new near the pots' paths -- the clearance check covers the body box)."""
    rng = np.random.default_rng(13)
    path = [Vector((x, -0.50, 0.30 + (0.30 + 0.06 * math.sin(math.pi * (x + 0.75) / 1.6)) + 0.04)) for x in np.linspace(-0.62, 0.70, 30)]
    path += [Vector((1.19, y, 0.62)) for y in np.linspace(-0.36, 0.48, 18)]
    leaves = bmesh.new(); berries = bmesh.new()
    for i, p in enumerate(path):
        for j in range(3):
            a = rng.uniform(0, 2 * math.pi); rot = Euler((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), a)).to_matrix()
            U.sphere(leaves, tuple(p + Vector((rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), rng.uniform(-0.01, 0.02)))), (0.034, 0.014, 0.005), segs=(8, 4), rot=rot)
        if i % 2 == 0:
            for j in range(3): U.sphere(berries, tuple(p + Vector((rng.uniform(-0.012, 0.012), rng.uniform(-0.012, 0.012), 0.018 + 0.006 * j))), (0.009,) * 3, segs=(8, 4))
    cen = sum(path, Vector()) / len(path)
    for bm_ in (leaves, berries): bmesh.ops.translate(bm_, verts=bm_.verts, vec=-cen)
    ob1 = U.obj_from_bm("garland", leaves, mats=[mats["holly"]], smooth=True); ob1.parent = root; ob1.location = cen
    ob2 = U.obj_from_bm("berries", berries, mats=[mats["berry"]], smooth=True); ob2.parent = root; ob2.location = cen
    DECO["pop"] = [ob1, ob2]; DECO["bulbs"] = []
    cols = [(1.0, 0.62, 0.28), (1.0, 0.42, 0.16), (1.0, 0.70, 0.38), (0.95, 0.30, 0.22)] if V14L else [(1.0, 0.78, 0.45), (1.0, 0.45, 0.20), (1.0, 0.86, 0.62), (0.95, 0.30, 0.25)]   # v14: warmer
    groups = [bmesh.new() for _ in cols]
    for i, p in enumerate(path[::2]):
        U.sphere(groups[i % len(cols)], tuple(p + Vector((0, 0, 0.034))), (0.011, 0.011, 0.014), segs=(10, 5))
    for k, (bm_, c) in enumerate(zip(groups, cols)):
        m = emit(f"bulb{k}", c, 0.0); ob = U.obj_from_bm(f"bulbs{k}", bm_, mats=[m], smooth=True); ob.parent = root
        DECO["bulbs"].append(m); DECO.setdefault("hide", []).append(ob)
    if V14L and MOCHI.get("c") is not None:                          # v14: a small dash lantern on the right, just behind the
        lp_ = Vector((1.02, -0.45, 0.70))                            # dash (inside the body's clearance box), with a warm spot
        lm = emit("lantern14", (1.0, 0.62, 0.30), 0.0); bm = bmesh.new()  # aimed at the mochi's face (from the camera side)
        U.cyl(bm, tuple(lp_ + Vector((0, 0, 0.08))), 0.010, 0.010, 0.16, segs=8)
        ob_p = U.obj_from_bm("lantern14_pole", bm, mats=[mats["iron"]], smooth=True); ob_p.parent = root
        bm = bmesh.new(); U.box(bm, tuple(lp_ + Vector((0, 0, 0.20))), (0.05, 0.05, 0.07))
        ob_g = U.obj_from_bm("lantern14_glass", bm, mats=[lm], smooth=False); ob_g.parent = root
        bm = bmesh.new(); U.cyl(bm, tuple(lp_ + Vector((0, 0, 0.25))), 0.035, 0.012, 0.03, segs=10)
        ob_c = U.obj_from_bm("lantern14_cap", bm, mats=[mats["iron"]], smooth=True); ob_c.parent = root
        Ls = bpy.data.lights.new("mochi_fill", "SPOT"); Ls.energy = 0.0; Ls.color = (1.0, 0.72, 0.46); Ls.shadow_soft_size = 0.10
        Ls.spot_size = math.radians(28.0); Ls.spot_blend = 0.6    # v14b: tighter, less spill on the snow
        so = bpy.data.objects.new("mochi_fill", Ls); U.collection().objects.link(so); so.parent = root
        src = lp_ + Vector((0.02, 0.0, 0.26)); so.location = src
        aim = (Vector(MOCHI["c"]) - src).normalized(); so.rotation_mode = "QUATERNION"; so.rotation_quaternion = (-aim).to_track_quat("Z", "Y")
        if hasattr(so, "visible_camera"): so.visible_camera = False
        DECO["fill"] = Ls; DECO["lantern_mat"] = lm; DECO.setdefault("hide", []).extend([ob_p, ob_g, ob_c])   # appears with the decorations
    if MOCHI.get("inner"):                                           # the mochi's Santa hat, on the crown, tipped right
        r = MOCHI["r"]; Minv = MOCHI["q0"].to_matrix().inverted()
        up = Minv @ Vector((0.18, -0.22, 1.0)).normalized(); base = up * (r * 0.93)
        hat = bmesh.new(); bmesh.ops.create_cone(hat, cap_ends=True, segments=24, radius1=r * 0.62, radius2=0.004, depth=r * 1.05,
                                                 matrix=Matrix.Translation((0, 0, r * 0.52)))
        brim = bmesh.new(); bmesh.ops.create_cone(brim, cap_ends=True, segments=28, radius1=r * 0.68, radius2=r * 0.66, depth=r * 0.22, matrix=Matrix.Translation((0, 0, 0.0)))
        pom = bmesh.new(); U.sphere(pom, (r * 0.18, 0, r * 1.02), (r * 0.17,) * 3, segs=(14, 7))
        hp = bpy.data.objects.new("santa_hat", None); U.collection().objects.link(hp); hp.parent = MOCHI["inner"]; hp.location = base
        hp.rotation_mode = "QUATERNION"; hp.rotation_quaternion = up.to_track_quat("Z", "Y")
        for nm, bm_, mat in (("hat_cone", hat, "red"), ("hat_brim", brim, "fur"), ("hat_pom", pom, "fur")):
            o_ = U.obj_from_bm(nm, bm_, mats=[mats[mat]], smooth=True); o_.parent = hp
        DECO["pop"].append(hp)


# v16 (director: "verse 2 is monotonous -- add a change of brightness"): DISPLAY/CHOSEN. In each "fa-la-la" refrain of
# Deck the Halls (bars 3-4, 7-8, 11-12) the snowmen wear coloured string lights and glow warm; the refrain's lights
# switch on half a beat before its first note, cascading away down the course, so the light follows the song's form.
# Bulbs sit on the snowballs' surface (+1.2 cm) and the glow is a light without geometry: nothing new in the pots' way.
V16R = os.environ.get("V16REFRAIN", "1") == "1"   # v16: DISPLAY/CHOSEN refrain lights (Fa-la-la bars light the snowmen ahead); V16REFRAIN=0 turns them off
REF_BARS = (2, 3, 6, 7, 10, 11)                                   # 0-based Deck bars of the three refrains
REF_COLS = [(1.0, 0.10, 0.06), (0.10, 0.85, 0.22), (1.0, 0.62, 0.12), (1.0, 0.86, 0.62)]   # red, green, gold, warm white
REF_BULB, REF_W, REF_LEAD, REF_STEP = 14.0, 30.0, 0.24, 0.045    # bulb emission, glow W, lead before the refrain (s), cascade step (s)
# v16b (22-reviewer round, director: "fix it all as recommended"): DISPLAY/CHOSEN. The fourth "fa-la-la" (bar 15 + the
# ramp's mi / sol / high do) lights up too; bulbs fewer, bigger, saturated and dimmer (they clipped to white); the foot
# glow is halved and amber; both fade as a snowman comes close to the camera (no white wash / rainbow streak at the strike).
V16B = os.environ.get("V16B", "1") == "1"
REF_GROUP = {2: 0, 3: 0, 6: 1, 7: 1, 10: 2, 11: 2} | ({14: 3, 15: 3, 16: 3} if V16B else {})
if V16B:
    REF_COLS = [(1.0, 0.04, 0.02), (0.04, 0.75, 0.10), (1.0, 0.50, 0.04)]          # red, green, gold (no warm white)
    REF_BULB, REF_W = 8.0, 15.0
REF_GLOW_C = (1.0, 0.45, 0.15) if V16B else (1.0, 0.60, 0.32)
REF_BR, REF_DENS = ((0.017, 0.017, 0.021), 17) if V16B else ((0.011, 0.011, 0.014), 26)   # bulb radius (m), bulbs per 0.2 m of ball radius
REF_NEAR = ((2.5, 7.0, 0.25), (2.0, 6.0, 0.35)) if V16B else None   # (d0, d1, floor) for the glow, then the bulbs: x floor at d0, x1 beyond d1
REFRAIN = []


def build_refrain_lights(mats):
    deck = [b for b in BELLS if b.get("song") == 2]
    if not deck: return
    bar0 = deck[0]["bar"]; groups = {}
    for b in deck:
        rb = b["bar"] - bar0
        if rb in REF_GROUP: groups.setdefault(REF_GROUP[rb], []).append(b)
    for g, bs in sorted(groups.items()):
        t0 = min(b["t"] for b in bs) - REF_LEAD
        for k, b in enumerate(sorted(bs, key=lambda b_: b_["t"])):
            sm = SMEN[b["i"]]; ax = sm["axis"]; F, Sd, Up = snowman_frame(sm); rb_, rm_, rh_ = sm["r"]; zb, zm, zh = sm["z"]
            bms = [bmesh.new() for _ in REF_COLS]; n = 0
            for (cz, r, turns, lo, hi) in ((zm, rm_, 2.2, -0.55, 0.62), (zb, rb_, 2.6, -0.15, 0.70)):
                N = int(REF_DENS * r / 0.2)
                for j in range(N):
                    u = j / (N - 1); zr = lo + (hi - lo) * u; ph = math.asin(max(-0.99, min(0.99, zr))); th = 2 * math.pi * turns * u + 0.7 * g
                    d = F * (math.cos(ph) * math.cos(th)) + Sd * (math.cos(ph) * math.sin(th)) + Up * math.sin(ph)
                    p = Vector((ax[0], ax[1], cz)) + d * (r + 0.012)
                    U.sphere(bms[n % len(REF_COLS)], tuple(p), REF_BR, segs=(8, 4)); n += 1
            ms = []
            for c, bm_ in zip(REF_COLS, bms):
                m = emit(f"ref{b['i']}_{len(ms)}", c, 0.0); U.obj_from_bm(f"refbulbs{b['i']}_{len(ms)}", bm_, mats=[m], smooth=True); ms.append(m)
            L = bpy.data.lights.new(f"refglow{b['i']}", "POINT"); L.energy = 0.0; L.color = REF_GLOW_C; L.shadow_soft_size = 0.25
            lo_ = bpy.data.objects.new(f"refglow{b['i']}", L); U.collection().objects.link(lo_)
            lo_.location = Vector((ax[0], ax[1], zb + 0.05)) + F * (rb_ + 0.55)   # a warm pool on the snow at its feet
            if hasattr(lo_, "visible_camera"): lo_.visible_camera = False
            REFRAIN.append(dict(t_on=t0 + REF_STEP * k, mats=ms, light=L, c=Vector((ax[0], ax[1], zm))))
    print("refrain lights", len(REFRAIN), "snowmen in", len(groups), "refrains")

V16S = os.environ.get("V16SNOW", "1" if V16B else "0") == "1"   # v16b (director: "what is the white smear at the lower right?"): DISPLAY/CHOSEN
POTFILL = {}
POTFILL_E = 1.0 if V16B else 0.0                                  # sun strength at full dusk (DISPLAY/CHOSEN, ~ +0.5 stop on the pots)
def build_pot_fill():
    """v16b (reviewers: the red pots sink into the dusk trees and purple snow): a soft sun from behind the camera that
    lights the pots and nothing else (light linking), only at dusk"""
    if not POTFILL_E or not OBJ_POTS: return
    co = bpy.data.collections.new("potfill_recv")
    for ob in OBJ_POTS:
        for o_ in [ob] + list(ob.children): co.objects.link(o_)
    L = bpy.data.lights.new("potfill", "SUN"); L.energy = 0.0; L.color = (1.0, 0.93, 0.86); L.angle = math.radians(20.0)
    so = bpy.data.objects.new("potfill", L); U.collection().objects.link(so); so.rotation_mode = "QUATERNION"
    so.light_linking.receiver_collection = co
    POTFILL["ob"] = so; POTFILL["L"] = L
    print("v16b: pot fill", len(OBJ_POTS), "pots")


def unlink_snow_from_sleigh_lights():
    """light linking: the sleigh lamp and the dash lantern spot light the sleigh, the mochi and the decorations but no
    longer the snow (their pools on the snow beside the sleigh, cut by the mochi's and the cane's shadows, read as a white
    smear that wobbles with the ride)"""
    ter = bpy.data.objects.get("terrain")
    if ter is None: return
    co = bpy.data.collections.new("no_sleigh_light"); co.objects.link(ter)
    for nm in ("sleigh_lamp", "mochi_fill"):
        ob = bpy.data.objects.get(nm)
        if ob is None: continue
        ob.light_linking.receiver_collection = co
        co.collection_objects[0].light_linking.link_state = "EXCLUDE"   # (the only member: the terrain)
    print("v16b: sleigh lights no longer light the snow")


def refrain_frame(f, campos):
    """v16b: per-frame refrain values = switch-on envelope (off, a short overshoot, steady) x a fade as the snowman
    comes within a few metres of the camera"""
    for R in REFRAIN:
        if "f_on" not in R: R["f_on"] = int(np.searchsorted(np.array([fr["t"] for fr in FR]), R["t_on"]))
        x = f - R["f_on"]
        env = 0.0 if x <= 0 else (0.75 * x if x <= 2 else (1.5 - 0.125 * (x - 2) if x <= 6 else 1.0))
        d = (R["c"] - campos).length; (g0, g1, gf), (b0, b1, bf) = REF_NEAR
        ng = gf + (1 - gf) * min(1.0, max(0.0, (d - g0) / (g1 - g0))); nb = bf + (1 - bf) * min(1.0, max(0.0, (d - b0) / (b1 - b0)))
        for m in R["mats"]:
            n_ = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; n_.default_value = REF_BULB * env * nb; n_.keyframe_insert("default_value", frame=f)
        R["light"].energy = REF_W * env * ng; R["light"].keyframe_insert("energy", frame=f)


def key_refrain_lights():
    """switch-on keys (independent of the rendered range): off, a short overshoot, then steady"""
    ts = np.array([fr["t"] for fr in FR])
    for R in REFRAIN:
        f_on = int(np.searchsorted(ts, R["t_on"]))
        for df, val in ((-1, 0.0), (0, 0.0), (2, 1.5), (6, 1.0)):
            f = f_on + df
            for m in R["mats"]:
                n_ = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; n_.default_value = REF_BULB * val; n_.keyframe_insert("default_value", frame=f)
            R["light"].energy = REF_W * val; R["light"].keyframe_insert("energy", frame=f)


def build_sky_extras(mats):
    """v12 (DISPLAY dressing for the take-off): a visible sun disc + glow (a camera-facing card in the real sun's
    direction, kept 1200 m from the camera each frame; seen by the camera only, so it lights nothing) and a few
    low-poly cumulus clouds around the direction the take-off looks toward (no shadows cast)."""
    al = math.radians(100.0); el = math.radians(28.0); D = Vector((math.cos(el) * math.cos(al), math.cos(el) * math.sin(al), math.sin(el)))
    m, nt, p = U.new_mat("sundisc"); nt.nodes.clear()
    out_ = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader"); tc = nt.nodes.new("ShaderNodeTexCoord"); grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"; mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / 110.0, 1 / 110.0, 1 / 110.0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    e2 = ramp.color_ramp.elements.new(0.55); e2.color = (0.30, 0.30, 0.30, 1); e4 = ramp.color_ramp.elements.new(0.80); e4.color = (0.70, 0.70, 0.70, 1)
    e3 = ramp.color_ramp.elements.new(0.90); e3.color = (1, 1, 1, 1)
    em.inputs["Color"].default_value = (1.0, 0.95, 0.82, 1); em.inputs["Strength"].default_value = 14.0
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out_.inputs["Surface"])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=110.0)
    sun = U.obj_from_bm("sun_disc", bm, mats=[m], smooth=False)
    for a_ in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
        if hasattr(sun, a_): setattr(sun, a_, False)
    SKYX["sun"] = sun; SKYX["dir"] = D; SKYX["mat"] = m
    cl = U.principled("cloud", base=(0.97, 0.98, 1.0), rough=1.0); cl.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.9, 0.93, 1.0, 1)
    cl.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.35
    import timeline_lite as TLL
    base = Vector(TLL.lip_point()); rng = np.random.default_rng(12)
    bm = bmesh.new()
    for k in range(11):
        az = math.radians(rng.uniform(35, 125)); e_ = math.radians(rng.uniform(9, 30)); dist = rng.uniform(650, 1100)
        c0 = base + Vector((math.cos(e_) * math.cos(az), math.cos(e_) * math.sin(az), math.sin(e_))) * dist
        w = rng.uniform(40, 80)
        for j in range(int(rng.integers(8, 13))):
            off = Vector((rng.uniform(-1, 1) * w, rng.uniform(-1, 1) * w * 0.6, rng.uniform(0.0, 0.45) * w * 0.5))
            rr = rng.uniform(0.45, 0.75) * w; U.sphere(bm, tuple(c0 + off), (rr, rr * 0.85, rr * 0.6), segs=(18, 9))
    clouds = U.obj_from_bm("clouds", bm, mats=[cl], smooth=False)
    if hasattr(clouds, "visible_shadow"): clouds.visible_shadow = False


def mat_snow(name="snow", track=True):
    m, nt, p = U.new_mat(name)
    p.inputs["Roughness"].default_value = 0.62; p.inputs["Subsurface Weight"].default_value = 0.25; p.inputs["Subsurface Scale"].default_value = 0.03
    tc = U.node(nt, "ShaderNodeTexCoord")
    nz = U.node(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 10.0
    U.link(nt, tc.outputs["Object"], nz.inputs["Vector"])
    bump = U.node(nt, "ShaderNodeBump"); bump.inputs["Strength"].default_value = float(os.environ.get("SNOWBUMP", 0.25)); bump.inputs["Distance"].default_value = 0.05   # (SNOWBUMP: test override)
    U.link(nt, nz.outputs["Fac"], bump.inputs["Height"]); U.link(nt, bump.outputs[0], p.inputs["Normal"])
    if track:
        # packed track (|u| < 0.8) a little greyer; two runner grooves at |u| = 0.42
        sep = U.node(nt, "ShaderNodeSeparateXYZ"); U.link(nt, tc.outputs["UV"], sep.inputs[0])
        au = U.math_node(nt, "ABSOLUTE", sep.outputs["X"])
        packed = U.math_node(nt, "LESS_THAN", au, vb=0.85)
        gd = U.math_node(nt, "ABSOLUTE", U.math_node(nt, "SUBTRACT", au, vb=0.42))
        groove = U.math_node(nt, "LESS_THAN", gd, vb=0.035)
        mix1 = U.node(nt, "ShaderNodeMix"); mix1.data_type = "RGBA"
        mix1.inputs[6].default_value = (0.86, 0.88, 0.92, 1); mix1.inputs[7].default_value = (0.74, 0.76, 0.81, 1); U.link(nt, packed, mix1.inputs[0])
        mix2 = U.node(nt, "ShaderNodeMix"); mix2.data_type = "RGBA"; U.link(nt, mix1.outputs[2], mix2.inputs[6])
        mix2.inputs[7].default_value = (0.42, 0.46, 0.56, 1); U.link(nt, groove, mix2.inputs[0])
        U.link(nt, mix2.outputs[2], p.inputs["Base Color"])
    else:
        p.inputs["Base Color"].default_value = (0.88, 0.90, 0.94, 1)
    return m


def tartan():
    m, nt, p = U.new_mat("tartan")
    tc = U.node(nt, "ShaderNodeTexCoord"); sep = U.node(nt, "ShaderNodeSeparateXYZ"); U.link(nt, tc.outputs["Object"], sep.inputs[0])
    w1 = U.node(nt, "ShaderNodeTexWave"); w1.wave_type = "BANDS"; w1.bands_direction = "X"; w1.inputs["Scale"].default_value = 6.0
    w2 = U.node(nt, "ShaderNodeTexWave"); w2.wave_type = "BANDS"; w2.bands_direction = "Y"; w2.inputs["Scale"].default_value = 6.0
    U.link(nt, tc.outputs["Object"], w1.inputs["Vector"]); U.link(nt, tc.outputs["Object"], w2.inputs["Vector"])
    a = U.math_node(nt, "GREATER_THAN", w1.outputs["Fac"], vb=0.8); b = U.math_node(nt, "GREATER_THAN", w2.outputs["Fac"], vb=0.8)
    s = U.math_node(nt, "MAXIMUM", a, b)
    mix = U.node(nt, "ShaderNodeMix"); mix.data_type = "RGBA"; mix.inputs[6].default_value = (0.02, 0.12, 0.05, 1); mix.inputs[7].default_value = (0.55, 0.05, 0.04, 1)
    U.link(nt, s, mix.inputs[0]); U.link(nt, mix.outputs[2], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.9
    return m


def emit(name, rgb, strength):
    m, nt, p = U.new_mat(name)
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Emission Color"].default_value = (*rgb, 1); p.inputs["Emission Strength"].default_value = strength
    return m


def cane_mat():
    m, nt, p = U.new_mat("cane")
    tc = U.node(nt, "ShaderNodeTexCoord"); w = U.node(nt, "ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Z"
    w.inputs["Scale"].default_value = 1.2; U.link(nt, tc.outputs["Generated"], w.inputs["Vector"])
    st = U.math_node(nt, "GREATER_THAN", w.outputs["Fac"], vb=0.55)
    mix = U.node(nt, "ShaderNodeMix"); mix.data_type = "RGBA"; mix.inputs[6].default_value = (0.95, 0.93, 0.90, 1); mix.inputs[7].default_value = (0.75, 0.02, 0.04, 1)
    U.link(nt, st, mix.inputs[0]); U.link(nt, mix.outputs[2], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.2; p.inputs["Coat Weight"].default_value = 0.8
    return m


def build():
    mats = dict(snow=mat_snow(), snowcap=mat_snow("snowcap", track=False), hill=U.principled("hill", base=(0.05, 0.07, 0.12), rough=0.9),
                pine=U.principled("pine", base=(0.012, 0.045, 0.028), rough=0.85), wood=U.principled("wood", base=(0.12, 0.07, 0.04), rough=0.7),
                post=U.principled("post", base=(0.16, 0.09, 0.05), rough=0.55, coat=0.2), iron=U.principled("iron", base=(0.05, 0.05, 0.05), rough=0.4, metal=1.0),
                lamp=emit("lamp", (1.0, 0.55, 0.22), 3.5), moon=emit("moon", (1.0, 0.96, 0.86), 6.0), flake=emit("flake", (1.0, 1.0, 1.0), 0.6),
                red=U.principled("red", base=(0.50, 0.025, 0.03), rough=0.38, coat=0.5), gold=U.principled("gold", base=(0.95, 0.72, 0.32), rough=0.22, metal=1.0),
                dark=U.principled("dark", base=(0.02, 0.02, 0.02), rough=0.4), skin=U.principled("skin", base=(0.85, 0.60, 0.48), rough=0.5, sss=0.2),
                fur=U.principled("fur", base=(0.92, 0.92, 0.90), rough=0.95), sack=U.principled("sack", base=(0.40, 0.28, 0.16), rough=0.9),
                glove=U.principled("glove", base=(0.10, 0.05, 0.025), rough=0.5, coat=0.2), handle=U.principled("handle", base=(0.35, 0.20, 0.09), rough=0.45, coat=0.4),
                malletball=U.principled("malletball", base=(0.93, 0.88, 0.76), rough=0.55), tartan=tartan(),
                snowball=mat_snow("snowball", track=False), coal=U.principled("coal", base=(0.015, 0.015, 0.018), rough=0.75),
                twig=U.principled("twig", base=(0.16, 0.09, 0.045), rough=0.85), carrot=U.principled("carrot", base=(0.92, 0.33, 0.04), rough=0.5, sss=0.1),
                berry=U.principled("berry", base=(0.62, 0.02, 0.04), rough=0.25, coat=0.6), pinecone=U.principled("pinecone", base=(0.30, 0.16, 0.07), rough=0.8),
                spoonwood=U.principled("spoonwood", base=(0.62, 0.42, 0.22), rough=0.55), holly=U.principled("holly", base=(0.02, 0.25, 0.07), rough=0.3, coat=0.5),
                steel=U.principled("steel", base=(0.80, 0.80, 0.82), rough=0.25, metal=1.0), straw=U.principled("straw", base=(0.80, 0.62, 0.25), rough=0.9),
                steelpot=(U.principled("steelpot", base=(0.86, 0.87, 0.89), rough=0.16, metal=1.0, aniso=0.6) if HAZE else
                          U.principled("steelpot", base=(0.66, 0.67, 0.69), rough=0.14, metal=1.0, aniso=0.25)),   # v6: plain stainless
                copper=U.principled("copper", base=(0.95, 0.56, 0.36), rough=0.22, metal=1.0),
                enamel=(U.principled("enamel", base=(0.93, 0.90, 0.80), rough=0.12, coat=1.0) if HAZE else
                        U.principled("enamel", base=(0.86, 0.83, 0.74), rough=0.18, coat=0.5)), enamelblue=U.principled("enamelblue", base=(0.05, 0.15, 0.55), rough=0.15, coat=1.0),
                enamelred=U.principled("enamelred", base=(0.80, 0.05, 0.035), rough=0.22, coat=0.6),
                enamelteal=U.principled("enamelteal", base=(0.02, 0.42, 0.48), rough=0.22, coat=0.6),
                mochi=U.principled("mochi", base=(0.96, 0.36, 0.58), rough=0.5, sss=0.12, sss_radius=(1.0, 0.5, 0.5), sss_scale=0.02),   # v9: deep, saturated pink
                mochimouth=U.principled("mochimouth", base=(0.16, 0.02, 0.03), rough=0.6),
                seat=U.principled("seat", base=(0.10, 0.10, 0.11), rough=0.35, metal=1.0),
                saddle=U.principled("saddle", base=(0.55, 0.06, 0.10), rough=0.8),          # v12: a red velvet cushion
                mochiface=U.principled("mochiface", base=(0.07, 0.04, 0.05), rough=0.75),
                mochiblush=U.principled("mochiblush", base=(0.85, 0.08, 0.25), rough=0.6),
                bakelite=U.principled("bakelite", base=(0.03, 0.025, 0.02), rough=0.3, coat=0.4), cane=cane_mat(),
                ladle=U.principled("ladle", base=(0.93, 0.94, 0.96), rough=0.07, metal=1.0, aniso=0.3),
                mittenknit=U.principled("mittenknit", base=(0.55, 0.03, 0.05), rough=0.95, sss=0.1),
                rimshine=emit("rimshine", (0.95, 0.97, 1.0), 0.8), puff=emit("puff", (0.92, 0.95, 1.0), 0.35),
                canered=U.principled("canered", base=(0.78, 0.02, 0.04), rough=0.18, coat=1.0),
                canewhite=U.principled("canewhite", base=(0.95, 0.93, 0.90), rough=0.18, coat=1.0, sss=0.1),
                reflector=emit("reflector", (1.0, 0.45, 0.08), 1.5))
    MATS.update(mats)
    for fn in (build_terrain, build_trees, build_flakes, build_snowmen, build_pots, build_world, build_sky_extras):
        t0 = time.time(); fn(mats); print(f"  {fn.__name__}: {time.time()-t0:.1f} s", flush=True)
    sl, santa = build_sleigh(mats)
    build_puffs(mats); build_poles(mats)
    build_cane_rig(mats, sl); build_mochi(mats, sl)
    if arg("--deco", 1, int): build_deco(mats, sl)
    if V16R and arg("--deco", 1, int): build_refrain_lights(mats)
    if V16S: unlink_snow_from_sleigh_lights()
    if V16B: build_pot_fill()
    return dict(sleigh=sl, santa=santa)


# ------------------------------------------------------------------------------------------------ animation
def place_seg(ob, a, b, f):
    a, b = Vector(a), Vector(b); d = b - a
    ob.location = a; q = d.to_track_quat("Z", "Y")
    if ob.get("q_prev") is not None and Quaternion(ob["q_prev"]).dot(q) < 0: q.negate()
    ob["q_prev"] = list(q); ob.rotation_quaternion = q; ob.scale = (1, 1, d.length)
    for p_ in ("location", "rotation_quaternion", "scale"): ob.keyframe_insert(p_, frame=f)


def place_pt(ob, a, f, q=None):
    ob.location = Vector(a); ob.keyframe_insert("location", frame=f)
    if q is not None:
        if ob.get("q_prev") is not None and Quaternion(ob["q_prev"]).dot(q) < 0: q.negate()
        ob["q_prev"] = list(q); ob.rotation_quaternion = q; ob.keyframe_insert("rotation_quaternion", frame=f)


def animate(parts, a, b):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    sc = bpy.context.scene
    co = bpy.data.objects.get("cam")
    if co is None:
        cd = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cd); U.collection().objects.link(co)
    cd = co.data; sc.camera = co
    co.rotation_mode = "QUATERNION"; cd.sensor_fit = "VERTICAL"; cd.clip_start = 0.03; cd.clip_end = 3000
    sl = parts["sleigh"]; qprev = None
    if REFRAIN and not V16B: key_refrain_lights()
    for f in range(max(a - 1, 0), min(b + 1, len(FR))):
        fr = FR[f]
        if REFRAIN and V16B: refrain_frame(f, Vector(fr["pos"]))
        co.location = fr["pos"]; q = Quaternion(fr["quat"])
        if SKYX.get("sun"):                                          # v12: the sun card stays 1200 m from the camera
            SKYX["sun"].location = Vector(fr["pos"]) + SKYX["dir"] * 1200.0
            SKYX["sun"].rotation_mode = "QUATERNION"; SKYX["sun"].rotation_quaternion = (-SKYX["dir"]).to_track_quat("-Z", "Y")
            SKYX["sun"].keyframe_insert("location", frame=f); SKYX["sun"].keyframe_insert("rotation_quaternion", frame=f)
        if qprev is not None and q.dot(qprev) < 0: q.negate()
        qprev = q.copy(); co.rotation_quaternion = q; cd.angle_y = math.radians(fr["fov"])
        co.keyframe_insert("location", frame=f); co.keyframe_insert("rotation_quaternion", frame=f); cd.keyframe_insert("lens", frame=f)
        if POTFILL: POTFILL["ob"].rotation_quaternion = q; POTFILL["ob"].keyframe_insert("rotation_quaternion", frame=f)   # v16b: along the view
        sl.location = fr["sleigh"]["o"]; sl.rotation_quaternion = Quaternion(fr["sleigh"]["q"])
        sl.keyframe_insert("location", frame=f); sl.keyframe_insert("rotation_quaternion", frame=f)
        if MOCHI and fr.get("mochi") is not None:                     # v8: simulated squash; face = display from it
            comp, face = fr["mochi"]; sq = MOCHI["sq"]; r = MOCHI["r"]; jg = Vector(fr.get("mochi_jig", [0, 0, 0]))
            if fr.get("mochi_v12") and MOCHI.get("saddle"):               # v12: the pose from timeline.mochi_pose (shared with the check)
                v = fr["mochi_v12"]; sb_ = MOCHI["sb"]
                sq.location = sb_ + Vector(v["c"]); sq.scale = (v["sp"], v["sp"], v["sn"])
                qt = (-Vector(v["nrm"])).to_track_quat("Z", "Y"); sq.rotation_quaternion = qt
                MOCHI["inner"].rotation_quaternion = qt.inverted() @ MOCHI["q0"]
                sq.keyframe_insert("rotation_quaternion", frame=f); MOCHI["inner"].keyframe_insert("rotation_quaternion", frame=f)
                sad = MOCHI["saddle"]; sad.location = sb_ + Vector(v["saddle"]); sad.keyframe_insert("location", frame=f)
                a_ = sb_ + Vector(v["anchor"]); b_ = sb_ + Vector(v["saddle"]) - Vector((0, 0, 0.024)); d = b_ - a_
                co_ = MOCHI["coil"]; co_.location = a_; co_.rotation_quaternion = d.to_track_quat("Z", "Y"); co_.scale = (1, 1, d.length)
                co_.keyframe_insert("location", frame=f); co_.keyframe_insert("rotation_quaternion", frame=f); co_.keyframe_insert("scale", frame=f)
                for (arm, paw), (p0, p1) in zip(MOCHI["arms"], v["arms"]):
                    p0 = sb_ + Vector(p0); p1 = sb_ + Vector(p1); d = p1 - p0
                    arm.location = p0; arm.rotation_quaternion = d.to_track_quat("Z", "Y"); arm.scale = (1, 1, d.length); paw.location = p1
                    for ob_, keys in ((arm, ("location", "rotation_quaternion", "scale")), (paw, ("location",))):
                        for k_ in keys: ob_.keyframe_insert(k_, frame=f)
                sq.keyframe_insert("location", frame=f); sq.keyframe_insert("scale", frame=f)
                for fo_ in MOCHI.get("facepop", []):                       # the laugh's pop-in: face features only
                    fo_.scale = (v.get("pop", 1.0),) * 3; fo_.keyframe_insert("scale", frame=f)
                for kf in (0, 1, 2):
                    MOCHI[kf].hide_render = kf != face; MOCHI[kf].keyframe_insert("hide_render", frame=f)
                for ob_ in MOCHI.get("f1", []):
                    ob_.hide_render = face != 1; ob_.keyframe_insert("hide_render", frame=f)
            else:                                                         # v8-v11
              sq.location = MOCHI["c"] + MOCHI["n"] * (comp / 2) + jg      # v10: + the simulated soft-body wobble in its seat
              k_ = 1 - comp / (2 * r) - 0.25 * min(abs(jg.z), 0.04) / r; side = 1.0 + 0.5 * (1 - k_)   # v11: less wobble squash
              pop = fr.get("mochi_pop", 1.0)                               # v11 display: the laugh's pop-in
              sq.scale = (side * pop, side * pop, max(0.6, k_) * pop)
              sq.keyframe_insert("location", frame=f); sq.keyframe_insert("scale", frame=f)
              for kf in (0, 1, 2):
                  MOCHI[kf].hide_render = kf != face; MOCHI[kf].keyframe_insert("hide_render", frame=f)
              for ob_ in MOCHI.get("f1", []):                              # the laugh's open mouth and tongue
                  ob_.hide_render = face != 1; ob_.keyframe_insert("hide_render", frame=f)
        if PIVOT and fr.get("hinge") is not None:                    # v6 sprung variant: the hinge angle from MuJoCo
            ax = Vector(TL["hinge_axis"]); PIVOT[0].rotation_quaternion = Quaternion(ax, fr["hinge"])
            PIVOT[0].keyframe_insert("rotation_quaternion", frame=f)
        for ob in parts["santa"]:
            ob.hide_render = not fr["santa"]; ob.keyframe_insert("hide_render", frame=f)
        for n, ob in enumerate(OBJ_POTS):                           # the MuJoCo poses
            pq = fr["pots"][n]; ob.location = pq[:3]; q = Quaternion(pq[3:])
            if ob.get("q_prev") is not None and Quaternion(ob["q_prev"]).dot(q) < 0: q.negate()
            ob["q_prev"] = list(q); ob.rotation_quaternion = q
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_quaternion", frame=f)
        for ob, tv in PUFFS:                                         # puffs: grow 0.45 s, then shrink away
            x = fr["t"] - tv
            s_ = 0.0 if x < 0 else (0.35 + 1.0 * min(1.0, x / 0.35)) * (1.0 if x < 0.45 else max(0.0, 1 - (x - 0.45) / 0.25))
            ob.scale = (s_, s_, s_ * 0.8); ob.keyframe_insert("scale", frame=f)
        for n, (smile, oh) in enumerate(MOUTHS):                    # display gag: smile -> "o" once the hat has gone
            smile.hide_render = fr["hatless"][n]; oh.hide_render = not fr["hatless"][n]
            smile.keyframe_insert("hide_render", frame=f); oh.keyframe_insert("hide_render", frame=f)
        # v2b: the lanterns brighten while the camera looks at the whole line (display)
        lp = MATS["lamp"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; lp.default_value = 3.5 * fr.get("lamp", 1.0)
        lp.keyframe_insert("default_value", frame=f)
        for L in LANTERNS:
            L.energy = 22.0 * (1 + 0.6 * (fr.get("lamp", 1.0) - 1)); L.keyframe_insert("energy", frame=f)
        if fr.get("grade") and WORLDX:
            apply_grade(f, fr["grade"], sc)


def render_settings(samples, res):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences; prefs.compute_device_type = "METAL"; prefs.get_devices()
    for dv in prefs.devices: dv.use = dv.type == "METAL"
    sc.cycles.device = os.environ.get("CYDEVICE", "GPU"); sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6; sc.cycles.glossy_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.transmission_bounces = 2
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02; sc.cycles.adaptive_min_samples = min(12, samples)
    sc.cycles.sample_clamp_indirect = 5.0; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.cycles.light_sampling_threshold = 0.01
    sc.render.use_persistent_data = True; sc.render.use_motion_blur = arg("--blur", 1, int) == 1; sc.render.motion_blur_shutter = 0.3
    sc.render.resolution_x = int(1080 * res) // 2 * 2; sc.render.resolution_y = int(1920 * res) // 2 * 2; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = arg("--look", "AgX - Punchy")
    sc.view_settings.exposure = float(arg("--exposure", 0.75, float))
    sc.render.image_settings.file_format = "PNG"; sc.render.fps = 30


def main():
    cmd = ARGS[0] if ARGS else "still"
    outdir = os.path.join(HERE, arg("--dir", "out/look1")); os.makedirs(outdir, exist_ok=True)
    if cmd == "still":
        nums = []
        for v in ARGS[1:]:
            if v.startswith("--"): break
            nums.append(int(v))
        frames = [f for f in nums if f < len(FR)]
    else:
        a, b = arg("--a", 0, int), arg("--b", len(FR), int); frames = list(range(a, min(b, len(FR))))
    todo = [f for f in frames if not os.path.exists(os.path.join(outdir, f"{f:05d}.png"))]
    print(f"{len(todo)} frames to render in {outdir}", flush=True)
    if not todo: return
    t0 = time.time()
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
    parts = build()
    keyset = sorted(set(todo))
    # key only around the frames we render (blocks, so a sparse still list stays cheap)
    blocks = []
    for f in keyset:
        if blocks and f <= blocks[-1][1] + 2: blocks[-1][1] = f
        else: blocks.append([f, f])
    for a_, b_ in blocks: animate(parts, a_, b_ + 1)
    render_settings(arg("--samples", 24, int), arg("--res", 0.4, float))
    print(f"build+keys {time.time()-t0:.1f} s", flush=True)
    if "--dry" in ARGS: return
    sc = bpy.context.scene
    if "--closeup" in ARGS:                                          # look-dev only: the cane rig from the side
        co = bpy.data.objects["cam"]; co.animation_data_clear(); co.data.animation_data_clear()
    for n, f in enumerate(todo):
        sc.frame_set(f); path = os.path.join(outdir, f"{f:05d}.png"); sc.render.filepath = path + ".tmp.png"
        if "--closeup" in ARGS:
            fr = FR[f]; o = Vector(fr["sleigh"]["o"]); q = Quaternion(fr["sleigh"]["q"]); M = q.to_matrix()
            eye = o + M @ Vector((2.5, 0.5, 1.9)); tgt = o + M @ Vector((1.2, -0.95, 0.85))   # v7: from inside, above (no snowman in the way)
            co.location = eye; co.rotation_mode = "QUATERNION"; co.rotation_quaternion = (tgt - eye).to_track_quat("-Z", "Y"); co.data.angle_y = math.radians(40)
        if "--rigcam" in ARGS:                                       # v8: the film camera, zoomed onto the stick + mochi
            co = bpy.data.objects["cam"]
            for g in (f - 1, f, f + 1):
                fr_ = FR[min(max(g, 0), len(FR) - 1)]; o = Vector(fr_["sleigh"]["o"]); M = Quaternion(fr_["sleigh"]["q"]).to_matrix()
                tgt_l = (MOCHI["c"] * 0.45 + Vector((1.45, -1.25, 0.95)) * 0.55) if MOCHI else Vector((1.3, -1.0, 0.9))
                if MOCHI.get("saddle"): tgt_l = MOCHI["c"] + Vector((0.0, 0.0, 0.10))      # v12: on the mochi at the stick's base
                tgt = o + M @ tgt_l; ce = Vector(fr_["pos"])
                co.rotation_quaternion = (tgt - ce).to_track_quat("-Z", "Y"); co.keyframe_insert("rotation_quaternion", frame=g)
                co.data.angle_y = math.radians(float(arg("--rigfov", 30.0, float))); co.data.keyframe_insert("lens", frame=g)
            sc.frame_set(f)
        if "--potcam" in ARGS:                                       # the film camera itself, zoomed onto pot N (tracking it over the shutter)
            n_ = arg("--potcam", 0, int); co = bpy.data.objects["cam"]
            for g in (f - 1, f, f + 1):
                pp = Vector(FR[g]["pots"][n_][:3]); ce = Vector(FR[g]["pos"]); dist = (pp - ce).length
                co.rotation_quaternion = (pp - ce).to_track_quat("-Z", "Y"); co.keyframe_insert("rotation_quaternion", frame=g)
                co.data.angle_y = 2 * math.atan(0.42 / dist); co.data.keyframe_insert("lens", frame=g)
            sc.frame_set(f)
        t1 = time.time(); bpy.ops.render.render(write_still=True); os.replace(path + ".tmp.png", path)
        print(f"frame {f}: {time.time()-t1:.1f} s ({n+1}/{len(todo)})", flush=True)


main()
