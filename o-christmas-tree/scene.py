"""The picture, in Blender 5.1 (Cycles): the giant tree, the spiral trough, 82 glass baubles, the sled and the mochi.
Everything is built in Python: no downloaded models, image textures or HDRIs.

    blender -b --factory-startup --python scene.py -- still --t 0.5 --shot open --res 0.5 --samples 32 --out out/look/a.png
"""
import os, sys, math, json, time
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bl_util as U  # noqa: E402
import rig as RG  # noqa: E402
import helpers as HP  # noqa: E402
import camera as CAM  # noqa: E402
import solve as SV  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None, cast=str): return cast(ARGS[ARGS.index(name) + 1]) if name in ARGS else default

RNG = np.random.default_rng(11)
Z_TOP = RG.RJ["z_top"]; L_SP = RG.RJ["L_spiral"]
K_R = (SV.R_BOT - SV.R_TOP) / (Z_TOP - SV.Z_BOT)
def track_R(z): return SV.R_TOP + K_R * (Z_TOP - z) if z > SV.Z_BOT else SV.R_BOT
BAUBLES = RG.placed()                     # where strike.py hung them (on the real, wobbling cane's path)
MATS = {}
OB = {}


# ------------------------------------------------------------------------------------------------ materials
def emit(name, rgb, strength):
    m, nt, p = U.new_mat(name)
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Emission Color"].default_value = (*rgb, 1)
    p.inputs["Emission Strength"].default_value = strength
    return m


def mat_snow(name="snow"):
    m, nt, p = U.new_mat(name)
    p.inputs["Base Color"].default_value = (0.86, 0.89, 0.95, 1); p.inputs["Roughness"].default_value = 0.6
    p.inputs["Subsurface Weight"].default_value = 0.2; p.inputs["Subsurface Scale"].default_value = 0.03
    tc = U.node(nt, "ShaderNodeTexCoord"); nz = U.node(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.0
    nz.inputs["Detail"].default_value = 8.0; U.link(nt, tc.outputs["Object"], nz.inputs["Vector"])
    bump = U.node(nt, "ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.2; bump.inputs["Distance"].default_value = 0.05
    U.link(nt, nz.outputs["Fac"], bump.inputs["Height"]); U.link(nt, bump.outputs[0], p.inputs["Normal"])
    return m


def mat_pine():
    """dark green needles, with snow settled where the surface faces up (display)"""
    m, nt, p = U.new_mat("pine")
    p.inputs["Roughness"].default_value = 0.85
    geo = U.node(nt, "ShaderNodeNewGeometry"); sep = U.node(nt, "ShaderNodeSeparateXYZ"); U.link(nt, geo.outputs["Normal"], sep.inputs[0])
    nz = U.node(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 6.0
    U.link(nt, geo.outputs["Position"], nz.inputs["Vector"])
    a = U.math_node(nt, "ADD", sep.outputs["Z"], U.math_node(nt, "MULTIPLY", nz.outputs["Fac"], vb=0.5))
    snow = U.math_node(nt, "GREATER_THAN", a, vb=float(arg("--snowT", 1.22, float)))
    mix = U.node(nt, "ShaderNodeMix"); mix.data_type = "RGBA"
    k = float(arg("--pineK", 1.0, float))      # round 6: the needles' brightness (director: "전체를 밝게")
    mix.inputs[6].default_value = (0.018 * k, 0.085 * k, 0.045 * k, 1); mix.inputs[7].default_value = (0.80, 0.84, 0.92, 1)
    U.link(nt, snow, mix.inputs[0])
    ND = float(arg("--needle", 1.0, float))   # round 7: needle strands (bump + colour variation) and a flocked sheen
    if ND > 0:
        mp = U.node(nt, "ShaderNodeMapping"); U.link(nt, geo.outputs["Position"], mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = (38.0, 38.0, 5.0)          # streaks running down the boughs
        ns = U.node(nt, "ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 1.0; ns.inputs["Detail"].default_value = 4.0
        U.link(nt, mp.outputs["Vector"], ns.inputs["Vector"])
        bp = U.node(nt, "ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6 * ND; bp.inputs["Distance"].default_value = 0.02
        U.link(nt, ns.outputs["Fac"], bp.inputs["Height"]); U.link(nt, bp.outputs["Normal"], p.inputs["Normal"])
        nz2 = U.node(nt, "ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 0.35; nz2.inputs["Detail"].default_value = 3.0
        U.link(nt, geo.outputs["Position"], nz2.inputs["Vector"])
        mr = U.node(nt, "ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 1 - 0.35 * ND; mr.inputs["To Max"].default_value = 1 + 0.25 * ND
        U.link(nt, nz2.outputs["Fac"], mr.inputs["Value"])
        st = U.node(nt, "ShaderNodeMapRange"); st.inputs["To Min"].default_value = 0.70; st.inputs["To Max"].default_value = 1.10
        U.link(nt, ns.outputs["Fac"], st.inputs["Value"])
        m1 = U.node(nt, "ShaderNodeMix"); m1.data_type = "RGBA"; m1.blend_type = "MULTIPLY"; m1.inputs[0].default_value = 1.0
        U.link(nt, mix.outputs[2], m1.inputs[6]); U.link(nt, mr.outputs["Result"], m1.inputs[7])
        m2 = U.node(nt, "ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "MULTIPLY"; m2.inputs[0].default_value = 1.0
        U.link(nt, m1.outputs[2], m2.inputs[6]); U.link(nt, st.outputs["Result"], m2.inputs[7])
        U.link(nt, m2.outputs[2], p.inputs["Base Color"])
        p.inputs["Sheen Weight"].default_value = 0.6 * ND; p.inputs["Sheen Tint"].default_value = (0.75, 0.95, 0.80, 1); p.inputs["Roughness"].default_value = 0.95
    else:
        U.link(nt, mix.outputs[2], p.inputs["Base Color"])
    # a little variation in the green (tier noise)
    return m


def mat_bunny():
    """packed snow: white, soft subsurface, a faint grain"""
    m = mat_snow("bunny"); p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.93, 0.94, 0.97, 1); p.inputs["Subsurface Weight"].default_value = 0.35
    p.inputs["Subsurface Scale"].default_value = 0.04; p.inputs["Roughness"].default_value = 0.55
    return m


def mat_stripes(name, a=(0.80, 0.03, 0.05), b=(0.95, 0.93, 0.90), period=1.4, twist=2.0, coat=0.8):
    """candy stripes from the mesh's UV (u = metres along, v = round the section)"""
    m, nt, p = U.new_mat(name)
    tc = U.node(nt, "ShaderNodeTexCoord"); sep = U.node(nt, "ShaderNodeSeparateXYZ"); U.link(nt, tc.outputs["UV"], sep.inputs[0])
    w = U.math_node(nt, "ADD", U.math_node(nt, "MULTIPLY", sep.outputs["X"], vb=1.0 / period), U.math_node(nt, "MULTIPLY", sep.outputs["Y"], vb=twist))
    fr = U.math_node(nt, "FRACT", w); st = U.math_node(nt, "GREATER_THAN", fr, vb=0.5)
    mix = U.node(nt, "ShaderNodeMix"); mix.data_type = "RGBA"; mix.inputs[6].default_value = (*b, 1); mix.inputs[7].default_value = (*a, 1)
    U.link(nt, st, mix.inputs[0]); U.link(nt, mix.outputs[2], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.25; p.inputs["Coat Weight"].default_value = coat
    return m


def mat_bauble(i, col):
    """a golden bell ornament (director, 9 Dec): polished gold; its emission (the sparkle at the strike, then a soft
    glow) is keyed per frame. DISPLAY: the sparkle and glow are not physics."""
    m, nt, p = U.new_mat(f"bauble{i}")
    p.inputs["Base Color"].default_value = (1.0, 0.74, 0.30, 1); p.inputs["Metallic"].default_value = 1.0
    p.inputs["Roughness"].default_value = 0.16; p.inputs["Coat Weight"].default_value = 0.5; p.inputs["Coat Roughness"].default_value = 0.05
    p.inputs["Emission Color"].default_value = (1.0, 0.42, 0.05, 1); p.inputs["Emission Strength"].default_value = 0.0   # deep gold
    return m


def bell_mesh(bm, r, segs=40):
    """the bell (rig.BELL, about its reference centre): the outer surface, a rolled lip, the inside, a clapper"""
    prof = [(rad * r, z * r) for rad, z in RG.BELL]
    inner = [(max(0.0, rad - 0.06 * r), z - 0.03 * r) for rad, z in prof[2:]][::-1]
    rings = []
    for rad, z in prof + inner:
        if rad < 1e-6: rings.append([bm.verts.new((0, 0, z))]); continue
        rings.append([bm.verts.new((rad * math.cos(2 * math.pi * k / segs), rad * math.sin(2 * math.pi * k / segs), z)) for k in range(segs)])
    for ra, rb in zip(rings, rings[1:]):
        if len(ra) == 1:
            for k in range(segs): bm.faces.new([ra[0], rb[k], rb[(k + 1) % segs]])
        else:
            for k in range(segs): bm.faces.new([ra[k], ra[(k + 1) % segs], rb[(k + 1) % segs], rb[k]])
    U.sphere(bm, (0, 0, -0.62 * r), (0.16 * r,) * 3, segs=(12, 6))          # the clapper, just inside the mouth


# ------------------------------------------------------------------------------------------------ world
def build_sky():
    """blue hour: a deep blue zenith over a warm, low glow on the horizon (chosen)"""
    w = bpy.data.worlds.new("dusk"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); el = ramp.color_ramp.elements
    el[0].position = 0.47; el[0].color = (0.55, 0.30, 0.32, 1)
    el[1].position = 0.80; el[1].color = (0.010, 0.022, 0.085, 1)
    e = el.new(0.52); e.color = (0.30, 0.20, 0.36, 1); e = el.new(0.60); e.color = (0.07, 0.08, 0.24, 1)
    nt.links.new(sep.outputs["Z"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = float(arg("--sky", 3.0, float)); nt.links.new(bg.outputs[0], out.inputs[0])
    moon = bpy.data.lights.new("moon", "SUN"); moon.energy = float(arg("--moon", 2.2, float)); moon.color = (0.70, 0.78, 1.0)
    moon.angle = math.radians(0.6); mo = bpy.data.objects.new("moon", moon); U.collection().objects.link(mo)
    mo.rotation_euler = Euler((math.radians(90 - 32), 0, math.radians(200)))
    OB["sky"] = (bg, [ramp.color_ramp.elements[i] for i in range(len(ramp.color_ramp.elements))], moon)


# round 8 (director: "joy랑 같은 문법으로 ... 시작은 밝은 배경으로 시작해서 2절 넘어가면서 어두운 배경으로 들어가자"): the light
# runs from a bright afternoon (verse 1) down to night through verse 2 (24.3 -> 36.3 s), so the finale's lights land on
# the dark. Sky ramp colours (by position: horizon .47, .52, .60, zenith .80), sky strength, the sun/moon's power+tint.
SKY_DAY = {0.47: (0.55, 0.30, 0.32), 0.52: (0.30, 0.20, 0.36), 0.60: (0.07, 0.08, 0.24), 0.80: (0.010, 0.022, 0.085)}   # round 9: v4's dusk
SKY_NIGHT = {0.47: (0.42, 0.22, 0.28), 0.52: (0.20, 0.13, 0.28), 0.60: (0.04, 0.05, 0.16), 0.80: (0.006, 0.012, 0.05)}
DAY = dict(sky=float(arg("--skyDay", 1.0, float)), sun=float(arg("--sunDay", 0.35, float)), tint=(0.70, 0.78, 1.0))
NIGHT = dict(sky=float(arg("--skyNight", 0.75, float)), sun=float(arg("--sunNight", 0.22, float)), tint=(0.65, 0.74, 1.0))
DUSK = (24.3, 36.3)


def _ss(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


def light_u(t):
    """0 = dusk (v4), 1 = night. round 10 (director: "마지막에 점프하면서 배경을 밝게 ... 눈에 파묻히면서 너무 어두우니까
    귀여움이 안살아서"): night through verse 2; back to the dusk light for the jump, the plop and the pop; night falls
    again as the camera pulls out and the lights climb the tree"""
    u = _ss((t - DUSK[0]) / (DUSK[1] - DUSK[0]))
    u = u * (1 - _ss((t - (RG.T_LIP - 0.4)) / 0.7))
    return max(u, _ss((t - (RG.T_POP + 1.1)) / 1.6))     # round 13: night only once the pull-out is under way (it fell
                                                          # during the pop's close-up: "왜 다시 어두워진 기분이지?")


def light_at(t):
    """the sky and the sun/moon at film time t"""
    if "sky" not in OB or arg("--fixedLight"): return
    bg, els, sun = OB["sky"]
    u = light_u(t)
    for e in els:
        k = min(SKY_DAY, key=lambda p_: abs(p_ - e.position)); c0, c1 = SKY_DAY[k], SKY_NIGHT[k]
        e.color = tuple(a_ * (1 - u) + b_ * u for a_, b_ in zip(c0, c1)) + (1.0,)
    bg.inputs[1].default_value = DAY["sky"] * (1 - u) + NIGHT["sky"] * u
    if t > RG.T_POP:                                     # round 13: the eye adapts as the night falls at the end (+0.3 EV)
        bpy.context.scene.view_settings.exposure = float(arg("--exposure", -0.3, float)) + 0.3 * _ss((t - (RG.T_POP + 1.1)) / 1.6)
    sun.energy = DAY["sun"] * (1 - u) + NIGHT["sun"] * u; sun.color = tuple(a_ * (1 - u) + b_ * u for a_, b_ in zip(DAY["tint"], NIGHT["tint"]))


def build_ground():
    m = MATS["snow"]
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=128, radius=900.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=0)
    U.obj_from_bm("ground", bm, mats=[m])
    # far hills: low mounds on a ring, with dark pines
    bm = bmesh.new(); pines = bmesh.new()
    for k in range(36):
        a = 2 * math.pi * k / 36 + RNG.uniform(-0.05, 0.05); d = RNG.uniform(420, 620); h = RNG.uniform(25, 70)
        U.sphere(bm, (d * math.cos(a), d * math.sin(a), -h * 0.35), (RNG.uniform(90, 160), RNG.uniform(90, 160), h), segs=(24, 12))
    U.obj_from_bm("hills", bm, mats=[m], smooth=True)
    for k in range(500):
        a = RNG.uniform(0, 2 * math.pi); d = RNG.uniform(110, 400); h = RNG.uniform(5, 13)
        if d < 95 and -0.6 < a < 1.4: continue
        x, y = d * math.cos(a), d * math.sin(a)
        for j in range(3):
            U.cyl(pines, (x, y, h * (0.25 + 0.3 * j)), h * (0.36 - 0.09 * j), 0.0, h * 0.5, segs=7)
    U.obj_from_bm("pines", pines, mats=[MATS["pinefar"]])


def build_village():
    """a little village below, to the west: houses with lit windows (display)"""
    bm = bmesh.new(); roofs = bmesh.new(); win = bmesh.new()
    for k in range(70):
        a = math.radians(RNG.uniform(150, 260)); d = RNG.uniform(60, 240); x, y = d * math.cos(a), d * math.sin(a)
        w, l, h = RNG.uniform(4, 7), RNG.uniform(5, 9), RNG.uniform(3, 5); rot = RNG.uniform(0, math.pi)
        R = Matrix.Rotation(rot, 3, "Z")
        U.box(bm, (x, y, h / 2), (w, l, h), rot=R)
        rf = bmesh.ops.create_cone(roofs, cap_ends=True, segments=4, radius1=max(w, l) * 0.78, radius2=0.0, depth=h * 0.7,
                                   matrix=Matrix.Translation((x, y, h + h * 0.35)) @ (R @ Matrix.Rotation(math.pi / 4, 3, "Z")).to_4x4() @ Matrix.Diagonal((w / max(w, l), l / max(w, l), 1, 1)))
        for j in range(int(RNG.integers(2, 5))):
            side = RNG.choice([-1, 1]); u = RNG.uniform(-0.3, 0.3)
            c = Vector((x, y, h * RNG.uniform(0.35, 0.65))) + R @ Vector((side * (w / 2 + 0.03), u * l, 0))
            U.box(win, tuple(c), (0.08, 0.9, 0.9), rot=R)
    U.obj_from_bm("houses", bm, mats=[MATS["house"]]); U.obj_from_bm("roofs", roofs, mats=[MATS["snow"]])
    U.obj_from_bm("windows", win, mats=[MATS["window"]])


# ------------------------------------------------------------------------------------------------ the tree
def helix_heights():
    """for every angle round the tree, the heights (and radii) where the slide's floor passes it: the spiral and the
    run-out until it is clear of the boughs (9 Dec: the groove used to stop where the spiral ends, so the run-out
    threaded the bottom tier and a bough crossed the face on the last note)"""
    P = RG.P; r = np.hypot(P[:, 0], P[:, 1]); n = int(np.argmax(r > SV.R_BOT + 2.5)) or len(P); P, r = P[:n], r[:n]
    # round 8 (director: boughs poking over the slide at the start): the groove also follows the pre-roll extension
    ext = np.array([RG.at(s_)[0] for s_ in np.arange(-2.0, 0.0, SV.DS * 5)])
    P = np.concatenate([ext, P]); r = np.hypot(P[:, 0], P[:, 1])
    phi_u = np.unwrap(np.arctan2(P[:, 1], P[:, 0])); return phi_u, P[:, 2], r


def mesh_from(name, V, Fc, mat):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], Fc.tolist()); me.update()
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); U.collection().objects.link(ob); return ob


def build_tree():
    """a stylised spruce: a cone of drooping tiers (a sawtooth in radius) that bulges out between the spiral's loops,
    with a groove where the trough runs, so the slide looks wound INTO the tree (display; the groove clears the trough,
    the sled, the mochi, the cane and the crooks)"""
    NA, DZ = 220, 0.08
    z_hi = Z_TOP + 2.6; zs = np.arange(0.0, z_hi, DZ); ph = np.linspace(0, 2 * np.pi, NA, endpoint=False)
    phi_u, zc, rc = helix_heights()
    cone = np.array([track_R(z) for z in zs]) + 0.7
    cone = np.where(zs > Z_TOP, (SV.R_TOP + 0.7) * np.clip((z_hi - zs) / (z_hi - Z_TOP), 0, 1) ** 1.1, cone)
    TIER = 1.7; u = ((zs - 0.3) / TIER) % 1.0                          # 0 at a tier's top, 1 at its drooping edge
    saw = 0.70 + 0.30 * u ** 1.6
    Rg = np.zeros((len(zs), NA))
    rng = np.random.default_rng(3); JAG = float(arg("--jag", 0.02, float))   # round 7: the accordion pleats, softened (v6: 0.06 read as folded paper)
    jag = 1 + JAG * (np.arange(NA) % 2) + JAG * 0.5 * rng.standard_normal(NA)
    for j, a in enumerate(ph):
        r = cone * saw * jag[j]
        # the groove: near every pass of the spiral at this angle
        k = np.arange(-1, 12); tgt = a + 2 * np.pi * k; ok = (tgt >= phi_u[0]) & (tgt <= phi_u[-1])
        for zh, rh in zip(np.interp(tgt[ok], phi_u, zc), np.interp(tgt[ok], phi_u, rc)):
            Rin = rh - RG.ARM_Y + 0.05                                   # room for the baubles and their swings
            w = np.clip(np.minimum((zs - (zh - 0.55)) / 0.45, ((zh + 2.3) - zs) / 0.6), 0, 1)   # 1 inside the band
            w = w * w * (3 - 2 * w)
            r = np.minimum(r, Rin * w + r * (1 - w))
        Rg[:, j] = np.maximum(r, 0.3)
    Rg[-1, :] = 0.0
    X = Rg * np.cos(ph)[None]; Y = Rg * np.sin(ph)[None]; Z = np.repeat(zs[:, None], NA, 1)
    # the drooping edge: tips hang a little (every other column)
    Z = Z - 0.18 * (u[:, None] ** 4) * ((np.arange(NA)[None] % 2) if JAG >= 0.03 else 0.6)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    ii, jj = np.meshgrid(np.arange(len(zs) - 1), np.arange(NA), indexing="ij")
    a0 = ii * NA + jj; a1 = ii * NA + (jj + 1) % NA
    Fc = np.stack([a0, a1, a1 + NA, a0 + NA], -1).reshape(-1, 4)
    OB["tree"] = mesh_from("tree", V, Fc, MATS["pine"])
    if arg("--treeSmooth", "1") == "1": OB["tree"].data.shade_smooth()
    OB["tree_R"] = (zs, ph, Rg)
    # fairy lights: small octahedra on the surface
    n = int(arg("--nfairy", 2500, int)); zi = rng.integers(2, len(zs) - 3, n); jj_ = rng.integers(0, NA, n)
    FMODE = arg("--fairyMode", "lux")    # round 6 (director: the white diamonds aren't pretty): orig | off | few (a third, small,
                                          # round, warm and dim until the cascade)
    rr = Rg[zi, jj_] + 0.03; pos = np.stack([rr * np.cos(ph[jj_]), rr * np.sin(ph[jj_]), zs[zi] - 0.05], 1)
    ok = rr > 0.5; pos = pos[ok]
    if arg("--runLights", "1") == "1": pos = np.concatenate([pos, runout_bulbs()])
    o = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float) * 0.05
    f = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
    if FMODE == "orig":
        V = (pos[:, None, :] + o[None]).reshape(-1, 3); Fc = (f[None] + 6 * np.arange(len(pos))[:, None, None]).reshape(-1, 3)
        OB["fairy"] = mesh_from("fairy", V, Fc, MATS["fairy"])
    elif FMODE == "lux":                  # round 10: all 2500 back, as small glass bulbs -- a bright core fading to the
        nv = len(ROUND_V)                 # rim, warm white to amber per bulb, each its own brightness and slow twinkle
        V = (pos[:, None, :] + ROUND_V[None] * 0.035).reshape(-1, 3); Fc = (ROUND_F[None] + nv * np.arange(len(pos))[:, None, None]).reshape(-1, 3)
        ob_ = mesh_from("fairy", V, Fc, lux_mat()); ob_.data.shade_smooth(); me_ = ob_.data
        r1 = rng.random(len(pos)); r2 = rng.random(len(pos))
        a1 = me_.attributes.new("hue", "FLOAT", "POINT"); a2 = me_.attributes.new("ph", "FLOAT", "POINT")
        a1.data.foreach_set("value", np.repeat(r1, nv).tolist()); a2.data.foreach_set("value", np.repeat(r2, nv).tolist())
        if hasattr(ob_, "visible_shadow"): ob_.visible_shadow = False
        OB["fairy"] = ob_
    elif FMODE == "few":
        ps = pos[::3]; nv = len(ROUND_V)
        V = (ps[:, None, :] + ROUND_V[None] * 0.028).reshape(-1, 3); Fc = (ROUND_F[None] + nv * np.arange(len(ps))[:, None, None]).reshape(-1, 3)
        ob_ = mesh_from("fairy", V, Fc, MATS["fairy"]); ob_.data.shade_smooth(); OB["fairy"] = ob_
    # the cascade's bulbs: round too (round 6)
    nv = len(ROUND_V); o_big = ROUND_V * 0.05; Fc = (ROUND_F[None] + nv * np.arange(len(pos))[:, None, None]).reshape(-1, 3)
    # the finale's lights (9 Dec panel): bigger warm bulbs at the same places, dark until a wave runs down the tree
    # from the pop (CASCADE); each keeps its own twinkle. Per-vertex attributes: the bulb's height, a phase.
    ob = mesh_from("fairy_big", (pos[:, None, :] + o_big[None] * float(arg("--bigBulb", 3.4, float))).reshape(-1, 3), Fc, cascade_mat())
    me = ob.data; zl = me.attributes.new("zl", "FLOAT", "POINT"); phs = me.attributes.new("ph", "FLOAT", "POINT"); me.shade_smooth()
    zl.data.foreach_set("value", np.repeat(pos[:, 2], nv).tolist()); phs.data.foreach_set("value", np.repeat(rng.random(len(pos)), nv).tolist())
    if hasattr(ob, "visible_shadow"): ob.visible_shadow = False
    OB["fairy_big"] = ob
    bm = bmesh.new(); U.cyl(bm, (0, 0, 1.2), 1.0, 0.8, 2.4, segs=16); U.obj_from_bm("trunk", bm, mats=[MATS["bark"]])


def runout_bulbs(s0=326.0, step=0.33, sag=0.13, span=1.1):         # v24: 0.22 -> 0.33 m (2/3; "전구가 너무 많은가?")
    """round 17b (director: "전구들을 그쪽에도 이어붙여서 대장뷰를 살짝 가려주는"): the tree's fairy lights carried on down
    the run-out and the kicker -- a garland draped along both outer walls (sagging between hooks on the rim every span
    m), the same bulbs (they twinkle, and the cascade lights them first: they sit lowest)"""
    out = []; L = len(RG.P) * SV.DS
    for s_ in np.arange(s0, L - 0.05, step):
        i = min(int(s_ / SV.DS), len(RG.P) - 1); p, t = RG.P[i], RG.T[i] / np.linalg.norm(RG.T[i])
        up = np.array([0, 0, 1.0]) - t[2] * t; up /= np.linalg.norm(up); lf = np.cross(up, t); C = p + up * RG.RT
        fr = (s_ - s0) / span % 1.0; d = sag * math.sin(math.pi * fr) ** 2
        for sd in (-1, 1):
            a = math.asin(min(d / (RG.RT + 0.05), 0.9))           # down the outer wall's curve by the sag
            out.append(C + lf * sd * (RG.RT + 0.05) * math.cos(a) - up * (RG.RT + 0.05) * math.sin(a))
    return np.array(out)


CASCADE = RG.CASCADE                       # from the pop, after the pause (rig.py)


def lux_mat():
    """round 10: a small glass bulb -- emission = colour(hue) x strength(ph) x twinkle(ph, time) x facing^1.5 (a hot core,
    a soft rim); the compositor's bloom adds the halo"""
    m = bpy.data.materials.new("fairy_lux"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); em = N.new("ShaderNodeEmission")
    hue = N.new("ShaderNodeAttribute"); hue.attribute_name = "hue"; ph = N.new("ShaderNodeAttribute"); ph.attribute_name = "ph"
    tm = N.new("ShaderNodeValue"); tm.name = "time"; lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    ramp = N.new("ShaderNodeValToRGB"); el = ramp.color_ramp.elements
    el[0].position = 0.0; el[0].color = (1.0, 0.86, 0.64, 1); el[1].position = 1.0; el[1].color = (1.0, 0.56, 0.18, 1)
    Lk(hue.outputs["Fac"], ramp.inputs[0]); Lk(ramp.outputs[0], em.inputs["Color"])
    def M(op, a, b):
        n = N.new("ShaderNodeMath"); n.operation = op
        for k_, x in enumerate((a, b)):
            if isinstance(x, (int, float)): n.inputs[k_].default_value = x
            else: Lk(x, n.inputs[k_])
        return n.outputs[0]
    face = M("POWER", M("SUBTRACT", 1.0, lw.outputs["Facing"]), 1.5)
    tw = M("ADD", M("MULTIPLY", M("SINE", M("MULTIPLY", M("ADD", M("MULTIPLY", ph.outputs["Fac"], 7.0), M("MULTIPLY", tm.outputs[0], M("ADD", 0.6, ph.outputs["Fac"]))), 2 * math.pi), 0), 0.22), 0.78)
    stren = M("MULTIPLY", M("ADD", 0.55, M("MULTIPLY", ph.outputs["Fac"], 0.9)), float(arg("--fairy", 2.5, float)) * 2.2)
    Lk(M("MULTIPLY", M("MULTIPLY", stren, tw), M("ADD", 0.25, face)), em.inputs["Strength"]); Lk(em.outputs[0], out.inputs["Surface"])
    return m


def cascade_mat():
    """emission x lit, over transparent: lit = (bulb height - wave) / 0.6, clamped; twinkle 0.7..1.0 per bulb"""
    m = bpy.data.materials.new("fairy_big"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); mix = N.new("ShaderNodeMixShader"); tr = N.new("ShaderNodeBsdfTransparent")
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.62, 0.26, 1)
    zl = N.new("ShaderNodeAttribute"); zl.attribute_name = "zl"; ph = N.new("ShaderNodeAttribute"); ph.attribute_name = "ph"
    wave = N.new("ShaderNodeValue"); wave.name = "wave"; tm = N.new("ShaderNodeValue"); tm.name = "time"
    def M(op, a, b, clamp=False):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for k_, x in enumerate((a, b)):
            if isinstance(x, (int, float)): n.inputs[k_].default_value = x
            else: Lk(x, n.inputs[k_])
        return n.outputs[0]
    lit = M("MULTIPLY", M("SUBTRACT", wave.outputs[0], zl.outputs["Fac"]), 1 / 0.6, clamp=True)   # round 8: lit BELOW the wave
    tw = M("ADD", M("MULTIPLY", M("SINE", M("MULTIPLY", M("ADD", ph.outputs["Fac"], tm.outputs[0]), 2 * math.pi), 0), 0.15), 0.85)
    Lk(M("MULTIPLY", M("MULTIPLY", lit, tw), float(arg("--bigE", 22.0, float))), em.inputs["Strength"])
    Lk(lit, mix.inputs["Fac"]); Lk(tr.outputs[0], mix.inputs[1]); Lk(em.outputs[0], mix.inputs[2]); Lk(mix.outputs[0], out.inputs["Surface"])
    return m


def wave_z(t):
    """round 8: the lights' wave height -- below the ground before the cascade, then UP the tree to its top (ease
    in-out: it starts with the camera's pull-out and reaches the star as the star enters the frame)"""
    z0 = Z_TOP + 2.8
    if t < CASCADE[0]: return -2.0
    u = min((t - CASCADE[0]) / (CASCADE[1] - CASCADE[0]), 1.0); u = u * u * (3 - 2 * u); return -1.0 + (z0 + 1.6) * u


def cascade(t):
    if "fairy_big" not in OB: return
    nt = OB["fairy_big"].active_material.node_tree
    nt.nodes["wave"].outputs[0].default_value = wave_z(t)
    nt.nodes["time"].outputs[0].default_value = t * 0.9
    fo = OB.get("fairy")
    if fo is not None and fo.active_material and "time" in fo.active_material.node_tree.nodes:
        fo.active_material.node_tree.nodes["time"].outputs[0].default_value = t
    finale(t)


_TW = np.linspace(RG.CASCADE[0], RG.CASCADE[1] + 0.01, 400)
def wave_cross(z):
    """the time the climbing wave passes height z"""
    w = np.array([wave_z(x) for x in _TW]); k = int(np.argmax(w >= z)); return _TW[k] if w[k] >= z else 1e9


FW_N = 360


LANTERN_RIDE = float(arg("--lantern", 20.0, float))
HAT_SEAT = float(arg("--hatSeat", 0.93, float))
CANE_TUBE = arg("--caneTube", "1") == "1"             # final 2: the smooth swept hook (0 = the old joined segments)
BRIM_ROUND = float(arg("--brimRound", 0.45, float))   # final 2: the rolled, rounded brim (director)
POM3D = arg("--pom3d", "1") == "1"; POM3D_CORE, POM3D_RIM = float(arg("--pomCore", 4.5, float)), float(arg("--pomRim", 0.05, float))   # final 2: pom "C"
POM3D_BLEND, POM3D_POW = float(arg("--pomBlend", 0.75, float)), float(arg("--pomPow", 0.8, float))       # 0 = the original (sharp) brim; 0.45 = a rounded fur cuff
POP_LANTERN_UP, POP_LANTERN_E = float(arg("--popLanternUp", 1.1, float)), float(arg("--popLanternE", 12.0, float))
POP_LANTERN_FWD = float(arg("--popLanternFwd", 0.60, float))
SIGN3D = arg("--sign3d", "1") == "1"
SIGN_T0 = 45.55 - RG.PRE                    # story time (film 45.55 s: just after the lights reach the star)
SIGN_TEXT = "Make a wish."


SIGN_SCALE = 1.5                                                         # v25: 1.5x ("팻말들이 작은 기분")
# v24: (text, height / z_top, deg round, delay s); v30: the order swapped -- "Happy Christmas" on top, then "Make a wish."
SIGNS = [("Happy Christmas", 0.57, 0.0, 0.0), ("Make a wish", 0.425, 0.0, 0.6)] if arg("--signs", "2") == "2" \
    else [("Make a wish.", 0.50, 0.0, 0.0)]


def build_sign():
    OB["signs"] = []
    for txt, hf, dg, dl in SIGNS: _build_one_sign(txt, hf, dg, dl)


def _build_one_sign(SIGN_TEXT, hf, dg, delay):
    """v23 (director: the 2D "Make a wish." board read as stuck on -- "영상이랑 톤이 다른데"): a REAL board hung on the
    tree's middle -- cream, a snow cap, two gold cords to a red bow on the boughs, raised dark-red letters (Fredoka, the
    captions' font); lit by the scene (the bulbs, a small warm lamp in front so it reads at night), it drops in and
    swings on its hook (sign_update)"""
    zt = RG.RJ["z_top"]; hz = hf * zt
    pe = CAM.pose(RG.T_END)[0]; dirc = pe - np.array([0, 0, hz]); dirc[2] = 0; dirc /= np.linalg.norm(dirc)
    ca, sa = math.cos(math.radians(dg)), math.sin(math.radians(dg)); dirc = np.array([ca * dirc[0] - sa * dirc[1], sa * dirc[0] + ca * dirc[1], 0.0])
    nl_ = SIGN_TEXT.count("\n") + 1; span = (2.3 + 3.1 + 1.55 * (nl_ - 1) + 0.3) * SIGN_SCALE   # the board's reach below
    r_ = 0.0                                                   # v25: OUTSIDE the foliage and the slide over the whole board
    for z_ in np.linspace(hz - span, hz, 12):                  # (the lower board sank into the wider boughs)
        rr = CAM.track_R(z_) + 0.7
        for _ in range(3): rr = CAM.tree_R(np.array([dirc[0] * rr, dirc[1] * rr, z_])) or rr
        r_ = max(r_, rr, CAM.track_R(z_) + RG.RT + 0.4)
    hook = np.array([dirc[0], dirc[1], 0.0]) * (r_ + 0.35) + np.array([0, 0, hz])
    piv = bpy.data.objects.new("sign_pivot", None); U.collection().objects.link(piv); piv.location = tuple(hook)
    piv.scale = (SIGN_SCALE,) * 3
    piv.rotation_mode = "XYZ"; piv.rotation_euler = (0, 0, math.atan2(dirc[1], dirc[0]) + math.pi / 2)   # local -Y faces out
    nl = SIGN_TEXT.count("\n") + 1; ln = max(len(x) for x in SIGN_TEXT.split("\n"))
    BW, BH, TH, CORD = max(8.4, 0.43 * ln * 1.45 + 2.2), 3.1 + 1.55 * (nl - 1), 0.24, 2.3
    cream = U.principled("signcream", base=(0.93, 0.86, 0.72), rough=0.55); edge = U.principled("signedge", base=(0.55, 0.40, 0.24), rough=0.6)
    ink = U.principled("signink", base=(0.42, 0.03, 0.07), rough=0.45); bow = U.principled("signbow", base=(0.62, 0.04, 0.07), rough=0.4, coat=0.5)
    cordm = U.principled("signcord", base=(0.75, 0.55, 0.22), rough=0.35, metal=0.6)
    parts = []
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(BW, TH, BH), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, -CORD - BH / 2), verts=bm.verts)
    o = U.obj_from_bm("sign_board", bm, mats=[cream]); md = o.modifiers.new("bev", "BEVEL"); md.width = 0.22; md.segments = 5; parts.append(o)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(BW + 0.16, TH * 0.8, BH + 0.16), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0.04, -CORD - BH / 2), verts=bm.verts)
    o = U.obj_from_bm("sign_rim", bm, mats=[edge]); md = o.modifiers.new("bev", "BEVEL"); md.width = 0.26; md.segments = 5; parts.append(o)
    bm = bmesh.new(); rs = np.random.default_rng(4); x = -BW / 2 + 0.2          # the snow cap
    while x < BW / 2 - 0.15:
        rr = rs.uniform(0.28, 0.42); U.sphere(bm, (x, rs.uniform(-0.05, 0.05), -CORD + 0.02), (rr, rr * 0.9, rr * 0.7), segs=(12, 6)); x += rr * 1.3
    parts.append(U.obj_from_bm("sign_snow", bm, mats=[MATS["snow"]], smooth=True))
    bm = bmesh.new()                                                           # the cords and the bow
    for sx in (-1, 1):
        a_ = Vector((0, 0, 0)); b_ = Vector((sx * (BW / 2 - 0.6), 0, -CORD + 0.1)); d_ = b_ - a_
        U.cyl(bm, tuple((a_ + b_) / 2), 0.035, 0.035, d_.length, segs=8, rot=d_.to_track_quat("Z", "Y").to_matrix())
    parts.append(U.obj_from_bm("sign_cords", bm, mats=[cordm], smooth=True))
    if delay == 0:                                     # v27: only the top board has the bow (the lower one's bow sat
        bm = bmesh.new()                               # under "Make a wish." -- director: "없어도 될 것 같아요")
        for sx in (-1, 1): U.sphere(bm, (sx * 0.42, -0.05, 0.0), (0.45, 0.16, 0.30), segs=(14, 7))
        U.sphere(bm, (0, -0.1, 0), (0.17, 0.17, 0.17), segs=(12, 6))
        parts.append(U.obj_from_bm("sign_bow", bm, mats=[bow], smooth=True))
    cu = bpy.data.curves.new("sign_text", "FONT"); cu.body = SIGN_TEXT                               # raised letters
    ff = os.path.join(HERE, "fonts/Fredoka[wdth,wght].ttf")
    if os.path.exists(ff): cu.font = bpy.data.fonts.load(ff)
    cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = 1.45; cu.extrude = 0.04; cu.bevel_depth = 0.045   # bold
    tx = bpy.data.objects.new("sign_text", cu); U.collection().objects.link(tx); cu.materials.append(ink)
    tx.rotation_euler = (math.pi / 2, 0, 0); tx.location = (0, -TH / 2 - 0.035, -CORD - BH / 2 - 0.05); parts.append(tx)
    swing = bpy.data.objects.new("sign_swing", None); U.collection().objects.link(swing); swing.parent = piv
    swing.rotation_mode = "XYZ"                                                # v30: the whole board swings as ONE piece
    for o in parts: o.parent = swing                                           # (the text used to turn on its own axis)
    L = bpy.data.lights.new("sign_lamp", "POINT"); L.energy = float(arg("--signLamp", 900.0, float)) * SIGN_SCALE ** 2; L.color = (1.0, 0.78, 0.5)
    L.shadow_soft_size = 1.5; lo = bpy.data.objects.new("sign_lamp", L); U.collection().objects.link(lo)
    lo.parent = swing; lo.location = (0, -4.5, -CORD - BH / 2 + 0.8)
    if hasattr(lo, "visible_shadow"): pass
    OB["signs"].append((swing, parts + [lo], delay))


def sign_update(t):
    for swing, parts, dl in OB.get("signs", []): _sign_update_one(t - dl, parts, swing)


def _sign_update_one(t, parts, swing):
    u = t - SIGN_T0; vis = u >= 0
    for o in parts: o.hide_render = not vis
    if not vis: return
    drop = 1.6 * (1 - min(u / 0.28, 1.0)) ** 2                               # it drops in and swings on its hook
    th = math.radians(16.0) * math.exp(-u / 0.45) * math.cos(2 * math.pi * u / 0.85)
    swing.location = (0, 0, drop); swing.rotation_euler = (0, th, 0)
    return
    for o in parts: o.hide_render = not vis
    if not vis: return
    drop = 1.6 * (1 - min(u / 0.28, 1.0)) ** 2                               # it drops in and swings on its hook
    th = math.radians(16.0) * math.exp(-u / 0.45) * math.cos(2 * math.pi * u / 0.85)
    for o in parts:
        if "base_loc" not in o: o["base_loc"] = tuple(o.location)
        b_ = Vector(o["base_loc"]); o.location = Matrix.Rotation(th, 3, "Y") @ (b_ + Vector((0, 0, drop)))
        if o.name.startswith("sign_text"): o.rotation_euler = (math.pi / 2, -th, 0)
        elif o.type != "LIGHT": o.rotation_euler = (0, th, 0)


def build_finale():
    """round 8 (director: "마지막에 전구가 켜지는 임팩트보다 더 화려한걸"): the star's flare (a big 8-ray glint) and the golden
    willow firework (4 emissive spark meshes: two gold, red, green), rebuilt per frame"""
    bm = bmesh.new(); c = bm.verts.new((0, 0, 0)); pts = []
    for j in range(32):
        a = math.pi * j / 16; rr = (1.0 if j % 4 == 0 else 0.55 if j % 4 == 2 else 0.06)
        pts.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), 0)))
    for j in range(32): bm.faces.new([c, pts[j], pts[(j + 1) % 32]])
    o = U.obj_from_bm("star_flare", bm, mats=[emit("flare", (1.0, 0.86, 0.55), 30.0)]); o.rotation_mode = "QUATERNION"; o.hide_render = True
    if hasattr(o, "visible_shadow"): o.visible_shadow = False
    OB["flare"] = o; OB["fw"] = []
    for nm, col, E in (("fw_gold", (1.0, 0.62, 0.18), 12.0), ("fw_red", (1.0, 0.16, 0.12), 14.0), ("fw_green", (0.25, 1.0, 0.35), 12.0), ("fw_gold2", (1.0, 0.85, 0.45), 12.0)):
        ob = bpy.data.objects.new(nm, bpy.data.meshes.new(nm)); U.collection().objects.link(ob); ob.data.materials.append(emit(nm, col, E))
        ob.hide_render = True
        if hasattr(ob, "visible_shadow"): ob.visible_shadow = False
        OB["fw"].append(ob)


def _willow(age, sd, n):
    """spark positions (n, k trail, 3) relative to the burst point and their sizes: thrown out mostly sideways, slowed
    by drag (tau 0.55 s), drooping under gravity; each spark trails 4 earlier copies, smaller"""
    rng = np.random.default_rng(sd); a = rng.uniform(0, 2 * np.pi, n); el = rng.uniform(-0.75, 0.08, n)
    spd = rng.uniform(26.0, 40.0, n); d = np.stack([np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)], 1)
    out = []
    for k, lag in enumerate((0.0, 0.05, 0.10, 0.15, 0.20, 0.25)):
        tt = max(age - lag, 0.0); tau = 0.65
        p = d * (spd * tau * (1 - math.exp(-tt / tau)))[:, None] + np.array([0, 0, -5.0 * tt * tt]); out.append(p)
    life = rng.uniform(2.0, 2.8, n); sz = 0.55 * np.clip(1 - (age / life) ** 2, 0, 1) * (0.7 + 0.6 * (rng.random(n) < 0.15))
    sz = sz * (0.75 + 0.25 * np.sin(2 * np.pi * (age * rng.uniform(5, 9, n) + rng.random(n))))       # twinkle
    return np.stack(out, 1), sz


def finale(t):
    if "flare" not in OB: return
    star_c = Vector((0, 0, Z_TOP + 3.6)); cam = Vector(tuple(CAM.pose(t)[0]))
    f = OB["flare"]; age = t - RG.T_BURST
    f.hide_render = age < 0 or not arg("--fireworks")                   # round 10: the ray flare goes with them
    if age >= 0:
        sc = 15.0 * min(1.0, age / 0.10) * (0.55 + 0.45 * math.exp(-age / 0.35)) * (1 + 0.04 * math.sin(2 * math.pi * 3 * age))
        f.location = star_c + (cam - star_c).normalized() * 1.5; f.scale = (sc, sc, sc)
        f.rotation_quaternion = (cam - star_c).to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), 0.3 + 0.25 * age)
    bursts = [(RG.T_BURST, 21, [0]), (RG.T_BURST2, 22, [1, 2, 3])] if arg("--fireworks") else []   # round 10: off ("유치함")
    for j, ob in enumerate(OB["fw"]):
        VV, FF = [], []; base = 0
        for tb, sd, objs in bursts:
            if j not in objs or not (0 <= t - tb < 3.0): continue
            n = FW_N if len(objs) == 1 else FW_N // 3
            P, sz = _willow(t - tb, sd + 7 * j, n); nv = len(ROUND_V)
            for k in range(P.shape[1]):
                s_k = sz * (1.0, 0.82, 0.66, 0.52, 0.40, 0.30)[k]
                VV.append((np.array(star_c)[None, None] + P[:, k, None, :] + ROUND_V[None] * s_k[:, None, None]).reshape(-1, 3))
                FF.append((ROUND_F[None] + base + nv * np.arange(n)[:, None, None]).reshape(-1, 3)); base += nv * n
        ob.hide_render = not VV
        if VV:
            me = ob.data; me.clear_geometry(); me.from_pydata(np.concatenate(VV).tolist(), [], np.concatenate(FF).tolist()); me.update()


def build_star():
    bm = bmesh.new(); n = 5; c = Vector((0, 0, Z_TOP + 3.6)); ro, ri, th = 1.5, 0.62, 0.45
    pts = [c + Vector(((ro if k % 2 == 0 else ri) * math.sin(math.pi * k / n), 0, (ro if k % 2 == 0 else ri) * math.cos(math.pi * k / n))) for k in range(2 * n)]
    f_ = bm.verts.new(tuple(c + Vector((0, -th, 0)))); b_ = bm.verts.new(tuple(c + Vector((0, th, 0))))
    vs = [bm.verts.new(tuple(p)) for p in pts]
    for k in range(2 * n):
        k2 = (k + 1) % (2 * n); bm.faces.new([f_, vs[k], vs[k2]]); bm.faces.new([b_, vs[k2], vs[k]])
    st = U.obj_from_bm("star", bm, mats=[MATS["star"]])
    st.rotation_euler = (0, 0, math.radians(-60)); OB["star"] = st
    bm = bmesh.new(); U.cyl(bm, (0, 0, Z_TOP + 2.0), 0.08, 0.08, 1.6, segs=8); U.obj_from_bm("star_post", bm, mats=[MATS["gold"]])


# ------------------------------------------------------------------------------------------------ the trough
S_SNOWRUN = 338.0                       # round 17: the run-out past the tree's foot (s, m) is snow
SNOWRUN = os.environ.get("SNOWRUN", "0") == "1"   # round 17b (director: the white run-out read as a render error, and
                                                  # its mound doubled the drift): off -- stripes back, lights instead


def sweep_trough():
    """the half-pipe: a semicircular section swept along the centreline (UV: u = metres, v = section fraction),
    the rails on its rims and the crooks + ribbons + baubles on its inner rim"""
    P, Tt = RG.P, RG.T; n_s = 18; step = 10                       # every 0.2 m
    # round 4: the slide starts 1.6 m further back (straight, up its first tangent): the sled waits there and the
    # mochi stands behind it for the opening hop (rig.PRE)
    S_BACK = 1.6; n_b = int(round(S_BACK / (step * SV.DS)))
    idx = [-(n_b - j) * step for j in range(n_b)] + list(range(0, len(P), step)); th = 0.035
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UV"); rows = []
    for i in idx:
        if i < 0: p, t, _ = RG.at(i * SV.DS)
        else: p, t = P[i], Tt[i] / np.linalg.norm(Tt[i])
        up = np.array([0, 0, 1.0]) - t[2] * t; up /= np.linalg.norm(up); lf = np.cross(up, t)
        C = p + up * RG.RT; row = []
        for rad in (RG.RT, RG.RT + th):
            for j in range(n_s + 1):
                a = math.pi * j / n_s                       # 0 = outer (right) rim, pi = inner (left) rim
                q = C - lf * rad * math.cos(a) - up * rad * math.sin(a)
                row.append(bm.verts.new(tuple(q)))
        rows.append(row)
    for r_, (ra, rb) in enumerate(zip(rows, rows[1:])):
        u0, u1 = idx[r_] * SV.DS, idx[r_ + 1] * SV.DS
        stripe_at_lip = RG.JUMPSTYLE == "astra2" and r_ >= len(rows) - 3
        for side, off in ((0, 0), (1, n_s + 1)):
            for j in range(n_s):
                q = [ra[off + j], ra[off + j + 1], rb[off + j + 1], rb[off + j]] if side == 0 else [ra[off + j + 1], ra[off + j], rb[off + j], rb[off + j + 1]]
                f = bm.faces.new(q)
                f.material_index = int(SNOWRUN and u0 >= S_SNOWRUN and not stripe_at_lip)
                for lp, (uu, vv) in zip(f.loops, ((u0, j / n_s), (u0, (j + 1) / n_s), (u1, (j + 1) / n_s), (u1, j / n_s)) if side == 0 else ((u0, (j + 1) / n_s), (u0, j / n_s), (u1, j / n_s), (u1, (j + 1) / n_s))):
                    lp[uv].uv = (uu, vv)
        for j in (0, n_s):                                  # rim caps
            bm.faces.new([ra[j], rb[j], rb[n_s + 1 + j], ra[n_s + 1 + j]])
    # (round 7: no back wall -- director: "시작하는 곳 막힌 것은 뚫어줘. 열린 시작 느낌")
    # round 17: the kicker's open end, seen head-on in the end shots, read as a dark frame (two posts and a bar): the
    # wall's thickness had no face there. Close the wall's edge (inner ring to outer ring) and the U with snow.
    ri, ro = rows[-1][:n_s + 1], rows[-1][n_s + 1:]
    for j in range(n_s):
        fe = bm.faces.new([ri[j], ri[j + 1], ro[j + 1], ro[j]]); fe.material_index = int(SNOWRUN)
    open_kicker = RG.JUMPSTYLE in ("astra", "astra2")
    if open_kicker:
        exit_profile = [v.co.copy() for v in ri]
    elif SNOWRUN:
        ec = bm.faces.new(ri); ec.material_index = 1
    ri0, ro0 = rows[0][:n_s + 1], rows[0][n_s + 1:]                  # the open start: its wall edge closed too (no hole)
    for j in range(n_s):
        bm.faces.new([ri0[j + 1], ri0[j], ro0[j], ro0[j + 1]])
    OB["trough"] = U.obj_from_bm("trough", bm, mats=[MATS["slide"], MATS["snow"]], smooth=True)
    if SNOWRUN:
        # round 17 (director: the striped run-out + kicker curling away from the tree's foot "너무 대장처럼 보이는데"): past the
        # tree the slide is a SNOW channel on a snow berm down to the ground -- the stripes stay on the tree
        # one continuous cross-section per row: left foot .. left rim | right rim .. right foot. Along the run-out the gap
        # between the rims is the trough itself (no face); past the lip the rims sink and the gap is closed, a snow ramp
        # sloping down to the ground in front of the kicker.
        bb = bmesh.new(); rows_ = []
        PROF = [(0.04, 0.0), (0.35, -0.12), (0.8, -0.55), (1.3, -0.88), (1.8, -1.02)]   # (out from the rim, drop as a share
        ss_ = list(range(int((S_SNOWRUN - 6.0) / SV.DS), len(P), 5))                     # of the rim's height above ground);
        t_end = Tt[-1] / np.linalg.norm(Tt[-1]); NR = 6                                   # it starts in the tree's skirt
        if open_kicker:
            # Carry the open channel into the apron. A flat lid at rim height
            # crosses the rider and hides the release from the travelling camera.
            last_channel = [bb.verts.new(co) for co in exit_profile]
        for i in ss_ + [None] * NR:
            if i is not None: p, t, fade, closed = P[i], Tt[i] / np.linalg.norm(Tt[i]), 1.0, False
            else:
                k_ = len(rows_) - len(ss_) + 1; t = t_end * np.array([1, 1, 0]); t /= np.linalg.norm(t)
                p = P[-1] + t * 0.25 * k_; fade = 0.5 * (1 + math.cos(math.pi * k_ / NR)); closed = True
            up = np.array([0, 0, 1.0]) - t[2] * t; up /= np.linalg.norm(up); lf = np.cross(up, t)
            C = p + up * RG.RT if i is not None else np.array([p[0], p[1], (P[-1] + up * RG.RT)[2]])
            hgt = C[2] * fade; row = []
            for sd in (-1, 1):
                prof = PROF[::-1] if sd == -1 else PROF
                for (o_, dz) in prof:
                    q = C + lf * sd * ((RG.RT if not closed else RG.RT * (0.4 + 0.6 * fade)) + o_ * (1 if not closed else 0.6 + 0.4 * fade))
                    q[2] = hgt * (1 + dz)
                    row.append(bb.verts.new(tuple(q)))
            rows_.append((row, closed))
            if closed and open_kicker:
                left, right = row[len(PROF) - 1], row[len(PROF)]
                if not rows_[-2][1]:
                    shoulder = rows_[-2][0]
                    bb.faces.new([shoulder[len(PROF) - 1], last_channel[0], left])
                    bb.faces.new([last_channel[-1], shoulder[len(PROF)], right])
                channel = [left]
                for j in range(1, n_s):
                    angle = math.pi * j / n_s
                    co = left.co.lerp(right.co, 0.5 * (1 - math.cos(angle)))
                    co.z -= RG.RT * fade * math.sin(angle)
                    channel.append(bb.verts.new(co))
                channel.append(right)
                for j in range(n_s):
                    bb.faces.new([last_channel[j], last_channel[j + 1], channel[j + 1], channel[j]])
                last_channel = channel
        n_ = len(PROF)
        for (ra, ca), (rb, cb) in zip(rows_, rows_[1:]):
            for j in range(2 * n_ - 1):
                if j == n_ - 1 and (open_kicker or not (ca and cb)): continue    # the trough's gap
                bb.faces.new([ra[j], ra[j + 1], rb[j + 1], rb[j]])
        bb.faces.new(rows_[0][0])                                                  # the cap at the start (inside the tree)
        sb_ = U.obj_from_bm("snowberm", bb, mats=[MATS["snow"]], smooth=True)
        sb_.visible_shadow = False
        if os.environ.get("WISH_NOSHADOW"):
            for n_ in os.environ["WISH_NOSHADOW"].split(","): bpy.data.objects[n_].visible_shadow = False      # its shadow from the tree's bulbs fell toward the end-shot camera as two dark posts
    # brackets to the trunk side every ~3 m (hidden in the boughs mostly)
    bm = bmesh.new()
    for i in range(0, int(L_SP / SV.DS), int(3.0 / SV.DS)):
        p = P[i]; r = math.hypot(p[0], p[1]); inward = -np.array([p[0], p[1], 0]) / r
        a = p - np.array([0, 0, 0.10]); b = a + inward * 2.2 - np.array([0, 0, 0.6])     # from under the slide's skin
        d = Vector(tuple(b - a)); U.cyl(bm, tuple((a + b) / 2), 0.05, 0.05, d.length, segs=8, rot=d.to_track_quat("Z", "Y").to_matrix())
    U.obj_from_bm("brackets", bm, mats=[MATS["bark"]])


def build_baubles():
    """each bauble: a glass sphere with a cap, on a ribbon from a candy-cane crook planted on the trough's inner rim.
    The ribbon, cap, glass and lamp hang from an empty at the hook (the pendulum's pivot), turned per frame by strike.py"""
    crooks = bmesh.new(); OB["baubles"] = []; OB["pivots"] = []
    for b in BAUBLES:
        c = Vector(b["c"]); pv = Vector(b["pivot"]); r = b["r"]
        p, t, _ = RG.at(b["s"]); t = t / np.linalg.norm(t)
        up = np.array([0, 0, 1.0]) - t[2] * t; up /= np.linalg.norm(up); lf = np.cross(up, t)
        # crook: an arm out of the tree's boughs (at ARM_Y + 0.25, hidden in the foliage) at the pivot's height + 0.10,
        # level over to just past the pivot, then a curl down onto it (a candy cane's crook)
        root = Vector(tuple(p + up * RG.RT + lf * (RG.ARM_Y + 0.25))); root.z = pv.z + 0.10
        end = Vector((pv.x, pv.y, root.z)); dirh = (end - root).normalized(); pts = []
        n_arm = max(2, int((end - root).length / 0.08))
        for k in range(n_arm): pts.append(root + (end - root) * (k / n_arm))
        for k in range(0, 9):                                            # a half-turn crook of radius 0.05, ending on the pivot
            a = math.pi * k / 8; pts.append(end + dirh * 0.05 * math.sin(a) + Vector((0, 0, -0.05 + 0.05 * math.cos(a))))
        pts.append(pv.copy())
        piv = bpy.data.objects.new(f"pivot{b['i']}", None); U.collection().objects.link(piv); piv.location = pv
        piv.rotation_mode = "QUATERNION"; OB["pivots"].append(piv)
        lc = c - pv                                                      # the centre, relative to the pivot (straight below)
        bm = bmesh.new(); U.cyl(bm, (0, 0, lc.z / 2 + r / 2), 0.004, 0.004, -lc.z - r, segs=6)
        ob = U.obj_from_bm(f"ribbon{b['i']}", bm, mats=[MATS["ribbon"]], smooth=True); ob.parent = piv
        bm = bmesh.new(); U.sphere(bm, (0, 0, lc.z + r * 1.04), (r * 0.10,) * 3, segs=(12, 6))      # the crown's knob
        ob = U.obj_from_bm(f"cap{b['i']}", bm, mats=[MATS["gold"]], smooth=True); ob.parent = piv
        bm = bmesh.new(); bell_mesh(bm, r)
        ob = U.obj_from_bm(f"bauble{b['i']}", bm, mats=[mat_bauble(b["i"], b["col"])], smooth=True); ob.parent = piv; ob.location = lc
        if hasattr(ob, "visible_shadow"): ob.visible_shadow = False      # its own lamp shines out through it
        OB["baubles"].append(ob)
        L = bpy.data.lights.new(f"bulb{b['i']}", "POINT"); L.color = (1.0, 0.68, 0.30); L.shadow_soft_size = r * 0.8; L.energy = 0.0
        lo = bpy.data.objects.new(f"bulb{b['i']}", L); U.collection().objects.link(lo); lo.parent = piv; lo.location = lc; OB.setdefault("bulbs", []).append(lo.data)
        if hasattr(lo, "visible_camera"): lo.visible_camera = False
    U.obj_from_bm("crooks", crooks, mats=[MATS["crook"]], smooth=True)


# ------------------------------------------------------------------------------------------------ the sled and the mochi
SLED_LIGHTS = arg("--sledLights", "0") == "1"   # v30: dropped (director: the sled became the hero, not the mochi)
SLED_LIGHTS_T = 26.05                        # v29b (13333, 20/22: the downbeat switch-on was unseen -- the trough hid the
                                             # deck): into the first close shot (film ~26.83), chasing from the near edge
SLED_LIGHT_E = float(arg("--sledLightE", 7.0, float))   # v29b: 9 -> 7 (the jump close-up's grazing edge bloomed)


def build_sled_lights(root):
    """v29 (director: a verse-2 variation; my pick: the sled's rim lights flick on at the verse-2 downbeat): tiny bulbs on
    the deck's edges and the bow's curl, four colours in turn, hidden in verse 1; on, a flicker, on (sled_lights)"""
    cols = [(0.25, 1.0, 0.38), (1.0, 0.66, 0.10), (0.25, 1.0, 0.38), (1.0, 0.86, 0.60)]   # v29b: green, gold, green,
                                                                           # white -- no red (it vanished on the red deck)
    mats = []
    for k, c in enumerate(cols):
        m = bpy.data.materials.new(f"sledbulb{k}"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = c + (1,); em.inputs["Strength"].default_value = 0.0
        out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs[0]); mats.append(m)
    pts = []
    z0 = RG.SLED_H - 0.005 + 0.012
    for x in np.linspace(-0.27, 0.27, 7):                                  # v29b: fewer, bigger (20 at 1.6x), seated
        for y in (-0.172, 0.172): pts.append((x, y, z0 + 0.004))           # on the deck edge
    for y in (-0.08, 0.08): pts.append((-0.315, y, z0 + 0.004))
    for y in (-0.10, 0.0, 0.10, ): pts.append((0.40, y, RG.SLED_H - 0.02 + 0.10 + 0.02))   # the bow's curl, lower
    pts = pts[:20]
    bms = [bmesh.new() for _ in cols]
    for i, p_ in enumerate(pts): U.sphere(bms[i % 4], p_, (0.019, 0.019, 0.019), segs=(10, 6))
    obs = []
    for k, bm_ in enumerate(bms):
        o = U.obj_from_bm(f"sled_bulbs{k}", bm_, mats=[mats[k]], smooth=True); o.parent = root
        if hasattr(o, "visible_shadow"): o.visible_shadow = False
        obs.append(o)
    OB["sled_lights"] = (obs, mats)


def sled_lights(t):
    if "sled_lights" not in OB: return
    obs, mats = OB["sled_lights"]; u = t - SLED_LIGHTS_T
    on = min(1.0, max(u, 0.0) / 0.03) * (1.0 + 0.6 * math.exp(-max(u, 0.0) / 0.12))  # v29b: one clean onset, a bloom pulse
    for k_, o in enumerate(obs): o.hide_render = u < 0.025 * k_                       # a quick chase (4 groups, 0.1 s)
    for k, m in enumerate(mats):
        tw = 0.85 + 0.15 * math.sin(2 * math.pi * (1.3 + 0.37 * k) * t + k)        # a slow twinkle, each colour its own
        m.node_tree.nodes["Emission"].inputs["Strength"].default_value = SLED_LIGHT_E * on * tw


def build_sled():
    root = bpy.data.objects.new("sled", None); U.collection().objects.link(root); root.rotation_mode = "QUATERNION"
    bm = bmesh.new()                                       # deck: a small wooden toboggan with a curled bow
    U.box(bm, (0.0, 0.0, RG.SLED_H - 0.02), (0.62, 0.34, 0.03))
    for k in range(7):
        a = math.pi / 2 * k / 6; x = 0.31 + 0.10 * math.sin(a); z = RG.SLED_H - 0.02 + 0.10 * (1 - math.cos(a))
        U.box(bm, (x, 0, z), (0.035, 0.34, 0.03), rot=Matrix.Rotation(-a, 3, "Y"))
    sl = U.obj_from_bm("sled_deck", bm, mats=[MATS["sledred"]], smooth=False); sl.parent = root
    bm = bmesh.new()
    # round 11 (director: a line poking out of the slide at 17 s): the runners at +-0.15 m sank 2.6 cm into the concave
    # half-pipe (+ the spiral's bend + the wall's facets) and showed through its 3.5 cm wall; moved in to +-0.09 m (~1 cm)
    for y in (-0.09, 0.09):                                 # runners
        U.box(bm, (0.0, y, 0.018), (0.66, 0.022, 0.026))
        for x in (-0.22, 0.0, 0.22): U.box(bm, (x, y, RG.SLED_H / 2), (0.025, 0.02, RG.SLED_H))
    ob = U.obj_from_bm("runners", bm, mats=[MATS["gold"]]); ob.parent = root
    if SLED_LIGHTS: build_sled_lights(root)
    # the rider: CHAR = "mochi" (director, 8 Dec, final: reuse film #10's pink mochi) or "bunny" (the snow bunny
    # look test, kept for reference)
    c = Vector(tuple(RG.MOCHI_C)); r = RG.MOCHI_R
    # round 4: the rider (mochi, cane, paw) hangs from its own empty in the sled frame, so it can hop in (rig.PRE)
    rider = bpy.data.objects.new("rider", None); U.collection().objects.link(rider); rider.parent = root; rider.rotation_mode = "QUATERNION"
    OB["rider"] = rider
    bm = bmesh.new(); U.sphere(bm, (0, 0, 0), BODY, segs=(48, 24))
    mo = U.obj_from_bm("mochi", bm, mats=[MATS["bunny" if CHAR == "bunny" else "mochi"]], smooth=True); mo.parent = rider; mo.location = c
    OB["mochi"] = mo
    OB["root"] = root
    if CHAR == "bunny": return root_rest(root)
    # film #10's Santa hat (joy scene.py, ported): a red cone with a fur brim and pompom, on the crown, tipped back and out
    up = Vector((-0.30, 0.16, 1.0)).normalized(); base = up * (BODY[2] * HAT_SEAT)   # final 2: HAT_SEAT (0.93 -> test 0.99:
                                                                                         # the brim's near edge dipped into the head)
    hat = bmesh.new(); bmesh.ops.create_cone(hat, cap_ends=True, segments=24, radius1=r * 0.62, radius2=0.004, depth=r * 1.05,
                                             matrix=Matrix.Translation((0, 0, r * 0.52)))
    brim = bmesh.new(); bmesh.ops.create_cone(brim, cap_ends=True, segments=28, radius1=r * 0.68, radius2=r * 0.66, depth=r * 0.22, matrix=Matrix.Translation((0, 0, 0.0)))
    # round 4 panel (12/21: a GOLD hat tip, this film's own mark): --tip pom (joy's white pom-pom) | bell (a tiny gold
    # jingle bell, as the ones it strikes) | star (a chunky gold wish-star). Look test; the director picks.
    TIP_KIND = arg("--tip", "pom"); tip_c = (r * 0.18, 0, r * 1.02)
    pom = bmesh.new()
    if TIP_KIND == "bell":
        bm_b = bmesh.new(); bell_mesh(bm_b, r * 0.17 * 1.25, segs=20)
        bmesh.ops.translate(bm_b, verts=bm_b.verts, vec=(tip_c[0], 0, tip_c[2] - r * 0.17 * 0.9)); pom = bm_b
    elif TIP_KIND == "star":
        ro, ri, th = r * 0.27, r * 0.115, r * 0.09; c0 = Vector(tip_c) + Vector((0, 0, r * 0.06))
        pts = [c0 + Vector(((ro if k % 2 == 0 else ri) * math.sin(math.pi * k / 5), 0, (ro if k % 2 == 0 else ri) * math.cos(math.pi * k / 5))) for k in range(10)]
        f_ = pom.verts.new(tuple(c0 + Vector((0, -th, 0)))); b_ = pom.verts.new(tuple(c0 + Vector((0, th, 0)))); vs = [pom.verts.new(tuple(p)) for p in pts]
        for k in range(10):
            k2 = (k + 1) % 10; pom.faces.new([f_, vs[k], vs[k2]]); pom.faces.new([b_, vs[k2], vs[k]])
    else:
        U.sphere(pom, tip_c, (r * 0.17,) * 3, segs=((48, 24) if POM3D else (14, 7)))   # v35: a round outline (it showed facets)
    if TIP_KIND in ("bell", "star") and "tipgold" not in MATS:
        m_ = U.principled("tipgold", base=(1.0, 0.62, 0.16), rough=0.28, metal=1.0); p_ = m_.node_tree.nodes["Principled BSDF"]
        p_.inputs["Emission Color"].default_value = (1.0, 0.50, 0.08, 1); p_.inputs["Emission Strength"].default_value = float(arg("--tipE", 0.35, float))
        MATS["tipgold"] = m_
    hp = bpy.data.objects.new("santa_hat", None); U.collection().objects.link(hp); hp.parent = mo; hp.location = base
    hp.rotation_mode = "QUATERNION"; hp.rotation_quaternion = up.to_track_quat("Z", "Y"); OB["hat"] = hp; OB["hat_rest"] = hp.rotation_quaternion.copy()
    OB["hat_base"] = hp.location.copy()
    POMGLOW = float(arg("--pomglow", 4.0, float))          # round 15 (director: "모자 끝 방울도 빛이 나는 광원으로"): a warm glow
    if POMGLOW > 0 and "pomglow" not in MATS:
        m_ = U.principled("pomglow", base=(1.0, 0.97, 0.90), rough=0.9); p_ = m_.node_tree.nodes["Principled BSDF"]
        p_.inputs["Emission Color"].default_value = (1.0, 0.86, 0.62, 1); p_.inputs["Emission Strength"].default_value = POMGLOW
        if POM3D:                                          # v35 (director: the pom read as a flat 2D disc): a glowing BALL --
            nt = m_.node_tree; N = nt.nodes; Lk = nt.links.new   # a hot core falling off to a warm rim (facing), not clipped
            lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = POM3D_BLEND
            inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; Lk(lw.outputs["Facing"], inv.inputs[1])
            pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = POM3D_POW; Lk(inv.outputs[0], pw.inputs[0])
            mx = N.new("ShaderNodeMapRange"); mx.inputs["To Min"].default_value = POM3D_RIM; mx.inputs["To Max"].default_value = POM3D_CORE
            Lk(pw.outputs[0], mx.inputs["Value"]); Lk(mx.outputs["Result"], p_.inputs["Emission Strength"])
            nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 260.0; nz.inputs["Detail"].default_value = 6.0   # fluff
            bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8; Lk(nz.outputs["Fac"], bp.inputs["Height"]); Lk(bp.outputs["Normal"], p_.inputs["Normal"])
        MATS["pomglow"] = m_
    for nm, bm_, mat in (("hat_cone", hat, "sledred"), ("hat_brim", brim, "fur"), ("hat_pom", pom, "tipgold" if TIP_KIND in ("bell", "star") else ("pomglow" if POMGLOW > 0 else "fur"))):
        o_ = U.obj_from_bm(nm, bm_, mats=[MATS[mat]], smooth=True); o_.parent = hp
        if nm == "hat_brim" and BRIM_ROUND > 0:          # v35 test: a rolled fur cuff -- the brim's edges rounded
            md_ = o_.modifiers.new("round", "BEVEL"); md_.width = r * 0.22 * BRIM_ROUND; md_.segments = 6; md_.limit_method = "ANGLE"
    if POMGLOW > 0:                                        # its light: warm, soft; by default it casts no shadow (the brim's
        L = bpy.data.lights.new("pomlight", "POINT"); L.energy = float(arg("--pomW", 3.0, float)); L.color = (1.0, 0.80, 0.55)
        L.shadow_soft_size = 0.05; lo_ = bpy.data.objects.new("pomlight", L); U.collection().objects.link(lo_); lo_.parent = hp
        lo_.location = (r * 0.18, 0, r * 1.02)                                  # shadow would fall over the eyes)
        if arg("--pomshadow", "0") != "1":
            if hasattr(L, "use_shadow"): L.use_shadow = False
            if hasattr(L, "cycles") and hasattr(L.cycles, "cast_shadow"): L.cycles.cast_shadow = False
        if hasattr(lo_, "visible_camera"): lo_.visible_camera = False
    return root_rest(root)


def root_rest(root):
    # cane: from the grip out to the tip (a straight stick with a hook at the tip end)
    g = Vector(tuple(RG.GRIP)); tp = Vector(tuple(RG.TIP)); d = tp - g
    st = Vector(tuple(RG.SHAFT_TOP)) - g                                        # built about the grip: it turns there (strike.py)
    bm = bmesh.new(); U.cyl(bm, tuple(st / 2), 0.022, 0.022, st.length, segs=14, rot=st.to_track_quat("Z", "Y").to_matrix())
    if CANE_TUBE:                                    # final 2 (director: the hook's "오돌토돌" bumps in close-ups): ONE
        bm.free(); bm = bmesh.new()                  # swept tube from the grip up the shaft and round the hook (parallel-
        g0 = np.array(tuple(g)); stv = np.array(tuple(st))      # transport rings) -- one surface, so no shading seam
        shaft = [stv * u_ for u_ in np.linspace(0.0, 1.0, 25)[:-1]]                            # where the shaft met the hook
        hk = shaft + [np.array(p_) - g0 for p_ in RG.hook_points(73)]   # (the separate cylinder read darker, director)
        T_ = [hk[min(i + 1, len(hk) - 1)] - hk[max(i - 1, 0)] for i in range(len(hk))]   # rings), not 24 joined cylinders
        T_ = [t_ / np.linalg.norm(t_) for t_ in T_]                                       # + joint balls
        n0 = np.cross(T_[0], [0, 1.0, 0]); n0 = n0 / np.linalg.norm(n0) if np.linalg.norm(n0) > 1e-6 else np.cross(T_[0], [1.0, 0, 0])
        rings = []; nrm = n0
        for i, (p_, t_) in enumerate(zip(hk, T_)):
            nrm = nrm - (nrm @ t_) * t_; nrm /= np.linalg.norm(nrm); bnr = np.cross(t_, nrm)
            rings.append([bm.verts.new(tuple(p_ + 0.022 * (math.cos(2 * math.pi * k / 24) * nrm + math.sin(2 * math.pi * k / 24) * bnr))) for k in range(24)])
        for ra, rb in zip(rings, rings[1:]):
            for k in range(24): bm.faces.new([ra[k], ra[(k + 1) % 24], rb[(k + 1) % 24], rb[k]])
        U.sphere(bm, tuple(hk[-1]), (0.022, 0.022, 0.022), segs=(24, 12))                  # the rounded tip
        U.sphere(bm, tuple(hk[0]), (0.022, 0.022, 0.022), segs=(24, 12))                   # the grip end (in the paw)
    else:
        hk = [Vector(tuple(p_)) - g for p_ in RG.hook_points(25)]                    # the candy cane's hook
        for a_, b_ in zip(hk, hk[1:]):
            dd = b_ - a_; U.cyl(bm, tuple((a_ + b_) / 2), 0.022, 0.022, dd.length + 0.004, segs=14, rot=dd.to_track_quat("Z", "Y").to_matrix())
        for p_ in hk[::3] + [hk[-1]]: U.sphere(bm, tuple(p_), (0.022, 0.022, 0.022), segs=(14, 7))
    me = bpy.data.meshes.new("cane"); bm.to_mesh(me); bm.free(); me.shade_smooth()
    cane = bpy.data.objects.new("cane", me); U.collection().objects.link(cane); me.materials.append(MATS["cane"]); cane.parent = OB.get("rider", root)
    cane.location = g; cane.rotation_mode = "QUATERNION"; OB["cane"] = cane
    # DISPLAY (director, 9 Dec: "충돌이 잘 안느껴져 그냥 지나가는것처럼"): the shaft flexes at each hit -- a Simple Deform
    # bend about the grip; its frame: X up the shaft, Y backward (the blow pushes the hook back), so +angle bows it back
    X = st.normalized(); Y = Vector((-1.0, 0, 0)); Y = (Y - X * Y.dot(X)).normalized(); Z = X.cross(Y)
    bo = bpy.data.objects.new("cane_bend", None); U.collection().objects.link(bo); bo.parent = cane
    bo.matrix_parent_inverse = Matrix.Identity(4); bo.location = (0, 0, 0); bo.rotation_mode = "QUATERNION"
    bo.rotation_quaternion = Matrix((X, Y, Z)).transposed().to_quaternion()
    md = cane.modifiers.new("flex", "SIMPLE_DEFORM"); md.deform_method = "BEND"; md.deform_axis = "Z"; md.origin = bo; md.angle = 0.0
    OB["cane_flex"] = md
    # paw
    bm = bmesh.new(); U.sphere(bm, tuple(g), (0.045, 0.045, 0.045), segs=(16, 8))
    paw = U.obj_from_bm("paw", bm, mats=[MATS["bunny" if CHAR == "bunny" else "mochi"]], smooth=True); paw.parent = OB.get("rider", root)
    OB["paw"] = paw
    # a small lantern on the bow (warm key light on the mochi's face; display)
    L = bpy.data.lights.new("lantern", "POINT"); L.energy = LANTERN_RIDE; L.color = (1.0, 0.62, 0.32); L.shadow_soft_size = 0.05   # v27: 6 -> 20 (v28: the ride only)
    lo = bpy.data.objects.new("lantern", L); U.collection().objects.link(lo); lo.parent = root; lo.location = (0.40, -0.13, 0.20)
    bm = bmesh.new(); U.sphere(bm, (0.40, -0.13, 0.20), (0.03, 0.03, 0.04), segs=(36, 18));   # final 2: smooth (it showed facets)
    lg = U.obj_from_bm("lantern_glass", bm, mats=[MATS["lamp"]], smooth=True); lg.parent = root
    OB["lantern"] = (lo, lg)                                   # round 5: off after the kicker (a hot blob over the mouth)
    return root


CHAR = arg("--char", "mochi")
BODY = (0.24, 0.19, 0.165) if CHAR == "bunny" else (0.205, 0.205, 0.19)      # ellipsoid radii (forward, side, up)


def leaf(bm, base, along, side, length=0.21, width=0.08, curl=0.035, n=10):
    """a camellia-like leaf: pointed oval outline, a slight curl across, a crease down the middle"""
    nrm = along.cross(side).normalized(); L, R, mid = [], [], []
    for k in range(n + 1):
        u = k / n; w = width / 2 * math.sin(math.pi * u) ** 0.8 * (1 - 0.25 * u)
        p = base + along * (length * u)
        mid.append(bm.verts.new(tuple(p - nrm * 0.006 * math.sin(math.pi * u))))
        L.append(bm.verts.new(tuple(p + side * w + nrm * curl * (w / (width / 2 + 1e-9)) ** 2 * 0.5)))
        R.append(bm.verts.new(tuple(p - side * w + nrm * curl * (w / (width / 2 + 1e-9)) ** 2 * 0.5)))
    for k in range(n):
        bm.faces.new([mid[k], mid[k + 1], L[k + 1], L[k]]); bm.faces.new([mid[k], R[k], R[k + 1], mid[k + 1]])


def face_mochi(cam_pos, face=None, pop=0.0, blush=1.0, gaze_down=0.0):
    """the rider's face, turned between forward and the camera (display): the bunny's berry eyes, leaf ears, a small
    smile and blush; or the mochi's flat cartoon features"""
    mo = OB["mochi"]; r = RG.MOCHI_R
    Mw = mo.matrix_world; inv = Mw.inverted()
    fwd = (Mw.to_3x3() @ Vector((1, 0, 0))).normalized(); to_cam = (Vector(cam_pos) - Mw.translation).normalized()
    F = Vector(tuple(RG.face_dir(np.array(fwd), np.array(to_cam), 0.0))); F = (inv.to_3x3() @ F).normalized()
    F = (F - Vector((0, 0, F.z * 0.6))).normalized()                   # keep the face fairly level
    # DISPLAY: the face's "up" leans only halfway with the sled's bank (so it reads upright on screen)
    wup = (inv.to_3x3() @ Vector((0, 0, 1))).normalized(); up0 = (Vector((0, 0, 1)) + wup).normalized()
    Up = (up0 - F * F.dot(up0)).normalized(); Rt = Up.cross(F)
    sx, sy, sz = BODY
    def surf(d):
        d = d.normalized(); return d / math.sqrt((d.x / sx) ** 2 + (d.y / sy) ** 2 + (d.z / sz) ** 2)
    def on(x, y, out=0.002):
        d = (F + Rt * (x / r) + Up * (y / r)).normalized(); p = surf(d); return tuple(p + d * out)
    def disc(bm_, x, y, rx, ry=None, n_=20):
        ry = ry or rx; cv = bm_.verts.new(on(x, y)); ring = [bm_.verts.new(on(x + rx * math.cos(2 * math.pi * k / n_), y + ry * math.sin(2 * math.pi * k / n_))) for k in range(n_)]
        for k in range(n_): bm_.faces.new([cv, ring[k], ring[(k + 1) % n_]])
    k9 = r / 0.09
    if CHAR == "bunny":
        ey = bmesh.new()
        for sx_ in (-1, 1):                                                # red berries, set into the snow
            p = Vector(on(sx_ * 0.075, 0.035, -0.006)); U.sphere(ey, tuple(p), (0.024, 0.024, 0.024), segs=(18, 10))
        o = U.obj_from_bm("face_eyes", ey, mats=[MATS["berry"]], smooth=True); o.parent = mo
        mt = bmesh.new()                                                   # a small open smile
        n_ = 14; cv = mt.verts.new(on(0, -0.025)); ring = [mt.verts.new(on(0.020 * math.cos(math.pi + math.pi * k / n_), -0.025 + 0.018 * math.sin(math.pi + math.pi * k / n_))) for k in range(n_ + 1)]
        for k in range(n_): mt.faces.new([cv, ring[k], ring[k + 1]])
        o = U.obj_from_bm("face_mouth", mt, mats=[MATS["mochiface"]], smooth=True); o.parent = mo
        bl = bmesh.new(); disc(bl, -0.115, -0.012, 0.026, 0.017); disc(bl, 0.115, -0.012, 0.026, 0.017)
        o = U.obj_from_bm("blush", bl, mats=[MATS["mochiblush"]], smooth=True); o.parent = mo
        ears = bmesh.new()
        for sx_ in (-1, 1):                                                # leaf ears, set in on top, swept back
            base = surf(Up * 0.9 - F * 0.10 + Rt * (0.38 * sx_)) - (Up * 0.015)
            along = (Up * 0.90 - F * 0.18 + Rt * (0.38 * sx_)).normalized()
            side = along.cross(F).normalized()                              # the leaf's width: its flat face looks forward
            leaf(ears, base, along, side)
        o = U.obj_from_bm("face_ears", ears, mats=[MATS["leaf"]], smooth=True); o.parent = mo
        return
    # the mochi: film #10's (joy) face, ported 1:1 (director, 8 Dec: reuse our own character). Flat sticker decals
    # drawn for r = 9 cm and scaled. FACE 0 = idle smile (dot eyes), 1 = the big laugh (^ ^ arcs + open "D" mouth),
    # 2 = easing back (^ ^ + wide smile). In the film the laugh follows each strike, as in #10 (display).
    fz = 1.0 + pop                                                       # round 4: joy's pop-in (the features only)
    def oj(x, y, out=0.0012): return on(x * k9 * fz, y * k9 * fz, out)
    def dj(bm_, x, y, rx, ry=None, out=0.0012, n_=24):
        ry = rx if ry is None else ry; cv = bm_.verts.new(oj(x, y, out))
        ring = [bm_.verts.new(oj(x + rx * math.cos(2 * math.pi * k / n_), y + ry * math.sin(2 * math.pi * k / n_), out)) for k in range(n_)]
        for k in range(n_): bm_.faces.new([cv, ring[k], ring[(k + 1) % n_]])
    def stroke(bm_, pts, rr=0.0035, out=0.0012):
        dense = [pts[0]]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            m_ = max(1, int(math.hypot(x2 - x1, y2 - y1) / 0.0015))
            dense += [(x1 + (x2 - x1) * i / m_, y1 + (y2 - y1) * i / m_) for i in range(1, m_ + 1)]
        L_, R_ = [], []
        for i, (x, y) in enumerate(dense):
            xa, ya = dense[max(0, i - 1)]; xb, yb = dense[min(len(dense) - 1, i + 1)]
            tl = math.hypot(xb - xa, yb - ya) or 1.0; nx, ny = -(yb - ya) / tl, (xb - xa) / tl
            L_.append(bm_.verts.new(oj(x + nx * rr, y + ny * rr, out))); R_.append(bm_.verts.new(oj(x - nx * rr, y - ny * rr, out)))
        for i in range(len(dense) - 1): bm_.faces.new([L_[i], L_[i + 1], R_[i + 1], R_[i]])
        for (x, y) in pts: dj(bm_, x, y, rr, out=out, n_=12)
    ex, ey, W_ = 0.034, 0.016, 0.0075
    face = int(arg("--face", 1, int)) if face is None else face; bm = bmesh.new()
    if face == 0:
        ey -= 0.013 * gaze_down
        dj(bm, -ex, ey, 0.011); dj(bm, ex, ey, 0.011)
        stroke(bm, [(-0.016, -0.016), (-0.006, -0.022), (0.006, -0.022), (0.016, -0.016)], W_)
    elif face == 1:
        for sx_ in (-1, 1):
            stroke(bm, [(sx_ * ex + 0.013 * math.cos(math.pi * k / 8), ey + 0.003 + 0.011 * math.sin(math.pi * k / 8)) for k in range(9)], W_ * 0.8)
        mo_ = bmesh.new(); NX, NY = 16, 6                                   # the open "D" mouth: one dark patch
        vv = [[mo_.verts.new(oj(-0.032 * (1 - 0.06 * j / NY) + 0.064 * (1 - 0.06 * j / NY) * i / NX,
                                -0.010 - 0.034 * math.sin(math.pi * i / NX) * j / NY, 0.0008)) for i in range(NX + 1)] for j in range(NY + 1)]
        for j in range(NY):
            for i in range(NX):
                q = [vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]]
                if len({id(v) for v in q}) == 4: mo_.faces.new(q)
        bmesh.ops.remove_doubles(mo_, verts=mo_.verts, dist=1e-6)
        o = U.obj_from_bm("face_mouth", mo_, mats=[MATS["mochi"]], smooth=True); o.parent = mo
        stroke(bm, [(-0.034, -0.008), (0.034, -0.008)], W_ * 0.7)
        stroke(bm, [(-0.034 + 0.068 * k / 10, -0.010 - 0.036 * math.sin(math.pi * k / 10)) for k in range(11)], W_ * 0.7)
    else:
        stroke(bm, [(-ex - 0.014, ey - 0.005), (-ex, ey + 0.009), (-ex + 0.014, ey - 0.005)], W_)
        stroke(bm, [(ex - 0.014, ey - 0.005), (ex, ey + 0.009), (ex + 0.014, ey - 0.005)], W_)
        stroke(bm, [(-0.026, -0.012), (-0.012, -0.026), (0.012, -0.026), (0.026, -0.012)], W_)
    o = U.obj_from_bm("face", bm, mats=[MATS["mochiface"]], smooth=True); o.parent = mo
    bl = bmesh.new(); dj(bl, -0.058, -0.008, 0.016 * blush, 0.012 * blush, out=0.0006); dj(bl, 0.058, -0.008, 0.016 * blush, 0.012 * blush, out=0.0006)
    o = U.obj_from_bm("blush", bl, mats=[MATS["mochiblush"]], smooth=True); o.parent = mo


# ------------------------------------------------------------------------------------------------ the ninja helpers
HELPER = arg("--helper", "none")          # "mochi" (two baby mochi, mint + cream) | "bunny" (two snow bunnies) | "none"
HELP_R = 0.11


def _helper_face(bm, r, face, sx=(1.0, 1.0, 1.0), out=0.0012):
    """flat decals on the helper's front (+X), drawn for r = 9 cm like the mochi's. face 0: a determined ninja look
    (dot eyes under slanted brows, a small set mouth); 1: the big laugh (^ ^ and an open D)"""
    k9 = r / 0.09
    def on(x, y, o=out):
        d = Vector((1.0, x * k9 / r, y * k9 / r)); d = Vector((d.x / sx[0], d.y / sx[1], d.z / sx[2])).normalized()
        sc = 1 / math.sqrt((d.x / sx[0]) ** 2 + (d.y / sx[1]) ** 2 + (d.z / sx[2]) ** 2) if False else 1.0
        p_ = Vector((d.x * sx[0], d.y * sx[1], d.z * sx[2])) * r
        return tuple(p_ + d * o)
    def disc(x, y, rr, n_=16):
        cv = bm.verts.new(on(x, y)); ring = [bm.verts.new(on(x + rr * math.cos(2 * math.pi * k / n_), y + rr * math.sin(2 * math.pi * k / n_))) for k in range(n_)]
        for k in range(n_): bm.faces.new([cv, ring[k], ring[(k + 1) % n_]])
    def stroke(pts, rr):
        dense = [pts[0]]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            m_ = max(1, int(math.hypot(x2 - x1, y2 - y1) / 0.002)); dense += [(x1 + (x2 - x1) * i / m_, y1 + (y2 - y1) * i / m_) for i in range(1, m_ + 1)]
        L_, R_ = [], []
        for i, (x, y) in enumerate(dense):
            xa, ya = dense[max(0, i - 1)]; xb, yb = dense[min(len(dense) - 1, i + 1)]
            tl = math.hypot(xb - xa, yb - ya) or 1.0; nx, ny = -(yb - ya) / tl, (xb - xa) / tl
            L_.append(bm.verts.new(on(x + nx * rr, y + ny * rr))); R_.append(bm.verts.new(on(x - nx * rr, y - ny * rr)))
        for i in range(len(dense) - 1): bm.faces.new([L_[i], L_[i + 1], R_[i + 1], R_[i]])
        for (x, y) in pts: disc(x, y, rr, 10)
    ex, ey, W_ = 0.036, 0.012, 0.0085
    if face == 0:
        disc(-ex, ey, 0.012); disc(ex, ey, 0.012)
        stroke([(-ex - 0.016, ey + 0.030), (-ex + 0.014, ey + 0.020)], W_ * 0.8)          # brows down to the middle
        stroke([(ex + 0.016, ey + 0.030), (ex - 0.014, ey + 0.020)], W_ * 0.8)
        stroke([(-0.010, -0.022), (0.010, -0.022)], W_ * 0.8)
    else:
        for s_ in (-1, 1):
            stroke([(s_ * ex + 0.014 * math.cos(math.pi * k / 8), ey + 0.003 + 0.012 * math.sin(math.pi * k / 8)) for k in range(9)], W_ * 0.8)
        stroke([(-0.030, -0.010), (0.030, -0.010)], W_ * 0.7)
        stroke([(-0.030 + 0.060 * k / 10, -0.012 - 0.030 * math.sin(math.pi * k / 10)) for k in range(11)], W_ * 0.7)


def build_helpers():
    """two little ninjas, each: a root (position + stretch along the motion), a body (faces the camera, flips), two
    faces (toggled), a red headband with tails, a tiny candy-cane katana, and a snow puff"""
    OB["helpers"] = []
    if HELPER == "none": return
    cols = [(0.25, 0.80, 0.58), (1.00, 0.72, 0.30)]                    # mint, honey (baby mochi)
    for hid in range(2):
        root = bpy.data.objects.new(f"h{hid}_root", None); U.collection().objects.link(root); root.rotation_mode = "QUATERNION"
        body = bpy.data.objects.new(f"h{hid}_body", None); U.collection().objects.link(body); body.parent = root; body.rotation_mode = "QUATERNION"
        if HELPER == "bunny":
            sx = (0.95, 1.0, 0.88); r = HELP_R * 1.05; mat = MATS["bunny"]
        else:
            sx = (1.0, 1.0, 0.92); r = HELP_R
            mat = U.principled(f"babymochi{hid}", base=cols[hid], rough=0.5, sss=0.12, sss_radius=(1.0, 0.6, 0.6), sss_scale=0.015)
        bm = bmesh.new(); U.sphere(bm, (0, 0, 0), (r * sx[0], r * sx[1], r * sx[2]), segs=(32, 16))
        o = U.obj_from_bm(f"h{hid}_mesh", bm, mats=[mat], smooth=True); o.parent = body
        faces = []
        for fc in (0, 1):
            bm = bmesh.new(); _helper_face(bm, r, fc, sx); o = U.obj_from_bm(f"h{hid}_face{fc}", bm, mats=[MATS["mochiface"]], smooth=True); o.parent = body; faces.append(o)
        bm = bmesh.new()                                                  # blush
        for s_ in (-1, 1):
            c = Vector((0.80, s_ * 0.52, -0.12)).normalized() * r; U.sphere(bm, tuple(c), (0.004, 0.016, 0.011), segs=(10, 6))
        o = U.obj_from_bm(f"h{hid}_blush", bm, mats=[MATS["mochiblush"]], smooth=True); o.parent = body
        if HELPER == "bunny":                                             # leaf ears, berry nose-dot (the v2 look)
            bm = bmesh.new()
            for s_ in (-1, 1):
                base = Vector((-0.15, s_ * 0.35, 0.9)).normalized() * r * 0.95
                along = Vector((-0.25, s_ * 0.35, 0.9)).normalized(); side = along.cross(Vector((1, 0, 0))).normalized()
                leaf(bm, base, along, side, length=0.11, width=0.045, curl=0.018)
            o = U.obj_from_bm(f"h{hid}_ears", bm, mats=[MATS["leaf"]], smooth=True); o.parent = body
        # the ninja headband: a red band round the brow, two tails out the back
        bm = bmesh.new(); zb = r * sx[2] * 0.42; rb = r * math.sqrt(max(0.0, 1 - 0.42 ** 2)) * 1.04
        U.cyl(bm, (0, 0, zb), rb, rb, r * 0.20, segs=32, caps=False)
        for s_, a_ in ((-1, 0.35), (1, -0.25)):
            U.box(bm, (-rb - 0.035, s_ * 0.018, zb - 0.01), (0.07, 0.012, 0.022), rot=Matrix.Rotation(a_, 3, "Y") @ Matrix.Rotation(s_ * 0.5, 3, "Z"))
        o = U.obj_from_bm(f"h{hid}_band", bm, mats=[MATS["sledred"]], smooth=True); o.parent = body
        bm = bmesh.new(); U.cyl(bm, (0, 0, HP.CANE_LEN / 2), 0.008, 0.008, HP.CANE_LEN, segs=10); U.sphere(bm, (0, 0, HP.CANE_LEN), (0.012,) * 3, segs=(10, 6))
        cane = U.obj_from_bm(f"h{hid}_cane", bm, mats=[MATS["cane"]], smooth=True); cane.rotation_mode = "QUATERNION"
        bm = bmesh.new()
        for k in range(9):
            a_ = 2 * math.pi * k / 9; U.sphere(bm, (math.cos(a_) * 0.06, math.sin(a_) * 0.06, 0.03 * math.sin(3 * a_)), (0.035,) * 3, segs=(10, 6))
        puff = U.obj_from_bm(f"h{hid}_puff", bm, mats=[MATS["fur"]], smooth=True)
        OB["helpers"].append(dict(root=root, body=body, faces=faces, cane=cane, puff=puff, strikes=[b for b in BAUBLES if b.get("helper") == hid]))


def pose_helpers(t, cam_pos):
    z = Vector((0, 0, 1))
    for h in OB.get("helpers", []):
        ps = None
        for b in h["strikes"]:
            p_ = HP.pose(t, np.array(b["hX"]), np.array(b["hf"]), np.array(b["htr"]), b["t"])
            if p_ is not None: ps = (p_, b)
        vis = ps is not None and ps[0]["scale"][0] > 1e-3
        for ob in [h["root"], h["body"], h["cane"]] + list(h["body"].children): ob.hide_render = not vis
        h["puff"].hide_render = True
        if ps is None: continue
        p_, b = ps
        if p_["puff"] is not None:                                        # the snow puff: grows and thins out
            c, u = p_["puff"]; u = min(max(u, 0.0), 1.0); h["puff"].hide_render = False
            h["puff"].location = Vector(tuple(c)); h["puff"].scale = (0.6 + 1.4 * u,) * 3 if u < 1 else (0, 0, 0)
            h["puff"].scale = tuple(x * (1 - u) ** 0.5 for x in h["puff"].scale)
        if not vis: continue
        pos = Vector(tuple(p_["pos"])); vel = Vector(tuple(p_["vel"]))
        va = vel.normalized() if vel.length > 1e-6 else z
        qa = va.to_track_quat("Z", "Y"); h["root"].location = pos; h["root"].rotation_quaternion = qa
        along, across = p_["scale"]; h["root"].scale = (across, across, along)
        tc = Vector(tuple(cam_pos)) - pos; tc.z = 0.0; tc.normalize()                         # face the camera, upright
        base = Matrix((tc, z.cross(tc).normalized(), z)).transposed().to_quaternion()
        trv = Vector(tuple(b["htr"])); qs = Quaternion(trv, p_["spin"])
        h["body"].rotation_quaternion = qa.inverted() @ (qs @ base)
        for k, fo in enumerate(h["faces"]): fo.hide_render = k != p_["face"]
        h["cane"].location = Vector(tuple(p_["pos"] + HP.HAND)); h["cane"].rotation_quaternion = Vector(tuple(p_["cane"])).to_track_quat("Z", "Y")
        h["cane"].scale = (min(1.0, along / 0.6),) * 3


# ------------------------------------------------------------------------------------------------ build + shots
def build():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)     # the factory scene's cube, light, camera
    MATS.update(snow=mat_snow(), pine=mat_pine(), pinefar=U.principled("pinefar", base=(0.008, 0.03, 0.022), rough=0.9),
                bark=U.principled("bark", base=(0.10, 0.06, 0.035), rough=0.8), house=U.principled("house", base=(0.25, 0.16, 0.12), rough=0.8),
                window=emit("window", (1.0, 0.62, 0.28), 12.0), fairy=emit("fairy", (1.0, 0.72, 0.40), float(arg("--fairy", 2.5, float))),
                star=emit("star", (1.0, 0.82, 0.45), float(arg("--starE", 2.0, float))), gold=U.principled("gold", base=(0.95, 0.72, 0.32), rough=0.22, metal=1.0),
                slide=mat_stripes("slide", period=0.9, twist=1.0), crook=mat_stripes("crook", period=0.12, twist=0.0), ribbon=U.principled("ribbon", base=(0.75, 0.05, 0.08), rough=0.5),
                sledred=U.principled("sledred", base=(0.60, 0.04, 0.05), rough=0.35, coat=0.6), fur=U.principled("fur", base=(0.93, 0.93, 0.92), rough=0.95),
                mochi=U.principled("mochi", base=(0.96, 0.36, 0.58), rough=0.5, sss=0.12, sss_radius=(1.0, 0.5, 0.5), sss_scale=0.02),
                mochiface=U.principled("mochiface", base=(0.07, 0.04, 0.05), rough=0.75), mochiblush=U.principled("mochiblush", base=(0.85, 0.08, 0.25), rough=0.6),
                cane=mat_stripes("cane", period=0.05, twist=0.0),
                bunny=mat_bunny(), berry=U.principled("berry", base=(0.70, 0.02, 0.04), rough=0.12, coat=1.0),
                leaf=U.principled("leaf", base=(0.03, 0.20, 0.06), rough=0.28, coat=0.6), lamp=emit("lamp", (1.0, 0.62, 0.30), 8.0))
    # the crook / cane stripes need a UV: give them a generated-coords variant instead
    for nm in ("crook", "cane"):
        nt = MATS[nm].node_tree; tc = [n for n in nt.nodes if n.type == "TEX_COORD"][0]; sep = [n for n in nt.nodes if n.type == "SEPRGB" or n.bl_idname == "ShaderNodeSeparateXYZ"][0]
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        mul = [n for n in nt.nodes if n.bl_idname == "ShaderNodeMath" and n.operation == "MULTIPLY"]
        nt.links.new(sep.outputs["Z"], mul[0].inputs[0])
    for fn in (build_sky, build_ground, build_village, build_tree, build_star, sweep_trough, build_baubles):
        t0 = time.time(); fn(); print(f"  {fn.__name__}: {time.time() - t0:.1f} s", flush=True)
    build_helpers(); build_sparkles(); build_drift(); build_finale()
    if SIGN3D: build_sign()
    root = build_sled()
    if FILL_W > 0: build_fill()        # round 6: off by default (director: the lit-only-the-mochi look read as odd)
    return root


def pose_sled(root, t):
    s, v = RG.state(t); o, R = RG.sled_pose(t)
    M = Matrix(R.tolist()); root.location = Vector(tuple(o)); root.rotation_quaternion = M.to_quaternion()
    return s, v, o, R


STRIKE = np.load(os.path.join(HERE, f"out/strike{RG.TAG}.npz"))
T_HIT = STRIKE["t_contact"]
T_SORT = np.sort(T_HIT)


def light_baubles(t):
    """the swing (strike.py, MuJoCo) and, DISPLAY: a struck bauble lights up -- a bright flash at the hit settling to a
    steady glow (its glass and a small warm lamp inside, which lights the slide)"""
    f = max(t, 0.0) * float(STRIKE["FPS"]); f0 = min(int(f), len(STRIKE["quat"]) - 2); a = min(max(f - f0, 0.0), 1.0)
    c0, c1 = Quaternion(STRIKE["cane"][f0]), Quaternion(STRIKE["cane"][f0 + 1]); cq = c0.slerp(c1, a)
    cq = Quaternion(tuple(RG.cane_display(np.array(cq), t, T_SORT))); OB["cane"].rotation_quaternion = cq; OB["cane_q"] = cq
    if "cane_flex" in OB: OB["cane_flex"].angle = cane_flex(t)
    for k, (b, ob, L, pv) in enumerate(zip(BAUBLES, OB["baubles"], OB["bulbs"], OB["pivots"])):
        q0, q1 = Quaternion(STRIKE["quat"][f0, k]), Quaternion(STRIKE["quat"][f0 + 1, k]); pv.rotation_quaternion = q0.slerp(q1, a)
        age = t - T_HIT[k]; on = age >= 0
        # DISPLAY: the bell sparkles at the hit (a bright gold flash, 0.12 s), then keeps a soft warm glow
        flash = (float(arg("--glow", 0.18, float)) + float(arg("--flash", 1.2, float)) * math.exp(-age / 0.12)
                 + float(arg("--spike", 1.6, float)) * math.exp(-age / 0.035)) if on else 0.0   # + the impact's spike (2 frames)
        tw = t - BELL_WAVE[k]                                            # round 8: the finale's wave lights every bell again
        if tw >= 0: flash += 0.9 + 3.0 * math.exp(-tw / 0.22)
        ob.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = flash
        L.energy = float(arg("--bulbW", 8.0, float)) * flash


BELL_WAVE = None                                          # (set in main: when the climbing wave passes each bell)


# ------------------------------------------------------------------------------------------------ the bells' faces
# round 9 (director: "떠있는 종 ... B. 표정 있는 종 ... Mochi Choir 같은 경우에 공을 맞으면 애들이 깜짝깜짝 놀라던 그런 스타일"):
# film #? (choir) grammar on every bell -- waiting: round eyes with a highlight that WATCH the approaching mochi, a
# small smile, its own blinks; the hit: "헉!" -- eyes wide, an "O" mouth, the bell squashes on a 5.5 Hz spring; then
# ^ ^ eyes, a smile and a blush while it swings. Decals on the bell's surface facing the camera (rebuilt per frame, only
# for bells within BF_DIST of the camera), parented to the bell so they swing with it. DISPLAY.
BF_DIST = 12.0
_BELL_Z = np.array([z for _, z in RG.BELL])[::-1]; _BELL_R = np.array([r_ for r_, _ in RG.BELL])[::-1]


def _bell_R(zr):
    return float(np.interp(zr, _BELL_Z, _BELL_R))


def _blink(k, t):
    rng = np.random.default_rng(500 + k); ts = np.cumsum(rng.uniform(1.6, 4.0, 30)) - 1.5
    j = np.searchsorted(ts, t) - 1
    if j < 0: return 0.0
    dt = t - ts[j]; return max(0.0, 1 - abs(dt - 0.06) / 0.06) if dt < 0.12 else 0.0


def bell_faces(t, cam_pos):
    for o_ in [o_ for o_ in bpy.data.objects if o_.name.startswith("bf_")]: U.remove(o_)
    faces_on = bool(arg("--bellface"))                 # round 10: the faces were a miss (dark, hard to notice): off
    cam = Vector(tuple(cam_pos)); mo = OB["mochi"].matrix_world.translation
    for k, (b, ob) in enumerate(zip(BAUBLES, OB["baubles"])):
        age = t - T_HIT[k]; r = b["r"]; rb = r          # rb: the bell's size (the surface); r: the features' scale
        # the squash spring of the hit (display), on the bell object
        sq = 0.20 * math.exp(-age / 0.16) * math.cos(2 * math.pi * 5.5 * age) if 0 <= age < 0.8 else 0.0
        ob.scale = (1 + 0.5 * sq, 1 + 0.5 * sq, 1 - sq)
        W = ob.matrix_world; c = W.translation
        if not faces_on or (c - cam).length > BF_DIST: continue
        Wi = W.inverted(); cl = (Wi.to_3x3() @ (cam - c)); F = Vector((cl.x, cl.y, 0.0))
        if F.length < 1e-6: continue
        F.normalize(); Z = Vector((0, 0, 1)); Rt = Z.cross(F)
        ml = Wi @ mo; look_x = max(-1.0, min(1.0, ml.dot(Rt) / max(ml.length, 1e-6))); look_y = max(-1.0, min(1.0, ml.z / max(ml.length, 1e-6)))
        def on(x, y, out=0.003):
            zr = (-0.12 * rb + y) / rb; R = _bell_R(zr) * rb + out; th = x / max(R, 1e-6)   # lower, on the bell's wide waist
            return tuple(F * (R * math.cos(th)) + Rt * (R * math.sin(th)) + Z * (zr * rb))
        def disc(bm_, x, y, rx, ry=None, out=0.003, n_=20):
            ry = rx if ry is None else ry; cv = bm_.verts.new(on(x, y, out))
            ring = [bm_.verts.new(on(x + rx * math.cos(2 * math.pi * q / n_), y + ry * math.sin(2 * math.pi * q / n_), out)) for q in range(n_)]
            for q in range(n_): bm_.faces.new([cv, ring[q], ring[(q + 1) % n_]])
        def arc(bm_, cx, cy, rad, a0, a1, w, out=0.003, n_=10):
            for q in range(n_):
                a = a0 + (a1 - a0) * q / (n_ - 1); disc(bm_, cx + rad * math.cos(a), cy + rad * math.sin(a), w, out=out, n_=8)
        ink, hl, mouth, blush = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
        ex, ey, my = 0.27 * r, 0.20 * r, -0.16 * r; r0 = r; r = r * 1.35        # features 1.35x (they read as two dots)
        if age < 0:                                           # waiting, watching the mochi come
            bl = _blink(k, t); lx, ly = 0.035 * r * look_x, 0.025 * r * look_y
            for s_ in (-1, 1):
                disc(ink, s_ * ex + lx, ey + ly, 0.075 * r, 0.075 * r * max(0.12, 1 - bl))
                if bl < 0.5: disc(hl, s_ * ex + lx - 0.022 * r, ey + ly + 0.025 * r, 0.024 * r, out=0.004)
            arc(ink, 0, my + 0.05 * r, 0.06 * r, math.radians(200), math.radians(340), 0.012 * r)
        elif age < 0.30:                                      # "헉!"
            e = 1.0 + 0.5 * math.exp(-age / 0.10)
            for s_ in (-1, 1):
                disc(ink, s_ * ex, ey + 0.01 * r, 0.085 * r * e); disc(hl, s_ * ex - 0.03 * r, ey + 0.04 * r, 0.03 * r, out=0.004)
            o_ = 0.6 + 0.4 * math.exp(-age / 0.15); disc(mouth, 0, my - 0.01 * r, 0.065 * r * o_, 0.085 * r * o_)
        else:                                                 # happy, ringing
            for s_ in (-1, 1):
                arc(ink, s_ * ex, ey - 0.03 * r, 0.065 * r, math.radians(20), math.radians(160), 0.014 * r)
                disc(blush, s_ * (ex + 0.07 * r), my + 0.04 * r, 0.05 * r, 0.032 * r, out=0.0025)
            arc(ink, 0, my + 0.04 * r, 0.085 * r, math.radians(200), math.radians(340), 0.014 * r)
        for nm, bm_, mat in (("ink", ink, "mochiface"), ("hl", hl, "fur"), ("mouth", mouth, "berry"), ("blush", blush, "mochiblush")):
            if len(bm_.verts) == 0: bm_.free(); continue
            o_ = U.obj_from_bm(f"bf_{k}_{nm}", bm_, mats=[MATS[mat]], smooth=True); o_.parent = ob
            if hasattr(o_, "visible_shadow"): o_.visible_shadow = False


def cane_flex(t):
    """DISPLAY: the shaft's bend (rad, + = bowed back) -- 0 at the contact (so the hit is the simulated one), bowed back
    most at +1 frame, whipping forward by +3, settled by ~0.3 s; 60 % when hits crowd (< 0.25 s apart)"""
    A = math.radians(float(arg("--flex", 29.5, float))); f = 0.0   # round 9: 24 -> 38 deg; round 10: 31; round 14: -5 %
    for j in range(len(T_SORT)):
        age = t - T_SORT[j]
        if 0 <= age < 0.4:
            a_ = 0.6 if j >= 1 and T_SORT[j] - T_SORT[j - 1] < 0.25 else 1.0
            f += A * a_ * math.exp(-age / 0.07) * math.sin(2 * math.pi * age / 0.13)
    return f


SPARK_N, GLINT_POOL, BURST_POOL = 16, 8, 8
LAND_N = 110                                 # round 8: bigger splash (was 64); round 5: more, smaller, ROUND chunks (the big faceted ones read as paper)


def build_drift():
    """the snow drift at the end of the run-out (solve.DRIFT), and a pool for the landing's snow burst"""
    if RG.DRIFTC is None: return
    cx, cy, rx, ry, h = RG.DRIFTC; n = 110; V, Fc = [], []      # round 8: finer (the crater needs ~3 cm cells)
    for i in range(n + 1):
        for j in range(n + 1):
            x = cx + rx * 1.4 * (2 * i / n - 1); y = cy + ry * 1.4 * (2 * j / n - 1)
            V.append((x, y, SV.drift_z(x, y, (cx, cy)) - 0.005))
    for i in range(n):
        for j in range(n): a = i * (n + 1) + j; Fc.append((a, a + n + 1, a + n + 2, a + 1))
    me = bpy.data.meshes.new("drift"); me.from_pydata(V, [], Fc); me.update(); me.shade_smooth()
    ob = bpy.data.objects.new("drift", me); U.collection().objects.link(ob); me.materials.append(MATS["snow"])
    OB["drift"] = (ob, np.array(V, float))
    o = bpy.data.objects.new("landpuff", bpy.data.meshes.new("landpuff")); U.collection().objects.link(o)
    o.data.materials.append(MATS["fur"]); o.hide_render = True; OB["landpuff"] = o


DUST_N = 160


def crater(t):
    """round 8 (director: "눈에 처박힐 때 좀더 푹 들어가는 느낌"): the drift is dented where the mochi went in -- a hole
    0.15 m deep inside r ~0.22 m with a raised rim (+5 cm at 0.34 m), punched in over 0.06 s at the plop; it stays"""
    if "drift" not in OB: return
    ob, V0 = OB["drift"]; al = t - RG.T_LAND; k = 0.0 if al < 0 else min(1.0, 0.55 * min(al / 0.05, 1.0) + 0.45 * min(al / 0.55, 1.0))
    if OB.get("crater_k") == k: return
    OB["crater_k"] = k; V = V0.copy()
    if k > 0:
        o, R = RG.sled_pose(RG.T_LAND + 0.2); c = o + R @ RG.MOCHI_C
        r = np.hypot(V[:, 0] - c[0], V[:, 1] - c[1])
        V[:, 2] += k * (-0.18 * np.exp(-(r / 0.22) ** 4) + 0.08 * np.exp(-((r - 0.34) / 0.09) ** 2))
    ob.data.vertices.foreach_set("co", V.reshape(-1)); ob.data.update()


def land_puff(t):
    """DISPLAY: at the landing, snow chunks burst up and out of the drift and fall back (gravity), fading by 1.0 s; a
    smaller burst off the head as it pops out ("뽁")"""
    o = OB.get("landpuff")
    if o is None: return
    crater(t)
    ev = [(RG.T_LAND, LAND_N, 1.0, 7), (T_POP, LAND_N // 2, 0.55, 11), (RG.T_LAND, DUST_N, -1.0, 5)]
    live = [(t - t0, n, g, sd) for t0, n, g, sd in ev if 0 <= t - t0 < 1.0]
    o.hide_render = not live
    if not live: return
    p0 = RG.FLIGHT[-1, 1:4]; vl = RG.FLIGHT[-1, 4:7]; VV, FF = [], []; base = 0
    for age, n, g, sd in live:
        rng = np.random.default_rng(sd)
        if g < 0:                                        # round 8: the fine snow dust -- a low ring thrown out flat, slowed
            a = rng.uniform(0, 2 * np.pi, n); sp = rng.uniform(1.0, 2.6, n); dr = (1 - np.exp(-age / 0.18)) * 0.18
            q = p0[None] + np.stack([np.cos(a) * sp * dr, np.sin(a) * sp * dr, 0.05 + rng.uniform(0, 0.35, n) * dr / 0.18 * (1 - age)], 1)
            sz = rng.uniform(0.004, 0.009, n) * max(0.0, 1 - age / 0.8)
            nv = len(OCTA); VV.append((q[:, None, :] + OCTA[None] * sz[:, None, None]).reshape(-1, 3))
            FF.append((OCTA_F[None] + base + nv * np.arange(n)[:, None, None]).reshape(-1, 3)); base += nv * n
            continue
        a = rng.uniform(0, 2 * np.pi, n); up = rng.uniform(1.2, 3.2, n) * g ** 0.5 * (1.25 if g == 1.0 else 1.0); out = rng.uniform(0.6, 2.2, n) * g
        v = np.stack([np.cos(a) * out, np.sin(a) * out, up], 1) + (np.array([vl[0], vl[1], 0]) * 0.12 if g == 1.0 else 0)
        q = p0[None] + v * age + np.array([0, 0, -4.9 * age * age])[None]; q[:, 2] = np.maximum(q[:, 2], 0.02)
        sz = rng.uniform(0.010, 0.026, n) * g ** 0.5 * max(0.0, 1 - age / 1.0) ** 0.7
        nv = len(ROUND_V); VV.append((q[:, None, :] + ROUND_V[None] * sz[:, None, None]).reshape(-1, 3))
        FF.append((ROUND_F[None] + base + nv * np.arange(n)[:, None, None]).reshape(-1, 3)); base += nv * n
    me = o.data; me.clear_geometry(); me.from_pydata(np.concatenate(VV).tolist(), [], np.concatenate(FF).tolist()); me.update(); me.shade_smooth()


def build_sparkles():
    """pools of glint stars (a flat 4-point star, billboarded) and gold sparks (tiny octahedra); DISPLAY"""
    gm = emit("glint", (1.0, 0.85, 0.50), 6.0); sm = emit("spark", (1.0, 0.75, 0.30), 6.0)
    OB["glints"], OB["sparks"] = [], []
    for k in range(GLINT_POOL):
        bm = bmesh.new(); c = bm.verts.new((0, 0, 0)); pts = []           # a thin 4-point twinkle (long rays, thin waist)
        for j in range(16):
            a = math.pi * j / 8; rr = (1.0 if j % 4 == 0 else 0.07 if j % 2 == 1 else 0.05) * (0.55 if j % 8 == 4 else 1.0)
            pts.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), 0)))
        for j in range(16): bm.faces.new([c, pts[j], pts[(j + 1) % 16]])
        o = U.obj_from_bm(f"glint{k}", bm, mats=[gm]); o.rotation_mode = "QUATERNION"; o.hide_render = True
        if hasattr(o, "visible_shadow"): o.visible_shadow = False
        OB["glints"].append(o)
    for k in range(BURST_POOL):
        bm = bmesh.new()
        for j in range(SPARK_N): U.sphere(bm, (0, 0, 0), (1.0, 1.0, 1.0), segs=(4, 2))
        o = U.obj_from_bm(f"sparks{k}", bm, mats=[sm]); o.hide_render = True
        if hasattr(o, "visible_shadow"): o.visible_shadow = False
        OB["sparks"].append(o)


def sparkle(t, cam_pos):
    """per hit within the last 0.5 s: a glint star at the contact side of the bell (pops in 0.03 s, spins, fades by
    0.35 s) and a burst of gold sparks thrown out ballistically (fade by 0.5 s)"""
    if "glints" not in OB: return
    live = [k for k in range(len(BAUBLES)) if 0 <= t - T_HIT[k] < 0.45][-GLINT_POOL:]
    cam = Vector(tuple(cam_pos))
    for j, o in enumerate(OB["glints"]):
        o.hide_render = j >= len(live) or bool(arg("--noglint"))
        if o.hide_render: continue
        k = live[j]; age = t - T_HIT[k]; ob = OB["baubles"][k]; c = ob.matrix_world.translation
        tip = Vector(tuple(RG.tip_at(min(T_HIT[k], RG.RIDE[-1, 0]))))
        p_ = c + (tip - c).normalized() * BAUBLES[k]["r"] * 0.9
        sz = BAUBLES[k]["r"] * float(arg("--glintR", 2.0, float)) * (min(1.0, age / 0.02) * math.exp(-max(0.0, age - 0.02) / 0.07))
        o.location = p_ + (cam - p_).normalized() * 0.05; o.scale = (sz, sz, sz)
        o.rotation_quaternion = (cam - p_).to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), 0.6 + 3.0 * age)
    for j, o in enumerate(OB["sparks"]):
        o.hide_render = j >= len(live) or bool(arg("--nospark"))
        if o.hide_render: continue
        k = live[j]; age = t - T_HIT[k]; c = OB["baubles"][k].matrix_world.translation
        rng = np.random.default_rng(1000 + k)
        dirs = rng.normal(size=(SPARK_N, 3)); dirs[:, 2] = np.abs(dirs[:, 2]) + 0.3; dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        spd = rng.uniform(1.2, 3.0, SPARK_N); sz = 0.02 * max(0.0, 1 - age / 0.45)
        q = np.array(c)[None] + dirs * (BAUBLES[k]["r"] + spd[:, None] * age) + np.array([0, 0, -4.9 * age * age])[None]
        nv = len(ROUND_V); V = (q[:, None, :] + ROUND_V[None] * sz).reshape(-1, 3); Fc = (ROUND_F[None] + nv * np.arange(SPARK_N)[:, None, None]).reshape(-1, 3)   # round 9: round
        me = o.data; me.clear_geometry(); me.from_pydata(V.tolist(), [], Fc.tolist()); me.update()


OCTA = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
OCTA_F = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
def _round(V, F):
    """one subdivision of a unit polyhedron, pushed onto the sphere (an octahedron -> 18 verts, 32 faces)"""
    V = [np.array(v, float) for v in V]; mid = {}; Fo = []
    def m(a, b):
        k = (min(a, b), max(a, b))
        if k not in mid: V.append((V[a] + V[b]) / 2); mid[k] = len(V) - 1
        return mid[k]
    for a, b, c in F:
        ab, bc, ca = m(a, b), m(b, c), m(c, a); Fo += [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]
    V = np.array(V); return V / np.linalg.norm(V, axis=1)[:, None], np.array(Fo)
ROUND_V, ROUND_F = _round(OCTA, OCTA_F)


T_POP = RG.T_POP                                        # the head pops out of the drift (rig.py; music.py: the "pop")


FILL_W = float(arg("--fillW", 0.0, float))


def build_fill():
    """round 5 (director: "영상이 전체적으로 좀 어두운 느낌"; 17/22 reviewers: the face is dark against the tree): a soft
    warm disc light that follows the camera, LIGHT-LINKED to the rider only (body, hat, paw, face decals), so the tree
    and the slide keep their dark for the lights' payoff. Its power scales with distance squared (a constant fill)."""
    L = bpy.data.lights.new("mochi_fill", "AREA"); L.shape = "DISK"; L.size = 0.6; L.color = (1.0, 0.88, 0.78); L.energy = 0.0
    ob = bpy.data.objects.new("mochi_fill", L); U.collection().objects.link(ob); ob.rotation_mode = "QUATERNION"
    for attr in ("visible_camera", "visible_glossy"):
        if hasattr(ob, attr): setattr(ob, attr, False)
    coll = bpy.data.collections.new("mochi_fill_recv")
    for o_ in [OB["mochi"], bpy.data.objects.get("paw")] + [c for c in bpy.data.objects if c.parent is OB.get("hat")]:
        if o_ is not None: coll.objects.link(o_)
    ob.light_linking.receiver_collection = coll
    OB["fill"] = (ob, coll)


def pose_lights(t, cam_pos):
    """the fill on the rider; the sled's lantern off after the kicker's lip (it made a hot blob over the mouth in the
    close-ups, round 4 panel)"""
    if "lantern" in OB:
        OB["lantern"][1].hide_render = t > RG.T_LIP          # round 9: only the glass goes (its light keeps the face warm)
    if "fill" not in OB: return
    ob, coll = OB["fill"]; m = OB["mochi"].matrix_world.translation
    # (the face decals, rebuilt every frame, are NOT linked: re-linking every frame left the hat black for 0.5 s in an
    # --anim render with persistent data; the decals are dark anyway)
    cam = Vector(tuple(cam_pos)); p = cam + Vector((0, 0, 0.35)) + (m - cam) * 0.15
    ob.location = p; ob.rotation_quaternion = (m - p).to_track_quat("-Z", "Y"); ob.data.energy = FILL_W * (m - p).length ** 2


def mochi_react(t):
    """DISPLAY (9 Dec panel: "put the recoil in the body"; director, 9 Dec: "여전히 충돌이 잘 안느껴져"): the mochi leans
    with the cane as shown (40 % of its turn about the grip); at each hit the blow goes through the body -- it is jolted
    back 3.5 cm and squashes 18 % at +1 frame, rebounding by +3 (60 % when hits crowd, < 0.25 s apart); the hat's
    pom-pom lags 2 frames and swings out.
    The ending (rig.DIVE / T_POP): the plop drives it into the drift (a big squash; only the hat's tip stays out,
    wobbling); a pause, a shiver of the hat; then "뽁" -- out of the snow with an overshoot and a stretch."""
    mo = OB["mochi"]; q = OB.get("cane_q", Quaternion()); ax, ang = q.to_axis_angle()
    mo.rotation_mode = "QUATERNION"; mo.rotation_quaternion = Quaternion(ax, 0.4 * ang)
    k = int(np.searchsorted(T_SORT, t, side="right")) - 1
    age = t - T_SORT[k] if k >= 0 else 9.0
    amp = 0.6 if k >= 1 and T_SORT[k] - T_SORT[k - 1] < 0.25 else 1.0
    sq = 0.18 * amp * math.exp(-age / 0.05) * math.cos(2 * math.pi * age / 0.14) if age < 0.4 else 0.0
    jolt = -0.035 * amp * math.exp(-age / 0.06) * math.sin(2 * math.pi * age / 0.16) if age < 0.4 else 0.0
    hat = math.radians(12) * amp * math.exp(-max(age - 0.067, 0) / 0.12) * math.sin(2 * math.pi * max(age - 0.067, 0) / 0.25) if age < 0.8 else 0.0
    rise = 0.0
    # round 4, the opening hop ("호잇!"): standing in the slide behind the sled, a crouch, the hop, the landing squash
    off, pitch = Vector((0.0, 0.0, 0.0)), 0.0
    if t < 0.4:
        sq_h, off, pitch, hat_h = hop(t); sq += sq_h; hat += hat_h
    # round 4, 22-24 s (director: "그 구간이 약간 지루함"): the wind-up into verse 2 -- as the slide steepens the mochi
    # tucks in (squashed, leaning into it, the hat blown flat back), then springs up on the 180 bpm drop
    hl = t - HAT_GAG[1]
    if 0 <= hl < 0.4: sq += 0.12 * math.exp(-hl / 0.07) * math.cos(2 * math.pi * hl / 0.18)
    # round 13 (director: the cause -- "귀요미가 덜컹~했기 때문에 모자도 휘리릭"): the hit on note 47 is a hard one -- the
    # body is thrown up out of its seat (6 cm) with a big squash first; the hat, flung by it, leaves 0.04 s later
    hj = t - HAT_JOLT
    if 0 <= hj < 0.40:
        sq += 0.30 * math.exp(-hj / 0.06) * math.cos(2 * math.pi * hj / 0.20); rise += 0.06 * math.sin(math.pi * min(hj / 0.32, 1.0))
    tk = tuck(t); sq += 0.10 * tk[0]; lean = math.radians(10) * tk[0]; hat += math.radians(-16) * tk[0] + tk[1]
    if lean: mo.rotation_quaternion = Quaternion((0, 1, 0), lean) @ mo.rotation_quaternion
    lp = t - RG.T_LIP                                    # round 12: the push-off at the kicker's lip -- a crouch, then a
    if RG.JUMPSTYLE == "astra":
        # Press into the deck, uncoil through the lip, then round out in the air.
        # Offset the centre by the change in radius so the seat stays in contact.
        if -0.16 < lp < 0.36:
            if lp < -0.05:
                spring = 0.14 * math.sin(0.5 * math.pi * (lp + 0.16) / 0.11) ** 2
            elif lp < 0.09:
                spring = 0.14 - 0.26 * math.sin(0.5 * math.pi * (lp + 0.05) / 0.14) ** 2
            else:
                spring = -0.12 * math.cos(0.5 * math.pi * (lp - 0.09) / 0.27) ** 2
            sq += spring
            rise -= BODY[2] * spring
    elif RG.JUMPSTYLE == "astra2":
        f = lp * 30
        if -4 < f < 12:
            if f < 0: spring = 0.15 * _ss((f + 4) / 4)
            elif f < 3: spring = 0.15 - 0.27 * _ss(f / 3)
            else: spring = -0.12 * (1 - _ss((f - 3) / 9))
            sq += spring
            rise -= BODY[2] * spring
    elif -0.12 <= lp < 0: sq += 0.16 * math.sin(math.pi * (lp + 0.12) / 0.24)     # long stretch as it springs up
    elif 0 <= lp < 0.5: sq += -0.20 * math.exp(-lp / 0.18) * math.cos(2 * math.pi * lp / 0.9)
    if RG.T_LAND - 0.16 <= t < RG.T_LAND:                # round 8: stretched tall just before it slams in
        u = (t - (RG.T_LAND - 0.16)) / 0.16; sq += -0.20 * u * u
    if t >= RG.T_LAND:                                   # the plop: in it goes, squashed, the hat wobbling
        al = t - RG.T_LAND; jolt = 0.0
        # round 10 ("푸~욱~"): a fast first 9 cm on impact, then it keeps sinking -- slowly, squishing -- to the full DIVE
        # over ~0.55 s (soft snow giving way), a small settle at the end
        u_ = min(al / 0.55, 1.0); u_ = 1 - (1 - u_) ** 2.2
        rise = -0.09 * (1 - math.exp(-al / 0.03)) - (RG.DIVE - 0.09) * u_ + 0.012 * math.exp(-max(al - 0.5, 0) / 0.1) * math.sin(2 * math.pi * max(al - 0.5, 0) / 0.25) * (al > 0.5)
        sq = 0.38 * math.exp(-al / 0.18) * math.cos(2 * math.pi * 3.2 * al) + 0.10 * math.sin(math.pi * min(al / 0.55, 1.0))
        hat = math.radians(24) * math.exp(-al / 0.25) * math.sin(2 * math.pi * al / 0.3)
        # round 6, the false start ("헛출발"): stillness ... the hat tip twitches up as if it is coming out -- and sinks
        # back; stillness again (0.7 s) ... then the real "뽁"
        fs = t - RG.T_FALSE
        if 0 <= fs < 0.30:
            u = fs / 0.30; rise += 0.045 * math.sin(math.pi * u) ** 1.5
            hat += math.radians(9) * math.sin(math.pi * u) * math.cos(2 * math.pi * 1.5 * u)
    if t >= T_POP:                                       # "뽁": out, with an overshoot and a stretch
        dp = t - T_POP; H = float(arg("--popH", 0.24, float))
        rise = -RG.DIVE + (H + RG.DIVE) * (1 - math.exp(-dp / 0.06) * math.cos(2 * math.pi * dp / 0.32))
        sq = -0.22 * math.exp(-dp / 0.08) * math.cos(2 * math.pi * dp / 0.25)
        hat = math.radians(18) * math.exp(-dp / 0.2) * math.sin(2 * math.pi * dp / 0.28)
    mo.scale = (1 + 0.5 * sq, 1 + 0.5 * sq, 1 - sq)
    mo.location = Vector(tuple(RG.MOCHI_C)) + Vector((jolt, 0, rise))
    if RG.JUMPSTYLE == "astra":
        # Fold the cane past the far cheek and into the powder with the hand.
        # The pom alone marks the pause. The hand opens again on the pop.
        tuck_cane = _ss((t - RG.T_LAND + 0.25) / 0.39) * (1 - _ss((t - T_POP) / 0.32)) if CANE_TUCK else 0.0
        grip = Vector(tuple(RG.GRIP))
        grip.z -= (RG.DIVE + 0.025) * _ss((t - RG.T_LAND) / 0.30) * tuck_cane
        if t >= (T_POP if CANE_TUCK else RG.T_LAND): grip.z += rise * (1 - tuck_cane)   # (CANE_TUCK=0: the paw holds the
                                                         # upright cane all the way down into the drift and back up)  # 17e (director: "이순간에는 손이 없어도 괜찮나?"): the paw and
                                                         # the cane rise with the popped body (the paw was left in the snow)
        OB["cane"].location = grip                       # 17d fix: the paw's mesh is built AT the grip (its object
        OB["paw"].location = grip - Vector(tuple(RG.GRIP))   # sits at 0) -- move it by the tuck's offset only (it was
                                                             # set to the grip itself: off the body by a whole grip)
        OB["cane"].rotation_quaternion = Quaternion((0, 1, 0), math.radians(76) * tuck_cane) @ q
        gone = (not POP_CANE) and t >= RG.T_LAND + 0.30  # 17g (director: "막대기랑 손 없이 얼굴만 나오면?"): the cane and
        OB["cane"].hide_render = OB["paw"].hide_render = gone   # the paw stay in the snow (hidden once tucked away)
    if "hat" in OB:
        OB["hat"].rotation_quaternion = Quaternion((0, 1, 0), -hat) @ OB["hat_rest"]
        OB["hat"].location = OB["hat_base"] + (OB["hat_rest"] @ Vector((0, 0, 1))) * hop_hat_lift(t)
        # final 2: the opening hop only (hop_hat_lift is 0 after T_SEAT + 0.6 s) -- everything later is unchanged
        bur = _ss((t - RG.T_LAND - 0.30) / 0.30) * (1 - _ss((t - T_POP + 0.02) / 0.06))     # 17e (director: "파묻혔을 때
        if bur > 0:                                      # 에는 모자끝 동그라미 광원만 남겨놓고 빨간색은 안보이게"): the hat sinks
            OB["hat"].location = OB["hat_base"] - (OB["hat_rest"] @ Vector((0, 0, 1))) * BURY_HAT * bur   # BURY_HAT more
        hp_ = (t - T_POP - 0.07) * 30.0                  # v31 (director: "모자가 들썩 하는걸 조금 더 귀여운 느낌"): a springy
        OB["hat"].scale = (1.0, 1.0, 1.0)                # double hop -- 6 cm (7 f), a squash on landing, 2 cm (5 f), a
        if 0 <= hp_ < 26:                                # squash; it stretches tall going up; then a side-to-side wobble
            if hp_ < 7: lift_ = 0.060 * math.sin(math.pi * hp_ / 7.0); st_ = 0.14 * math.sin(math.pi * hp_ / 7.0)
            elif hp_ < 9: lift_ = 0.0; st_ = -0.16 * math.sin(math.pi * (hp_ - 7.0) / 2.0)
            elif hp_ < 14: lift_ = 0.020 * math.sin(math.pi * (hp_ - 9.0) / 5.0); st_ = 0.06 * math.sin(math.pi * (hp_ - 9.0) / 5.0)
            elif hp_ < 15.5: lift_ = 0.0; st_ = -0.07 * math.sin(math.pi * (hp_ - 14.0) / 1.5)
            else: lift_ = 0.0; st_ = 0.0
            ax_ = OB["hat_rest"] @ Vector((0, 0, 1))
            OB["hat"].location = OB["hat"].location + ax_ * lift_
            OB["hat"].scale = (1 - 0.5 * st_, 1 - 0.5 * st_, 1 + st_)
            if hp_ >= 9:                                 # the wobble: rocks side to side, settling
                wb_ = math.radians(9.0) * math.exp(-(hp_ - 9.0) / 6.0) * math.sin(2 * math.pi * (hp_ - 9.0) / 7.0)
                OB["hat"].rotation_quaternion = Quaternion((1, 0, 0), wb_) @ OB["hat"].rotation_quaternion
        if RG.JUMPSTYLE == "astra":
            # The loose hat floats a little longer than the rider at the crest.
            u = (t - RG.T_APEX + 0.16) / (RG.T_DROP - RG.T_APEX + 0.26)
            if 0 < u < 1:
                OB["hat"].location.z += 0.024 * math.sin(math.pi * u) ** 2
        elif RG.JUMPSTYLE == "astra2":
            # The brim stays seated for the look, then trails the first drop.
            u = (t - RG.T_DROP) / (8 / 30)
            if 0 < u < 1: OB["hat"].location.z += 0.022 * math.sin(math.pi * u) ** 2
        # round 10 (director: "강박마다 들썩이는 것 한번 넣어보자"): on accented notes (a downbeat or a held note) the hat
        # LIFTS off the head along its axis -- 3.5 cm, peak at +2 frames, down by +6, a 1 cm dip, settled by +8
        ka = int(np.searchsorted(T_SORT, t, side="right")) - 1
        if ka >= 0 and NOTE_ACC_T[ka] and 0 <= t - T_SORT[ka] < 0.3 and not (HAT_GAG[0] - 0.01 <= T_SORT[ka] <= HAT_GAG[1] + 0.01) \
                and t + RG.PRE >= 39.0:                  # round 17: "00:08까지 ... 들썩이지 않게"; 17b: "39초 마지막만 빼놓고 ... 39초
                                                         # 이전까지 모자 들썩 모두 없애줄래" -- no accent lifts at all
            ah = (t - T_SORT[ka]) * 30.0; lift = 0.035 * math.sin(math.pi * min(ah / 6.0, 1.0)) - 0.010 * math.sin(math.pi * min(max(ah - 6.0, 0) / 2.0, 1.0))
            OB["hat"].location = OB["hat_base"] + (OB["hat_rest"] @ Vector((0, 0, 1))) * lift
        hg = t - HAT_GAG[0]; dur = HAT_GAG[1] - HAT_GAG[0]
        if 0 <= hg < dur:                                # round 9, the hat gag: knocked off by the hit, one flip, back on
            u = hg / dur; hz = 4 * 0.65 * u * (1 - u)            # round 14: 31 -> 50 cm; round 17: 65 cm, two flips
            OB["hat"].location = OB["hat_base"] + Vector((-0.05 * math.sin(math.pi * u), 0.0, hz))
            OB["hat"].rotation_quaternion = Quaternion((0, 1, 0), -4 * math.pi * (u * u * (3 - 2 * u))) @ OB["hat_rest"]
        elif 0 <= hg - dur < 0.5:                        # landed: a squash of the body and a wobble of the hat
            a_ = hg - dur
            OB["hat"].rotation_quaternion = Quaternion((0, 1, 0), math.radians(16) * math.exp(-a_ / 0.12) * math.sin(2 * math.pi * a_ / 0.22)) @ OB["hat"].rotation_quaternion
    if "rider" in OB:                                    # the hop moves the whole rider (body, paw, cane), pitched about
        rq = Quaternion((0, 1, 0), pitch); c = Vector(tuple(RG.MOCHI_C))    # the body's centre
        OB["rider"].rotation_quaternion = rq; OB["rider"].location = off + c - rq @ c


# round 14b (director: "모자개그를 앞은 빼고 faster 구간 시작할 때 넣는건 어때?"): HATGAG=v2 moves it to verse 2's first note
# -- the tuck's spring-up throws the body up and the hat off; it lands back on verse 2's 4th note (24.81)
BURY_HAT = float(os.environ.get("BURY_HAT", 0.06))
CANE_TUCK = os.environ.get("CANE_TUCK", "1") == "1"
POP_CANE = os.environ.get("POP_CANE", "1") == "1"     # 17g: 0 = only the face pops out (no cane, no paw)   # 17f: astra's cane folded into the snow (1) | held upright (0)
HAT_JOLT = 25.478 if os.environ.get("HATGAG", "v1") == "v2" else 19.25          # round 15: v2 1.2 s later -- note 66 (a held
HAT_GAG = (25.52, 26.311) if os.environ.get("HATGAG", "v1") == "v2" else (19.29, 19.72)   # 17e: was (18.79, 19.25) --
# the flight overlapped the 19.12/19.25 strikes ("종들과 타이밍이 겹쳐서 덜보이는데"); now knocked off by the 19.25 hit, it
# flies through the 0.5 s gap and is back on before the 19.75 strike   # B4) in the low front swoop's close-up;
                                                                          # it lands back on note 69
# (v1) round 9 (director: 16-22 s, "A+D"): the hit on note 47 knocks the hat off; it lands back
                                 # on the head on note 49 (a held G), 0.5 s later
HOP_FROM = Vector(tuple(RG.HOP_FROM))                    # perched on the treetop's boughs beside the slide (rig.py)


def hop(t):
    """DISPLAY, the opening (rig.PRE): (squash, offset in the sled frame, pitch rad (+ = nose down), hat rad).
    Perched on the treetop's boughs beside the waiting sled: a little bounce, a crouch (0.16 s), the hop over the
    slide's inner rim (T_TAKEOFF -> T_SEAT: 0.32 s, stretched, tipping forward), the landing squash in the seat (the
    sled is kicked off by it, rig.state)."""
    T0, T1 = RG.T_TAKEOFF, RG.T_SEAT
    if t < T0 - 0.16:
        return 0.04 * math.sin(2 * math.pi * (t + RG.PRE) / 0.30), HOP_FROM.copy(), 0.0, 0.0
    if t < T0:
        u = (t - (T0 - 0.16)) / 0.16; u = u * u * (3 - 2 * u)
        return 0.24 * u, HOP_FROM.copy(), math.radians(-6) * u, 0.0
    if t < T1:
        u = (t - T0) / (T1 - T0)
        off = Vector(tuple(RG.hop_offset(t)))
        sq = -0.20 * (1 - u) ** 0.8 * min(1.0, (t - T0) / 0.03) + 0.24 * max(0.0, 1 - (t - T0) / 0.03)
        return sq, off, math.radians(18) * math.sin(math.pi * u), 0.0   # final 2: no rocking (director: "좌우 흔들림 없이 들썩")
    a = t - T1                                           # landed: squash, rebound, settle
    return (0.30 * math.exp(-a / 0.08) * math.cos(2 * math.pi * a / 0.20), Vector((0, 0, 0)),
            math.radians(-6) * math.exp(-a / 0.07) * math.sin(2 * math.pi * a / 0.24),
            0.0)                                         # final 2: no rocking -- the hat only lifts (hop_hat_lift)


def hop_hat_lift(t):
    """final 2 (director: the opening hat "그냥 좌우 흔들림 없이 들썩 수준으로만"): metres along the hat's axis -- it
    floats up a little as the body springs up, lags, and gives one small bounce on the landing"""
    T0, T1 = RG.T_TAKEOFF, RG.T_SEAT
    if t < T0 or t > T1 + 0.6: return 0.0
    if t < T1:
        u = (t - T0) / (T1 - T0); return 0.030 * math.sin(math.pi * u) ** 1.5
    a = t - T1
    return 0.022 * max(0.0, math.sin(2 * math.pi * a / 0.26)) * math.exp(-a / 0.14)


TUCK0, V2_HIT = 23.35, None


def tuck(t):
    """(tuck 0..1, extra hat rad): the wind-up over 23.35 .. 24.3 s, released at verse 2's first note with a stretch
    and a flick of the hat (DISPLAY; the body only -- the cane, and so every strike, is untouched)"""
    t2 = V2_START
    if t < TUCK0 or t > t2 + 0.8: return 0.0, 0.0
    if t < t2:
        u = (t - TUCK0) / (t2 - TUCK0); u = u * u * (3 - 2 * u); return u, 0.0
    r = t - t2
    return -0.9 * math.exp(-r / 0.10) * math.cos(2 * math.pi * r / 0.36), math.radians(22) * math.exp(-r / 0.18) * math.sin(2 * math.pi * r / 0.30)


V2_START = 24.3                                          # verse 2 (180 bpm)
V1_HOLD = 0.22 + 0.08                                    # round 8 (director: "joy랑 같게"): joy laughed 0.22 s + eased 0.08 s, then calm
POP_T = 0.10                                             # joy's laugh pop-in: a quick overshoot of the features


def _accent(n):
    """a note's weight: 1 on a bar's downbeat or a held note (>= 1 beat), else a passing note"""
    return 1.0 if abs(((n["beat"] - S.PICKUP) % 3)) < 1e-6 or n["dur"] >= 1.0 else 0.0


import score as S  # noqa: E402
NOTE_ACC = np.array([_accent(n) for n in S.NOTES])
NOTE_ACC_T = NOTE_ACC[np.argsort(T_HIT)]                  # accents in T_SORT order


def face_at(t):
    """DISPLAY (director, round 4: "표정을 세가지로 하지 말고 joy랑 같은 문법으로 그냥 표정을 두개만"). Two faces, as in joy:
    0 = dot eyes + small smile (calm), 1 = ^ ^ + open laugh. The laugh comes with every strike and holds V1_HOLD
    (0.57 s) in verse 1, so it drops back to calm only in the rests; from verse 2's 180 bpm turn it stays on to the end.
    The light and shade (강약) is in the pop-in (joy: the features overshoot up to +14 % over 0.1 s): big on accented
    notes (a downbeat or a held note), half on passing notes in verse 1, none on verse 2's passing notes (no jitter at
    180 bpm); biggest on the hop, the last note and the "뽁". Returns (face, pop)."""
    if RG.JUMPSTYLE == "astra2" and RG.T_APEX - 8 / 30 <= t < T_POP:
        return 0, 0.0
    ev = [(RG.T_TAKEOFF, 0.20), (T_POP, 0.26)]
    for k, th in enumerate(T_HIT):
        last = k == len(T_HIT) - 1
        a = 0.24 if last else (0.14 if NOTE_ACC[k] else (0.07 if th < V2_START else 0.0))
        ev.append((float(th), a))
    pop = sum(a * math.sin(math.pi * (t - te) / POP_T) for te, a in ev if 0 <= t - te < POP_T)
    if t >= V2_START - 0.05: return 1, pop
    past = [te for te in [RG.T_TAKEOFF] + list(T_HIT) if te <= t]
    if not past: return 0, pop
    return (1 if t - max(past) < V1_HOLD else 0), pop


SHOTS = {   # (behind, outside(-L), up, look-ahead, look-left, look-up, lens) in the sled's frame, z world-up
    "open":  (1.25, 0.55, 0.75, 2.0, 0.3, -0.5, 18),
    "open2": (1.6, 1.4, 2.6, 3.5, 1.2, -3.8, 15),
    "open3": (0.9, 2.2, 1.6, 2.5, 2.5, -4.5, 14),
    "chase": (1.1, 0.35, 0.55, 1.5, 0.4, 0.15, 20),
    "hook":  (0.80, 0.20, 0.42, 1.6, 0.55, 0.22, 22),     # tight behind the mochi: its face and the baubles above
    "strike": (-0.25, 1.2, 1.3, 0.5, 0.4, 0.6, 24),      # the opening: from the side, the cane reaching up to the next bauble
    "duo":   (-0.30, 1.5, 1.35, 0.6, 0.35, 0.85, 22),    # the same, a little wider and higher: the ninja helpers above
    "ninja": (-0.30, 1.5, 1.35, 0.75, 0.35, 1.30, 40),   # a close-up on the helpers' leap (look test)
    "side":  (-0.9, 1.6, 0.25, 0.0, 0.3, 0.25, 24),
}


for _sd in [a_ for a_ in ARGS if a_.count("=") == 1 and "," in a_]:    # look tests: name=b,out,up,la,ll,lu,lens
    _n, _v = _sd.split("="); SHOTS[_n] = tuple(float(x) for x in _v.split(","))


def camera(shot, t, o, R):
    co = bpy.context.scene.camera
    if co is None:
        cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); U.collection().objects.link(co); bpy.context.scene.camera = co
    cam = co.data; roll = 0.0
    F, L, Up = R[:, 0], R[:, 1], R[:, 2]; z = np.array([0, 0, 1.0])
    Lb = L                                                   # the sled's banked left (kept for the look tests below)
    L = L - (L @ z) * z; L /= np.linalg.norm(L)              # ride shots use the LEVEL left: with the banked one the camera
                                                             # climbed overhead as the bank grew (8 Dec, open_test v1)
    if shot == "film":            # the film's camera timeline (camera.py)
        pos, look, cam.lens, roll = CAM.pose(t)
    elif ">" in shot:                # "a>b": an orbit from shot a to shot b over --blend t0,t1 (smoothstep), in the sled frame
        a_, b_ = shot.split(">"); t0, t1 = (float(x) for x in arg("--blend", "1.0,3.0").split(","))
        w = min(max((t - t0) / (t1 - t0), 0.0), 1.0); w = w * w * (3 - 2 * w)
        b, out, up, la, ll, lu, lens = [x * (1 - w) + y * w for x, y in zip(SHOTS[a_], SHOTS[b_])]
        pos = o - F * b - L * out + z * up; look = o + F * la + L * ll + z * lu; cam.lens = lens
    elif shot in SHOTS:
        b, out, up, la, ll, lu, lens = SHOTS[shot]
        pos = o - F * b - L * out + z * up; look = o + F * la + L * ll + z * lu; cam.lens = lens
    elif shot == "portrait":      # a close look at the rider (look test)
        pos = o + F * 1.0 - L * 0.45 + z * 0.45; look = o + z * 0.25; cam.lens = 50
    elif shot == "front":
        pos = o + F * 1.2 + Up * 0.35; look = o + Up * 0.25; cam.lens = 50
    elif shot == "reveal":        # the whole tree from the meadow, low
        pos = np.array([34.0, -21.0, 1.8]); look = np.array([0, 0, Z_TOP * 0.52]); cam.lens = 18
    elif shot == "reveal2":
        pos = np.array([52.0, -30.0, 3.0]); look = np.array([0, 0, Z_TOP * 0.50]); cam.lens = 22
    co.location = Vector(tuple(pos)); d = Vector(tuple(look - pos))
    co.rotation_mode = "QUATERNION"; co.rotation_quaternion = d.to_track_quat("-Z", "Y")
    if shot == "film" and roll:                                          # roll about the view axis
        co.rotation_quaternion = Quaternion(d.normalized(), math.radians(roll)) @ co.rotation_quaternion
    cam.clip_start = 0.02; cam.clip_end = 3000; cam.sensor_width = 36
    return pos


def render_settings(samples, res):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences; prefs.compute_device_type = "METAL"; prefs.get_devices()
    for dv in prefs.devices: dv.use = dv.type == "METAL"
    sc.cycles.device = "GPU"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6; sc.cycles.glossy_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.transmission_bounces = 2
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02; sc.cycles.sample_clamp_indirect = 5.0
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.render.resolution_x = int(1080 * res) // 2 * 2; sc.render.resolution_y = int(1920 * res) // 2 * 2; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = arg("--look", "AgX - Punchy")
    sc.view_settings.exposure = float(arg("--exposure", -0.3, float)); sc.render.image_settings.file_format = "PNG"   # round 9: back to v4's tone
    sc.render.use_persistent_data = arg("--persist", "0") == "1"   # round 14: OFF -- a long --anim run with it on rendered the hat black from ~15 s (a fresh short run: fine)
    if arg("--bloom", "1") == "1":           # round 10: a soft bloom (compositor glare) -- the bulbs, the star, the lantern
        ng = bpy.data.node_groups.new("comp", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers"); gl = ng.nodes.new("CompositorNodeGlare"); go = ng.nodes.new("NodeGroupOutput")
        gl.inputs["Type"].default_value = "Bloom"; gl.inputs["Threshold"].default_value = float(arg("--bloomT", 1.2, float))
        gl.inputs["Strength"].default_value = float(arg("--bloomS", 0.55, float)); gl.inputs["Size"].default_value = float(arg("--bloomZ", 0.5, float))
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"]); ng.links.new(gl.outputs["Image"], go.inputs[0])
        sc.compositing_node_group = ng


OCCLUDERS = ("tree", "trough", "crooks", "drift", "ground", "hills", "pines", "trunk", "brackets", "houses")


def line_of_sight(root, t0, t1, fps=30.0):
    """--los t0:t1 -- no render: ray-cast from the film camera to the mochi's head every frame, and to each struck bell
    from 0.1 s before to 0.3 s after its note, against the real geometry (camera.py's check only keeps the camera out of
    the tree; a bough between the lens and the rider is what hid the last note, 9 Dec panel). Writes out/los.json."""
    sc = bpy.context.scene; blocked = []
    def ray(a, b):
        d = b - a; D = d.length; dg = bpy.context.evaluated_depsgraph_get()
        hit, loc, _, _, ob, _ = sc.ray_cast(dg, a, d.normalized(), distance=max(D - 0.12, 0.01))
        return ob.name if hit and ob is not None and ob.name.startswith(OCCLUDERS) else None
    for f in range(int(round(t0 * fps)), int(round(t1 * fps)) + 1):
        t = f / fps; s, v, o, R = pose_sled(root, t); light_baubles(t); mochi_react(t); bpy.context.view_layer.update()
        pos = Vector(tuple(camera("film", t, o, R))); mo = OB["mochi"].matrix_world
        head = mo @ Vector((0.08, 0, 0.06))                        # the face side of the body, a little up
        h = ray(pos, head)
        if h: blocked.append(dict(t=round(t, 3), what="head", by=h))
        for k in np.nonzero((t - T_HIT >= -0.1) & (t - T_HIT <= 0.3))[0]:
            b_ = ray(pos, OB["baubles"][k].matrix_world.translation.copy())
            if b_: blocked.append(dict(t=round(t, 3), what=f"bell{k}", by=b_, note=round(float(T_HIT[k]), 3)))
    json.dump(blocked, open(os.path.join(HERE, "out/los.json"), "w"), indent=0)
    heads = [b for b in blocked if b["what"] == "head"]; bells = [b for b in blocked if b["what"] != "head"]
    print(f"LOS: head blocked {len(heads)} frames, struck bells blocked {len(bells)} frame-bells", flush=True)
    for b in blocked: print("  ", b, flush=True)


def main():
    """--jobs "t:shot[:exposure],..." renders several stills from one build into --dir;
    --anim "t0:t1:shot" renders frames t0..t1 at the strike sim's FPS into --dir as f_0000.png (frame index from t = 0)"""
    outdir = os.path.join(HERE, arg("--dir", "out/look")); os.makedirs(outdir, exist_ok=True)
    root = build(); render_settings(arg("--samples", 32, int), arg("--res", 0.5, float))
    global BELL_WAVE; BELL_WAVE = [wave_cross(b["c"][2]) for b in BAUBLES]
    if arg("--los"): return line_of_sight(root, *(float(x) for x in arg("--los").split(":")))
    star = OB["star"].active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    if arg("--anim"):
        t0, t1, shot = arg("--anim").split(":"); fps = float(arg("--fps", STRIKE["FPS"], float))
        f_a = int(round(float(t0) * fps))                     # round 4: files numbered from t0 (t0 < 0 in the pre-roll)
        jobs = [(f / fps, shot, None, os.path.join(outdir, f"f_{f - f_a:04d}.png")) for f in range(f_a, int(round(float(t1) * fps)) + 1)]
    else:
        jobs = [(float(j[0]), j[1], j[2] if len(j) > 2 else None, None) for j in [j.split(":") for j in arg("--jobs", "0.5:open").split(",")]]
    for t, shot, ex, out in jobs:
        s, v, o, R = pose_sled(root, t); light_baubles(t); light_at(t)
        star.default_value = float(arg("--starOn", 40.0, float)) if t >= RG.RJ["t_notes"][-1] else float(arg("--starE", 2.0, float))
        if t >= RG.T_BURST: star.default_value = 80.0 + 160.0 * math.exp(-(t - RG.T_BURST) / 0.35)   # the wave reaches the star
        if ex is not None: bpy.context.scene.view_settings.exposure = float(ex)
        bpy.context.view_layer.update()
        for ob in [o_ for o_ in bpy.data.objects if o_.name.startswith(("face", "blush"))]: U.remove(ob)
        mochi_react(t); cascade(t); bpy.context.view_layer.update()
        fa, pp = face_at(t); pos = camera(shot, t, o, R); bell_faces(t, pos)
        gaze = 0.0
        if RG.JUMPSTYLE == "astra2" and t < T_POP:
            # Three frames to notice the drift. Keep looking until buried.
            gaze = _ss(((t - RG.T_APEX) * 30 - 3) / 3)
        face_mochi(pos, None if arg("--face") else fa, pp, 1.25 if t >= V2_START - 0.05 else 1.0, gaze)
        pose_helpers(t, pos); sparkle(t, pos); land_puff(t)
        pose_lights(t, pos); sign_update(t); sled_lights(t)
        if "lantern" in bpy.data.lights:              # v28: 20 for the ride, back to 6 for the jump and the ending (the
            u_ = min(max((t - (RG.T_LIP - 0.6)) / 0.5, 0.0), 1.0)   # jump close-up sits right over the lantern: the face
            bpy.data.lights["lantern"].energy = LANTERN_RIDE + (6.0 - LANTERN_RIDE) * u_ * u_ * (3 - 2 * u_)   # blew out)
            lo_ = bpy.data.objects.get("lantern")      # v29 (director: the popped face "갑자기 얼굴이 어두워보여서"): the
            if lo_ is not None:                        # lantern was buried with the sled; on the pop its LIGHT (the glass
                w_ = min(max((t - T_POP) / 0.15, 0.0), 1.0); w_ = w_ * w_ * (3 - 2 * w_)   # stays hidden) rises in front of
                lo_.location = (0.40 + POP_LANTERN_FWD * w_, -0.13, 0.20 + POP_LANTERN_UP * w_)   # the face, a little brighter
                we_ = min(max((t - T_POP - 0.10) / 0.15, 0.0), 1.0); we_ = we_ * we_ * (3 - 2 * we_)   # v31: brighten only
                if w_ > 0: bpy.data.lights["lantern"].energy = (6.0 + (POP_LANTERN_E - 6.0) * we_) * (0.25 + 0.75 * we_)  # once clear of the snow (it flashed the drift)
        out = out or os.path.join(outdir, f"{shot}_{t:05.2f}{'_e' + ex if ex else ''}.png"); bpy.context.scene.render.filepath = out
        if os.environ.get("WISH_HATPROBE"):                                    # debug: the hat's world size and the body's scale
            hm = OB["hat"].matrix_world; mm = OB["mochi"].matrix_world
            print("HATPROBE", f"{t:.2f}", "hat", tuple(round(v, 4) for v in hm.to_scale()), "mochi", tuple(round(v, 4) for v in mm.to_scale()), "mochi.scale", tuple(round(v, 3) for v in OB["mochi"].scale), flush=True)
        if os.environ.get("WISH_PROBE"):                                       # debug: which object is at screen (x, y)?
            sc_ = bpy.context.scene; cam_ = sc_.camera; dg_ = bpy.context.evaluated_depsgraph_get()
            fr_ = [cam_.matrix_world @ v_ for v_ in cam_.data.view_frame(scene=sc_)]       # TR, BR, BL, TL
            for xy_ in os.environ["WISH_PROBE"].split(";"):
                x_, y_ = (float(z_) for z_ in xy_.split(","))
                top_ = fr_[3].lerp(fr_[0], x_); bot_ = fr_[2].lerp(fr_[1], x_); pt_ = top_.lerp(bot_, y_)
                o_ = cam_.matrix_world.translation; hit_ = sc_.ray_cast(dg_, o_, (pt_ - o_).normalized())
                print("PROBE", xy_, hit_[0], hit_[4].name if hit_[4] else None, tuple(round(c_, 2) for c_ in hit_[1]), flush=True)
        t_ = time.time(); bpy.ops.render.render(write_still=True); print(f"rendered {out} in {time.time() - t_:.1f} s (t {t:.3f}, s {s:.1f}, v {v:.2f})", flush=True)


if __name__ == "__main__":
    main()
