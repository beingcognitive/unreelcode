"""Arrangement variations (director, 9 Dec: "the camera is thrilling but the music is a little calm -- show me more
variations"; and a witty end: a last high bell in the air, then the plop).

The melody is fixed: every note is a bell the mochi strikes (strike.py), so the variations are in what plays UNDER it,
in the bells' voice, and in the ending's sound design. Verse 1 stays light in every arrangement; verse 2 (180 bpm, the
camera's swoop) is where they differ. All synthesised here (numpy), no samples.

    python music.py [sleigh|jazz|epic|pop|all]     -> out/music_<name>.wav  (film time: the wav's 0 is story t = -rig.PRE, the film's first frame)

The ending (all arrangements; rig.py times): the band stops dead on the last note -> a whoosh off the kicker -> a high
bell "ting!" at the apex (G6, two octaves over the last note) -> a slide whistle down -> "pomf" into the snow -> a beat
of silence -> "pop!" as the head pops out -> the fairy lights cascade down the tree as a chime run, settling on a soft
bell chord.
"""
import os, sys, math, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
import score as S  # noqa: E402
import rig as RG  # noqa: E402
from audition import felt_piano, write_wav  # noqa: E402

SR = 48000
rng = np.random.default_rng(11)
LEAD = json.load(open(os.path.join(HERE, "out/ride.json")))["LEAD"]
T_LAST = LEAD + S.NOTES[-1]["t"]
T_LIP, T_LAND = RG.T_LIP, RG.T_LAND
T_APEX = RG.T_APEX if RG.FLIGHT is not None else T_LAST + 1.7          # round 17: the rocket's stop (rig)
T_POP = RG.T_POP                         # the head pops out of the drift (rig.py, as scene.py)
T_CASC = RG.CASCADE                      # the fairy-light cascade (rig.py, as scene.py)
PRE = RG.PRE                             # round 4: the opening hop's pre-roll (story t = -PRE is the wav's 0)
FREEZE = float(os.environ.get("FREEZE", 0.1))   # v26 (director: "정점 샷에서 3 프레임정도만 유지"): every sound after the
DUR = RG.T_END + PRE + FREEZE            # apex moves FREEZE s later (compose holds the apex frame as long) -- wav length
L_BEAT = S.NOTES[-1]["beat"]
V2 = S.V2_START


def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)
def tb(b): return LEAD + S.t_of_beat(b)
def bt(b): return 60.0 / S.bpm_at(b)
def ts(n): return np.arange(int(n * SR)) / SR


def filt(x, lo=None, hi=None, order=2):
    """zero-phase FFT filter: high-pass above lo, low-pass below hi (Butterworth-like magnitude)"""
    n = len(x); X = np.fft.rfft(x, 2 * n); f = np.fft.rfftfreq(2 * n, 1 / SR); H = np.ones_like(f)
    if hi: H /= np.sqrt(1 + (f / hi) ** (2 * order))
    if lo: H *= (f / lo) ** order / np.sqrt(1 + (f / lo) ** (2 * order))
    return np.fft.irfft(X * H)[:n]


def env(n, a, tau):
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / tau)


# ---------------------------------------------------------------- voices
HANDBELL = [(1.0, 1.0, 1.0), (3.0, 0.32, 0.45), (4.07, 0.10, 0.30), (5.43, 0.08, 0.22), (6.80, 0.04, 0.15)]


def bell(f0, amp, t60=None):
    """a small golden bell: a tuned handbell's partials (the fundamental, the twelfth, then inharmonic upper modes),
    a bright metal tick at the strike"""
    t60 = t60 or 2.4 * (1046.5 / f0) ** 0.5
    n = int(min(t60 + 0.3, 6.0) * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for r, a, dk in HANDBELL:
        f = f0 * r
        if f > 18000: continue
        y += a * np.sin(2 * np.pi * f * t + rng.random() * 6.28) * np.exp(-t / (t60 * dk / 6.91))
    y *= 1 + 0.04 * np.sin(2 * np.pi * 5.5 * t)                     # a slow shimmer (the bell swinging)
    tick = filt(rng.standard_normal(n) * env(n, 0.0002, 0.0012), lo=3000) * 0.40
    # the cane's knock on the bell (director, 9 Dec: the strikes read as "just passing" -- give the contact a body): a
    # short candy "tok", 0.8-2.5 kHz, gone in ~10 ms
    tok = filt(rng.standard_normal(n) * env(n, 0.0003, 0.006), lo=800, hi=2500) * 0.22
    return amp * (y * np.minimum(1, t / 0.0004) + tick + tok)


def pluck(m, amp, dur=0.6, bright=1.0, nh=12):
    """a plucked string / harp / pizzicato: harmonics that die faster the higher they are"""
    f = mtof(m); n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for k in range(1, nh + 1):
        if f * k > 12000: break
        y += (bright ** (k - 1)) / k * np.sin(2 * np.pi * f * k * t + rng.random() * 6.28) * np.exp(-t / (dur * 0.5 / k ** 0.7))
    return amp * y * np.minimum(1, t / 0.002) * np.clip((dur - t) / 0.03, 0, 1)


def musicbox(m, amp, dur=1.2):
    f = mtof(m); n = int(dur * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.5) + 0.35 * np.sin(2 * np.pi * f * 3.96 * t) * np.exp(-t / 0.12) \
        + 0.15 * np.sin(2 * np.pi * f * 9.1 * t) * np.exp(-t / 0.04)
    return amp * y * np.minimum(1, t / 0.0008)


def saw(m, amp, dur, attack=0.12, release=0.25, detune=(0.997, 1.0, 1.004), hi=3500, nh=24):
    """a string / synth pad: detuned saws, soft attack and release, low-passed"""
    f = mtof(m); n = int((dur + release) * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for d in detune:
        ph = rng.random() * 6.28
        for k in range(1, nh + 1):
            if f * d * k > 9000: break
            y += np.sin(2 * np.pi * f * d * k * t + ph * k) / k
    e = np.minimum(1, t / attack) * np.clip(1 - (t - dur) / release, 0, 1)
    return amp * filt(y * e / len(detune), hi=hi)


def brass(m, amp, dur, release=0.12):
    """a brass stab: a saw whose brightness swells in with the attack"""
    f = mtof(m); n = int((dur + release) * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for k in range(1, 20):
        if f * k > 8000: break
        a_k = 0.012 + 0.006 * k                                       # the higher harmonics come in later
        y += np.sin(2 * np.pi * f * k * t + 0.3 * k) / k * np.minimum(1, t / a_k)
    e = np.minimum(1, t / 0.015) * np.clip(1 - (t - dur) / release, 0, 1) * (0.75 + 0.25 * np.exp(-t / 0.08))
    return amp * y * e


def kick(amp, tau=0.28):
    n = int(0.5 * SR); t = np.arange(n) / SR
    f = 45 + 95 * np.exp(-t / 0.035); ph = 2 * np.pi * np.cumsum(f) / SR
    return amp * (np.sin(ph) * np.exp(-t / tau) + 0.3 * filt(rng.standard_normal(n), lo=2000) * np.exp(-t / 0.004))


def snare(amp, tau=0.12, tone=190):
    n = int(0.45 * SR); t = np.arange(n) / SR
    return amp * (0.7 * filt(rng.standard_normal(n), lo=900, hi=9000) * np.exp(-t / tau) + 0.4 * np.sin(2 * np.pi * tone * t) * np.exp(-t / 0.05))


def brush(amp, tau=0.09):
    n = int(0.3 * SR); return amp * filt(rng.standard_normal(n), lo=2500, hi=11000) * env(n, 0.012, tau)


def clap(amp):
    n = int(0.35 * SR); t = np.arange(n) / SR; e = np.zeros(n)
    for d in (0.0, 0.009, 0.019): e += np.exp(-np.clip(t - d, 0, None) / 0.006) * (t >= d)
    e += 0.5 * np.exp(-t / 0.09)
    return amp * filt(rng.standard_normal(n), lo=900, hi=6000) * e


def hat(amp, tau=0.035):
    n = int(0.3 * SR); return amp * filt(rng.standard_normal(n), lo=7000) * np.exp(-np.arange(n) / SR / tau)


METAL = [3127, 3971, 4519, 5341, 6203, 7480]


def ride(amp, tau=0.7, bell_=False):
    n = int(1.2 * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for f in METAL: y += np.sin(2 * np.pi * f * t + rng.random() * 6.28)
    y = y / len(METAL) * (0.9 if bell_ else 0.35) + 0.4 * filt(rng.standard_normal(n), lo=5000)
    return amp * y * np.exp(-t / tau) * np.minimum(1, t / 0.001)


def crash(amp, tau=1.6):
    n = int(3.0 * SR); t = np.arange(n) / SR
    y = filt(rng.standard_normal(n), lo=2500) + 0.3 * sum(np.sin(2 * np.pi * f * 1.13 * t + rng.random() * 6) for f in METAL) / len(METAL)
    return amp * y * np.exp(-t / tau) * np.minimum(1, t / 0.002)


def sleigh(amp, n_jingles=7, spread=0.03):
    """a shake of sleigh bells: a few tiny jingles (inharmonic high partials) a few ms apart"""
    n = int(0.25 * SR); y = np.zeros(n); t = np.arange(n) / SR
    for j in range(n_jingles):
        d = rng.uniform(0, spread); f = rng.uniform(4200, 7800); i = int(d * SR)
        g = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.48 * t)) * np.exp(-t / 0.045)
        y[i:] += g[:n - i] * rng.uniform(0.5, 1.0)
    return amp * (y / n_jingles + 0.15 * filt(rng.standard_normal(n), lo=6000) * np.exp(-t / 0.03))


def tinkle(amp, n_bells=4, spread=0.07, seed=11):
    """17f: a tiny "딸랑" -- small round bells (harmonic partials 1, 2, 3 at 2.4-3.4 kHz, fast-decaying overtones), no
    metallic clang"""
    r_ = np.random.default_rng(seed); n = int(0.4 * SR); y = np.zeros(n); t = np.arange(n) / SR
    for j in range(n_bells):
        d = r_.uniform(0, spread); f = r_.uniform(2400, 3400); i = int(d * SR)
        g = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.09) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.04)
             + 0.12 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.02)) * np.minimum(1, t / 0.002)
        y[i:] += g[:n - i] * r_.uniform(0.6, 1.0)
    return amp * y / n_bells


def timpani(m, amp, tau=0.9):
    f = mtof(m); n = int(2.0 * SR); t = np.arange(n) / SR
    fr = f * (1 + 0.03 * np.exp(-t / 0.05)); ph = 2 * np.pi * np.cumsum(fr) / SR
    y = np.sin(ph) + 0.5 * np.sin(1.5 * ph) * np.exp(-t / 0.3) + 0.3 * np.sin(1.98 * ph) * np.exp(-t / 0.2)
    return amp * (y * np.exp(-t / tau) + 0.3 * filt(rng.standard_normal(n), hi=600) * np.exp(-t / 0.02))


def roll(amp, dur, voice, rate0=12, rate1=24, cresc=(0.2, 1.0)):
    """a roll (snare / timpani / sleigh): hits accelerating from rate0 to rate1 per second, swelling"""
    hits, t = [], 0.0
    while t < dur:
        u = t / dur; hits.append((t, amp * (cresc[0] + (cresc[1] - cresc[0]) * u ** 1.5))); t += 1 / (rate0 + (rate1 - rate0) * u)
    return hits, voice


def riser(amp, dur):
    """white noise whose band sweeps up and swells (the build into a drop)"""
    n = int(dur * SR); y = np.zeros(n); x = rng.standard_normal(n); k = 8
    for j in range(k):
        a, b = j * n // k, (j + 1) * n // k; fc = 400 * (12000 / 400) ** (j / (k - 1))
        y[a:b] = filt(x, lo=fc * 0.5, hi=fc)[a:b]
    return amp * y * np.linspace(0.05, 1, n) ** 2


# ---------------------------------------------------------------- the ending's sound effects
def whoosh(amp, dur=0.45):
    n = int(dur * SR); x = rng.standard_normal(n); y = np.zeros(n); k = 6
    for j in range(k):
        a, b = j * n // k, (j + 1) * n // k; fc = 500 * 6 ** (j / (k - 1)); y[a:b] = filt(x, lo=fc * 0.6, hi=fc * 1.6)[a:b]
    return amp * y * np.sin(np.pi * np.arange(n) / n) ** 1.5


def slide_whistle(amp, dur=0.5, f0=1700, f1=420):
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur
    f = f0 * (f1 / f0) ** (u ** 1.3) * (1 + 0.012 * np.sin(2 * np.pi * 7 * t)); ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) + 0.08 * filt(rng.standard_normal(n), lo=1500, hi=5000)
    return amp * y * np.minimum(1, t / 0.03) * np.clip((dur - t) / 0.06, 0, 1)


def rise_whoosh(amp, dur):
    """round 17: "붕~" -- air rushing faster and higher all the way up, cut dead at the stop (the "ting" takes over)"""
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur; x = rng.standard_normal(n); y = np.zeros(n); k = 10
    for j in range(k):
        a, b = j * n // k, (j + 1) * n // k; fc = 350 * 9 ** ((j / (k - 1)) ** 1.6); y[a:b] = filt(x, lo=fc * 0.6, hi=fc * 1.7)[a:b]
    f = 380 * (1500 / 380) ** (u ** 1.6); ph = 2 * np.pi * np.cumsum(f) / SR        # a faint slide whistle UP under it
    y = y + 0.35 * np.sin(ph) * (1 + 0.01 * np.sin(2 * np.pi * 7 * t))
    return amp * y * (0.25 + 0.75 * u ** 1.5) * np.minimum(1, t / 0.04) * np.clip((dur - t) / 0.012, 0, 1)


def pomf(amp):
    """"푹": a soft body into deep snow -- a low muffled thump, a crunchy compression, no ring"""
    n = int(0.6 * SR); t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (60 + 40 * np.exp(-t / 0.03)) * t) * np.exp(-t / 0.10)
    body = filt(rng.standard_normal(n), hi=700) * np.exp(-t / 0.12) * 1.4
    crunch = filt(rng.standard_normal(n) * (rng.random(n) < 0.02), lo=1500, hi=6000) * np.exp(-t / 0.18) * 3.0
    return amp * (thump + body + crunch) * np.minimum(1, t / 0.004)


def pop(amp):
    """"뽁": a quick upward bloop as the head pops out"""
    n = int(0.16 * SR); t = np.arange(n) / SR; f = 380 * (1500 / 380) ** (t / 0.16); ph = 2 * np.pi * np.cumsum(f) / SR
    return amp * np.sin(ph) * np.sin(np.pi * t / 0.16) ** 0.7


# ---------------------------------------------------------------- round 12: snow sounds, intro and coda variants
INTRO = os.environ.get("INTRO", "A"); CODA = os.environ.get("CODA", "S")   # v31: S (director: "② 심플")


def snow_crunch(amp, dur, dens0, tau_d, lo=1400, hi=7000, seed=3):
    """snow crystals breaking: many tiny grains (1-4 ms noise bursts), their rate falling off with tau_d"""
    r = np.random.default_rng(seed); n = int(dur * SR); y = np.zeros(n); t = 0.0
    while t < dur:
        rate = dens0 * math.exp(-t / tau_d); t += r.exponential(1.0 / max(rate, 1.0))
        i = int(t * SR); L = int(r.uniform(0.001, 0.004) * SR)
        if i + L >= n: break
        y[i:i + L] += r.standard_normal(L) * np.exp(-np.arange(L) / (L / 3)) * r.uniform(0.3, 1.0)
    return amp * filt(y, lo=lo, hi=hi)


PLUNGE = os.environ.get("PLUNGE", "A")


def soft_bloop(amp, dur=0.22, f0=300, f1=1100):
    """a cute "뽀옥": a round upward bloop, a soft attack, a little wobble in the tail"""
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur
    f = f0 * (f1 / f0) ** (u ** 0.7) * (1 + 0.02 * np.sin(2 * np.pi * 14 * t)); y = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return amp * (y + 0.15 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.minimum(1, t / 0.012) * np.sin(np.pi * np.minimum(u * 1.05, 1)) ** 0.6


def fluffy_plunge(amp, var=None):
    """round 13 (director: "여전히 뭔가 찢어지는 소리 ... 좀더 퐁신~한 소리" / "그냥 푹 하고 바람 빠지는 소리같은 것도"): no high
    crunch grains at all. A: into a pillow -- a muffled low poof; B: air going out -- a "pfff" whose band falls; C: a
    cartoon "pu-ung" -- a soft pitched drop under a fluffy poof"""
    var = var or PLUNGE; n = int(0.7 * SR); t = np.arange(n) / SR
    if var == "A":                                   # round 14 (director: A, "로우 부분을 거의 없애고 높은 쪽만 ... 푸욱~ 하면서 눈에
        # 깊이 파묻히는 느낌"): no thud; an airy "fuuk" (600 Hz - 3.2 kHz) that keeps breathing out while it sinks
        poof = filt(rng.standard_normal(n), lo=600, hi=3200) * np.minimum(1, t / 0.012) * (0.7 * np.exp(-t / 0.10) + 0.35 * np.exp(-t / 0.40))
        return amp * 2.2 * poof
    if var == "B":
        y = np.zeros(n); x = rng.standard_normal(n); k = 6
        for j in range(k):                                           # the band falls as the air goes out
            a_, b_ = j * n // k, (j + 1) * n // k; fc = 1800 * (0.25 ** (j / (k - 1)))
            y[a_:b_] = filt(x, lo=fc * 0.35, hi=fc * 1.2)[a_:b_]
        return amp * 1.7 * y * np.minimum(1, t / 0.006) * np.exp(-t / 0.20)
    f = 260 * (95 / 260) ** np.minimum(t / 0.22, 1.0); tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.16) * 0.45
    poof = filt(rng.standard_normal(n), lo=80, hi=900) * np.minimum(1, t / 0.012) * np.exp(-t / 0.15)
    return amp * (tone + 1.4 * poof) * np.minimum(1, t / 0.006)


def snow_plunge(amp):
    """"푸~욱": into deep powder -- the soft "fff" of displaced snow (no pitched thump: it read as a wooden board), a
    dense crunch that keeps going while the mochi sinks (0.55 s)"""
    n = int(0.9 * SR); t = np.arange(n) / SR
    fff = filt(rng.standard_normal(n), lo=120, hi=900) * np.minimum(1, t / 0.018) * np.exp(-t / 0.30) * 1.6
    body = filt(rng.standard_normal(n), hi=260) * np.minimum(1, t / 0.010) * np.exp(-t / 0.12) * 1.2
    return amp * (fff + body + snow_crunch(1.0, 0.9, 1400, 0.28, seed=5))


def snow_burst(amp):
    """bursting out of the snow: a bright, short crunch + an airy puff; the cute bloop stays, quieter"""
    n = int(0.45 * SR); t = np.arange(n) / SR
    puff = filt(rng.standard_normal(n), lo=300, hi=2500) * np.minimum(1, t / 0.01) * np.exp(-t / 0.09)
    y = snow_crunch(1.0, 0.45, 1800, 0.10, lo=1800, hi=8000, seed=9) + 0.8 * puff
    y[:int(0.16 * SR)] += 0.45 * pop(1.0)
    return amp * y


def intro_jump(var):
    """the hop's take-off sound ("뾰옹" -- the director asked for variations)"""
    if var == "A":                                   # a boing spring
        d = 0.34; n = int(d * SR); t = np.arange(n) / SR; u = t / d
        f0, oc = (196.0, math.log2(587.33 / 196.0)) if os.environ.get("HOPTUNE", "1") == "1" else (230, 1.4)   # final 2 (astra-6.3
        f = f0 * 2 ** (oc * u) * (1 + 0.07 * np.exp(-t / 0.15) * np.sin(2 * np.pi * 19 * t))   # x3 loop idea): G3 (the coda's last G) -> D5 (bell 1)
        y = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
        return 0.11 * y * np.minimum(1, t / 0.006) * np.clip((d - t) / 0.08, 0, 1)
    if var == "B":                                   # a glockenspiel run up
        y = np.zeros(int(0.9 * SR))
        for j, m in enumerate((79, 83, 86, 91)):
            x = bell(mtof(m), 0.07 + 0.01 * j, t60=0.9); i = int(j * 0.045 * SR); y[i:i + len(x)] += x[:len(y) - i]
        return y
    d = 0.30; n = int(d * SR); t = np.arange(n) / SR; u = t / d       # C: an airy "whee"
    f = 650 * (1900 / 650) ** (u ** 0.8); tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
    air = filt(rng.standard_normal(n), lo=1500, hi=6000) * 0.25
    return 0.09 * (tone + air) * np.minimum(1, t / 0.04) * np.clip((d - t) / 0.07, 0, 1)


def opening(buf):
    """round 4, the hop; round 12: the take-off sound in variants (INTRO), and the landing in the seat is a soft
    cushion puff + a shake of sleigh bells as the sled sets off (the "푸직" is gone)"""
    add(buf, intro_jump(INTRO), RG.T_TAKEOFF - 0.02, -0.1)
    n = int(0.25 * SR); t = np.arange(n) / SR
    SEAT = os.environ.get("SEATSFX", "D")   # 17f: the director chose C, its "퐁" at 70 %
    gC = 0.7 if SEAT == "C" else 1.0
    if SEAT == "D":                        # v24 (director: "푸욱의 소리를 ... 20초부터 나오는 낮은 베이스드럼 소리로"): the
        add(buf, kick(0.19, tau=0.18), RG.T_SEAT, 0.0)   # verse-1 heartbeat kick (kick 0.45 x band 0.45 x lift ~0.75
        gC = 0.0                           # / sfx 0.8), in place of the cushion puff
    add(buf, gC * 0.35 * filt(rng.standard_normal(n), lo=200, hi=1200) * np.minimum(1, t / 0.008) * np.exp(-t / 0.05), RG.T_SEAT, 0.0)   # 17f (director: "썰매에 올라탈 때 쇳소리 ... 의도한거니?"): A the sleigh-bell
    if SEAT == "A":                        # shake (inharmonic 4-8 kHz -- reads metallic, "철컹") | B a tiny "딸랑" (round,
        add(buf, sleigh(0.28), RG.T_SEAT + 0.03, 0.2); add(buf, sleigh(0.176), RG.T_SEAT + 0.20, -0.2)   # round 14: x0.8
    elif SEAT == "B":                      # harmonic small bells, softer) | C none (the cushion "퐁" alone, a bit fuller)
        add(buf, tinkle(0.20), RG.T_SEAT + 0.03, 0.2); add(buf, tinkle(0.11, seed=5), RG.T_SEAT + 0.22, -0.2)
    elif SEAT == "C":
        add(buf, gC * 0.15 * filt(rng.standard_normal(n), lo=150, hi=700) * np.minimum(1, t / 0.01) * np.exp(-t / 0.08), RG.T_SEAT, 0.0)
    if os.environ.get("SEATWHOOSH", "0") == "1":       # v24: the slide-off "파사삭" (SEATWHOOSH=0 mutes it)
        add(buf, whoosh(0.10, dur=0.55), RG.T_SEAT, 0.1)


def coda(buf, t0):
    """the chord as the lights reach the star (the director: "44초 ... 코드가 인상적이지는 않아. 다르게")"""
    if CODA == "A":                                  # a harp glissando up G pentatonic into a warm, shimmering Gmaj9
        gl = [55, 57, 59, 62, 64, 67, 69, 71, 74, 76, 79, 81, 83, 86]
        for j, m in enumerate(gl): add(buf, pluck(m, 0.10, dur=1.2, bright=0.9), t0 - 0.62 + j * 0.045, -0.5 + j / len(gl))
        for m in (43, 55, 62, 66, 69, 71):
            add(buf, saw(m, 0.035, 3.2, attack=0.25, release=1.6, hi=2400), t0, 0.0)
        for j, m in enumerate((86, 90, 93, 98, 93, 98)): add(buf, bell(mtof(m), 0.05, t60=2.5), t0 + 0.15 + j * 0.16, 0.5 - 0.2 * j)
        add(buf, sleigh(0.30), t0 + 0.02, 0.0)
    elif CODA == "S":                                # v29 (director: "쉬머가 너무 과한"): the warm Gmaj9 pad alone, softer,
        for m in (43, 55, 62, 66, 69, 71):           # and two quiet high notes -- no harp run, no celesta flurry, no sleigh
            add(buf, saw(m, 0.030, 3.2, attack=0.35, release=1.8, hi=2000), t0, 0.0)
        for j, m in enumerate((86, 91)): add(buf, bell(mtof(m), 0.04, t60=2.8), t0 + 0.25 + j * 0.45, 0.3 - 0.6 * j)
    elif CODA == "B":                                # the band comes back for one last hit
        add(buf, crash(0.42, tau=2.2), t0, 0.2); add(buf, kick(1.0), t0)
        add(buf, saw(31, 0.25, 2.0, attack=0.005, release=0.6, detune=(1.0,), hi=400, nh=8), t0, 0.0)
        for m in (55, 59, 62, 67, 71, 74):
            add(buf, saw(m, 0.05, 2.4, attack=0.01, release=1.2, hi=3000), t0, 0.0)
        for m in (79, 83, 86, 91): add(buf, bell(mtof(m), 0.08, t60=2.8), t0, 0.3)
        add(buf, sleigh(0.4), t0, -0.2)
    else:                                            # C: a music box plays the song's head (D G G G) slowly, then a chord
        for j, m in enumerate((74, 79, 79, 79)): add(buf, musicbox(m + 12, 0.16, dur=1.6), t0 - 0.9 + j * (0.30 if j < 1 else 0.22) + (0.08 if j > 1 else 0), 0.0)
        for m in (67, 71, 74, 78, 83): add(buf, musicbox(m + 12, 0.08, dur=2.6), t0 + 0.35, 0.0)
        for m in (55, 62, 71): add(buf, saw(m, 0.03, 2.6, attack=0.4, release=1.5, hi=1800), t0 + 0.35, 0.0)


def lights_on(amp, dur=0.45, seed=21):
    """v29b: the sled's lights switching on -- an UNPITCHED glassy sparkle (high, bandpassed noise grains), so it never
    reads as an extra melody note (the panel: don't muddy one-bell-per-note)"""
    r_ = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    g = (r_.random(n) < 0.012 * np.exp(-t / 0.15)) * r_.uniform(0.4, 1.0, n)
    return amp * filt(g, lo=6000, hi=12000) * 3.0 * np.minimum(1, t / 0.005)


def ending(buf, cascade=True):
    if os.environ.get("SLEDLIGHT_SFX", "0") == "1": add(buf, lights_on(0.10), 26.05, -0.3)   # v29b: the sled lights on
    if RG.JUMPSTYLE == "rocket":        # round 17: 붕~ (rising, cut dead) | ting + the hang's silence | a short steep whistle
        add(buf, rise_whoosh(0.22, T_APEX - T_LIP + 0.05), T_LIP - 0.05, 0.1)      # down, ending on the "푹"
        add(buf, bell(mtof(91), 0.55, t60=1.6), T_APEX, 0.35)
        add(buf, slide_whistle(0.10, RG.T_LAND - RG.T_DROP + 0.02, 1800, 380), RG.T_DROP, 0.0)
    elif RG.JUMPSTYLE == "astra":
        add(buf, whoosh(0.20), T_LIP - 0.05, 0.2)
        add(buf, bell(mtof(91), 0.46, t60=2.2), T_APEX, 0.35)
        # Let the crest ring by itself. The whistle follows the last half-second
        # of travel and hands off to the powder on its first contact.
        fall = min(0.50, T_LAND - RG.T_DROP)
        add(buf, slide_whistle(0.075, fall), T_LAND - fall, 0.0)
    elif RG.JUMPSTYLE == "astra2":
        add(buf, whoosh(0.20, dur=20 / 30), T_LIP, 0.1)
        add(buf, bell(mtof(91), 0.46, t60=1.6), T_APEX, 0.15)
        whistle = RG.T_DROP + 1 / 30
        add(buf, slide_whistle(0.085, T_LAND - whistle), whistle, 0.0)
    else:
        add(buf, whoosh(0.20), T_LIP - 0.05, 0.2)
        add(buf, bell(mtof(91), 0.55, t60=2.2), T_APEX, 0.35)              # round 13: the high G "ting~" at the apex is back
        add(buf, slide_whistle(0.10), T_APEX + 0.12, 0.0)
    plunge = T_LAND if RG.JUMPSTYLE == "astra2" else T_LAND - 0.01
    add(buf, fluffy_plunge(0.9), plunge, 0.0)                            # round 13: soft ("퐁신~"), variants PLUNGE A/B/C
    add(buf, soft_bloop(0.24), T_POP - 0.01, 0.1)                       # round 13: out with a cute "뽀옥~" only
    add(buf, fluffy_plunge(0.18, "A")[:int(0.25 * SR)], RG.T_FALSE + 0.02, 0.05)   # the false start: a tiny soft poof
    CASC = os.environ.get("CASC", "S1")   # v29 (director: "뾰로로로로롱 ... 너무 현란하지 않고 심플하게"): A the 12-note run |
    if cascade and CASC == "A":            # S1 a slow 4-note arpeggio | S2 a soft shimmer swell + one bell at the star
        run = [98, 95, 93, 91, 88, 86, 83, 81, 79, 76, 74, 71][::-1]    # round 8: the lights CLIMB -- B4 up to D7
        for j, m in enumerate(run):
            u = j / (len(run) - 1); t = T_CASC[0] + (T_CASC[1] - T_CASC[0]) * u ** 0.85
            add(buf, bell(mtof(m), 0.10 + 0.05 * u, t60=1.6), t, 0.6 - 1.2 * u)
    elif cascade and CASC == "S1":
        for j, m in enumerate([79, 83, 86, 91]):                        # G5 B5 D6 G6, evenly up the climb, soft
            u = j / 3; add(buf, bell(mtof(m), 0.085 + 0.025 * u, t60=2.2), T_CASC[0] + (T_CASC[1] - T_CASC[0]) * u, 0.3 - 0.6 * u)
    elif cascade:
        dur = T_CASC[1] - T_CASC[0] + 0.3; n_ = int(dur * SR); tt_ = np.arange(n_) / SR; u_ = tt_ / dur
        sh = np.zeros(n_)
        for m in (79, 86, 91, 95):                                      # a soft glassy pad on G, swelling up
            ph = 2 * np.pi * mtof(m) * tt_ * (1 + 0.002 * np.sin(2 * np.pi * 5 * tt_)); sh += np.sin(ph) + 0.3 * np.sin(2 * ph)
        sh = sh / 4 * (u_ ** 1.6) * np.clip((1 - u_) / 0.08, 0, 1) + 0.25 * filt(rng.standard_normal(n_), lo=5000, hi=11000) * u_ ** 2
        add(buf, 0.045 * sh, T_CASC[0], 0.0)
        add(buf, bell(mtof(91), 0.13, t60=2.4), T_CASC[1], 0.15)          # one "ting" as the lights reach the star
    if cascade:
        coda(buf, T_CASC[1] + 0.05)                                     # round 12: the chord, in variants (CODA)
        for tb, g in (((RG.T_BURST, 1.0), (RG.T_BURST2, 0.8)) if "--fireworks" in sys.argv else ()):   # round 10: off            # round 8: the star's fireworks -- a soft boom,
            n = int(2.6 * SR); tt_ = np.arange(n) / SR                    # a crackle that thins out, a high shimmer
            boom = np.sin(2 * np.pi * (55 + 25 * np.exp(-tt_ / 0.05)) * tt_) * np.exp(-tt_ / 0.25) * np.minimum(1, tt_ / 0.005)
            cr = filt(rng.standard_normal(n) * (rng.random(n) < 0.0025 * np.exp(-tt_ / 1.0)), lo=2000, hi=9000) * 6.0
            add(buf, g * 0.35 * boom, tb, 0.0); add(buf, g * 0.25 * cr, tb + 0.08, -0.3); add(buf, g * 0.25 * cr[::-1][-n:] * 0, tb, 0.3)
            for m, a in ((86, 0.05), (91, 0.05), (95, 0.04), (98, 0.03)):
                add(buf, g * bell(mtof(m), a, t60=2.5), tb + 0.05, 0.4)


# ---------------------------------------------------------------- helpers
def add(buf, x, t, pan=0.0, g=1.0):
    if FREEZE and t > RG.T_APEX + 1e-3: t = t + FREEZE                  # v26: the apex hold
    i = int(round((t + PRE) * SR))
    if i >= len(buf) or i + len(x) <= 0: return
    if i < 0: x = x[-i:]; i = 0
    x = x[:len(buf) - i] * g
    gl, gr = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    buf[i:i + len(x), 0] += x * gl; buf[i:i + len(x), 1] += x * gr


def chord_at(b):
    for c in S.CHORD_LIST:
        if c["beat"] - 1e-6 <= b < c["beat"] + c["dur"] - 1e-6: return c["name"]
    return None


def bar_beats(b0, b1):
    """every beat (1, 2, 3 of the bar) from b0 to b1, as (beat, which 1..3)"""
    b = S.PICKUP + math.ceil((b0 - S.PICKUP) - 1e-6)
    while b < b1 - 1e-6:
        yield b, int(round((b - S.PICKUP) % 3)) + 1; b += 1.0


def melody(buf, amp=0.5):
    lo, hi = min(n["midi"] for n in S.NOTES), max(n["midi"] for n in S.NOTES)
    for n in S.NOTES:
        pan = (-0.5 + (n["midi"] - lo) / (hi - lo)) * 0.6
        add(buf, bell(mtof(n["midi"]), amp, t60=4.0 if n is S.NOTES[-1] else None), LEAD + n["t"], pan)


def waltz_piano(buf, b0, b1, amp=1.0, voicing=None):
    voicing = voicing or S.CHORDS
    for b, w in bar_beats(b0, b1):
        c = chord_at(b)
        if c is None: continue
        if w == 1: add(buf, felt_piano(S.ROOT[c], 0.5 * amp, dur=bt(b) * 1.6), tb(b), -0.2)
        else:
            for m in voicing[c]: add(buf, felt_piano(m, 0.18 * amp, dur=bt(b) * 0.9), tb(b), 0.1)


def in_B(b): return int(b // S.SEC_BEATS) in (2, 5)


# ---------------------------------------------------------------- the arrangements
def arr_sleigh(acc, drm):
    """a sleigh ride: the waltz piano, sleigh bells joining line by line; verse 2 gallops (kick, brushes, pizzicato,
    sleigh bells on every eighth, a string pad, brass stabs in the B line)"""
    waltz_piano(acc, 0, V2)
    for b, w in bar_beats(12.5, V2 - 2):
        if w > 1 or b >= 24: add(drm, sleigh(0.22 if b < 36 else 0.3), tb(b), 0.5)
        if b >= 36: add(drm, sleigh(0.18), tb(b + 0.5), 0.5)
        if b >= 24 and w > 1: add(drm, brush(0.2), tb(b), -0.3)
    hits, v = roll(0.30, tb(V2) - tb(V2 - 2), sleigh, 8, 22, (0.15, 1.0))
    for t, a in hits: add(drm, v(a), tb(V2 - 2) + t, 0.5)
    add(drm, crash(0.35), tb(V2), 0.0)
    for b, w in bar_beats(V2, L_BEAT):
        c = chord_at(b) or "G"; rit = b >= S.RIT_START
        add(drm, sleigh(0.30), tb(b), 0.5); add(drm, sleigh(0.22), tb(b + 0.5), 0.5)
        if w == 1:
            add(drm, kick(0.8), tb(b)); add(acc, pluck(S.ROOT[c] - 12, 0.9, dur=0.5, bright=0.6), tb(b), -0.1)
            add(acc, saw(S.CHORDS[c][1], 0.10, bt(b) * 3, attack=0.2), tb(b), 0.0); add(acc, saw(S.CHORDS[c][2], 0.08, bt(b) * 3, attack=0.2), tb(b), 0.2)
            if in_B(b): [add(acc, brass(m + 12, 0.10, bt(b) * 0.5), tb(b), 0.0) for m in S.CHORDS[c]]
        else:
            if not rit or w == 3: add(drm, snare(0.25, tau=0.07), tb(b), -0.2)
            for m in S.CHORDS[c]: add(acc, felt_piano(m + 12, 0.12, dur=bt(b) * 0.5), tb(b), 0.15)
            if w == 3: add(acc, pluck(S.ROOT[c] - 5, 0.6, dur=0.4, bright=0.6), tb(b), -0.1)
    button(acc, drm)


JAZZ = {"G": [59, 62, 64, 66], "C": [59, 62, 64, 67], "D": [57, 60, 62, 66], "D7": [54, 57, 60, 64], "Am": [55, 60, 62, 64],
        "G7": [53, 57, 59, 64]}                      # 6/9 and 9th voicings, rootless


def walk(c, nxt, w):
    r = S.ROOT[c] - 12; tones = [r, r + 4 if c not in ("Am",) else r + 3, r + 7]
    if w == 3: return S.ROOT[nxt] - 12 + (1 if (S.ROOT[nxt] - S.ROOT[c]) % 12 > 6 else -1)      # approach the next root
    return tones[w - 1]


def arr_jazz(acc, drm):
    """a jazz waltz: rootless 6/9 voicings, an upright bass that starts walking in the second line, brushes; verse 2
    swings hard on the ride cymbal (ding, ding-a ding) with the piano comping off the beat"""
    waltz_piano(acc, 0, 12, voicing=JAZZ)
    for b, w in bar_beats(12, V2):
        c = chord_at(b) or "G"; nxt = chord_at(b + 1) or c
        add(acc, pluck(walk(c, nxt, w), 0.85, dur=bt(b) * 1.1, bright=0.55), tb(b), -0.15)
        if w == 2: [add(acc, felt_piano(m, 0.16, dur=bt(b) * 0.8), tb(b + (0.5 if b >= 24 else 0)), 0.15) for m in JAZZ[c]]
        if b >= 24: add(drm, brush(0.18, tau=0.15 if w == 1 else 0.07), tb(b), 0.3)
    add(drm, ride(0.3, bell_=True), tb(V2), 0.3)
    for b, w in bar_beats(V2, L_BEAT):
        c = chord_at(b) or "G"; nxt = chord_at(b + 1) or c
        add(acc, pluck(walk(c, nxt, w), 1.0, dur=bt(b) * 1.0, bright=0.55), tb(b), -0.15)
        add(drm, ride(0.22, tau=0.5), tb(b), 0.35)
        if w == 2: add(drm, ride(0.12, tau=0.3), tb(b + 2 / 3), 0.35)          # the swung "-a" before beat 3
        if w in (2, 3): add(drm, hat(0.10, tau=0.02), tb(b), -0.35)
        if w == 1: add(drm, kick(0.35, tau=0.15), tb(b))
        if w == 2: [add(acc, felt_piano(m, 0.17, dur=bt(b) * 0.6), tb(b + 0.5), 0.15) for m in JAZZ[c]]
        if w == 3 and in_B(b): [add(acc, felt_piano(m + 12, 0.10, dur=bt(b) * 0.4), tb(b), 0.25) for m in JAZZ[c]]
    button(acc, drm, jazz=True)


def arr_epic(acc, drm):
    """an orchestral build: strings and harp in verse 1, timpani creeping in; a riser and a timpani roll into verse 2,
    which hits with brass, a string ostinato on every eighth, timpani and a march snare"""
    for b, w in bar_beats(0.5, V2):
        c = chord_at(b) or "G"
        if w == 1: [add(acc, saw(m, 0.07, bt(b) * 3, attack=0.4, release=0.4), tb(b), 0.0) for m in S.CHORDS[c]]
        arp = [S.ROOT[c] + 12] + S.CHORDS[c]
        for h in range(2): add(acc, pluck(arp[(2 * (w - 1) + h) % len(arp)] + 12, 0.18, dur=0.9, bright=0.8), tb(b + h / 2), 0.4)
        if b >= 36 and w == 1: add(drm, timpani(S.ROOT[c] - 12, 0.45), tb(b), 0.0)
    add(acc, riser(0.12, tb(V2) - tb(V2 - 3)), tb(V2 - 3), 0.0)
    hits, v = roll(0.5, tb(V2) - tb(V2 - 2), lambda a: timpani(43 - 12, a, tau=0.3), 10, 26, (0.2, 1.0))
    for t, a in hits: add(drm, v(a), tb(V2 - 2) + t, 0.0)
    add(drm, crash(0.45), tb(V2)); add(drm, timpani(31, 1.0), tb(V2))
    for b, w in bar_beats(V2, L_BEAT):
        c = chord_at(b) or "G"; rit = b >= S.RIT_START
        for h in range(2):
            m = [S.ROOT[c], S.ROOT[c] + 7, S.ROOT[c] + 12][(w - 1 + h) % 3]
            add(acc, pluck(m, 0.35, dur=0.25, bright=0.8, nh=10), tb(b + h / 2), -0.3)
        if w == 1:
            add(drm, timpani(S.ROOT[c] - 12, 0.8), tb(b))
            [add(acc, brass(m, 0.11, bt(b) * (2.5 if rit else 0.9)), tb(b), 0.1) for m in S.CHORDS[c]]
            add(acc, brass(S.ROOT[c], 0.10, bt(b) * (2.5 if rit else 0.9)), tb(b), 0.0)
        if w == 3: add(drm, snare(0.25), tb(b), -0.2); add(drm, snare(0.12), tb(b + 0.5), -0.2)
        if w == 1 and in_B(b): add(drm, crash(0.15, tau=0.8), tb(b), 0.3)
    hits, v = roll(0.45, tb(L_BEAT) - tb(L_BEAT - 1), lambda a: timpani(31, a, tau=0.25), 12, 28, (0.3, 1.0))
    for t, a in hits: add(drm, v(a), tb(L_BEAT - 1) + t, 0.0)
    button(acc, drm, epic=True)


def arr_pop(acc, drm):
    """a music box that drops: verse 1 is a music box and a soft pad, a heartbeat kick in the last line; a riser and an
    accelerating snare roll, then verse 2 drops into a pop waltz (kick, claps, hats on the eighths, sub bass, a pumping
    pad, plucky synth chords)"""
    for b, w in bar_beats(0.5, V2 - 2):
        c = chord_at(b) or "G"; arp = S.CHORDS[c] + [S.CHORDS[c][0] + 12]
        add(acc, musicbox(arp[(w - 1) % 4] + 24, 0.10), tb(b), 0.3); add(acc, musicbox(arp[w % 4] + 24, 0.07), tb(b + 0.5), -0.3)
        if w == 1: [add(acc, saw(m, 0.04, bt(b) * 3, attack=0.5, release=0.5, hi=1800), tb(b), 0.0) for m in S.CHORDS[c]]
        if b >= 36 and w == 1: add(drm, kick(0.45, tau=0.18), tb(b))
    add(acc, riser(0.16, tb(V2) - tb(V2 - 2.5)), tb(V2 - 2.5), 0.0)
    hits, v = roll(0.28, tb(V2) - tb(V2 - 2), lambda a: snare(a, tau=0.05), 8, 32, (0.1, 1.0))
    for t, a in hits: add(drm, v(a), tb(V2 - 2) + t, -0.1)
    add(drm, crash(0.4), tb(V2))
    for b, w in bar_beats(V2, L_BEAT):
        c = chord_at(b) or "G"; rit = b >= S.RIT_START
        add(drm, hat(0.10), tb(b + 0.5), 0.3)
        if w == 1:
            add(drm, kick(0.95), tb(b))
            add(acc, saw(S.ROOT[c] - 12, 0.22, bt(b) * 2.6, attack=0.005, release=0.1, detune=(1.0,), hi=400, nh=8), tb(b), 0.0)
            for m in S.CHORDS[c]:                                       # the pumping pad: ducked under every kick
                p = saw(m + 12, 0.06, bt(b) * 3, attack=0.01, release=0.2, hi=2500); n = len(p)
                p *= 0.35 + 0.65 * np.clip(np.arange(n) / SR / (bt(b) * 0.8), 0, 1) ** 1.5; add(acc, p, tb(b), 0.0)
        else:
            add(drm, clap(0.32 if w == 2 else 0.22), tb(b), 0.0) if not rit or w == 2 else None
            add(drm, hat(0.12), tb(b), -0.3)
            for m in S.CHORDS[c]: add(acc, pluck(m + 12, 0.16, dur=0.22, bright=0.85), tb(b), 0.2)
    button(acc, drm)


def button(acc, drm, jazz=False, epic=False):
    """the band's last chord, on the last note -- short; then nothing (the flight gag gets the silence)"""
    t = T_LAST
    add(drm, crash(0.30 if not jazz else 0.15, tau=1.0), t, 0.2)
    add(drm, kick(0.8), t)
    if epic: add(drm, timpani(31, 1.0, tau=0.5), t); [add(acc, brass(m, 0.10, 0.35), t) for m in (43, 55, 59, 62)]
    elif jazz: [add(acc, felt_piano(m, 0.16, dur=0.6), t) for m in (43, 59, 62, 64, 66)]
    else: add(acc, pluck(31, 1.0, dur=0.5, bright=0.6), t); [add(acc, felt_piano(m, 0.14, dur=0.4), t) for m in (55, 59, 62)]


ARRS = dict(sleigh=arr_sleigh, jazz=arr_jazz, epic=arr_epic, pop=arr_pop)


def render(name):
    n = int(DUR * SR); mel, acc, drm, sfx = (np.zeros((n, 2)) for _ in range(4))
    melody(mel); ARRS[name](acc, drm); ending(sfx); opening(sfx)
    tt = np.arange(n) / SR - PRE                                             # the band: held back in verse 1, up in verse 2
    lift = np.interp(tt, [0, tb(V2 - 2), tb(V2), tb(S.RIT_START), T_LAST + 0.5], [0.7, 0.8, 1.35, 1.35, 1.2])[:, None]
    # v21 (panel, Codex sol-6.2: "give the first bell attacks room"): the band dips under the first three strikes
    TC0 = np.sort(np.load(os.path.join(HERE, f"out/strike{RG.TAG}.npz"))["t_contact"])[:3]; duck = np.ones(n)
    for tc in TC0:
        u = tt - tc; duck *= 1 - 0.45 * np.clip(np.minimum((u + 0.02) / 0.02, 1.0), 0, 1) * np.exp(-np.clip(u, 0, None) / 0.12) * (u > -0.02)
    lift = lift * duck[:, None]
    mix = mel * 1.0 + (acc * 0.55 + drm * 0.45) * lift + sfx * 0.8
    mix = np.tanh(mix / np.abs(mix).max() * 1.6) / np.tanh(1.6) * 0.9
    out = os.path.join(HERE, os.environ.get("MUSIC_OUT", f"out/music_{name}.wav")); write_wav(out, mix); print(out, f"{DUR:.1f} s")
    return out


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for nm in (ARRS if which == "all" else [which]): render(nm)
