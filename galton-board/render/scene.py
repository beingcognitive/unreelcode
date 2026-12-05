"""The film's picture: the Galton board and its room, built in Blender 5.1 Cycles from a board.py recording.
Everything is procedural: every mesh and material is made here, with no downloaded models, image textures or HDRIs.
The scene is modelled at a 3 mm reference ball and enlarged to the recording's ball size before rendering.
  Blender -b --factory-startup --python render/scene.py -- --rec out/h42_s4.npz --cam wide --time 60 --out out/look/wide.png
  ... --cam tour --t0 32.0 --tour 52,54,64,66 --seq 0 --end 40 --out out/final/c_tour        (video frames 0-39 of a shot; see render/final.sh)

--cam   wide | feed (the wheel) | macro (among the pins) | one (travels with --ball, then draws back) | tour (wide, pushes in to the bins and back)
--t0    simulated time of the shot's first frame; a shot always plays in real time, 30 frames a second
--back wood --metal steel --gold 1 --shutter 0.5      the film's look: walnut back panel, steel pins and bars, ball 1 in brass, a 1/120 s shutter
--proj  instead of rendering, write where given points fall in the picture (curve.py uses it to place the bell curve)
"""
import sys, os, math
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import bl_util as U  # noqa: E402
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None, cast=str):
    return cast(ARGS[ARGS.index(name) + 1]) if name in ARGS else default

import json
Z = np.load(os.path.join(ROOT, arg("--rec", "out/h42_s4.npz")), allow_pickle=True)
Q = json.loads(str(Z["params"])); D = float(Z["D"]); HZ = float(Z["hz"])
P = Z["pos"]                               # (frames, balls, xyz) in metres
# The scene is modelled at a 3 mm reference ball and then enlarged S times (textures stay at their real size).
# --scale on a 3 mm recording uses dynamic similarity: lengths x S, times x sqrt(S).
S = D / 0.003
if "--scale" in ARGS and abs(S - 1) < 1e-6: S = arg("--scale", 1.0, float); HZ /= math.sqrt(S)
else: P = P * (0.003 / D)
D = 0.003
PEGS = Z["pegs"] * D; WH = Z["wheel"]
rp, r, a, W = Q["rp"] * D, D / 2, Q["a"] * D, Q["W"] * D
nb, zb, zf = Q["nb"], Q["z_bins"] * D, Q["z_floor"] * D
gap = Q["gap"] * D; zw = Q["zw"] * D
TOP = (Q["z_lip"] + arg("--hop", Q["z_top"] - Q["z_lip"] if "R0" in Q else 17.0, float)) * D     # inner top of the cavity: the hopper is drawn this many d tall
FR = 0.011                    # frame bar width
GL = 0.003                    # front sheet thickness
BK = 0.006                    # back panel thickness
BASE_H, BASE_D = 0.014, 0.07
ZT = zf - FR - BASE_H         # table top
RY = Matrix.Rotation(math.pi / 2, 3, "X")
BIG = S > 1.5                 # the large machine stands on the floor of a room, 1.2 m in front of a wall
WY = 1.2 / S if BIG else 0.62 # wall position (build units)


def mat_wood(name, c1, c2, k=90.0, stretch=0.04, axis=2, rough=0.45, coat=0.4, bump=0.00006, plank=None, pore=0.8):
    """wood, in object coordinates: growth bands, fine fibre streaks and short dark pores, all stretched along `axis`.
    Every object gets its own piece (Object Info > Random). plank=(width, across_axis) cuts the surface into boards."""
    m, nt, p = U.new_mat(name)
    tc = U.node(nt, "ShaderNodeTexCoord", (-1500, 0)); oi = U.node(nt, "ShaderNodeObjectInfo", (-1500, -300))
    cb = U.node(nt, "ShaderNodeCombineXYZ", (-1350, -300))
    for i, mul in enumerate((3.1, 5.7, 4.3)): U.link(nt, U.math_node(nt, "MULTIPLY", oi.outputs["Random"], vb=mul), cb.inputs[i])
    v = U.node(nt, "ShaderNodeVectorMath", (-1200, 0)); v.operation = "ADD"
    U.link(nt, tc.outputs["Object"], v.inputs[0]); U.link(nt, cb.outputs[0], v.inputs[1]); vec = v.outputs[0]; seam = None
    if plank:
        pw, pa = plank; sep = U.node(nt, "ShaderNodeSeparateXYZ", (-1350, 300)); U.link(nt, tc.outputs["Object"], sep.inputs[0])
        q = U.math_node(nt, "MULTIPLY", sep.outputs[pa], vb=1.0 / pw)
        idx = U.math_node(nt, "FLOOR", q); fr = U.math_node(nt, "FRACT", q)
        seam = U.math_node(nt, "LESS_THAN", fr, vb=0.0007 / pw)
        cb2 = U.node(nt, "ShaderNodeCombineXYZ", (-1200, 300))
        for i, mul in enumerate((1.37, 2.11, 0.73)): U.link(nt, U.math_node(nt, "MULTIPLY", idx, vb=mul), cb2.inputs[i])
        v2 = U.node(nt, "ShaderNodeVectorMath", (-1050, 0)); v2.operation = "ADD"
        U.link(nt, vec, v2.inputs[0]); U.link(nt, cb2.outputs[0], v2.inputs[1]); vec = v2.outputs[0]
    def noise(across, along, detail, y):
        mp = U.node(nt, "ShaderNodeMapping", (-900, y)); s = [across] * 3; s[axis] = along; mp.inputs["Scale"].default_value = s
        U.link(nt, vec, mp.inputs["Vector"])
        nz = U.node(nt, "ShaderNodeTexNoise", (-700, y)); nz.inputs["Scale"].default_value = 1.0
        nz.inputs["Detail"].default_value = detail; nz.inputs["Roughness"].default_value = 0.6
        U.link(nt, mp.outputs[0], nz.inputs["Vector"]); return nz.outputs["Fac"]
    n1 = noise(k, k * stretch, 5.0, 0)
    g = nt.nodes.new("ShaderNodeMath"); g.operation = "MULTIPLY_ADD"
    U.link(nt, U.math_node(nt, "SINE", U.math_node(nt, "MULTIPLY", n1, vb=38.0)), g.inputs[0]); g.inputs[1].default_value = 0.5; g.inputs[2].default_value = 0.5
    fib = noise(2600.0, 28.0, 2.0, -250)                      # fibres about 0.4 mm across
    por = U.math_node(nt, "LESS_THAN", noise(6500.0, 160.0, 0.0, -500), vb=0.37)   # pores: short dark dashes
    fac = U.math_node(nt, "ADD", U.math_node(nt, "MULTIPLY", g.outputs[0], vb=0.55), U.math_node(nt, "MULTIPLY", fib, vb=0.45))
    sm = U.node(nt, "ShaderNodeMapRange", (-300, 0)); sm.inputs["From Min"].default_value = 0.22; sm.inputs["From Max"].default_value = 0.80
    U.link(nt, fac, sm.inputs["Value"])
    dark = U.math_node(nt, "MULTIPLY", por, vb=pore)
    if seam is not None: dark = U.math_node(nt, "MAXIMUM", dark, seam)
    mix = U.node(nt, "ShaderNodeMix", (-100, 100)); mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*c1, 1); mix.inputs[7].default_value = (*c2, 1); U.link(nt, sm.outputs[0], mix.inputs["Factor"])
    mix2 = U.node(nt, "ShaderNodeMix", (100, 100)); mix2.data_type = "RGBA"; mix2.inputs[7].default_value = (c2[0] * 0.35, c2[1] * 0.35, c2[2] * 0.35, 1)
    U.link(nt, mix.outputs[2], mix2.inputs[6]); U.link(nt, dark, mix2.inputs["Factor"]); U.link(nt, mix2.outputs[2], p.inputs["Base Color"])
    h = U.math_node(nt, "SUBTRACT", U.math_node(nt, "MULTIPLY", fib, vb=0.4), U.math_node(nt, "MULTIPLY", dark, vb=2.0 if seam is not None else 1.0))
    bp = U.node(nt, "ShaderNodeBump", (-100, -300)); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = bump
    U.link(nt, h, bp.inputs["Height"])
    bv = U.node(nt, "ShaderNodeBevel", (-500, -700)); bv.samples = 6; bv.inputs["Radius"].default_value = 0.0006
    U.link(nt, bv.outputs[0], bp.inputs["Normal"]); U.link(nt, bp.outputs[0], p.inputs["Normal"])
    U.link(nt, U.math_node(nt, "ADD", U.math_node(nt, "MULTIPLY", dark, vb=0.2), vb=rough), p.inputs["Roughness"])
    p.inputs["Coat Weight"].default_value = coat; p.inputs["Coat Roughness"].default_value = 0.08
    return m


def mat_sheet():
    """clear acrylic with hairline scratches, faint finger smudges and dust; shadow rays pass through"""
    m, nt, p = U.new_mat("sheet")
    p.inputs["Base Color"].default_value = (1, 1, 1, 1)
    p.inputs["Transmission Weight"].default_value = 1.0; p.inputs["IOR"].default_value = 1.49
    tc = U.node(nt, "ShaderNodeTexCoord", (-1400, 0))
    def lines(rot, seed):
        mp = U.node(nt, "ShaderNodeMapping", (-1200, 0)); mp.inputs["Rotation"].default_value = (0, rot, 0)
        mp.inputs["Scale"].default_value = (22.0, 1.0, 5200.0); mp.inputs["Location"].default_value = (seed, 0, seed * 0.37)
        U.link(nt, tc.outputs["Object"], mp.inputs["Vector"])
        nz = U.node(nt, "ShaderNodeTexNoise", (-1000, 0)); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 0.0
        U.link(nt, mp.outputs[0], nz.inputs["Vector"])
        return U.math_node(nt, "LESS_THAN", U.math_node(nt, "ABSOLUTE", U.math_node(nt, "SUBTRACT", nz.outputs["Fac"], vb=0.5)), vb=0.00028)
    scr = U.math_node(nt, "MAXIMUM", U.math_node(nt, "MAXIMUM", lines(0.35, 1.0), lines(-0.9, 5.0)), lines(1.4, 9.0))
    # smudges: a few soft patches with a fine ridge pattern
    sn = U.node(nt, "ShaderNodeTexNoise", (-1000, -300)); sn.inputs["Scale"].default_value = 26.0; sn.inputs["Detail"].default_value = 2.0
    U.link(nt, tc.outputs["Object"], sn.inputs["Vector"])
    sm = U.node(nt, "ShaderNodeMapRange", (-800, -300)); sm.interpolation_type = "SMOOTHSTEP"
    sm.inputs["From Min"].default_value = 0.66; sm.inputs["From Max"].default_value = 0.76
    U.link(nt, sn.outputs["Fac"], sm.inputs["Value"])
    r1 = U.math_node(nt, "MULTIPLY", scr, vb=0.22); r2 = U.math_node(nt, "MULTIPLY", sm.outputs[0], vb=0.012)
    U.link(nt, U.math_node(nt, "MAXIMUM", r1, r2), p.inputs["Roughness"])
    # dust: a small fraction of tiny Voronoi cells become pale specks
    vo = U.node(nt, "ShaderNodeTexVoronoi", (-1000, -600)); vo.inputs["Scale"].default_value = 3800.0
    U.link(nt, tc.outputs["Object"], vo.inputs["Vector"])
    sepc = U.node(nt, "ShaderNodeSeparateColor", (-800, -700)); U.link(nt, vo.outputs["Color"], sepc.inputs[0])
    chosen = U.math_node(nt, "LESS_THAN", sepc.outputs[0], vb=0.022)
    sizev = U.math_node(nt, "MULTIPLY", sepc.outputs[1], vb=0.13)
    near = U.math_node(nt, "LESS_THAN", vo.outputs["Distance"], sizev)
    dust = U.math_node(nt, "MULTIPLY", chosen, near)
    dd = U.node(nt, "ShaderNodeBsdfDiffuse", (-300, -200)); dd.inputs["Color"].default_value = (0.55, 0.52, 0.48, 1)
    mxd = U.node(nt, "ShaderNodeMixShader", (0, 0)); U.link(nt, U.math_node(nt, "MULTIPLY", dust, vb=0.85), mxd.inputs[0])
    U.link(nt, p.outputs[0], mxd.inputs[1]); U.link(nt, dd.outputs[0], mxd.inputs[2])
    lp = U.node(nt, "ShaderNodeLightPath", (-300, 300)); tr = U.node(nt, "ShaderNodeBsdfTransparent", (-300, 100))
    mx = U.node(nt, "ShaderNodeMixShader", (200, 100)); out = nt.nodes["Material Output"]
    U.link(nt, lp.outputs["Is Shadow Ray"], mx.inputs[0]); U.link(nt, mxd.outputs[0], mx.inputs[1])
    U.link(nt, tr.outputs[0], mx.inputs[2]); U.link(nt, mx.outputs[0], out.inputs["Surface"])
    return m


def mat_metal(name, base, tarnish, rough=0.2, brush=(1, 0, 0), streak=0.14, blotch=0.35, pits=0.012, bevel=0.00012, seed=0.0):
    """a worked metal bar: brushed streaks along one axis, uneven tarnish, a few dark pits, soft worn edges.
    brush: the axis the brushing runs along, in object coordinates."""
    m, nt, p = U.new_mat(name); p.inputs["Metallic"].default_value = 1.0
    tc = U.node(nt, "ShaderNodeTexCoord", (-1400, 0))
    def noise(scale, detail=2.0, loc=(0, 0, 0), y=0):
        mp = U.node(nt, "ShaderNodeMapping", (-1200, y)); mp.inputs["Scale"].default_value = scale
        mp.inputs["Location"].default_value = (loc[0] + seed, loc[1] + seed * 0.7, loc[2] - seed * 0.3)
        U.link(nt, tc.outputs["Object"], mp.inputs["Vector"])
        nz = U.node(nt, "ShaderNodeTexNoise", (-1000, y)); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = detail
        U.link(nt, mp.outputs[0], nz.inputs["Vector"]); return nz.outputs["Fac"]
    sc = [9000.0 if b == 0 else 55.0 for b in brush]
    st = noise(sc, 3.0)                                          # brushing streaks
    st2 = noise([v * 0.31 for v in sc], 2.0, (3.1, 1.7, 5.3), -200)
    bl = noise((70.0, 70.0, 70.0), 4.0, (9.0, 2.0, 4.0), -400)   # tarnish patches, about 1.5 cm
    bl2 = noise((420.0, 420.0, 420.0), 3.0, (1.0, 7.0, 2.0), -600)
    pt = noise((11000.0, 11000.0, 11000.0), 0.0, (4.0, 4.0, 4.0), -800)
    blot = U.node(nt, "ShaderNodeMapRange", (-800, -400)); blot.interpolation_type = "SMOOTHSTEP"
    blot.inputs["From Min"].default_value = 0.42; blot.inputs["From Max"].default_value = 0.68
    U.link(nt, U.math_node(nt, "ADD", U.math_node(nt, "MULTIPLY", bl, vb=0.7), U.math_node(nt, "MULTIPLY", bl2, vb=0.3)), blot.inputs["Value"])
    pit = U.math_node(nt, "LESS_THAN", pt, vb=0.14 + pits * 10)      # a small fraction of fine noise cells
    mix = U.node(nt, "ShaderNodeMix", (-500, 200)); mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*base, 1); mix.inputs[7].default_value = (*tarnish, 1)
    U.link(nt, U.math_node(nt, "MULTIPLY", blot.outputs[0], vb=blotch), mix.inputs["Factor"])
    mix2 = U.node(nt, "ShaderNodeMix", (-300, 200)); mix2.data_type = "RGBA"; mix2.inputs[7].default_value = (tarnish[0] * 0.35, tarnish[1] * 0.3, tarnish[2] * 0.25, 1)
    U.link(nt, mix.outputs[2], mix2.inputs[6]); U.link(nt, U.math_node(nt, "MULTIPLY", pit, vb=0.35), mix2.inputs["Factor"])
    U.link(nt, mix2.outputs[2], p.inputs["Base Color"])
    rr = U.math_node(nt, "ADD", U.math_node(nt, "MULTIPLY", st, vb=streak), U.math_node(nt, "MULTIPLY", blot.outputs[0], vb=0.10 * min(1.0, blotch / 0.14)))
    rr = U.math_node(nt, "ADD", U.math_node(nt, "ADD", rr, U.math_node(nt, "MULTIPLY", pit, vb=0.12)), vb=rough - streak * 0.5, clamp=True)
    U.link(nt, rr, p.inputs["Roughness"])
    bv = U.node(nt, "ShaderNodeBevel", (-500, -500)); bv.samples = 6; bv.inputs["Radius"].default_value = bevel
    bp = U.node(nt, "ShaderNodeBump", (-200, -400)); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.000004
    U.link(nt, U.math_node(nt, "ADD", st, U.math_node(nt, "MULTIPLY", st2, vb=0.6)), bp.inputs["Height"])
    U.link(nt, bv.outputs[0], bp.inputs["Normal"]); U.link(nt, bp.outputs[0], p.inputs["Normal"])
    return m


def mat_steel(name="steel", base=(0.63, 0.64, 0.66)):
    """a used chrome-steel bearing ball: near-mirror, with handling haze and a few hairline scratches.
    Each ball gets its own pattern (Object Info > Random shifts the texture)."""
    m, nt, p = U.new_mat(name)
    p.inputs["Base Color"].default_value = (*base, 1); p.inputs["Metallic"].default_value = 1.0
    tc = U.node(nt, "ShaderNodeTexCoord", (-1300, 0)); oi = U.node(nt, "ShaderNodeObjectInfo", (-1300, -300))
    sh = U.node(nt, "ShaderNodeVectorMath", (-1100, 0)); sh.operation = "ADD"
    cb = U.node(nt, "ShaderNodeCombineXYZ", (-1200, -300))
    for k_, mul in enumerate((7.3, 3.1, 5.9)): U.link(nt, U.math_node(nt, "MULTIPLY", oi.outputs["Random"], vb=mul), cb.inputs[k_])
    U.link(nt, tc.outputs["Object"], sh.inputs[0]); U.link(nt, cb.outputs[0], sh.inputs[1])
    nz = U.node(nt, "ShaderNodeTexNoise", (-800, 0)); nz.inputs["Scale"].default_value = 700.0; nz.inputs["Detail"].default_value = 3.0
    U.link(nt, sh.outputs[0], nz.inputs["Vector"])
    def lines(rot, loc):
        mp = U.node(nt, "ShaderNodeMapping", (-900, -400)); mp.inputs["Rotation"].default_value = rot
        mp.inputs["Scale"].default_value = (60.0, 60.0, 42000.0); mp.inputs["Location"].default_value = loc
        U.link(nt, sh.outputs[0], mp.inputs["Vector"])
        n2 = U.node(nt, "ShaderNodeTexNoise", (-700, -400)); n2.inputs["Scale"].default_value = 1.0; n2.inputs["Detail"].default_value = 0.0
        U.link(nt, mp.outputs[0], n2.inputs["Vector"])
        return U.math_node(nt, "LESS_THAN", U.math_node(nt, "ABSOLUTE", U.math_node(nt, "SUBTRACT", n2.outputs["Fac"], vb=0.5)), vb=0.004)
    scr = U.math_node(nt, "MAXIMUM", U.math_node(nt, "MAXIMUM", lines((0.3, 0.2, 0), (1, 2, 3)), lines((1.2, -0.7, 0.4), (5, 1, 8))), lines((-0.6, 1.5, 1.0), (2, 9, 4)))
    haze = U.node(nt, "ShaderNodeMapRange", (-600, 0)); haze.interpolation_type = "SMOOTHSTEP"
    haze.inputs["From Min"].default_value = 0.45; haze.inputs["From Max"].default_value = 0.75; hz_ = [float(v) for v in arg("--haze", "0.03,0.11").split(",")]; haze.inputs["To Min"].default_value = hz_[0]; haze.inputs["To Max"].default_value = hz_[1]
    U.link(nt, nz.outputs["Fac"], haze.inputs["Value"])
    U.link(nt, U.math_node(nt, "MAXIMUM", haze.outputs[0], U.math_node(nt, "MULTIPLY", scr, vb=0.30)), p.inputs["Roughness"])
    bp = U.node(nt, "ShaderNodeBump", (-200, -400)); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.000002
    U.link(nt, scr, bp.inputs["Height"]); U.link(nt, bp.outputs[0], p.inputs["Normal"])
    return m


STEEL = arg("--metal", "brass") == "steel"      # nickel-plated steel instead of brass for pins, bars and screws
BR, BT = ((0.74, 0.75, 0.77), (0.42, 0.42, 0.43)) if STEEL else ((0.80, 0.56, 0.24), (0.36, 0.23, 0.10))


def mat_brass_turned(matte=False):
    """lathe-turned brass: fine concentric tool marks around the pin's own axis (local Y)"""
    m, nt, p = U.new_mat("pin_matte" if matte else "brass_turned")
    c1, c2 = ((0.80, 0.54, 0.21), (0.42, 0.25, 0.10)) if not STEEL else (((0.070, 0.072, 0.078), (0.045, 0.045, 0.048)) if matte else (BR, BT))
    r0 = 0.48 if matte else 0.14
    p.inputs["Base Color"].default_value = (*((0.80, 0.54, 0.21) if not STEEL else BR), 1); p.inputs["Metallic"].default_value = 1.0
    p.inputs["Roughness"].default_value = 0.16
    tc = U.node(nt, "ShaderNodeTexCoord", (-900, 0)); sep = U.node(nt, "ShaderNodeSeparateXYZ", (-700, 0))
    U.link(nt, tc.outputs["Object"], sep.inputs[0])
    x2 = U.math_node(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]); z2 = U.math_node(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])
    rad = U.math_node(nt, "SQRT", U.math_node(nt, "ADD", x2, z2))
    ring = U.math_node(nt, "SINE", U.math_node(nt, "MULTIPLY", rad, vb=2 * math.pi / 0.00028))
    axial = U.math_node(nt, "SINE", U.math_node(nt, "MULTIPLY", sep.outputs["Y"], vb=2 * math.pi / 0.00022))
    h = U.math_node(nt, "ADD", ring, axial)
    bp = U.node(nt, "ShaderNodeBump", (-200, -300)); bp.inputs["Strength"].default_value = 0.04
    bp.inputs["Distance"].default_value = 0.000006
    U.link(nt, h, bp.inputs["Height"])
    bv = U.node(nt, "ShaderNodeBevel", (-500, -500)); bv.samples = 6; bv.inputs["Radius"].default_value = 0.00010
    U.link(nt, bv.outputs[0], bp.inputs["Normal"]); U.link(nt, bp.outputs[0], p.inputs["Normal"])
    # uneven tarnish: each pin a little different (Object Info > Random), darker and duller in patches
    oi = U.node(nt, "ShaderNodeObjectInfo", (-900, 400)); nz = U.node(nt, "ShaderNodeTexNoise", (-700, 400)); nz.inputs["Scale"].default_value = 150.0
    nz.inputs["Detail"].default_value = 3.0; nz.noise_dimensions = "4D"; U.link(nt, tc.outputs["Object"], nz.inputs["Vector"])
    U.link(nt, U.math_node(nt, "MULTIPLY", oi.outputs["Random"], vb=40.0), nz.inputs["W"])
    pat = U.node(nt, "ShaderNodeMapRange", (-500, 400)); pat.interpolation_type = "SMOOTHSTEP"; pat.inputs["From Min"].default_value = 0.40; pat.inputs["From Max"].default_value = 0.85
    U.link(nt, nz.outputs["Fac"], pat.inputs["Value"])
    amt = U.math_node(nt, "MULTIPLY", pat.outputs[0], U.math_node(nt, "ADD", U.math_node(nt, "MULTIPLY", oi.outputs["Random"], vb=0.12), vb=0.02))
    mix = U.node(nt, "ShaderNodeMix", (-300, 400)); mix.data_type = "RGBA"; mix.inputs[6].default_value = (*c1, 1); mix.inputs[7].default_value = (*c2, 1)
    U.link(nt, amt, mix.inputs["Factor"]); U.link(nt, mix.outputs[2], p.inputs["Base Color"])
    rg = U.math_node(nt, "ADD", U.math_node(nt, "MULTIPLY", amt, vb=0.5), vb=r0)
    if STEEL and not matte:      # a lathe-faced part: the highlight is a bright fan turning about the axis, and the tool's rings differ in sheen
        tg = U.node(nt, "ShaderNodeTangent", (-500, -700)); tg.direction_type = "RADIAL"; tg.axis = "Y"
        p.inputs["Anisotropic"].default_value = 0.75; U.link(nt, tg.outputs[0], p.inputs["Tangent"])
        cx = U.node(nt, "ShaderNodeCombineXYZ", (-700, 700)); U.link(nt, rad, cx.inputs[0])
        rn = U.node(nt, "ShaderNodeTexNoise", (-500, 700)); rn.inputs["Scale"].default_value = 700.0; rn.inputs["Detail"].default_value = 4.0
        U.link(nt, cx.outputs[0], rn.inputs["Vector"])
        rg = U.math_node(nt, "ADD", rg, U.math_node(nt, "MULTIPLY", U.math_node(nt, "SUBTRACT", rn.outputs["Fac"], vb=0.5), vb=0.30), clamp=True)
        rg = U.math_node(nt, "ADD", rg, vb=0.10)
        bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.00002
    U.link(nt, rg, p.inputs["Roughness"])
    return m


def mat_anodised():
    """the back panel. Default: pale blue-grey powder-coated metal (fine orange-peel texture).
    A dark --panel colour gives the old black anodised aluminium, brushed along x."""
    m, nt, p = U.new_mat("panel")
    pc = [float(v) for v in arg("--panel", "0.36,0.42,0.50").split(",")]; dark = max(pc) < 0.05
    p.inputs["Base Color"].default_value = (*pc, 1); p.inputs["Metallic"].default_value = 0.0
    p.inputs["Roughness"].default_value = 0.62 if dark else 0.48; p.inputs["Specular IOR Level"].default_value = 0.3 if dark else 0.5
    tc = U.node(nt, "ShaderNodeTexCoord", (-900, 0)); mp = U.node(nt, "ShaderNodeMapping", (-700, 0))
    mp.inputs["Scale"].default_value = (25.0, 1.0, 9000.0) if dark else (2600.0, 2600.0, 2600.0)
    U.link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    nz = U.node(nt, "ShaderNodeTexNoise", (-500, 0)); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 2.0
    U.link(nt, mp.outputs[0], nz.inputs["Vector"])
    bp = U.node(nt, "ShaderNodeBump", (-200, -300)); bp.inputs["Strength"].default_value = 0.25 if dark else 0.35
    bp.inputs["Distance"].default_value = 0.000006 if dark else 0.00002
    U.link(nt, nz.outputs["Fac"], bp.inputs["Height"]); U.link(nt, bp.outputs[0], p.inputs["Normal"])
    return m


def mat_felt(c):
    """wool felt (baize): no gloss, a soft sheen at grazing angles, matted fibres, slightly uneven dye"""
    m, nt, p = U.new_mat("felt")
    p.inputs["Roughness"].default_value = 1.0; p.inputs["Specular IOR Level"].default_value = 0.1
    p.inputs["Sheen Weight"].default_value = 1.0; p.inputs["Sheen Roughness"].default_value = 0.45
    p.inputs["Sheen Tint"].default_value = (min(1, c[0] * 3 + 0.2), min(1, c[1] * 3 + 0.2), min(1, c[2] * 3 + 0.2), 1)
    tc = U.node(nt, "ShaderNodeTexCoord", (-1200, 0))
    def noise(scale, detail, y, rough=0.6):
        nz = U.node(nt, "ShaderNodeTexNoise", (-900, y)); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
        nz.inputs["Roughness"].default_value = rough; U.link(nt, tc.outputs["Object"], nz.inputs["Vector"]); return nz.outputs["Fac"]
    fib = noise(2600.0, 3.0, 0, 0.8); clump = noise(260.0, 3.0, -250); dye = noise(9.0, 4.0, -500)
    v = U.math_node(nt, "ADD", U.math_node(nt, "ADD", U.math_node(nt, "MULTIPLY", fib, vb=0.45), U.math_node(nt, "MULTIPLY", clump, vb=0.35)), U.math_node(nt, "MULTIPLY", dye, vb=0.5))
    mr = U.node(nt, "ShaderNodeMapRange", (-500, 0)); mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.95
    mr.inputs["To Min"].default_value = 0.62; mr.inputs["To Max"].default_value = 1.25; U.link(nt, v, mr.inputs["Value"])
    mix = U.node(nt, "ShaderNodeMix", (-300, 100)); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1.0
    mix.inputs[6].default_value = (*c, 1); cmb = U.node(nt, "ShaderNodeCombineColor", (-400, -100))
    for i in range(3): U.link(nt, mr.outputs[0], cmb.inputs[i])
    U.link(nt, cmb.outputs[0], mix.inputs[7]); U.link(nt, mix.outputs[2], p.inputs["Base Color"])
    bp = U.node(nt, "ShaderNodeBump", (-200, -300)); bp.inputs["Strength"].default_value = 0.8; bp.inputs["Distance"].default_value = 0.0004
    U.link(nt, U.math_node(nt, "ADD", U.math_node(nt, "MULTIPLY", fib, vb=0.5), clump), bp.inputs["Height"]); U.link(nt, bp.outputs[0], p.inputs["Normal"])
    return m


def mat_painted(c):
    """boards painted by brush: the grain and the board joints show through, brush marks run along the boards, thin worn patches"""
    m, nt, p = U.new_mat("painted")
    tc = U.node(nt, "ShaderNodeTexCoord", (-1400, 0)); sep = U.node(nt, "ShaderNodeSeparateXYZ", (-1200, 300)); U.link(nt, tc.outputs["Object"], sep.inputs[0])
    q = U.math_node(nt, "MULTIPLY", sep.outputs["X"], vb=1.0 / 0.14); idx = U.math_node(nt, "FLOOR", q); fr = U.math_node(nt, "FRACT", q)
    seam = U.math_node(nt, "LESS_THAN", fr, vb=0.0012 / 0.14)
    cb = U.node(nt, "ShaderNodeCombineXYZ", (-1100, 100)); U.link(nt, U.math_node(nt, "MULTIPLY", idx, vb=3.7), cb.inputs[2]); U.link(nt, U.math_node(nt, "MULTIPLY", idx, vb=1.3), cb.inputs[0])
    vv = U.node(nt, "ShaderNodeVectorMath", (-1000, 0)); vv.operation = "ADD"; U.link(nt, tc.outputs["Object"], vv.inputs[0]); U.link(nt, cb.outputs[0], vv.inputs[1])
    def noise(scale, detail, y):
        mp = U.node(nt, "ShaderNodeMapping", (-850, y)); mp.inputs["Scale"].default_value = scale; U.link(nt, vv.outputs[0], mp.inputs["Vector"])
        nz = U.node(nt, "ShaderNodeTexNoise", (-650, y)); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = detail
        U.link(nt, mp.outputs[0], nz.inputs["Vector"]); return nz.outputs["Fac"]
    grain = noise((900.0, 900.0, 12.0), 3.0, 0); brush = noise((2600.0, 2600.0, 30.0), 2.0, -250); tone = noise((6.0, 6.0, 2.0), 4.0, -500)
    board = U.node(nt, "ShaderNodeTexWhiteNoise", (-650, 300)); board.noise_dimensions = "1D"; U.link(nt, idx, board.inputs["W"])
    v = U.math_node(nt, "ADD", U.math_node(nt, "ADD", U.math_node(nt, "MULTIPLY", tone, vb=0.5), U.math_node(nt, "MULTIPLY", board.outputs["Value"], vb=0.14)), U.math_node(nt, "MULTIPLY", brush, vb=0.2))
    mr = U.node(nt, "ShaderNodeMapRange", (-400, 0)); mr.inputs["From Min"].default_value = 0.2; mr.inputs["From Max"].default_value = 0.7
    mr.inputs["To Min"].default_value = 0.72; mr.inputs["To Max"].default_value = 1.18; U.link(nt, v, mr.inputs["Value"])
    cmb = U.node(nt, "ShaderNodeCombineColor", (-300, -100))
    for i in range(3): U.link(nt, mr.outputs[0], cmb.inputs[i])
    mix = U.node(nt, "ShaderNodeMix", (-150, 100)); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1.0
    mix.inputs[6].default_value = (*c, 1); U.link(nt, cmb.outputs[0], mix.inputs[7])
    mix2 = U.node(nt, "ShaderNodeMix", (0, 100)); mix2.data_type = "RGBA"; mix2.inputs[7].default_value = (c[0] * 0.25, c[1] * 0.25, c[2] * 0.25, 1)
    U.link(nt, mix.outputs[2], mix2.inputs[6]); U.link(nt, seam, mix2.inputs["Factor"]); U.link(nt, mix2.outputs[2], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.42
    U.link(nt, U.math_node(nt, "ADD", U.math_node(nt, "MULTIPLY", brush, vb=0.25), vb=0.28), p.inputs["Roughness"])
    h = U.math_node(nt, "SUBTRACT", U.math_node(nt, "ADD", U.math_node(nt, "MULTIPLY", grain, vb=0.6), U.math_node(nt, "MULTIPLY", brush, vb=0.5)), U.math_node(nt, "MULTIPLY", seam, vb=4.0))
    bp = U.node(nt, "ShaderNodeBump", (-200, -300)); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.00025
    U.link(nt, h, bp.inputs["Height"]); U.link(nt, bp.outputs[0], p.inputs["Normal"])
    return m


def mat_wall():
    m, nt, p = U.new_mat("wall")
    p.inputs["Base Color"].default_value = (0.16, 0.15, 0.14, 1); p.inputs["Roughness"].default_value = 0.9
    nz = U.node(nt, "ShaderNodeTexNoise", (-500, 0)); nz.inputs["Scale"].default_value = 180.0
    nz.inputs["Detail"].default_value = 5.0
    bp = U.node(nt, "ShaderNodeBump", (-200, -200)); bp.inputs["Strength"].default_value = 0.3
    bp.inputs["Distance"].default_value = 0.0004
    U.link(nt, nz.outputs["Fac"], bp.inputs["Height"]); U.link(nt, bp.outputs[0], p.inputs["Normal"])
    return m


def build():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bk = arg("--back", "flat"); pc_ = [float(v) for v in arg("--panel", "0.36,0.42,0.50").split(",")]
    birch = (mat_felt(pc_) if bk == "felt" else mat_painted(pc_) if bk == "paint" else
             mat_wood("backwood", (0.085, 0.045, 0.022), (0.022, 0.012, 0.007), k=45, axis=2, rough=0.4, coat=0.25, plank=(0.22, 0), pore=0.7) if bk == "wood" else mat_anodised())
    walnut = mat_wood("walnut", (0.150, 0.078, 0.036), (0.030, 0.016, 0.009), k=110, axis=2, rough=0.45, coat=0.15, bump=0.00005)
    walnut_x = mat_wood("walnut_x", (0.150, 0.078, 0.036), (0.030, 0.016, 0.009), k=110, axis=0, rough=0.45, coat=0.15, bump=0.00005)
    dowel = mat_wood("dowel", (0.74, 0.58, 0.38), (0.66, 0.50, 0.31), k=60, axis=1, stretch=0.2, rough=0.4, coat=0.5, bump=0.00001)
    oak = mat_wood("oak", (0.42, 0.28, 0.15), (0.20, 0.12, 0.06), k=40, axis=0, rough=0.38, coat=0.35, bump=0.00008, plank=(0.085, 1), pore=0.6)
    brass = mat_metal("brass_bar", BR, BT, rough=0.24, brush=(1, 0, 0), blotch=0.03 if STEEL else 0.14, pits=0.004, streak=0.26 if STEEL else 0.14)
    brass_v = mat_metal("brass_strip", BR, BT, rough=0.26, brush=(0, 0, 1), seed=3.0, blotch=0.03 if STEEL else 0.14, pits=0.004, streak=0.26 if STEEL else 0.14)
    steel_pin = mat_metal("steel_pin", (0.60, 0.61, 0.63), (0.30, 0.29, 0.28), rough=0.16, brush=(0, 1, 0), blotch=0.2, seed=6.0)
    bead = mat_steel()
    yb, yf = gap / 2, -gap / 2                 # back and front of the cavity
    x0, x1 = -W / 2, W / 2
    # back panel
    bm = bmesh.new(); U.box(bm, (0, yb + BK / 2, (zf + TOP) / 2), (W + 2 * FR, BK, TOP - zf + 2 * FR))
    U.obj_from_bm("back", bm, [birch])
    # frame: sides, bottom, top; from the front of the sheet to the back of the panel
    yc = (yf - GL + yb + BK) / 2; dy = (yb + BK) - (yf - GL)
    for name, c, s, mt in (("fl", (x0 - FR / 2, yc - 0.0005, (zf + TOP) / 2), (FR, dy + 0.001, TOP - zf + 2 * FR), walnut),
                           ("fr", (x1 + FR / 2, yc - 0.0005, (zf + TOP) / 2), (FR, dy + 0.001, TOP - zf + 2 * FR), walnut),
                           ("fb", (0, yc - 0.0005, zf - FR / 2), (W, dy + 0.001, FR), walnut_x),
                           ("ft", (0, yc - 0.0005, TOP + FR / 2), (W, dy + 0.001, FR), walnut_x)):
        bm = bmesh.new(); U.box(bm, c, s); U.bevel_all(bm, 0.0009, 3); U.obj_from_bm(name, bm, [mt], smooth=True, sharp_angle=40)
    # the feed. Hopper walls and drop chute: brass bar, exactly the simulation's boxes
    bm = bmesh.new()
    for (cx, cz, hx, hz_, ang), nm in zip(Z["boxes"], Z["box_names"]):
        if str(nm) not in ("hopper", "chute"): continue
        if str(nm) == "hopper":                  # trim the wall where it would stick out above the drawn hopper
            top = cz + hx * abs(math.sin(ang))
            if top * D > TOP: hx2 = hx - (top * D - TOP) / D / abs(math.sin(ang)) / 2; cx -= math.copysign((hx - hx2) * math.cos(ang), cx); cz -= (hx - hx2) * abs(math.sin(ang)); hx = hx2
        U.box(bm, (cx * D, 0, cz * D), (2 * hx * D, gap - 0.0003, 2 * hz_ * D), rot=Matrix.Rotation(-ang, 3, "Y"))
    for lx, lz, lr in Z["rods"]: U.cyl(bm, (lx * D, 0, lz * D), lr * D, lr * D, gap - 0.0003, segs=32, rot=RY)
    U.obj_from_bm("feed", bm, [brass], smooth=True, sharp_angle=30)
    # the wheel housing: two smooth brass arcs (the simulation uses 10 flat segments a side; the inner faces differ by under 0.02 d)
    tht, thb = math.asin(Q["OPEN"] / 2 / Q["RHS"]), math.asin(Q["CH_W"] / 2 / Q["RHS"]); R0, R1 = Q["RHS"] * D, (Q["RHS"] + 0.5) * D
    bm = bmesh.new(); NA = 72
    for sgn in (-1, 1):
        ang = [tht + (math.pi - thb - tht) * i / NA for i in range(NA + 1)]
        ring = [(sgn * R0 * math.sin(t), R0 * math.cos(t)) for t in ang] + [(sgn * R1 * math.sin(t), R1 * math.cos(t)) for t in reversed(ang)]
        vf = [bm.verts.new((x, -gap / 2 + 0.00007, z + zw)) for x, z in ring]; vb = [bm.verts.new((x, gap / 2, z + zw)) for x, z in ring]      # front 0.08 mm (0.7 mm at film scale) proud of the hopper bars: a clean lap joint, no coincident faces
        n = len(ring)
        for i in range(NA):                      # front and back faces, as quads between the inner and outer arcs
            q = [vf[i], vf[i + 1], vf[n - 2 - i], vf[n - 1 - i]]; bm.faces.new(q if sgn > 0 else q[::-1])
        for i in range(n):
            q = [vf[i], vb[i], vb[(i + 1) % n], vf[(i + 1) % n]]; bm.faces.new(q if sgn > 0 else q[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    U.obj_from_bm("housing", bm, [mat_metal("brass_ring", BR, BT, rough=0.22, brush=(0, 1, 0), seed=11.0, blotch=0.03 if STEEL else 0.14, pits=0.004, streak=0.26 if STEEL else 0.14)], smooth=True, sharp_angle=30)
    # the feed wheel: a turned brass hub with a recessed face and a slotted steel screw, and steel dowel pins for teeth
    wheel = bpy.data.objects.new("wheel", None); U.collection().objects.link(wheel); wheel.location = (0, 0, zw)
    bm = bmesh.new(); U.cyl(bm, (0, 0.0005, 0), Q["RH"] * D, Q["RH"] * D, gap - 0.0010, segs=128, rot=RY)   # front face 1.0 mm behind the sheet
    U.cyl(bm, (0, -gap / 2 + 0.0008, 0), 0.62 * D, 0.62 * D, 0.0006, segs=64, rot=RY)                       # a raised boss, 0.5 mm behind
    hub = U.obj_from_bm("hub", bm, [mat_brass_turned()], smooth=True, sharp_angle=20); hub.parent = wheel
    bm = bmesh.new(); U.cyl(bm, (0, -gap / 2 + 0.00045, 0), 0.40 * D, 0.40 * D, 0.0005, segs=48, rot=RY)
    scr = U.obj_from_bm("screw", bm, [steel_pin], smooth=True, sharp_angle=30); scr.parent = wheel
    bm = bmesh.new(); U.box(bm, (0, -gap / 2 + 0.00019, 0), (0.70 * D, 0.00006, 0.10 * D))
    slot = U.obj_from_bm("slot", bm, [U.principled("slot", base=(0.02, 0.02, 0.02), rough=0.7)]); slot.parent = wheel
    rt_ = Q["RT"] * D; bm = bmesh.new(); U.cyl(bm, (0, 0, 0), rt_, rt_, gap - 0.0004, segs=40, rot=RY)      # teeth: turned steel dowels, chamfered
    fr_ = [e for e in bm.edges if all(v.co.y < -gap / 2 + 0.0002 + 1e-7 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=fr_, offset=0.12 * rt_, offset_type="OFFSET", segments=4, profile=0.5, affect="EDGES")
    tme = bpy.data.meshes.new("tooth"); bm.to_mesh(tme); bm.free(); tme.shade_smooth(); tme.set_sharp_from_angle(angle=math.radians(8)); tme.materials.append(mat_brass_turned())
    for i in range(Q["K"]):
        t = 2 * math.pi * (i + 0.5) / Q["K"]
        o = bpy.data.objects.new(f"tooth{i}", tme); U.collection().objects.link(o); o.parent = wheel
        o.location = (Q["RC"] * math.sin(t) * D, 0, Q["RC"] * math.cos(t) * D); o.rotation_euler = (0, 2.3 * i, 0)
    global WHEEL; WHEEL = wheel
    # brass screws with slots at the frame's corners and mid-sides, each turned to its own angle
    ks = 2.4 / S if BIG else 1.0                # screw heads 14 mm across on the big machine
    bm = bmesh.new(); U.cyl(bm, (0, 0, 0), 0.0030 * ks, 0.0024 * ks, 0.0010 * ks, segs=40, rot=RY)
    sme = bpy.data.meshes.new("screwhead"); bm.to_mesh(sme); bm.free(); sme.shade_smooth(); sme.set_sharp_from_angle(angle=math.radians(30)); sme.materials.append(mat_brass_turned())
    bm = bmesh.new(); U.box(bm, (0, -0.00052 * ks, 0), (0.0046 * ks, 0.0002 * ks, 0.0007 * ks)); slme = bpy.data.meshes.new("screwslot"); bm.to_mesh(slme); bm.free()
    slme.materials.append(U.principled("slot2", base=(0.03, 0.02, 0.015), rough=0.7))
    yfr = (yf - GL) - 0.0005 - 0.0005 * ks
    nsz = 8 if BIG else 3; spots = [(sx, zf - FR / 2 + (TOP - zf + FR) * i / (nsz - 1)) for sx in (x0 - FR / 2, x1 + FR / 2) for i in range(nsz)]
    if BIG: spots += [(x0 + W * i / 4, sz) for sz in (zf - FR / 2, TOP + FR / 2) for i in (1, 2, 3)]
    for k_, (sx, sz) in enumerate(spots):
        for me_ in (sme, slme):
            o = bpy.data.objects.new(f"scr{k_}", me_); U.collection().objects.link(o); o.location = (sx, yfr, sz); o.rotation_euler = (0, 0.7 + 1.9 * k_, 0)
    # base
    bm = bmesh.new(); U.box(bm, (0, yc, ZT + BASE_H / 2), (W + 2 * FR + 0.03, BASE_D, BASE_H)); U.bevel_all(bm, 0.0015, 3)
    U.obj_from_bm("base", bm, [walnut_x], smooth=True, sharp_angle=40)
    # pegs: one turned brass pin, bevelled at the front, instanced
    CL = 0.00012                                   # clearance to the front sheet
    bm = bmesh.new(); U.cyl(bm, (0, CL / 2, 0), rp, rp, gap - CL, segs=64, rot=RY)
    front = [e for e in bm.edges if all(v.co.y < -gap / 2 + CL + 1e-7 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=front, offset=0.10 * rp, offset_type="OFFSET", segments=4, profile=0.5, affect="EDGES")
    bm.faces.ensure_lookup_table(); bm.normal_update()
    cap = max((f for f in bm.faces if f.normal.y < -0.99), key=lambda f: f.calc_area())
    bmesh.ops.inset_region(bm, faces=[cap], thickness=0.04 * rp, depth=0.0)       # keeps the flat cap's shading flat
    me = bpy.data.meshes.new("pin"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(8))
    me.materials.append(mat_brass_turned(matte=STEEL and arg("--pins", "matte") == "matte"))
    for i, (x, z) in enumerate(PEGS):
        ob = bpy.data.objects.new(f"pin{i}", me); U.collection().objects.link(ob); ob.location = (float(x), 0, float(z))
    # bin dividers (brass strip)
    bm = bmesh.new()
    for j in range(1, nb):
        x = (j - nb / 2) * a; dh = Q.get("DIVH", 0.15) * D
        if dh > 0.3 * D:               # single-file bins: thick slats with rounded tops, 0.2 mm (at 3 mm scale) short of the sheet
            U.box(bm, (x, 0.0001, (zb - dh + zf) / 2), (2 * dh, gap - 0.0002, zb - dh - zf)); U.cyl(bm, (x, 0.0001, zb - dh), dh, dh, gap - 0.0002, segs=48, rot=RY)
        else: U.box(bm, (x, 0, (zb + zf) / 2), (2 * dh, gap, zb - zf))
    U.obj_from_bm("dividers", bm, [brass_v if Q.get("DIVH", 0.15) <= 0.3 else mat_wood("slat", (0.150, 0.078, 0.036), (0.030, 0.016, 0.009), k=110, axis=2, rough=0.42, coat=0.2, bump=0.00005)], smooth=True, sharp_angle=30)
    # front sheet
    bm = bmesh.new(); U.box(bm, (0, yf - GL / 2, (zf + TOP) / 2), (W, GL, TOP - zf))
    sh = U.obj_from_bm("sheet", bm, [mat_sheet()]); sh.hide_render = "--nosheet" in ARGS
    # table and wall
    bm = bmesh.new(); U.box(bm, (0, 0.1, ZT - 0.02), (3.0, 1.6, 0.04)); U.obj_from_bm("table", bm, [oak])
    bm = bmesh.new(); U.box(bm, (0, WY, ZT + 1.0), (6.0, 0.02, 3.0)); U.obj_from_bm("wall", bm, [mat_wall()])
    # the room (seen mostly in reflections)
    wallm = mat_wall(); dark = U.principled("dark", base=(0.03, 0.025, 0.02), rough=0.6)
    for name, c, sz in (("wl", (-2.2, 0, ZT + 1.0), (0.02, 6, 3.4)), ("wr", (2.2, 0, ZT + 1.0), (0.02, 6, 3.4)),
                        ("wb", (0, -2.8, ZT + 1.0), (6, 0.02, 3.4)), ("ceil", (0, 0, ZT + 2.2), (6, 6, 0.02)), ("flr", (0, 0, ZT - 0.78), (6, 6, 0.02))):
        bm = bmesh.new(); U.box(bm, c, sz); U.obj_from_bm(name, bm, [wallm])
    for name, c, sz in (("shelf", (1.5, -2.5, ZT + 0.3), (0.9, 0.35, 1.9)), ("door", (-0.9, -2.75, ZT + 0.25), (0.85, 0.06, 2.0)),
                        ("chair", (0.5, -1.2, ZT - 0.3), (0.45, 0.45, 0.9))):
        bm = bmesh.new(); U.box(bm, c, sz); U.obj_from_bm(name, bm, [dark])
    # things on the desk behind the board, out of focus: a stack of cloth-bound books and a pencil in front
    cloth = lambda nm, c: U.principled(nm, base=c, rough=0.85)
    paper = U.principled("pages", base=(0.78, 0.72, 0.60), rough=0.9)
    zz = ZT
    bm = bmesh.new(); U.box(bm, (0, WY - 0.01 - 0.009 / S, ZT + 0.06 / S), (6.0, 0.018 / S, 0.12 / S)); U.obj_from_bm("skirting", bm, [U.principled("skirt", base=(0.62, 0.60, 0.56), rough=0.45)])
    for i, (w_, d_, h_, c, rot, dx) in enumerate(() if S > 1.5 else ((0.21, 0.15, 0.028, (0.10, 0.16, 0.14), 0.10, 0.0), (0.19, 0.135, 0.022, (0.30, 0.09, 0.07), -0.06, 0.006),
                                                 (0.17, 0.12, 0.018, (0.42, 0.36, 0.26), 0.16, -0.004))):
        R = Matrix.Rotation(rot, 3, "Z"); c0 = Vector((-0.19 + dx, 0.24, zz + h_ / 2))
        bm = bmesh.new(); U.box(bm, c0, (w_, d_, h_), rot=R); U.bevel_all(bm, 0.0012, 2); U.obj_from_bm(f"book{i}", bm, [cloth(f"cloth{i}", c)], smooth=True, sharp_angle=40)
        bm = bmesh.new(); U.box(bm, c0 + R @ Vector((0.004, 0.003, 0)), (w_ - 0.004, d_ - 0.002, h_ - 0.005), rot=R); U.obj_from_bm(f"pg{i}", bm, [paper])
        zz += h_
    if BIG:      # things of known size: a wooden stool beside the machine and a light switch on the wall (real metres / S)
        u = 1.0 / S; sx_, sy_ = x1 + FR + 0.24 * u, -0.25 * u
        bm = bmesh.new(); U.cyl(bm, (sx_, sy_, ZT + 0.455 * u), 0.165 * u, 0.165 * u, 0.034 * u, segs=64); U.bevel_all(bm, 0.006 * u, 3)
        U.obj_from_bm("seat", bm, [mat_wood("stool", (0.46, 0.30, 0.16), (0.24, 0.14, 0.07), k=60, axis=0, rough=0.4, coat=0.3)], smooth=True, sharp_angle=40)
        bm = bmesh.new()
        for i in range(4):
            t = math.pi / 4 + i * math.pi / 2; lx_, ly_ = sx_ + 0.115 * u * math.cos(t), sy_ + 0.115 * u * math.sin(t)
            U.cyl(bm, (lx_, ly_, ZT + 0.22 * u), 0.019 * u, 0.016 * u, 0.44 * u, segs=24)
        for i in range(4):
            t = i * math.pi / 2; R = Matrix.Rotation(t, 3, "Z") @ Matrix.Rotation(math.pi / 2, 3, "X")
            U.cyl(bm, (sx_ + 0.081 * u * math.cos(t + math.pi / 2) * 0 + 0.0813 * u * math.cos(t), sy_ + 0.0813 * u * math.sin(t), ZT + 0.16 * u), 0.010 * u, 0.010 * u, 0.163 * u, segs=16, rot=R)
        U.obj_from_bm("legs", bm, [mat_wood("stool_leg", (0.46, 0.30, 0.16), (0.24, 0.14, 0.07), k=60, axis=2, rough=0.4, coat=0.3)], smooth=True, sharp_angle=40)
        wx, wz = x0 - FR - 0.22 * u, ZT + 1.15 * u; white = U.principled("switch", base=(0.80, 0.79, 0.76), rough=0.35)
        bm = bmesh.new(); U.box(bm, (wx, WY - 0.01 - 0.004 * u, wz), (0.086 * u, 0.008 * u, 0.086 * u)); U.bevel_all(bm, 0.002 * u, 2)
        U.box(bm, (wx, WY - 0.01 - 0.010 * u, wz), (0.030 * u, 0.006 * u, 0.050 * u), rot=Matrix.Rotation(0.10, 3, "X"))
        U.obj_from_bm("switch", bm, [white], smooth=True, sharp_angle=40)
    # balls
    bm = bmesh.new(); U.sphere(bm, (0, 0, 0), (r, r, r), segs=(64, 32))
    me = bpy.data.meshes.new("ball"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(bead)
    sub = None
    balls = []
    gold = arg("--gold", -1, int)                # one ball of polished brass: the "one ball" the film asks about (same size; the simulation treats it like the rest)
    for i in range(P.shape[1]):
        ob = bpy.data.objects.new(f"b{i}", me); U.collection().objects.link(ob); balls.append(ob)
    if gold >= 0:
        me2 = me.copy(); me2.materials.clear(); me2.materials.append(mat_steel("brass_ball", (0.86, 0.60, 0.22))); balls[gold].data = me2
    return balls


def pose_blur(balls, f):
    """video frame f at 30 fps; simulation time = t0 + f / (30 * slow). The shutter is sampled at 5 true simulated
    positions, so a ball that bounces while it is open bends at the pin instead of cutting a straight line through it."""
    sh = arg("--shutter", 0.25, float) / 60.0                 # seconds of simulation time
    c = (arg("--t0", 0.0, float) + f / (30.0 * arg("--slow", 1.0, float))) * HZ; h = sh * HZ / 2
    idx = [int(round(min(max(c + k * h / 2, 0), len(P) - 1))) for k in (-2, -1, 0, 1, 2)]
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    for ob in balls + [WHEEL]: ob.animation_data_clear()
    for k, j in enumerate(idx):
        fr = 9.5 + 0.25 * k
        for i, ob in enumerate(balls):
            ob.location = [float(v) * S for v in P[j][i]]; ob.keyframe_insert("location", frame=fr)
        WHEEL.rotation_euler = (0, float(WH[j]), 0); WHEEL.keyframe_insert("rotation_euler", frame=fr)
    for ob in balls + [WHEEL] + list(WHEEL.children): ob.cycles.use_motion_blur = True; ob.cycles.motion_steps = 2    # 5 time samples
    sc = bpy.context.scene; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 1.0
    sc.render.motion_blur_position = "CENTER"; sc.frame_set(10)


def pose(balls, t):
    j = min(int(round(t * HZ)), len(P) - 1)
    for ob, p in zip(balls, P[j]): ob.location = [float(v) * S for v in p]
    WHEEL.rotation_euler = (0, float(WH[j]), 0)


def light():
    """a room: a tall window on the left wall (with glazing bars), a warm lamp on the right, dim ambient"""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("room"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.9, 0.85, 0.8, 1); bg.inputs[1].default_value = arg("--amb", 0.0, float)
    zc = (zf + TOP) / 2
    def area(name, pos, size, power, color, aim=None):
        L = bpy.data.lights.new(name, "AREA"); L.shape = "RECTANGLE"; L.size = size[0]; L.size_y = size[1]
        L.energy = power; L.color = color
        o = bpy.data.objects.new(name, L); U.collection().objects.link(o); o.location = pos
        o.rotation_euler = (Vector(aim or (0, 0, zc)) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); return o
    wpos = Vector((-2.1, arg("--winy", -1.7, float), ZT + 1.05))
    area("window", wpos, (1.3, 1.7), arg("--key", 330.0, float), (0.92, 0.96, 1.0), aim=(0, wpos.y, ZT + 1.05))
    dark = U.principled("bar", base=(0.5, 0.48, 0.45), rough=0.5)
    bm = bmesh.new()
    U.box(bm, wpos + Vector((0.03, 0, 0)), (0.02, 0.05, 1.75)); U.box(bm, wpos + Vector((0.03, 0, 0.2)), (0.02, 1.35, 0.05))
    for k in (-0.33, 0.33): U.box(bm, wpos + Vector((0.03, k, 0)), (0.02, 0.035, 1.75))
    U.box(bm, wpos + Vector((0.03, 0, -0.35)), (0.02, 1.35, 0.035))
    U.obj_from_bm("bars", bm, [dark])
    area("window2", (0.9, -2.72, ZT + 1.15), (0.7, 1.0), arg("--key2", 40.0, float), (0.85, 0.92, 1.0), aim=(0.9, 0, ZT + 1.15))
    area("ceiling", (0.3, -1.2, ZT + 2.15), (0.25, 0.25), arg("--ceil", 6.0, float), (1.0, 0.85, 0.68), aim=(0.3, -1.2, 0))
    area("lamp", (1.2, -1.0, ZT + 0.9), (0.35, 0.35), arg("--fill", 12.0, float), (1.0, 0.78, 0.55))
    # a patch of low sun on the wall behind, through a second window's glazing bars
    sp = bpy.data.lights.new("sun", "SPOT"); sp.energy = arg("--sun", 900.0, float); sp.color = (1.0, 0.80, 0.58); sp.spot_size = math.radians(26); sp.spot_blend = 0.05; sp.shadow_soft_size = 0.012
    so = bpy.data.objects.new("sun", sp); U.collection().objects.link(so); so.location = (-1.9, -0.35, ZT + 0.95)
    tgt = Vector((0.18, WY, ZT + 0.42)); q = (tgt - so.location).to_track_quat("-Z", "Y"); so.rotation_euler = q.to_euler()
    bm = bmesh.new(); Rg = q.to_matrix(); gc = so.location + (tgt - so.location).normalized() * 0.5
    for off, sz in (((0, 0, 0), (0.012, 0.26, 0.004)), ((0, 0.03, 0), (0.26, 0.012, 0.004)), ((-0.075, 0, 0), (0.008, 0.26, 0.004)), ((0.075, 0, 0), (0.008, 0.26, 0.004)),
                    ((0, -0.06, 0), (0.26, 0.008, 0.004)), ((-0.19, 0, 0), (0.16, 0.5, 0.004)), ((0.19, 0, 0), (0.16, 0.5, 0.004)), ((0, 0.19, 0), (0.5, 0.16, 0.004)), ((0, -0.19, 0), (0.5, 0.16, 0.004))):
        U.box(bm, gc + Rg @ Vector(off), sz, rot=Rg)
    gb = U.obj_from_bm("gobo", bm, [dark]); gb.visible_camera = False; gb.visible_glossy = False; gb.visible_diffuse = False
    area("wallwash", (0.5, WY - 0.37, ZT + 1.2), (0.5, 0.5), arg("--wash", 5.0, float), (1.0, 0.93, 0.85), aim=(0, WY, zc))


def camera(pos, target, fov, fstop=None):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cd); U.collection().objects.link(co); sc.camera = co
    co.location = pos; co.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cd.sensor_fit = "VERTICAL"; cd.angle_y = math.radians(fov); cd.clip_start = 0.005; cd.clip_end = 50
    if fstop: cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.focus_distance = (Vector(target) - Vector(pos)).length


def blend_cam(A, B, k, off=None):
    """the camera between two set-ups (position, target, field of view, f-stop), all in unscaled metres: the target and the view direction move
    linearly, the height framed at the target shrinks or grows geometrically, so a push-in feels even"""
    tg = A[1].lerp(B[1], k) + (off or Vector((0, 0, 0))); dr = (A[0] - A[1]).normalized().lerp((B[0] - B[1]).normalized(), k).normalized(); fov = A[2] + (B[2] - A[2]) * k
    hh = [2 * (c[0] - c[1]).length * math.tan(math.radians(c[2]) / 2) for c in (A, B)]
    d_ = math.exp(math.log(hh[0]) + (math.log(hh[1]) - math.log(hh[0])) * k) / (2 * math.tan(math.radians(fov) / 2))
    co = bpy.context.scene.camera; co.location = (tg + dr * d_) * S; co.rotation_euler = (-dr).to_track_quat("-Z", "Y").to_euler()
    co.data.angle_y = math.radians(fov); co.data.dof.aperture_fstop = A[3] + (B[3] - A[3]) * k; co.data.dof.focus_distance = d_ * S


def settings(samples, res):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences; prefs.compute_device_type = "METAL"; prefs.get_devices()
    for dv in prefs.devices: dv.use = dv.type == "METAL"
    sc.cycles.device = "GPU"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 12; sc.cycles.glossy_bounces = 8; sc.cycles.transmission_bounces = 6; sc.cycles.diffuse_bounces = 3
    sc.cycles.transparent_max_bounces = 8; sc.cycles.sample_clamp_indirect = 8.0
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.render.resolution_x = int(1080 * res); sc.render.resolution_y = int(1920 * res); sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = arg("--lookname", "AgX - Medium High Contrast"); sc.view_settings.exposure = arg("--exposure", 0.0, float)
    sc.render.image_settings.file_format = "PNG"


def rescale():
    for me in bpy.data.meshes: me.transform(Matrix.Scale(S, 4))
    for o in bpy.data.objects: o.location = o.location * S
    for L in bpy.data.lights:
        L.energy *= S * S
        if L.type == "AREA": L.size *= S; L.size_y *= S
        else: L.shadow_soft_size *= S
    for c in bpy.data.cameras: c.clip_start *= S; c.clip_end *= S; c.dof.focus_distance *= S


balls = build(); light()
zc = (zf + TOP) / 2; H = TOP - zf + 2 * FR + BASE_H
cam = arg("--cam", "wide")
if cam == "wide":
    dist = 1.1; camera((0.10, -dist, zc + 0.05), (0, 0, zc - 0.006), math.degrees(2 * math.atan(0.5 * H / (0.80 if BIG else 0.90) / dist)), fstop=8)
elif cam == "front":                  # head-on, the whole board
    dist = 1.6; camera((0.0, -dist, zc), (0, 0, zc - 0.004), math.degrees(2 * math.atan(0.5 * H / 0.92 / dist)), fstop=11)
elif cam == "feed":                   # the hopper outlet and the wheel
    camera((-0.035, -0.150, zw + 0.03), (0.0, 0, zw + 0.004), 16, fstop=arg('--fstop', 11.0, float))
elif cam == "macro":
    zm = float(PEGS[:, 1].min()) + 5 * a
    camera((-0.030, -0.120, zm + 0.019), (0.003, 0, zm), 22, fstop=arg('--fstop', 10.0, float))
elif cam == "macrof":                 # head-on, long lens: a ball touching a pin looks like it touches (almost no parallax)
    zm = float(PEGS[:, 1].min()) + 3 * a
    camera((0.0, -0.300, zm), (0.0, 0, zm), 8.9, fstop=arg('--fstop', 16.0, float))
elif cam == "follow":                 # travels with one ball (--ball), smoothed over 0.7 s so the camera glides while the ball bounces
    FOFF = Vector((-0.034, -0.135, 0.021)); camera(tuple(FOFF), (0.0, 0, -0.004), 22, fstop=arg('--fstop', 10.0, float))
elif cam == "tour":                   # the wide view that pushes in to the bins and pulls back: --tour t_in0,t_in1,t_out0,t_out1 (simulated seconds)
    dist = 1.1; CA = (Vector((0.10, -dist, zc + 0.05)), Vector((0, 0, zc - 0.006)), math.degrees(2 * math.atan(0.5 * H / (0.80 if BIG else 0.90) / dist)), 8.0)
    CB = (Vector((0.07, -0.20, zf + 0.085)), Vector((0.0, 0, zf + 0.035)), 30.0, 11.0)
    camera(tuple(CA[0]), tuple(CA[1]), CA[2], fstop=CA[3]); TOUR = [float(v) for v in arg("--tour", "46,48,54,56").split(",")]
    def tour_cam(t):
        e = lambda x: x * x * x * (x * (6 * x - 15) + 10)                       # smootherstep: the move starts and ends at rest
        k = e(min(1.0, max(0.0, (t - TOUR[0]) / (TOUR[1] - TOUR[0])))) * (1 - e(min(1.0, max(0.0, (t - TOUR[2]) / (TOUR[3] - TOUR[2])))))
        blend_cam(CA, CB, k)
elif cam == "one":                    # travels with one ball (--ball) down through the pins, then draws back to the wide view: --tour t_out0,t_out1
    dist = 1.1; CB = (Vector((0.10, -dist, zc + 0.05)), Vector((0, 0, zc - 0.006)), math.degrees(2 * math.atan(0.5 * H / (0.80 if BIG else 0.90) / dist)), 8.0)
    FOFF = Vector((-0.034, -0.135, 0.021)); camera(tuple(FOFF), (0.0, 0, -0.004), 22, fstop=10.0); TOUR = [float(v) for v in arg("--tour", "11,12.6").split(",")]
    def one_cam(t):
        c_ = t * HZ; h_ = int(0.35 * HZ); seg = P[max(0, int(c_) - h_):int(c_) + h_ + 1, arg("--ball", 0, int)]      # the ball's path smoothed over 0.7 s: the camera glides while the ball bounces
        bp_ = Vector([float(v) for v in seg.mean(0)]); x = min(1.0, max(0.0, (t - TOUR[0]) / (TOUR[1] - TOUR[0])))
        k_ = x * x * x * (x * (6 * x - 15) + 10); CA_ = (bp_ + FOFF, bp_ + Vector((0.0, 0, -0.004)), 22.0, 10.0)
        # the ball drops down its bin faster than the smoothed path follows: while the camera draws back it tilts down as far as it must
        # to keep the ball in the picture (never lower than 0.28 of the framed height under the centre), and lets go as the wide view is reached
        hb_ = int(0.06 * HZ); bz = float(P[max(0, int(c_) - hb_):int(c_) + hb_ + 1, arg("--ball", 0, int), 2].mean())
        hh = [2 * (c[0] - c[1]).length * math.tan(math.radians(c[2]) / 2) for c in (CA_, CB)]; hk = math.exp(math.log(hh[0]) + (math.log(hh[1]) - math.log(hh[0])) * k_)
        y_ = (bz - (CA_[1].z + (CB[1].z - CA_[1].z) * k_)) / hk; w_ = 0.05
        blend_cam(CA_, CB, k_, Vector((0, 0, -w_ * math.log1p(math.exp((-0.28 - y_) / w_)) * hk * (1 - k_ ** 3) * min(1.0, k_ * 8))))
elif cam == "bins":
    camera((0.07, -0.20, zf + 0.085), (0.0, 0, zf + 0.035), 30, fstop=arg('--fstop', 11.0, float))
rescale(); pose(balls, arg("--time", 20.0, float))
settings(arg("--samples", 64, int), arg("--res", 0.5, float))
if "--proj" in ARGS:      # write where given world points (real metres, JSON list) fall in the picture, as fractions from the top left
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update(); sc_ = bpy.context.scene
    pts = json.load(open(os.path.join(ROOT, arg("--proj"))))
    out_ = [[(v := world_to_camera_view(sc_, sc_.camera, Vector(q)))[0], 1 - v[1]] for q in pts]
    json.dump(out_, open(os.path.join(ROOT, arg("--out", "out/proj.json")), "w")); sys.exit(0)
if "--seq" in ARGS:      # a shot: video frames --seq to --end. Frames that exist are skipped; a frame is written under a temporary name and renamed when it is whole
    a0 = arg("--seq", 0, int); b0 = arg("--end", 40, int); d = os.path.join(ROOT, arg("--out", "out/look/clip")); os.makedirs(d, exist_ok=True)
    for f in range(a0, b0):
        path = os.path.join(d, f"{f:05d}.png")
        if os.path.exists(path): continue
        pose_blur(balls, f)
        if cam == "tour": tour_cam(arg("--t0", 0.0, float) + f / (30.0 * arg("--slow", 1.0, float)))
        if cam == "one": one_cam(arg("--t0", 0.0, float) + f / (30.0 * arg("--slow", 1.0, float)))
        if cam == "follow":
            c_ = (arg("--t0", 0.0, float) + f / (30.0 * arg("--slow", 1.0, float))) * HZ; h_ = int(0.35 * HZ)
            seg = P[max(0, int(c_) - h_):int(c_) + h_ + 1, arg("--ball", 0, int)]
            bpy.context.scene.camera.location = (Vector([float(v) for v in seg.mean(0)]) + FOFF) * S
        bpy.context.scene.render.filepath = path + ".tmp.png"
        bpy.ops.render.render(write_still=True); os.replace(path + ".tmp.png", path)
else:
    if cam == "tour": tour_cam(arg("--time", 20.0, float))
    if cam == "one": one_cam(arg("--time", 20.0, float))
    bpy.context.scene.render.filepath = os.path.join(ROOT, arg("--out", "out/look/test.png"))
    bpy.ops.render.render(write_still=True)
