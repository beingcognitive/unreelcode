"""An audition of the arrangement, before any physics: the bauble melody on the score's own grid, over a felt-piano
waltz (bass on beat 1, chord on beats 2 and 3). For the director to judge the song, the key, the tempo and the voice.

    python audition.py [bpm]      -> out/audition_<bpm>.wav
"""
import os, sys, math, wave, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) > 1: os.environ["BPM"] = sys.argv[1]
import score as S  # noqa: E402

SR = 48000
rng = np.random.default_rng(7)
def env_exp(n, tau): return np.exp(-np.arange(n) / (tau * SR))

# A thin glass shell rung by a light tap. The partial ratios are Rayleigh's for the bending modes n = 2..5 of a thin
# shell, f_n ~ n (n^2 - 1) / sqrt(n^2 + 1) (the wine-glass series: 1, 2.83, 5.42, 8.77). The fundamental is tuned to the
# note and dominates, so the melody is in tune; each mode is a split pair (an out-of-round blown bauble), +-0.2 %.
GLASS = [(1.000, 1.00, 1.00), (2.828, 0.30, 0.55), (5.423, 0.14, 0.32), (8.770, 0.06, 0.20)]


def bauble(f0, amp, t60=None):
    t60 = t60 or 2.6 * (1046.5 / f0) ** 0.6
    n = int(min(t60 + 0.3, 5.0) * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for r, a, dk in GLASS:
        f = f0 * r
        if f > 18000: continue
        tau = t60 * dk / 6.91
        y += a * 0.5 * (np.sin(2 * np.pi * f * 0.998 * t + rng.random() * 6.28) + np.sin(2 * np.pi * f * 1.002 * t + rng.random() * 6.28)) * np.exp(-t / tau)
    tick = rng.standard_normal(n) * env_exp(n, 0.0015) * 0.08          # the tap: a hard sugar cane on glass
    return amp * (y * np.minimum(1, t / 0.0005) + tick)


def felt_piano(m, amp, dur=1.2, decay=1.0):
    f = 440.0 * 2 ** ((m - 69) / 12); n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n); B_ = 0.0004
    for k in range(1, 9):
        fk = f * k * math.sqrt(1 + B_ * k * k)
        if fk > 9000: break
        y += (1 / k ** 1.9) * np.sin(2 * np.pi * fk * t + rng.random() * 6.28) * env_exp(n, decay * 0.9 / k ** 0.6)
    return amp * y * np.minimum(1, t / 0.006) * np.clip((dur - t) / 0.08, 0, 1)


def add(buf, x, t, pan=0.0):
    i = int(round(t * SR)); x = x[:len(buf) - i]
    gl, gr = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    buf[i:i + len(x), 0] += x * gl; buf[i:i + len(x), 1] += x * gr


def write_wav(path, x):
    y = np.clip(x, -1, 1); b = (y * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(b.tobytes())


def main():
    lead = json.load(open(os.path.join(HERE, "out/ride.json")))["LEAD"]      # the film's first note time
    dur = lead + S.SONG_T + 4.5; buf = np.zeros((int(dur * SR), 2)); keys = np.zeros_like(buf)
    lo, hi = min(n["midi"] for n in S.NOTES), max(n["midi"] for n in S.NOTES)
    for n in S.NOTES:
        pan = -0.5 + (n["midi"] - lo) / (hi - lo)                       # low baubles left, high right (display choice)
        last = n is S.NOTES[-1]
        add(buf, bauble(S.freq_m(n["midi"]), 0.5, t60=5.0 if last else None), lead + n["t"], pan * 0.6)
    for c in S.CHORD_LIST:
        for k in range(int(math.ceil(c["dur"] - 1e-6))):
            b = c["beat"] + k; t = lead + S.t_of_beat(b); bt = 60.0 / S.bpm_at(b)
            if S.is_downbeat(b):                     # beat 1 of the bar: the bass
                add(keys, felt_piano(S.ROOT[c["name"]], 0.55, dur=bt * 1.6), t)
            elif k == 0:                             # a chord change mid-bar: its bass, softer, plus the chord
                add(keys, felt_piano(S.ROOT[c["name"]], 0.38, dur=bt * 1.2), t)
                for m in S.CHORDS[c["name"]]: add(keys, felt_piano(m, 0.20, dur=bt * 0.9), t)
            else:
                for m in S.CHORDS[c["name"]]: add(keys, felt_piano(m, 0.22, dur=bt * 0.9), t)
    # (director, 8 Dec: no held piano chord under the last note -- the last "Year" is the bauble alone)
    mix = buf + keys * 0.8
    mix *= 0.9 / np.abs(mix).max()
    out = os.path.join(HERE, os.environ.get("AUD_OUT") or f"out/audition_{int(S.BPM)}_v2_{int(S.V2_BPM)}.wav"); write_wav(out, mix); print(out, f"{dur:.1f} s")


if __name__ == "__main__":
    main()
