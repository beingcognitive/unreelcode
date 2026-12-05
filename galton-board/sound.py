"""The film's sound, synthesized from the simulation's own recorded motion: no recordings, no samples.
Every abrupt change of a ball's velocity is a knock at that instant, as loud as the change is large, panned by where it happened:
a short burst of noise over the low, damped modes of the board. Hundreds a second add up to the hiss of the pour.
  TAIL="68.530:3.2,68.863:1.9,69.063:1.0" METAL=0.62 FLOOR=0 python sound.py out/h42_s4.npz out/final.wav "6.8:22:1,32:81.5:1"
The last argument is the film's time map: the simulated stretches it shows and their speed (here 6.8-22 s and 32-81.5 s, both real time).
TAIL adds the end card's three clinks ("film time:loudness"): the only sounds in the film that are not read from the simulation.
"""
import sys, os, json, math, wave
import numpy as np


def fftconvolve(x, k):
    m = len(x) + len(k) - 1; N = 1 << (m - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(k, N), N)[:m]


REC, OUT = sys.argv[1], sys.argv[2]
Z = np.load(REC, allow_pickle=True); Q = json.loads(str(Z["params"])); D = float(Z["D"])
# the film's time map: "sim0:sim1:speed,..." (a stretch shown at 3x plays its contacts three times as densely, at their own pitch)
MAP = [tuple(float(v) for v in m.split(":")) for m in (sys.argv[3] if len(sys.argv) > 3 else f"0:{len(Z['pos']) / float(Z['hz'])}:1").split(",")]
LEN = sum((b_ - a_) / v for a_, b_, v in MAP)


def film(t):                        # simulated time -> film time; nan outside the map
    t = np.asarray(t, float); out = np.full(t.shape, np.nan); acc = 0.0
    for a_, b_, v in MAP:
        m = (t >= a_) & (t < b_); out[m] = acc + (t[m] - a_) / v; acc += (b_ - a_) / v
    return out


T0, T1 = 0.0, LEN
TAIL = [tuple(float(v) for v in q.split(":")) for q in os.environ.get("TAIL", "").split(",") if q]     # a few extra clinks after the film, "time:loudness,..." (the end card's little joke; not from the simulation)
SR = 48000; n = int((max([T1 - T0] + [q[0] for q in TAIL]) + 1.5) * SR); rng = np.random.default_rng(7)
pegs = Z["pegs"]; W = Q["W"] * D


def kernel(freqs, decays, amps, click=0.0, dur=0.12):
    t = np.arange(int(dur * SR)) / SR; k = np.zeros(len(t))
    for f, d, a in zip(freqs, decays, amps): k += a * np.sin(2 * np.pi * f * t) * np.exp(-t / d)
    if click: k[:int(0.0015 * SR)] += click * rng.standard_normal(int(0.0015 * SR)) * np.hanning(int(0.0015 * SR) * 2)[int(0.0015 * SR):]
    k[:24] *= np.linspace(0, 1, 24); return k


def knock(lo, hi, decay, body, dur=0.10):
    """a heavy ball on a pin set in wood: not a ring but a knock. A few ms of noise in a band, over short, low, damped modes of the board."""
    m = int(dur * SR); t = np.arange(m) / SR
    F = np.fft.rfft(rng.standard_normal(m) * np.exp(-t / decay)); f = np.fft.rfftfreq(m, 1 / SR)
    F *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4); k = np.fft.irfft(F, m) * np.exp(-t / (decay * 2.5))
    k /= np.abs(k).max() + 1e-9
    for fb, db, ab in body: k += ab * np.sin(2 * np.pi * fb * t) * np.exp(-t / db)
    k[:16] *= np.linspace(0, 1, 16); return k


# The knocks are read from the recorded paths: wherever a ball changes velocity abruptly, it struck something, and the size of the
# change is how hard. (The contact log is not used: a ball resting or rolling on a pin makes and breaks contact many times a second,
# which sounded like a ratchet.) Among the pins it is a pin, in the bins another ball or a divider, on the floor it is wood.
P = Z["pos"]; hz = float(Z["hz"]); zb = Q["z_bins"] * D; zfl = Q["z_floor"] * D; zch = Q["z_ch0"] * D
V = np.diff(P, axis=0) * hz; dv = np.linalg.norm(V[1:] - V[:-1], axis=2)
ti, bi = np.where((dv > 0.35) & (P[1:-1, :, 2] < zch)); o = np.lexsort((ti, bi)); ti = ti[o]; bi = bi[o]
grp = np.cumsum(np.r_[True, (bi[1:] != bi[:-1]) | (ti[1:] - ti[:-1] > 0.012 * hz)]) - 1          # one knock per ball in any 12 ms: its hardest sample
amp = np.zeros(grp[-1] + 1); np.maximum.at(amp, grp, dv[ti, bi]); first = np.r_[True, grp[1:] != grp[:-1]]; ti = ti[first]; bi = bi[first]
ft = film((ti + 1) / hz); ok = np.isfinite(ft); ft = ft[ok]; ti = ti[ok]; bi = bi[ok]; amp = amp[ok]
x = P[ti + 1, bi, 0]; z = P[ti + 1, bi, 2]; wood = z - zfl < 0.75 * D; inbin = (z < zb - D) & ~wood; pin = ~wood & ~inbin
print("knocks: pins", int(pin.sum()), "bins", int(inbin.sum()), "floor", int(wood.sum()))
NV = 40; L = np.zeros(n); R = np.zeros(n)
voice = (np.round(x / (Q["a"] * D) * 2).astype(int) * 31 + np.round(z / (Q["b"] * D)).astype(int) * 17) % NV      # a pin keeps its voice
i = (ft * SR).astype(int); a = (amp / 0.8) ** 1.5 * rng.uniform(0.8, 1.0, len(amp)); th = (np.clip(x / (W / 2), -1, 1) * 0.75 + 1) * math.pi / 4
M = float(os.environ.get("METAL", 0.5))                 # how much steel there is in a knock: short, high, inharmonic partials (0 = noise only)
def ring(f0): return [(f0, 0.007, M), (f0 * 1.47, 0.005, M * 0.7), (f0 * 2.09, 0.003, M * 0.4)]
kc = knock(1500, 10000, 0.0022, ring(6800), dur=0.06)
FLOOR = float(os.environ.get("FLOOR", 1.0))            # 0 = no wooden thump under a landing ball, only the steel click
BASS = float(os.environ.get("BASS", 1.0))               # the wood floor under a landing ball: 1 = as first approved, more = a deeper, drum-like thump
kw = knock(150, 900, 0.010, [(98, 0.055, 0.7 * (BASS - 1)), (170, 0.035 + 0.01 * (BASS - 1), 0.8), (310, 0.022, 0.5)], dur=0.3)
kern = [knock(rng.uniform(900, 1600), rng.uniform(7000, 11000), rng.uniform(0.002, 0.0035),
              [(rng.uniform(230, 340), 0.010, 0.07), (rng.uniform(450, 700), 0.008, 0.07)] + ring(rng.uniform(4200, 7600))) for _ in range(NV)]
jobs = [(kern[v], pin & (voice == v), 1.0) for v in range(NV)] + [(kc, inbin, 1.0), (kw, wood, 0.45 * (1 + 0.3 * (BASS - 1)) * FLOOR), (kc, wood, 0.3 if FLOOR else 0.7)]
for kk, m, g in jobs:
    m = m & (i < n - len(kk))
    if not m.any(): continue
    il = np.zeros(n); ir = np.zeros(n); np.add.at(il, i[m], a[m] * np.cos(th[m])); np.add.at(ir, i[m], a[m] * np.sin(th[m]))
    L += g * fftconvolve(il, kk)[:n]; R += g * fftconvolve(ir, kk)[:n]

for tq, aq in TAIL:
    kk = kern[3]; j0 = int(tq * SR); L[j0:j0 + len(kk)] += aq * 0.7071 * kk; R[j0:j0 + len(kk)] += aq * 0.7071 * kk
# a small quiet room: 0.4 s of decaying noise, different in each ear
t = np.arange(int(0.45 * SR)) / SR
def room(x, seed):
    ir_ = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t / 0.085); ir_[:int(0.004 * SR)] = 0
    return fftconvolve(x, ir_)[:n] * 0.012
L, R = L + room(L, 1) + 0.4 * room(R, 3), R + room(R, 2) + 0.4 * room(L, 4)
def shelf(x, f0=3500.0, gain=float(__import__("os").environ.get("BRIGHT", 1.5))):      # a gentle lift of everything above a few kHz
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(F * (1 + (gain - 1) * f ** 2 / (f ** 2 + f0 ** 2)), len(x))
L, R = shelf(L), shelf(R)
pk = np.percentile(np.abs(np.r_[L, R]), 99.97); g = 1.5 / pk
S = np.tanh(np.stack([L, R], 1) * g) * 0.62                  # soft limit for the loudest ticks, and a ceiling 2 dB under full scale: lossy encoding overshoots the peaks
fade = int(0.02 * SR); S[:fade] *= np.linspace(0, 1, fade)[:, None]
with wave.open(OUT, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((S * 32000).astype(np.int16).tobytes())
sec = [float(np.sqrt((S[i * SR:(i + 1) * SR] ** 2).mean())) for i in range(len(S) // SR)]
print("seconds", len(S) / SR, "rms per 5 s:", [round(20 * math.log10(max(1e-6, np.mean(sec[i:i + 5]))), 1) for i in range(0, len(sec), 5)])
