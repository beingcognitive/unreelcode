"""Sound for Joy to the World.
- The bells (from the solve): one strike per bell at its solved strike time. A tuned handbell model: harmonic partials
  (1, 2, 3, 4, 5, 6 x f0) with a strong fundamental and twelfth (3 f0), as tuned English handbells are voiced; no
  minor-third "tierce", so every note is in tune (equal temperament, A = 440 Hz). A 25 ms inharmonic strike transient.
  Lower bells ring longer. Loudness rises gently with the sleigh's speed at the strike (display).
- ADDED, NOT from the physics (disclosed): sleigh bells on every beat with a 4-beat count-in, a soft pad and a plucked
  bass on the chords (D, A, G), a quiet rising handbell sparkle at lift-off, and wind/runner noise whose level follows
  the solved speed (runners silent after lift-off).
- Master: -14 LUFS integrated, true peak <= -1 dBTP, measured with ffmpeg ebur128 on the AAC encode.
  python sound.py -> cache/audio.wav, out/audio_meas.json
"""
import os, sys, json, math, re, subprocess, wave
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
import timeline as T  # noqa: E402

SR = 48000
DUR = T.T_TOTAL; N = int(DUR * SR) + SR
B = T.B; BEAT = T.SV.BEAT; V0 = T.V0
rng = np.random.default_rng(5)
os.makedirs(os.path.join(ROOT, "cache"), exist_ok=True)


def midi_f(m): return 440.0 * 2 ** ((m - 69) / 12)
def env_exp(n, tau): return np.exp(-np.arange(n) / (tau * SR))


HB_PARTIALS = [(1, 1.00), (2, 0.16), (3, 0.50), (4, 0.07), (5, 0.06), (6, 0.03)]
# v3: the struck pot. Mode ratios of a clamped circular plate (Leissa, NASA SP-160, 1969, Table 2.1: lambda^2 =
# 10.2158, 21.260, 34.877, 39.771, 51.030, 60.829, 69.666, 84.583, 89.104), normalised to the fundamental.
# APPROXIMATION: a real pot also has wall (shell) modes, handle rattle and a non-ideal clamp; we keep the plate set,
# tune the fundamental to the note, let it ring longest and loudest so the melody reads in tune, and let the
# inharmonic upper modes give the short "clang". Each mode is a slightly split pair (an out-of-round pot), +-0.35 %.
POT_MODES = [(1.000, 1.00, 1.00), (2.081, 0.55, 0.45), (3.414, 0.42, 0.30), (3.893, 0.30, 0.26), (4.995, 0.22, 0.18),
             (5.954, 0.16, 0.14), (6.819, 0.12, 0.11), (8.280, 0.08, 0.08), (8.722, 0.07, 0.07)]   # (ratio, amp, decay factor)


def pot_clang(f0, amp, family="saucepan", muffle=0.0, dur=None, ring=1.0):
    """struck pot: plate modes (above), the fundamental's T60 by size family; muffle (0..1) = damped by the snow;
    ring > 1 lets it ring longer (v13: the final high do, a sound-design choice)"""
    t60 = {"stockpot": 3.0, "saucepan": 2.2, "milkpan": 1.6}[family] * (1 - 0.85 * muffle) * ring
    dur = dur or min(t60 + 0.3, 3.5 * ring); n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for r, a, dk in POT_MODES:
        f = f0 * r
        if f > 15000: continue
        tau = t60 * dk / 6.91; a_ = a * (1 - 0.7 * muffle) ** (r ** 0.5)
        y += a_ * 0.5 * (np.sin(2 * np.pi * f * 0.9965 * t + rng.random() * 6.28) + np.sin(2 * np.pi * f * 1.0035 * t + rng.random() * 6.28)) * np.exp(-t / tau)
    att = np.minimum(1, t / 0.0008)
    # v5: a hard, glossy candy-cane striker (sugar or resin prop) on metal: a duller tick than steel -- the noise is
    # low-passed (~2.5 kHz) and a touch longer and quieter; the pot's own modes are unchanged
    nz = rng.standard_normal(n); a_ = math.exp(-2 * math.pi * 2500 / SR); lpz = np.empty(n); acc = 0.0
    m_ = min(n, int(0.03 * SR))
    for i_ in range(m_): acc = a_ * acc + (1 - a_) * nz[i_]; lpz[i_] = acc
    lpz[m_:] = 0.0
    hit = lpz * env_exp(n, 0.005) * 0.22 * (1 - muffle)
    return amp * (y * att + hit)


def snow_thud(v, f0, family):
    """a pot landing in snow: a soft low thump plus a heavily muffled ring of that pot (from the sim's contact speed)"""
    n = int(0.35 * SR); t = np.arange(n) / SR; x = rng.standard_normal(n)
    a = math.exp(-2 * math.pi * 260 / SR); y = np.empty(n); s_ = 0.0
    for i in range(n): s_ = a * s_ + (1 - a) * x[i]; y[i] = s_
    thump = y * env_exp(n, 0.05) * 6.0 + 0.6 * np.sin(2 * np.pi * 95 * t) * env_exp(n, 0.06)
    ring = pot_clang(f0, 0.25, family, muffle=0.85, dur=0.35)[:n]
    return min(1.0, v / 3.0) ** 1.2 * (thump + ring)


def handbell(f0, amp, dur=None):
    """tuned handbell: harmonic partials only; T60 of the fundamental 4.2 s at D5, longer for lower bells"""
    t60 = 4.2 * (587.33 / f0) ** 0.5
    dur = dur or min(t60 + 0.5, 7.5); n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for k, a in HB_PARTIALS:
        f = f0 * k
        if f > 16000: continue
        tau = (t60 / k ** 0.9) / 6.91
        if k == 1:      # a slow shimmer: two components 0.25 Hz apart
            y += a * 0.5 * (np.sin(2 * np.pi * (f - 0.125) * t) + np.sin(2 * np.pi * (f + 0.125) * t + 0.7)) * np.exp(-t / tau)
        else:
            y += a * np.sin(2 * np.pi * f * t + rng.random() * 6.28) * np.exp(-t / tau)
    att = np.minimum(1, t / 0.0015)
    # strike transient: short inharmonic clang + a felt-ish knock, gone within ~25 ms
    tr = (0.10 * np.sin(2 * np.pi * f0 * 2.76 * t) + 0.06 * np.sin(2 * np.pi * f0 * 5.40 * t)) * env_exp(n, 0.008)
    tr += 0.05 * rng.standard_normal(n) * env_exp(n, 0.003)
    return amp * (y * att + tr)


def sleighbell(amp):
    n = int(0.3 * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for f in (3100, 3700, 4300, 5300, 6200):
        for j in range(3):
            i0 = int(rng.uniform(0, 0.025) * SR)
            y[i0:] += np.sin(2 * np.pi * f * (1 + rng.uniform(-0.02, 0.02)) * t[:n - i0]) * env_exp(n - i0, 0.045)
    y += 0.5 * rng.standard_normal(n) * env_exp(n, 0.015)
    return amp * y / 12


def pad(notes, dur, amp, fade_in=0.5, fade_out=0.8):
    n = int(max(dur, 0.1) * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for m in notes:
        f = midi_f(m)
        for d in (-0.12, 0.12):
            y += np.sin(2 * np.pi * (f + d) * t) + 0.15 * np.sin(2 * np.pi * 2 * (f + d) * t)
    env = np.minimum(1, t / fade_in) * np.clip((dur - t) / fade_out, 0, 1)
    return amp * y * env / len(notes)


def pluck(m, amp, dur=0.6):
    n = int(dur * SR); t = np.arange(n) / SR; f = midi_f(m)
    y = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) + 0.1 * np.sin(2 * np.pi * 3 * f * t)) * env_exp(n, 0.22)
    return amp * y * np.minimum(1, t / 0.004)


def add(buf, x, t_video, pan=0.0):
    i = int(round(t_video * SR))
    if i >= N or i + len(x) <= 0: return
    if i < 0: x = x[-i:]; i = 0
    x = x[:N - i]; gl, gr = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    buf[i:i + len(x), 0] += x * gl; buf[i:i + len(x), 1] += x * gr


def noise_beds():
    """wind (low) and runner hiss (high) envelopes from the solved speed; noise shaped at 4 kHz then upsampled"""
    sr2 = 4000; n2 = int(DUR * sr2) + sr2
    tv = np.arange(n2) / sr2; ts = np.array([T.sim_t(x) for x in tv])          # v8: the replay replays the ride noise too
    vv = np.interp(ts, T.ST, T.SVv)
    on_track = ts <= T.T_LIFT
    wind_g = (vv / 10.0) ** 2.6 * np.where(on_track, 1.0, np.exp(-(ts - T.T_LIFT) / 2.5) * 0.7 + 0.15)   # v5: rises clearly with speed
    wind_g *= np.clip((T.V_CARD + 2.0 - tv) / 2.0, 0, 1)
    run_g = (vv / 10.0) ** 1.8 * on_track * np.clip((ts - 0.05) / 0.3, 0, 1)
    rep = np.array([T.in_replay(x) for x in tv]); wind_g = wind_g * np.where(rep, 0.5, 1.0); run_g = run_g * np.where(rep, 0.5, 1.0)   # heard from above
    # wind: low-passed noise (~300 Hz) with slow gusts
    w = rng.standard_normal(n2); a = math.exp(-2 * math.pi * 300 / sr2); s = 0.0; wl = np.empty(n2)
    for i in range(n2): s = a * s + (1 - a) * w[i]; wl[i] = s
    gust = 1 + 0.35 * np.sin(2 * np.pi * 0.31 * tv) * np.sin(2 * np.pi * 0.13 * tv + 1)
    wind = np.interp(np.arange(N) / SR, tv, wl * wind_g * gust) * 4.0
    # runners: white noise high-passed (full rate), with a slight crunch modulation
    r = rng.standard_normal(N); rh = r - np.concatenate([[0], r[:-1]]) * 0.95
    crunch = 1 + 0.4 * np.sin(2 * np.pi * 23 * np.arange(N) / SR) ** 2
    runner = rh * np.interp(np.arange(N) / SR, tv, run_g) * crunch * 0.05
    return wind, runner


# component levels relative to the bells (RMS over the music section, dB); the bells lead
# ------------------------------------------------------------------------------------------------ v9 accompaniment
# Replaces v3-v8's sine "pad" (detuned sine chords: an organ-like drone), the sine-cluster sleigh bell on every beat
# and the sine pluck bass -- the parts that sounded cheap. No noise beds any more (the wind and runner hiss are gone).
# Three styles for the director (cache/beat_X.wav clips); STYLE env picks one for the film.
def ks_bass(m, amp, dur=0.9, bright=0.35):
    """pizzicato upright bass: Karplus-Strong string (two-point average loss filter; 'bright' blends in the unfiltered
    sample), a soft-finger excitation and a small body thump"""
    f = midi_f(m); n = int(dur * SR); L = max(2, int(round(SR / f))); buf = rng.standard_normal(L)
    for _ in range(4): buf = 0.5 * (buf + np.roll(buf, 1))                    # soft finger
    buf -= buf.mean(); y = np.empty(n); d = 0.997; idx = 0
    for i in range(n):
        v = buf[idx]; nx = buf[(idx + 1) % L]; y[i] = v
        buf[idx] = d * ((1 - bright) * 0.5 * (v + nx) + bright * v); idx = (idx + 1) % L
    t = np.arange(n) / SR; thump = 0.5 * np.sin(2 * np.pi * f * t) * env_exp(n, 0.06)
    y = y / (np.abs(y[:L * 4]).max() + 1e-9)
    return amp * (y * env_exp(n, 0.5) + thump) * np.minimum(1, t / 0.003) * np.clip((dur - t) / 0.05, 0, 1)


def jingle(amp, dur=0.35):
    """a shake of real-ish sleigh bells: 8-14 small closed bells hit within ~40 ms, each a few inharmonic partials
    (2.6-9 kHz) with fast decays, plus the pellet rattle"""
    n = int(dur * SR); y = np.zeros(n); t = np.arange(n) / SR
    for _ in range(rng.integers(8, 15)):
        i0 = int(rng.uniform(0, 0.04) * SR); f0 = rng.uniform(2600, 4200); m = n - i0
        for r, a_ in ((1.0, 1.0), (1.58, 0.6), (2.31, 0.35), (2.9, 0.2)):
            y[i0:] += a_ * np.sin(2 * np.pi * f0 * r * t[:m] + rng.random() * 6.28) * env_exp(m, rng.uniform(0.04, 0.09))
    hp = rng.standard_normal(n); hp = hp - np.concatenate([[0], hp[:-1]])
    y += 0.25 * hp * env_exp(n, 0.02)
    return amp * y / 14


def felt_piano(m, amp, dur=1.2, decay=1.0):
    """a felt (muted) upright piano note: slightly inharmonic partials, steep roll-off (felt), soft hammer"""
    f = midi_f(m); n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n); B_ = 0.0004
    for k in range(1, 9):
        fk = f * k * math.sqrt(1 + B_ * k * k)
        if fk > 9000: break
        y += (1 / k ** 1.9) * np.sin(2 * np.pi * fk * t + rng.random() * 6.28) * env_exp(n, decay * 0.9 / k ** 0.6)
    return amp * y * np.minimum(1, t / 0.006) * np.clip((dur - t) / 0.08, 0, 1)


KEYS_VOICE = os.environ.get("KEYS_VOICE", "felt")     # v17 test: the chord comp's instrument: felt | bright | ep


def bright_piano(m, amp, dur=1.2, decay=1.0):
    """an open (un-felted) upright: the same model with a gentler roll-off, more partials and a harder hammer"""
    f = midi_f(m); n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n); B_ = 0.0004
    for k in range(1, 15):
        fk = f * k * math.sqrt(1 + B_ * k * k)
        if fk > 12000: break
        y += (1 / k ** 1.25) * np.sin(2 * np.pi * fk * t + rng.random() * 6.28) * env_exp(n, decay * 0.9 / k ** 0.7)
    return amp * y * np.minimum(1, t / 0.002) * np.clip((dur - t) / 0.08, 0, 1)


def e_piano(m, amp, dur=1.2, decay=1.0):
    """a tine electric piano (FM): carrier = modulator = f, a bright attack that mellows (index 2.2 -> 0.4), plus a
    short bell 'tine' partial near 14 f"""
    f = midi_f(m); n = int(dur * SR); t = np.arange(n) / SR; ph = rng.random() * 6.28
    I = 0.4 + 1.8 * env_exp(n, 0.18)
    y = np.sin(2 * np.pi * f * t + ph + I * np.sin(2 * np.pi * f * t)) * env_exp(n, decay * 1.1)
    y += 0.12 * np.sin(2 * np.pi * min(14 * f, 9000) * t) * env_exp(n, 0.025)
    return amp * y * np.minimum(1, t / 0.002) * np.clip((dur - t) / 0.08, 0, 1)


def keys_note(m, amp, dur=1.2, decay=1.0):
    return {"felt": felt_piano, "bright": bright_piano, "ep": e_piano}[KEYS_VOICE](m, amp, dur, decay)


def brush(amp, dur=0.28, sweep=False):
    """a brush on a snare: band-passed noise, a soft attack (a swish) and a short decay; sweep = the circular stir"""
    n = int(dur * SR); x = rng.standard_normal(n)
    hp = x - np.concatenate([[0], x[:-1]]); a = math.exp(-2 * math.pi * 6000 / SR); y = np.empty(n); s_ = 0.0
    for i in range(n): s_ = a * s_ + (1 - a) * hp[i]; y[i] = s_
    t = np.arange(n) / SR
    env = (np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2) if sweep else np.minimum(1, t / 0.012) * env_exp(n, 0.07)
    return amp * y * env * 3.0


# chords (voicing in MIDI, bass root MIDI)
CHD = {"D": ([62, 66, 69], 38), "A": ([61, 64, 69], 45), "A7": ([61, 67, 69], 45), "G": ([62, 67, 71], 43)}
CH1 = [("D", "D"), ("D", "D"), ("D", "A"), ("D", "D"), ("G", "G"), ("A", "A"), ("D", "D"), ("D", "D"), ("D", "A"), ("D", "D"),
       ("D", "A"), ("D", "D"), ("D", "D"), ("A", "A"), ("A7", "A7"), ("D", "G"), ("D", "A7"), ("D", "A7"), ("D", "D")]     # Joy: per 2/4 bar
_C_L1 = [("D", "A"), ("D", "D"), ("A7", "D"), ("A7", "D")]; _C_L3 = [("A", "A"), ("D", "A"), ("D", "A"), ("A", "A")]
CH2 = _C_L1 + _C_L1 + _C_L3 + _C_L1                                                                                     # Deck: per 4/4 bar (half-bar chords)
ENDING13 = T.SV.ENDING13
if ENDING13:                                            # v13: the last line "E F# G E | mi (held) | sol (held) | high do"
    HOLD = T.SV.HOLD                                    # v14: 2 beats (v13: 4)
    CH2 = _C_L1 + _C_L1 + _C_L3 + ([("D", "A"), ("D", "D"), ("G", "A7"), ("D", "D"), ("A7", "A7"), ("D", "D")] if HOLD == 4 else
                                   [("D", "A"), ("D", "D"), ("G", "A7"), ("D", "A7"), ("D", "D")])
    T_MI, T_SOL, T_DO = [T.SV.T2 + k * T.SV.BEAT2 + V0 for k in (60, 60 + HOLD, 60 + 2 * HOLD)]   # video times of the three held strikes
    ENDING_CHORDS = [(T_MI, 38, [50, 57, 62], 0.5 * HOLD), (T_SOL, 45, [55, 61, 64], 0.5 * HOLD),   # D under mi, A7 under sol,
                     (T_DO, 38, [50, 57, 62, 66, 69, 74, 78], 5.0)]                         # D full and bright under do


def grid():
    """the beat grid (video times): (t, beat length s, chord, beat-in-bar, beats per bar, section)"""
    SV = T.SV; g = []; t1 = SV.T0 + V0
    for k in range(-4, 0): g.append((t1 + k * SV.BEAT, SV.BEAT, "D", (k + 4) % 2, 2, "count"))
    for bar, (c1, c2) in enumerate(CH1):
        for j, c in enumerate((c1, c2)): g.append((t1 + (2 * bar + j) * SV.BEAT, SV.BEAT, c, j, 2, "joy"))
    tj = t1 + 2 * len(CH1) * SV.BEAT                                         # Joy's last bar ends
    for k in range(SV.PICKUP2): g.append((tj + k * SV.BEAT2, SV.BEAT2, "A7", 2 + k, 4, "pickup"))
    t2 = SV.T2 + V0
    for bar, (c1, c2) in enumerate(CH2):
        for j in range(4): g.append((t2 + (4 * bar + j) * SV.BEAT2, SV.BEAT2, c1 if j < 2 else c2, j, 4, "deck"))
    return g


def accompaniment(style, buf):
    """fill buf (dict of stems) with the chosen style on the grid; returns the final chord time"""
    g = grid()
    for t, bl, c, j, bpb, sec in g:
        notes, root = CHD[c]; down = j == 0
        if style == "A":                                  # sleigh bells + pizzicato upright bass on the roots
            add(buf["perc"], jingle(1.0 if down else 0.6), t, -0.2 if j % 2 else 0.15)
            # (v9: no off-beat shakes -- a steady shimmer read as hiss)
            if sec in ("joy", "deck") and (down or (bpb == 4 and j == 2)) or (sec == "joy" and j == 1):
                add(buf["bass"], ks_bass(root - 12 if root > 40 else root, 1.0 if down else 0.75), t, -0.05)
            if sec == "pickup": add(buf["bass"], ks_bass({2: 33, 3: 37}[j], 0.8), t, -0.05)      # walk-up A1, C#2
        elif style == "B":                                # warm felt-piano comp: root low, chord on the off-beats
            if ENDING13 and sec == "deck" and t >= T_MI - 0.01:
                continue                                  # v13: the held ending gets sustained chords instead (below)
            if sec in ("joy", "deck", "pickup"):
                if down or (bpb == 4 and j == 2): add(buf["bass"], felt_piano(root, 1.0, 1.0), t, -0.1)
                if not down or bpb == 2:
                    for m in notes: add(buf["keys"], keys_note(m, 0.55, 0.5), t + (bl / 2 if bpb == 2 else 0.0), 0.1)
            # (v10: no count-in jingles -- the director chose B; A/C's transient timbres are not used anywhere)
        elif style == "C":                                # brushed snare + soft upright bass
            if sec != "count" or j == 1:
                accent = (j % 2 == 1)
                add(buf["perc"], brush(1.0 if accent else 0.45), t, 0.1)
                # (v9: no continuous stir -- it read as hiss)
            if sec in ("joy", "deck") and (down or (bpb == 4 and j == 2) or (bpb == 2 and j == 1)):
                add(buf["bass"], ks_bass(root - 12 if root > 40 else root, 0.9 if down else 0.7, bright=0.25), t, -0.05)
            if sec == "pickup": add(buf["bass"], ks_bass({2: 33, 3: 37}[j], 0.8, bright=0.25), t, -0.05)
    if ENDING13 and style == "B":                         # v13: sustained felt-piano chords under mi, sol and high do
        b2 = T.SV.BEAT2
        for k, (t0, root, notes, dur) in enumerate(ENDING_CHORDS):
            last = k == len(ENDING_CHORDS) - 1
            add(buf["bass"], felt_piano(root, 1.0, dur + 0.8, decay=1.8), t0, -0.1)
            if last:                                      # the high do chord: rolled upward (a quick ta-da), long
                for j, m in enumerate(notes):
                    add(buf["final"], felt_piano(m, 0.62, dur, decay=2.2), t0 + 0.045 * j, -0.25 + 0.5 * j / (len(notes) - 1))
            else:                                         # "mi-2-3-4": the chord on beats 1-3 of the hold, beat 4 rests
                for q, a_ in ((0, 0.55), (1, 0.32), (2, 0.28))[:HOLD - 1 if HOLD > 2 else 2]:   # v14: beats 1-2 of a 2-beat hold
                    for m in notes: add(buf["keys"], keys_note(m, a_, 1.2, decay=1.5), t0 + q * b2, 0.1)
        return T_DO
    return g[-1][0] + g[-1][1]


LANDINGS = os.environ.get("LANDINGS") == "1"           # v14 (director): no landing thuds / clatter -- strikes + felt piano only
STYLE = os.environ.get("STYLE", "B")                     # v9 recommendation: B (felt piano), see NOTES
LEVELS = dict(thuds=-9.0, perc=-19.0, bass=-14.0, keys=-16.0, sparkle=-20.0, final=-14.0)
KEYS_DB = float(os.environ.get("KEYS_DB", 1.6))        # v17 (director chose "k16"): chord comp +1.6 dB (~+20%); KEYS_DB=0 gives v16b
LEVELS["keys"] += KEYS_DB
TAG = os.environ.get("SOUND_TAG", "")                   # v17 test: write cache/audio_<tag>.wav, no stems / meas overwrite


def main(style=STYLE, clip=None):
    bells = np.zeros((N, 2)); comp = {k: np.zeros((N, 2)) for k in LEVELS}
    PJ = T.PJ
    for b in B:                                   # the clang, at the sim's first contact (on the beat)
        ls = PJ["hit"][b["i"]]["launch_speed"] if PJ["hit"][b["i"]] else 2.0
        amp = 0.55 * (ls / 2.0) ** 0.3 * (1.15 if b["i"] == len(B) - 1 else 1.0)
        last = ENDING13 and b["i"] == len(B) - 1                                   # v13: the final high do rings long
        add(bells, pot_clang(b["f"], amp * (1.2 if last else 1.0), b["family"], ring=2.6 if last else 1.0), V0 + (PJ["first_hit"][b["i"]] or b["t"]), 0.28)
    for e in (PJ["events"] if LANDINGS else []):  # landings in the snow, bonks on snowmen, clatter (from the sim); v14: off
        p = B[e["pot"]]
        if e["kind"] == "snow": add(comp["thuds"], snow_thud(e["v"], p["f"], p["family"]), V0 + e["t"], 0.35)
        elif e["kind"] == "pot": add(comp["thuds"], pot_clang(p["f"], 0.35 * min(1, e["v"] / 3), p["family"]), V0 + e["t"], 0.35)
        elif e["kind"] == "snowman": add(comp["thuds"], snow_thud(e["v"] * 0.7, p["f"], p["family"]) * 0.8, V0 + e["t"], 0.3)
    t_fin = accompaniment(style, comp)
    # the final chord over the lift-off and the card (added): D major in the chosen instrument, held
    if style == "B" and ENDING13:
        pass                                              # v13: the rolled high-do chord is the final chord
    elif style == "B":
        for m in (50, 62, 66, 69, 74): add(comp["final"], felt_piano(m, 0.8, 3.5), t_fin, 0.0)
    else:
        add(comp["final"], ks_bass(26, 1.0, 2.5), t_fin, -0.05); add(comp["final"], jingle(0.8), t_fin, 0.1)
        for m in (62, 66, 69): add(comp["final"], felt_piano(m, 0.5, 3.0), t_fin, 0.15)
    if style == "B" and ENDING13:                                 # v13: just a soft high D shimmer over the sky + card
        for m in (74, 78, 81, 86): add(comp["sparkle"], felt_piano(m, 0.55, dur=3.4), T.V_LIFT + 0.6, 0.0)
    elif style == "B":                                            # v12 take-off swell: a rising felt-piano D-major arpeggio
        for k, m in enumerate([62, 66, 69, 74, 78, 81, 86]):      # at the lip, then a high D chord held over the sky + card
            add(comp["sparkle"], felt_piano(m, 0.9 - 0.05 * k, dur=2.8), T.V_LIFT - 0.05 + 0.085 * k, -0.3 + 0.1 * k)
        for m in (74, 78, 81, 86): add(comp["sparkle"], felt_piano(m, 0.55, dur=3.2), T.V_LIFT + 0.75, 0.0)
    else:
        for k, m in enumerate([74, 78, 81, 86, 90, 93, 98]):      # lift-off sparkle (added)
            add(comp["sparkle"], handbell(midi_f(m), 1.0, dur=2.5), T.V_LIFT + 0.10 + 0.11 * k, 0.4 - 0.12 * k)
    a, b = int((V0 + B[0]["t"]) * SR), int((V0 + B[-1]["t"] + 1.0) * SR)
    ref = rms_db(bells[a:b]); rest = np.zeros((N, 2))
    for k, x in comp.items():
        if not np.any(x): continue
        if k == "thuds":
            rest += x * (np.abs(bells).max() * 10 ** (-8 / 20) / max(np.abs(x).max(), 1e-9)); continue
        if k == "sparkle": i0 = int(T.V_LIFT * SR); r = rms_db(x[i0:i0 + 2 * SR])
        elif k == "final": i0 = int(t_fin * SR); r = rms_db(x[i0:i0 + 2 * SR])
        else:
            nz = np.where(np.abs(x).max(axis=1) > 1e-9)[0]                    # v9: measure where the stem actually plays
            r = rms_db(x[max(a, nz[0]):min(b, nz[-1]) + 1]) if nz[-1] > a and nz[0] < b else rms_db(x[nz[0]:nz[-1] + 1])
        rest += x * 10 ** ((ref + LEVELS[k] - r) / 20)
    end = int(DUR * SR); nf = int(0.4 * SR)
    for st in (bells, rest):
        st[end - nf:end] *= np.linspace(1, 0, nf)[:, None]; st[end:] = 0
        n0 = int(0.03 * SR); st[:n0] *= np.linspace(0, 1, n0)[:, None]      # cold open: no click
    bells, rest = bells[:end], rest[:end]
    if clip:                                     # a short A/B/C audition clip (same passage), normalised by the master loop
        i0, i1 = int(clip[0] * SR), int(clip[1] * SR); bells, rest = bells[i0:i1].copy(), rest[i0:i1].copy()
        for st in (bells, rest):
            nf_ = int(0.3 * SR); st[:nf_] *= np.linspace(0, 1, nf_)[:, None]; st[-nf_:] *= np.linspace(1, 0, nf_)[:, None]
        return master(bells, rest, out=os.path.join(ROOT, f"out/beat_{style}.wav"), seg=False)
    if TAG: return master(bells, rest, out=os.path.join(ROOT, f"cache/audio_{TAG}.wav"))
    np.save(os.path.join(ROOT, "cache/stem_bells.npy"), bells.astype(np.float32)); np.save(os.path.join(ROOT, "cache/stem_rest.npy"), rest.astype(np.float32))
    master(bells, rest)


# ------------------------------------------------------------------------------------------------ master
def write_wav(path, x):
    y = np.clip(x, -1, 1); b = (y * (2 ** 23 - 1)).astype(np.int32)
    raw = np.zeros((len(b), 2, 3), np.uint8)
    for k in range(3): raw[:, :, k] = (b >> (8 * k)) & 0xFF
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(raw.tobytes())


def ebur(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-v", "verbose", "-i", path, "-filter_complex", "ebur128=peak=true:framelog=verbose",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1]); TP = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)[-1])
    LRA = float(re.findall(r"LRA:\s+(-?[\d.]+) LU", r)[-1])
    return I, TP, LRA


def limit(x, ceiling_db, look=0.003, release=0.08):
    from numpy.lib.stride_tricks import sliding_window_view
    c = 10 ** (ceiling_db / 20); a = np.max(np.abs(x), axis=1)
    need = np.minimum(1.0, c / np.maximum(a, 1e-12)); n = int(look * SR)
    g = sliding_window_view(np.concatenate([need, np.ones(n)]), n + 1).min(axis=1)[:len(need)]
    rel = np.exp(-1 / (release * SR)); out = np.empty_like(g); s = 1.0
    for k in range(len(g)): s = min(g[k], rel * s + (1 - rel) * g[k]); out[k] = s
    return x * out[:, None], 20 * np.log10(out.min())


def rms_db(x): return 10 * np.log10(np.mean(x ** 2) + 1e-20)


def master(bells, rest, out=None, seg=True):
    wav = out or os.path.join(ROOT, "cache/audio.wav"); m4a = os.path.join(ROOT, "cache/audio_test.m4a")
    a, b = (int((V0 + B[0]["t"]) * SR), int((V0 + B[-1]["t"] + 2.0) * SR)) if seg else (0, len(bells))
    print(f"music section: bells {rms_db(bells[a:b]):.1f} dB RMS, accompaniment+noise {rms_db(rest[a:b]):.1f} dB RMS "
          f"(bells {rms_db(bells[a:b]) - rms_db(rest[a:b]):+.1f} dB over the rest)")
    g = 0.0
    for it in range(12):
        mix = (bells + rest) * 10 ** (g / 20)
        y, gr = limit(mix, -2.2)
        write_wav(wav, y)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "aac", "-b:a", "256k", m4a], check=True)
        I, TP, LRA = ebur(m4a)
        print(f"iter {it}: gain {g:+.2f} dB -> I {I:.2f} LUFS, TP {TP:.2f} dBTP, LRA {LRA:.1f}, limiter GR {gr:.2f} dB", flush=True)
        if abs(I + 14) <= 0.12 and TP <= -1.0: break
        g += (-14 - I) * (0.95 if TP <= -1.0 else 0.8)
    json.dump(dict(I=I, TP=TP, LRA=LRA, gain_db=g, limiter_max_gr_db=gr,
                   bells_over_rest_db=rms_db(bells[a:b]) - rms_db(rest[a:b])), open(os.path.join(ROOT, f"out/audio_meas{'_' + TAG if TAG else ''}.json"), "w"), indent=1)


if __name__ == "__main__":
    if "clips" in sys.argv:                      # the three audition clips: the same 15 s (Joy's end, the turnaround, Deck's start)
        c0 = T.V0 + T.SV.T2 - 9.0
        for st in ("A", "B", "C"): main(st, clip=(c0, c0 + 15.0))
    else: main()
