# Chance has a shape

<img src="media/still-65.0.jpg" width="300" align="right" alt="440 steel balls piled in 27 bins, with a bell curve drawn over the pile">

A wheel hands 440 steel balls, one at a time, into 24 rows of pins. Every pin sends a ball left or right, and nobody
can say where any one ball will land. The film follows the first ball, a brass one, all the way down, then watches
the rest. **The pile they make is a bell curve:** 2.56 bins wide where the textbook says 2.45. Every bounce is
simulated at true size, and every knock you hear is read from the same simulation.

**Watch:** [on Instagram](https://www.instagram.com/p/DgjELIdxutw/), [on YouTube](https://youtube.com/shorts/Ldw-pvoLccU), or download it from the [`galton-board-v1` release](https://github.com/beingcognitive/unreelcode/releases/tag/galton-board-v1):
70 s, 1080x1920 (9:16), 30 fps, with sound.

<br clear="right">

| | | | |
|---|---|---|---|
| ![the brass ball leaves the wheel](media/still-00.5.jpg) | ![down through the pins](media/still-02.0.jpg) | ![one ball in one bin](media/still-07.0.jpg) | ![the wheel speeds up](media/still-12.0.jpg) |
| 0:00 the brass ball leaves the wheel | 0:02 down through the pins with it | 0:07 one ball, one bin | 0:12 the wheel speeds up |
| ![among the pins](media/still-30.0.jpg) | ![the bins](media/still-38.5.jpg) | ![the hopper runs empty](media/still-57.0.jpg) | ![the curve](media/still-65.0.jpg) |
| 0:30 among the pins, above the same instant seen whole | 0:38 the bins | 0:57 the hopper runs empty | 1:05 the curve |

## The film
Every picture plays in real time. There is one cut that skips ahead, at 0:15.

| Film time | Simulated time | What happens |
|---|---|---|
| 0–1.1 | 6.8–7.9 | The feed wheel, close. The first ball, a brass one, leaves it. "Where will one ball land?" |
| 1.1–5.8 | 7.9–12.6 | The camera travels down through the pins with the brass ball, then draws back to the whole machine as the ball drops into its bin (4.5 s) |
| 5.8–10.5 | 12.6–17.3 | The whole machine: one ball in one bin, and the next ones landing. "Nobody knows. It's random." |
| 10.5–15.2 | 17.3–22.0 | Back at the wheel as the feed speeds up |
| 15.2 | 22 → 32 | **The cut: 10 simulated seconds are skipped** |
| 15.2–53.2 | 32–70 | One unbroken take of the whole machine. The top half shows the pins up close for 12 s (23.2–35.2), the same instant as the picture under it. Then the camera pushes in to the bins, holds for 10 s and pulls back. "Pure chance. Yet a shape appears." |
| 53.2–64.7 | 70–81.5 | The last balls. The top half shows the hopper running empty (53.7–60.7). "Almost there.." The last ball is in at 62.7 s, and the curve draws itself over the pile from 62.0 to 64.2 s |
| 64.7–65.9 | | The pile and the curve, held |
| 65.9–69.9 | | The end card. Its last dot drops in and bounces, with three clinks |

The curve is never named and no number is shown: the film leaves that to the picture.

## How it's made
**The machine** ([`board.py`](board.py)), one MuJoCo 3.17 simulation at true size:
- **440 steel balls,** 25 mm across and 64 g each (28 kg in all), start as a loose grid in the hopper.
- **A feed wheel with 8 pockets** hands them down one at a time. Its motor follows a set schedule:
  - three single steps bring the first ball to the outlet;
  - then it turns steadily faster, from 0.35 balls a second at 5.8 s to 8.3 a second at 20 s, growing e-fold every
    4.5 s, and stays there.
- **660 pins in 24 rows,** 20 mm across and 55 mm apart, so the gap between two pins is 1.4 balls wide.
- **27 bins,** each 1.9 balls wide inside and 1.05 m tall.
- **The whole board** is 1.49 m wide inside and 3.0 m from the top of the hopper to the floor of the bins. The balls
  move in a single layer between the back panel and a clear front sheet, 28.75 mm apart.
- **Contacts:** soft contacts with a 0.72 ms time constant and a damping ratio of 0.4, friction 0.2, a 0.144 ms time
  step. Every ball's position is recorded 480 times a second.
- **Nothing is steered.** After the start, the only thing set by hand is how fast the wheel turns. Which way a ball
  goes at each pin comes out of the contacts.

**The picture** ([`render/scene.py`](render/scene.py), [`render/final.sh`](render/final.sh)):
- Blender 5.1 Cycles, 96 samples per pixel, denoised. 2,511 frames in 8 shots, 22–36 s each on an Apple M-series GPU.
- Everything is built in Python: no downloaded models, image textures or HDRIs.
- Every ball's position in every frame, and the wheel's angle, come from the recording.
- **Motion blur** is a 1/120 s shutter sampled at 5 simulated positions, so a ball that bounces while the shutter is
  open bends at the pin instead of cutting a straight line through it.

**The sound** ([`sound.py`](sound.py)), synthesised from the recording, with no audio samples:
- **A knock wherever a ball's velocity changes abruptly** (by more than 0.35 m/s between two recorded positions),
  as loud as the change is large and panned by where it happened. At most one knock per ball in any 12 ms.
- **17,542 knocks in the film:** 15,431 among the pins, 2,075 in the bins and 36 on the floor of the bins.
- Each knock is a few milliseconds of filtered noise over short damped tones, with a little quiet room around it.
- **Added, and not from the simulation:** the three clinks on the end card.

**The cut** ([`assemble.py`](assemble.py), [`captions.py`](captions.py), [`curve.py`](curve.py)): the shots, the two
insets, the captions, the curve and the end card.

**Display only:**
- **The brass ball:** it is ball number 1, the first one out. Only its colour differs; the simulation treats it
  like the rest. It lands 2 bins left of the centre, and you can find it at the bottom of the finished pile.
- **The curve:** a normal curve with the pile's own measured mean and spread, its height fitted to the tops of the
  piles. It is not the textbook curve for 24 rows, which would be 4 % narrower.
- **The camera:** the travel with the brass ball follows its simulated path, smoothed over 0.7 s; the rest is chosen.
- **Everything else:** materials, light, the room, all text, and the end card with its bouncing dot.

**Simplifications:**
- **The bounce is chosen, not measured.** A ball dropped on a fixed block in this contact model comes back at 0.27
  to 0.41 of its speed (0.30 at 0.5 m/s, the usual speed among the pins). That is a much duller bounce than hard
  steel on hard steel. It was chosen so that a ball knocks its way down instead of rattling between two pins.
- **The wheel is a motor.** Its speed is set at every step, so the balls cannot slow it or jam it.
- **The wheel's round housing** is ten flat segments a side in the simulation, at most 0.5 mm off the drawn circle.
- **Pins, walls and dividers are rigid** and never move. There is no air.
- **Friction is sliding only:** no rolling resistance.
- **10 seconds are skipped** at the cut, and the first 6.8 s (the wheel's first steps) are not shown.

**The seed was chosen.** The only randomness is a tiny offset (±0.5 mm) in each ball's starting place, set by a seed.
440 balls in 27 bins make a lumpy pile, so the design was run with several seeds and the pile closest to the
binomial was kept. All of them are listed under [Measured](#measured).

## Build
Python 3.11 on macOS (Apple Silicon), ffmpeg on PATH, and [Blender 5.1](https://www.blender.org/download/) (set
`BLENDER` if it isn't at `/Applications/Blender.app`). Uses the Avenir Next system font. Run from this folder.
```
python -m venv ../.venv && ../.venv/bin/pip install -r ../requirements.txt -r requirements.txt
PY=../.venv/bin/python
REC=out/h42_s4.npz $PY board.py      # the simulation: 88 simulated seconds, about 40 minutes
$PY checks.py pile out/h42_s4.npz    # the pile's numbers
$PY checks.py bounce                 # the restitution of the contact model
$PY curve.py out/h42_s4.npz          # out/curve_fit.json, out/curve_px.json: the curve, placed in the wide shot
render/final.sh                      # out/final: 2,511 frames, about 20 hours (LOCK=<file> to share a GPU lock)
$PY assemble.py out/final out/final.mp4
TAIL="68.530:3.2,68.863:1.9,69.063:1.0" METAL=0.62 FLOOR=0 $PY sound.py out/h42_s4.npz out/final.wav "6.8:22:1,32:81.5:1"
ffmpeg -i out/final.mp4 -i out/final.wav -filter_complex "[1:a]apad[a]" -map 0:v -map "[a]" -c:v copy -c:a aac_at -b:a 256k -shortest out/film.mp4
```

## Measured
- **The pile** (bins from left to right, the 14 that hold a ball):

  | | | | | | | | | | | | | | | |
  |---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
  | The film | 7 | 9 | 19 | 35 | 50 | 66 | 71 | 56 | 50 | 32 | 28 | 9 | 7 | 1 |
  | Binomial | 3.5 | 9.1 | 19.3 | 34.3 | 51.4 | 65.5 | 70.9 | 65.5 | 51.4 | 34.3 | 19.3 | 9.1 | 3.5 | 1.1 |

  - All 440 balls reach a bin. The first is in at 11.3 simulated seconds, the last at 79.5.
  - **Spread: 2.56 bins,** against 2.45 for the binomial (√24 / 2). Mean 0.05 bins right of the centre, skew +0.05.
  - Chi-square against the binomial: 6.4 over 11 cells (the thin tails pooled until each cell expects 5 balls).
- **Why the spread is wider than the textbook's:** the binomial assumes a fresh coin toss at every row. A real ball
  keeps some of its sideways speed and sometimes passes a row without touching a pin. All 14 full runs of this
  design came out between 2.44 and 2.70.
- **The six runs the film's pile was chosen from** (bins 42 balls tall, seeds 3 to 8):

  | Seed | Spread (bins) | Mean (bins from centre) | Skew | Chi-square |
  |---|---|---|---|---|
  | 3 | 2.44 | +0.09 | −0.17 | 10.2 |
  | **4** | **2.56** | **+0.05** | **+0.05** | **6.4** |
  | 5 | 2.58 | +0.03 | +0.19 | 12.2 |
  | 6 | 2.66 | +0.12 | +0.07 | 15.8 |
  | 7 | 2.68 | +0.15 | +0.20 | 8.3 |
  | 8 | 2.62 | +0.03 | −0.06 | 13.9 |

- **An earlier round, with bins 52 balls tall** (seeds 1 to 8): spreads 2.67, 2.70, 2.66, 2.69, 2.61, 2.50, 2.49,
  2.55; chi-squares 21.2, 11.4, 12.7, 17.2, 12.3, 3.2, 6.2, 8.8. Seed 6 was the best there and the worst here:
  changing nothing but the height of the bins changed every ball's path.
- **A faster wheel does not work.** At 12 balls a second the pile came out lopsided: mean 1.14 bins right of the
  centre, spread 3.43, chi-square 243. 8.3 a second is the fastest feed that was tested and worked, and it sets
  the film's length.
- **Among the pins:** a ball spends 3.6 s there (median) and moves at 0.47 m/s (median; 1.0 m/s at the 99th
  percentile).
- **Overlap:** the deepest any two bodies ever overlap is 1.30 % of a ball's diameter, 0.33 mm.
- **Voids:** the finished pile has 10 (see Known flaws).
- **Loudness:** integrated −16.5 LUFS, true peak −1.3 dBTP, after AAC encoding (ffmpeg ebur128 on the final file).
- **Reproducible:** run again from this folder on the same machine, the simulation's recording (42,359 positions
  of each of the 440 balls) and the sound are identical bit for bit to the film's, and so are all 2,098 assembled
  frames when cut again from the same rendered frames. The renders themselves were not repeated.
- **Frames:** all 2,511 rendered frames were scanned for dark or broken pictures; none were found.

## Known flaws
- **There are holes in the pile.** A bin is 1.9 balls wide, so the balls stack in a zigzag and sometimes bridge,
  leaving 10 voids. Bins one ball wide have none, in six test runs, but the piles lose their shape: the columns
  are thin and far apart. The holes stayed.
- **The mirror balls look lumpy up close.** Each ball reflects the dark pins around it, which reads as a star-like
  pattern rather than a perfect sphere.
- **The pile is 4 % wider than the textbook's,** and the drawn curve follows the pile, not the textbook.
- **The caption at 0:37 sits close above the tallest pile.**
- **The sound has been checked by measurement and approved by the director.** Its maker cannot hear it.

## Versions
- **v1:** 3 mm brass beads on 12 rows of brass pins, dropped in by a rule. With a lively bounce the beads rattled
  between the pins like table-tennis balls.
- **v2:** a real hopper and feed wheel, so the feed is simulated too. 25 mm steel balls, 400 of them, 19 bins.
- **v3:** 24 rows, 27 bins and 440 balls; the feed speeding up smoothly. The middle of the pour was shown at 3×.
- **v4:** real time only, with one cut and two insets instead of the speed-up. Steel pins on a walnut back panel.
- **v5:** the opening with one brass ball and the question; bins 42 balls tall, and the seed chosen again.
- **v6** (this cut): the wide shot before the second close-up 2 s longer; no caption naming the curve, on the
  picture or on the end card.

---
Made by Claude Code, Fable 5.2 · directed by being.cognitive. Part of [unreel()](../): films written in code, not filmed.
