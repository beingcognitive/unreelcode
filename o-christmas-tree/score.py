"""O Christmas Tree (O Tannenbaum; German folk melody, words by Ernst Anschuetz 1824; public domain): melody, chords,
tempo map. Every melody note is one bauble.

Melody and chords as in the score on the English Wikipedia article "O Tannenbaum" (LilyPond source, G major, 3/4,
an eighth-note pickup). The baubles sound it one octave up (OCT), like a celesta.
Form (director, 8 Dec, after a viewer asked for this song): verse 1 = A A B A at BPM; verse 2 = A B A, faster
(V2_BPM), its last line broadening as the slide levels out.

    python score.py          prints the note table
"""
import os
import numpy as np

BPM = float(os.environ.get("BPM", 120.0))
BEAT = 60.0 / BPM
OCT = 12
PICKUP = 0.5                  # every section starts with an eighth-note pickup; bars start PICKUP beats in

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def midi(n): return 12 * (int(n[-1]) + 1) + NOTE[n[0]] + (1 if "#" in n else 0)
def freq_m(m): return 440.0 * 2 ** ((m - 69) / 12)

# each section: pickup + 4 bars; the last bar is 2.5 beats (an eighth rest, filled by the next section's pickup)
A = [[("D4", .5)],                                                      # O
     [("G4", .75), ("G4", .25), ("G4", 1), ("A4", 1)],                  # Christ-mas tree, O
     [("B4", .75), ("B4", .25), ("B4", 1.5), ("B4", .5)],               # Christ-mas tree, how
     [("A4", .5), ("B4", .5), ("C5", 1), ("F#4", 1)],                   # love-ly are thy
     [("A4", 1), ("G4", 1.5)]]                                          # bran-ches (+ the rest)
B = [[("D5", .5)],                                                      # Not
     [("D5", .5), ("B4", .5), ("E5", 1.5), ("D5", .5)],                 # on-ly green when
     [("D5", .5), ("C5", .5), ("C5", 1.5), ("C5", .5)],                 # sum-mer's here, but
     [("C5", .5), ("A4", .5), ("D5", 1.5), ("C5", .5)],                 # al-so when it's
     [("C5", .5), ("B4", .5), ("B4", 1.5)]]                             # cold and drear (+ the rest)
# chords per bar as (name, beats); the pickup has none
CH_A = [None, [("G", 2), ("D", 1)], [("G", 3)], [("Am", 2), ("D7", 1)], [("D7", 1), ("G", 1.5)]]
CH_B_VARIANTS = {                                        # the middle line is harmonised differently by different sources
    "wiki":  [None, [("G7", 1), ("C", 2)], [("D7", 3)], [("D7", 3)], [("G", 2.5)]],    # Wikipedia's score
    "riff":  [None, [("C", 3)], [("D7", 3)], [("G", 3)], [("G", 2.5)]],                # riffspot.com chord chart
    "am":    [None, [("C", 3)], [("Am", 3)], [("D7", 3)], [("G", 2.5)]],               # a common singalong variant
}
CH_B = CH_B_VARIANTS[os.environ.get("CHB", "wiki")]
CHORDS = {"G": [55, 59, 62], "C": [55, 60, 64], "D": [54, 57, 62], "D7": [54, 57, 60], "Am": [57, 60, 64],
          "G7": [53, 59, 62]}
ROOT = {"G": 43, "C": 48, "D": 50, "D7": 50, "Am": 45, "G7": 43}

SECTIONS = [("v1", A, CH_A), ("v1", A, CH_A), ("v1", B, CH_B), ("v1", A, CH_A),
            ("v2", A, CH_A), ("v2", B, CH_B), ("v2", A, CH_A)]
SEC_BEATS = 12.0
FINAL_HOLD = 3.0              # the last "branches" is held a full bar


def build():
    notes, chords = [], []
    for si, (name, bars, chs) in enumerate(SECTIONS):
        b = si * SEC_BEATS
        for k, (bar, ch) in enumerate(zip(bars, chs)):
            bb = b
            for nm, d in bar:
                notes.append(dict(i=len(notes), name=nm, midi=midi(nm) + OCT, beat=b, dur=d, sec=name, part=si, bar=k))
                b += d
            if ch is not None:
                c = bb
                for cn, d in ch: chords.append(dict(beat=c, dur=d, name=cn)); c += d
    notes[-1]["dur"] = FINAL_HOLD
    return notes, chords, notes[-1]["beat"] + FINAL_HOLD


NOTES, CHORD_LIST, TOTAL_BEATS = build()

# ---- the tempo map (director, 8 Dec: verse 2 "a lot faster", 180 chosen over 160, for variation).
# Over verse 1's last held note it speeds up to V2_BPM; on the last line it broadens to RIT_BPM as the slide levels.
V2_BPM = float(os.environ.get("V2BPM", 180.0))
RIT_BPM = float(os.environ.get("RITBPM", 96.0))
V2_START = 4 * SEC_BEATS                                 # verse 2's first pickup
STEEPEN_BEAT = V2_START - 2.0                           # the slide steepens and the tempo rises over these 2 beats
RIT_START = (len(SECTIONS) - 1) * SEC_BEATS + PICKUP + 6.0     # bar 3 of the last A ("love-ly are thy")
LEVEL_END_BEAT = RIT_START + 3.0                        # "bran-": the slide is level; the last "-ches" is struck on the level
TEMPO = [(0.0, BPM), (STEEPEN_BEAT, BPM), (V2_START, V2_BPM), (RIT_START, V2_BPM), (RIT_START + 4.0, RIT_BPM), (999.0, RIT_BPM)]


def bpm_at(b): return float(np.interp(b, [x for x, _ in TEMPO], [y for _, y in TEMPO]))


_B = np.linspace(0.0, TOTAL_BEATS + 4.0, 40001)
_T = np.concatenate([[0.0], np.cumsum(60.0 / np.array([bpm_at(x) for x in (_B[1:] + _B[:-1]) / 2]) * np.diff(_B))])
def t_of_beat(b): return float(np.interp(b, _B, _T))


for _n in NOTES: _n["t"] = t_of_beat(_n["beat"]); _n["t_dur"] = t_of_beat(_n["beat"] + _n["dur"]) - _n["t"]
for _c in CHORD_LIST: _c["t"] = t_of_beat(_c["beat"])
SONG_T = t_of_beat(TOTAL_BEATS)


def is_downbeat(b): return abs((b - PICKUP) % 3.0) < 1e-6


if __name__ == "__main__":
    gaps = np.diff([n["t"] for n in NOTES])
    print(f"{len(NOTES)} notes, {TOTAL_BEATS:g} beats = {SONG_T:.2f} s (verse 1 {BPM:g} bpm, verse 2 {V2_BPM:g}, last line to {RIT_BPM:g}); "
          f"closest strikes {gaps.min() * 1000:.0f} ms apart")
    for n in NOTES: print(f"{n['i']:3d} {n['sec']} part {n['part']} bar {n['bar']} beat {n['beat']:6.2f} t {n['t']:6.3f} {n['name']:4s} dur {n['dur']}")
