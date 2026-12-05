"""The film's Galton board, in MuJoCo: a hopper of 440 steel balls, a toothed feed wheel that hands them down one at a
time, 24 rows of pins, and 27 bins. All lengths below are in ball diameters (d) unless they end in _m.
The defaults are the film's: 25 mm balls, seed 4, bins 42 d tall, 88 simulated seconds.
  REC=out/h42_s4.npz python board.py        (about 40 minutes; writes every ball's position 480 times a second)

Env: N (balls), SEED (the tiny random offsets of the balls' starting grid), D (ball diameter, m), T (simulated seconds),
     DT, REC (npz path), RECHZ (480), ROWS, PITCH, PEG, DEPTH, EXTRA, HBIN (bin height), DIVH (bin divider half-thickness),
     TC, ZETA, MU (contact time constant, damping ratio, friction), RATE, R0, TAU (the feed wheel's speed-up).
"""
import os, sys, time, math, json
import numpy as np, mujoco

E = os.environ.get
N = int(E("N", 440)); SEED = int(E("SEED", 4)); D = float(E("D", 0.025))                   # ball diameter, m (25 mm steel balls: the board is 1.485 m wide inside)
TS = math.sqrt(D / 0.012)                  # every time below was chosen for 12 mm balls; gravity-driven motion scales as sqrt(size)
DT = float(E("DT", 1e-4 * TS))
ROWS, PITCH, PEG, DEPTH, EXTRA = int(E("ROWS", 24)), float(E("PITCH", 2.2)), float(E("PEG", 0.4)), float(E("DEPTH", 1.15)), int(E("EXTRA", 1))
TC, ZETA, MU = float(E("TC", 5e-4 * TS)), float(E("ZETA", 0.4)), float(E("MU", 0.2))
# the feed speeds up exponentially: R0 balls/s at RAMP0, growing e-fold every TAU seconds until it reaches RATE
RATE = float(E("RATE", 12.0 / TS)); R0 = float(E("R0", 0.5 / TS)); TAU = float(E("TAU", 3.1 * TS)); RAMP0 = 4.0 * TS
T_RAMP = TAU * math.log(RATE / R0); T = float(E("T", 88.0))       # the hopper is empty at about 76 s and the last ball is in its bin at 79.5 s
PRIME = [2.0 * TS, 2.6 * TS, 3.2 * TS]                    # three steps bring the first filled pocket to the edge of the outlet
STEP_T = 0.32 * TS                              # seconds for one pocket step

a = PITCH; b = a * math.sqrt(3) / 2; rp = PEG; gap = DEPTH; nb = ROWS + 1 + 2 * EXTRA; W = nb * a
z_bins = -(ROWS - 1) * b - 1.2 * a; HBIN = float(E("HBIN", 42.0)); z_floor = z_bins - HBIN
# feed wheel: K pockets, each holds one ball between two round teeth, resting on the hub
K = 8; RT = 0.30; CLR = 0.27                # teeth radius, clearance in a pocket
RC = (1 + 2 * RT + CLR) / (2 * math.sin(math.pi / K))      # radius of the tooth centres
RP = RC - 0.15                             # radius of a seated ball's centre
RH = RP - 0.5                              # hub radius
RHS = RP + 0.58                            # inner radius of the housing
CH_W, CH_L = 1.3, 3.0                      # drop chute under the wheel: inner width, length
z_ch0 = rp + 1.2; z_ch1 = z_ch0 + CH_L; zw = z_ch1 + RHS          # chute bottom, chute top, wheel centre
OPEN = 3.5                                 # hopper outlet width, above the wheel
HANG = math.radians(40)                    # hopper wall angle from horizontal
th_top = math.asin(OPEN / 2 / RHS); th_bot = math.asin(CH_W / 2 / RHS)
z_lip = zw + RHS * math.cos(th_top)

g = []; draw = dict(boxes=[], pegs=[], rods=[])       # draw: geometry for the renderer and the debug plot, in d
STAT = 'contype="2" conaffinity="1"'


def box(cx, cz, hx, hz, ang=0.0, hy=None, name=None):
    """a static box in the x-z plane, half-sizes hx, hz, rotated by ang (radians, anticlockwise seen from the front)"""
    hy = gap / 2 if hy is None else hy
    g.append(f'<geom type="box" pos="{cx*D:.7f} 0 {cz*D:.7f}" euler="0 {-math.degrees(ang):.5f} 0" '
             f'size="{hx*D:.7f} {hy*D:.7f} {hz*D:.7f}" {STAT}/>')
    draw["boxes"].append((cx, cz, hx, hz, ang, name or "wall"))


# pins: a staggered lattice; the top row has a pin at x = 0
for k in range(ROWS):
    for j in range(-nb, nb + 1):
        x = (j + (k % 2) / 2) * a
        if abs(x) > W / 2 + 1e-9: continue
        g.append(f'<geom type="cylinder" pos="{x*D:.7f} 0 {-k*b*D:.7f}" euler="90 0 0" size="{rp*D:.7f} {gap/2*D:.7f}" {STAT}/>')
        draw["pegs"].append((x, -k * b))
NPEG = len(draw["pegs"])
# bins
DIVH = float(E("DIVH", 0.15))                  # half the thickness of a bin divider. 0.15: bins two balls wide (zigzag). 0.5: single file, with rounded tops
for j in range(nb + 1):
    if DIVH > 0.3:
        box((j - nb / 2) * a, (z_bins - DIVH + z_floor) / 2, DIVH, (HBIN - DIVH) / 2, name="bin")
        g.append(f'<geom type="cylinder" pos="{(j - nb / 2)*a*D:.7f} 0 {(z_bins - DIVH)*D:.7f}" euler="90 0 0" size="{DIVH*D:.7f} {gap/2*D:.7f}" {STAT}/>')
    else: box((j - nb / 2) * a, (z_bins + z_floor) / 2, DIVH, HBIN / 2, name="bin")
box(0, z_floor - 0.5, W / 2 + 1, 0.5, name="floor")
# drop chute
for s in (-1, 1):
    box(s * (CH_W / 2 + 0.2), (z_ch0 + z_ch1) / 2, 0.2, CH_L / 2, name="chute")
# wheel housing: flat segments around the wheel on both sides, from the hopper lip down to the chute
NSEG = 10
for s in (-1, 1):
    for i in range(NSEG):
        t0 = th_top + (math.pi - th_bot - th_top) * i / NSEG; t1 = th_top + (math.pi - th_bot - th_top) * (i + 1) / NSEG
        tm = (t0 + t1) / 2; half = RHS * math.tan((t1 - t0) / 2) + 0.02; th = 0.25
        cx = s * (RHS + th) * math.sin(tm); cz = zw + (RHS + th) * math.cos(tm)
        box(cx, cz, half, th, ang=-s * tm, name="housing")      # the box's local x runs along the tangent
# hopper: two sloped walls from the lips up to the side walls
x_lip = OPEN / 2; Lh = (W / 2 - x_lip) / math.cos(HANG); TH = 0.4; LIPGAP = 0.35; RLIP = 0.3
for s in (-1, 1):
    mx = s * (x_lip + (Lh + LIPGAP) / 2 * math.cos(HANG)); mz = z_lip + (Lh + LIPGAP) / 2 * math.sin(HANG)   # the wall stops short of the lip
    nx, nz = -s * math.sin(HANG), math.cos(HANG)                # normal, pointing into the hopper
    box(mx - nx * TH, mz - nz * TH, Lh / 2 - LIPGAP / 2, TH, ang=s * HANG, name="hopper")
    # a round lip closes the corner between the sloped wall and the wheel housing; it touches the wheel cavity at the lip point
    # a round lip, flush with the wall's surface (its top is tangent to the wall plane, so no ledge can hold a ball)
    # and tangent to the housing circle from outside
    lx = s * (x_lip + LIPGAP * math.cos(HANG)) - nx * RLIP; lz = z_lip + LIPGAP * math.sin(HANG) - nz * RLIP
    g.append(f'<geom type="cylinder" pos="{lx*D:.7f} 0 {lz*D:.7f}" euler="90 0 0" size="{RLIP*D:.7f} {gap/2*D:.7f}" {STAT}/>')
    draw["rods"].append((lx, lz, RLIP))
z_hop = z_lip + (W / 2 - x_lip) * math.tan(HANG)               # where the sloped walls meet the side walls

# balls: a loose grid in the hopper
rng = np.random.default_rng(SEED); pos = []; zz = z_lip + 1.2; row = 0
while len(pos) < N:                        # staggered rows 1.06 d apart sideways and 0.95 d up: neighbours start 1.09 d apart
    half = min(x_lip + (zz - z_lip) / math.tan(HANG) - 1.3, W / 2 - 1.3)
    nx_ = int(2 * half // 1.06)
    for i in range(nx_):
        if len(pos) >= N: break
        pos.append(((i - (nx_ - 1) / 2) * 1.06 + (row % 2) * 0.53 - 0.265 + rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), zz))
    zz += 0.95; row += 1
z_top = zz + 2.5
zc = (z_top + z_floor) / 2; hz = (z_top - z_floor) / 2 + 1
for s in (-1, 1):
    g.append(f'<geom type="box" pos="0 {s*(gap/2+1)*D:.7f} {zc*D:.7f}" size="{(W/2+2)*D:.7f} {D:.7f} {hz*D:.7f}" {STAT}/>')   # plates
    box(s * (W / 2 + 0.5), zc, 0.5, hz, name="side")
m = 7800 * 4 / 3 * math.pi * (D / 2) ** 3
balls = "".join(f'<body pos="{p[0]*D:.7f} {p[1]*D:.7f} {p[2]*D:.7f}"><freejoint/><geom type="sphere" size="{D/2:.7f}" mass="{m:.6e}"/></body>'
                for p in pos)
# the wheel: a heavy flywheel on a hinge; its speed is set every step (a motor), so the balls cannot slow it
wg = f'<geom type="cylinder" euler="90 0 0" size="{RH*D:.7f} {gap/2*D*0.96:.7f}" contype="4" conaffinity="1"/>'
for i in range(K):
    t = 2 * math.pi * (i + 0.5) / K
    wg += (f'<geom type="cylinder" pos="{RC*math.sin(t)*D:.7f} 0 {RC*math.cos(t)*D:.7f}" euler="90 0 0" '
           f'size="{RT*D:.7f} {gap/2*D*0.96:.7f}" contype="4" conaffinity="1"/>')
wheel = f'<body name="wheel" pos="0 0 {zw*D:.7f}"><joint name="wheel" type="hinge" axis="0 1 0" armature="100.0" damping="0"/>{wg}</body>'
xml = f"""<mujoco><option timestep="{DT}" cone="pyramidal" solver="CG" iterations="50" tolerance="1e-8"/>
<size memory="4G"/>
<default><geom solref="{TC} {ZETA}" solimp="0.99 0.999 {0.02*D}" friction="{MU} 0.005 0.0001" condim="3"/></default>
<worldbody>{''.join(g)}{wheel}{balls}</worldbody></mujoco>"""
model = mujoco.MjModel.from_xml_string(xml); data = mujoco.MjData(model)
jw = model.joint("wheel"); wq = jw.qposadr[0]; wd = jw.dofadr[0]
bj = [j for j in range(model.njnt) if model.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE]
qadr = model.jnt_qposadr[bj]; dadr = model.jnt_dofadr[bj]
ball_geom0 = model.ngeom - N; body_of_geom = model.geom_bodyid
print(f"N={N} W={W:.1f}d ({W*D*1e3:.0f} mm) height={z_top - z_floor:.1f}d ({(z_top-z_floor)*D*1e3:.0f} mm) hopper top {z_top:.1f}d wheel z {zw:.2f}d "
      f"RC={RC:.2f} RP={RP:.2f} RH={RH:.2f} RHS={RHS:.2f} pegs={NPEG} ngeom={model.ngeom} dt={DT}", flush=True)

PSTEP = 2 * math.pi / K
OM_POUR = RATE * PSTEP


def omega(t):
    """the motor's schedule: three single pocket steps (a raised-cosine pulse each), then a feed that speeds up e-fold every TAU seconds to RATE"""
    for t0 in PRIME:
        if t0 <= t < t0 + STEP_T: return PSTEP / STEP_T * (1 - math.cos(2 * math.pi * (t - t0) / STEP_T))
    if t >= RAMP0: return PSTEP * min(R0 * math.exp((t - RAMP0) / TAU), RATE)
    return 0.0


REC = E("REC", ""); RECHZ = float(E("RECHZ", 480)); rec = []; recw = []; hits = []; landed = np.full(N, np.nan); landbin = np.full(N, -1)
steps = int(T / DT); chunk = int(0.25 / DT); t0w = time.time(); maxpen = 0.0; prev = np.zeros(0, np.int64)
for c in range(0, steps, chunk):
    tc = time.time()
    for _ in range(chunk):
        data.qvel[wd] = omega(data.time)
        mujoco.mj_step(model, data)
        n = data.ncon
        if n:
            g1 = data.contact.geom[:n, 0]; g2 = data.contact.geom[:n, 1]
            lo = np.minimum(g1, g2); hi = np.maximum(g1, g2)
            pk = (lo < NPEG) & (hi >= ball_geom0)                      # ball on pin (pins are the first geoms)
            if pk.any():
                keys = lo[pk].astype(np.int64) * 100000 + hi[pk]
                new = np.setdiff1d(keys, prev, assume_unique=False)
                for kk in new:
                    bi = int(kk % 100000) - ball_geom0; v = data.qvel[dadr[bi]:dadr[bi] + 3]
                    hits.append((data.time, bi, int(kk // 100000), float(np.linalg.norm(v))))
                prev = keys
            else: prev = np.zeros(0, np.int64)
        if REC and data.time >= len(rec) / RECHZ:
            rec.append(np.stack([data.qpos[qadr], data.qpos[qadr + 1], data.qpos[qadr + 2]], 1).astype(np.float32)); recw.append(data.qpos[wq])
    if data.ncon: maxpen = max(maxpen, float(-data.contact.dist[:data.ncon].min()))
    z = data.qpos[qadr + 2] / D; x = data.qpos[qadr] / D
    nowin = (z < z_bins) & np.isnan(landed); landed[nowin] = data.time; landbin[nowin] = np.clip(np.floor(x[nowin] / a + nb / 2), 0, nb - 1)
    inbin = int((z < z_bins).sum()); hop = int((z > zw).sum()); vmax = float(np.abs(data.qvel[dadr[:, None] + np.arange(3)]).max())
    print(f"t={data.time:6.2f}s {1e3*(time.time()-tc)/chunk:6.2f} ms/step ncon={data.ncon:5d} hopper={hop:4d} binned={inbin:4d} "
          f"vmax={vmax:5.2f} pen={maxpen/D*100:5.2f}%d wheel={math.degrees(data.qpos[wq]):8.1f}deg", flush=True)
    if not np.isfinite(data.qpos).all(): print("NaN"); break
    if inbin == N and vmax < 0.02: break

z = data.qpos[qadr + 2] / D; x = data.qpos[qadr] / D; y = data.qpos[qadr + 1] / D
sel = z < z_bins; idx = np.clip(np.floor(x[sel] / a + nb / 2).astype(int), 0, nb - 1); h = np.bincount(idx, minlength=nb)
ideal = np.array([math.comb(ROWS, k - EXTRA) if 0 <= k - EXTRA <= ROWS else 0 for k in range(nb)]) / 2 ** ROWS * sel.sum()
kk = np.arange(nb); mean = (h * kk).sum() / max(1, h.sum()); sd = math.sqrt((h * (kk - mean) ** 2).sum() / max(1, h.sum()))
esc = int(((np.abs(x) > W / 2) | (np.abs(y) > gap) | (z < z_floor - 1)).sum())
print("bins  ", h.tolist()); print("ideal ", np.round(ideal).astype(int).tolist())
print(f"mean {mean - (nb - 1) / 2:+.2f} bins from centre, sd {sd:.2f} (textbook {math.sqrt(ROWS)/2:.2f}), binned {int(sel.sum())}/{N}, "
      f"escaped {esc}, deepest overlap {maxpen/D*100:.2f}% d, pin hits {len(hits)}, wall {time.time()-t0w:.0f}s, sim {data.time:.2f}s")
if REC:
    np.savez_compressed(REC, pos=np.array(rec), wheel=np.array(recw, np.float32), hz=RECHZ, D=D, pegs=np.array(draw["pegs"], np.float32),
                        boxes=np.array([bx[:5] for bx in draw["boxes"]], np.float32), rods=np.array(draw["rods"], np.float32), box_names=np.array([bx[5] for bx in draw["boxes"]]),
                        hits=np.array(hits, np.float32).reshape(-1, 4), landed=landed, landbin=landbin, bins=h, ideal=ideal,
                        params=json.dumps(dict(DIVH=DIVH, N=N, ROWS=ROWS, PITCH=PITCH, PEG=PEG, DEPTH=DEPTH, EXTRA=EXTRA, nb=nb, W=W, a=a, b=b, rp=rp, gap=gap,
                                               z_bins=z_bins, z_floor=z_floor, HBIN=HBIN, K=K, RT=RT, RC=RC, RP=RP, RH=RH, RHS=RHS, zw=zw,
                                               z_ch0=z_ch0, z_ch1=z_ch1, CH_W=CH_W, OPEN=OPEN, HANG=HANG, z_lip=z_lip, z_hop=z_hop, z_top=z_top,
                                               TC=TC, ZETA=ZETA, MU=MU, DT=DT, RATE=RATE, R0=R0, TAU=TAU, RAMP0=RAMP0, PRIME=PRIME, SEED=SEED,
                                               sd=sd, mean=mean - (nb - 1) / 2, maxpen=maxpen / D)))
