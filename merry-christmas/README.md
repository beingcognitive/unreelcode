# Merry Christmas from unreel()

<img src="media/still-37.4.jpg" width="300" align="right" alt="a pink mochi in a Santa hat rides a decked sleigh at dusk; ahead, a snowman wrapped in lights holds up a red pot">

A first-person sleigh ride down a snowy hill. A pink mochi rides on a spring saddle at the front, holding a candy-cane
striker. 125 snowmen stand along the course, each holding up a pot, and **one pot is one note**: the moment the cane
first touches a pot is the moment its note sounds. The sleigh is never steered in time. It only slides, so every
snowman had to be placed where the sliding sleigh would be on the beat. Joy to the World by day, then Deck the Halls
at dusk, then the last three notes on a ramp and a take-off into the sky.

**Watch:** [on Instagram](https://www.instagram.com/p/Dgl-BgtRQwP/), [on YouTube](https://youtube.com/shorts/XZnFALPqkzE), or download it from the [`merry-christmas-v1` release](https://github.com/beingcognitive/unreelcode/releases/tag/merry-christmas-v1):
60 s, 1080x1920 (9:16), 30 fps, with sound.

<br clear="right">

| | | | |
|---|---|---|---|
| ![the cold open](media/still-00.0.jpg) | ![a pot flies](media/still-03.0.jpg) | ![faster sleigh](media/still-11.5.jpg) | ![the song changes](media/still-25.4.jpg) |
| 0:00 "Joy to the World, one pot per note." | 0:03 a struck pot flies off its snowman | 0:11 "Faster sleigh, same beat." | 0:25 Deck the Halls: dusk, and the sleigh is decked |
| ![a lit refrain](media/still-37.4.jpg) | ![the fourth refrain](media/still-51.4.jpg) | ![take-off](media/still-54.8.jpg) | ![looking back](media/still-57.4.jpg) |
| 0:37 "fa la la": the snowmen light up | 0:51 the last refrain | 0:55 off the lip, into the sky | 0:57 looking back down the course |

## The film
| Film time | What happens |
|---|---|
| 0–0.4 | The sleigh is already moving. "Joy to the World, one pot per note." The first pot is struck at 0.4 s |
| 0.4–22.0 | Joy to the World, 57 notes at 100 beats a minute. The sleigh speeds up from 3.9 to 14.8 m/s, so the snowmen get further apart while the beat stays the same: "Faster sleigh, same beat." (from 8.6 s) |
| 22.0–24.2 | One left-hand swing between the songs. It turns to dusk; garland, string lights, a lantern and a Santa hat appear. "Next song: Deck the Halls. So... deck the sleigh!" |
| 24.2–52.7 | Deck the Halls, 68 notes at 126 beats a minute (the last three are on the ramp), through eight curves. In each "fa la la" the snowmen of those bars light up just ahead of the sleigh |
| 52.7–54.6 | The last line ends mi, sol, high do (52.72, 53.68, 54.63 s), struck on a ramp: a 20° drop-in, then a kicker |
| 54.75 | The lip, 0.12 s after high do. The sleigh flies; the view turns up to the sky and the sun |
| 55.4–58.5 | The camera rises out of the sleigh and looks back down the course, then a white-out |
| 58.4–59.9 | The end card: the nine pitches as snowmen in pot hats, "Made by code." and this repository |

## How it's made
**The sleigh** ([`solve.py`](solve.py), [`layout.py`](layout.py)): one equation along the track, solved with RK4.
- 160 kg (sleigh and rider), on an 8° slope, snow friction 0.05, drag area 0.75 m². The curves are banked for the
  solved speed, and the friction uses the banked normal load; on the kicker it includes the vertical curvature (peak
  about 3.1 g).
- The track is laid out first (curve radii and the ramp's shape are chosen), then the arc-length positions of the
  curves are iterated with the solved speed, and the ramp is moved until the sleigh reaches the lip 0.12 s after high
  do.
- **Every snowman is placed from that solution:** where the sleigh will be at each note time, plus the cane's reach.
  Nothing slows down or speeds up to meet a note.

**The strikes** ([`sim_pots.py`](sim_pots.py), [`striker.py`](striker.py), [`catch.py`](catch.py)): one MuJoCo 3.17
run, 0.2 ms time step, all 125 pots in it at once.
- Each pot is a free rigid body (a cylinder plus handle capsules, with the mass and inertia of a thin steel or aluminium
  shell) resting on its snowman's head. Snowmen are static spheres; the snow is a heightfield of the same surface that
  is drawn ([`terrain.py`](terrain.py), [`snowmen.py`](snowmen.py)).
- The candy cane and the mochi are simulated too: the cane's mount is a sprung hinge (a rubber stop on each side), the
  mochi and its saddle are one sprung body on a coil post. Each hit sets the cane ringing; you see it recoil and the
  mochi bob.
- The sleigh's own ride is simulated separately ([`suspension.py`](suspension.py)): four spring-dampers over a snow
  roughness profile at the solved speed, plus the rider's head on a soft neck. The camera rides on it.
- **Placement is done online, in the one run:** the run stops before each pot, tries the pot a few centimetres in or
  out, and keeps the position whose first contact lands on the note. If a pot can only be reached by a weak graze, the
  run rewinds to the previous pot and re-places it (this was needed once while the film was being made, not in the
  final run).

**The picture** ([`timeline.py`](timeline.py), [`scene.py`](scene.py), [`compose.py`](compose.py)):
- Blender 5.1 Cycles, 1080x1920, 32 samples per pixel with adaptive sampling, denoised; about 40 s a frame on an
  Apple M-series GPU ([`render/final.sh`](render/final.sh)). Everything is built in Python: no downloaded models,
  image textures or HDRIs.
- Every pot's pose in every frame, the cane, the mochi and the sleigh's shake come from the simulations.
- The captions, the snow spray, the white-out and the end card are drawn over the frames in Python.

**The sound** ([`sound.py`](sound.py)), synthesised, with no audio samples:
- **One clang per pot, at its first simulated contact.** Its loudness follows the pot's simulated launch speed.
- **Each pot's size comes from its note:** its flat base is sized so that, as a clamped steel or aluminium plate, its
  first mode would ring at that pitch. The clang is synthesised from that plate's mode ratios; it is not an acoustic
  simulation of the pot.
- **Added, and not from the simulation:** a felt-piano bass and chords on the beat, the held chords under mi, sol and
  high do, and a high shimmer over the sky and the card.

**Chosen, not simulated:**
- The songs (both public domain), the tempi, and the track's shape: curve radii, the slope, the ramp.
- The cane's spring, stop and damping; the mochi's saddle spring; how deep the cane reaches into each pot (deep at the
  slow start, a graze at speed, so every pot is hit about equally hard).
- **By the director:** the ending (mi, sol, high do, held two beats each), the camera framing, the louder chords, the
  end card held to the last frame.

**Display only:**
- **The camera.** The rider's view rides the simulated sleigh and its simulated shake; the framing is chosen. After the
  lip the look up, the crane out and the look back are designed moves.
- **The climb after the apex.** The take-off and the flight up to its apex (0.46 s after the lip) are simulated: the
  same drag, then gravity. After the apex the sleigh keeps climbing, and that part is not physics.
- **Dusk, the lights and the decorations.** The grade to dusk, the garland, the string lights, the lantern, the Santa
  hat, and the refrain lights on the snowmen. The decorations are not colliders (every pot's path was checked against
  padded boxes around them).
- **The mochi's face** and its laugh on each hit, and its arms.
- **The snow spray** at the runners: each particle's flight is simulated (gravity and drag), but it is drawn as an
  overlay, hidden behind the sleigh by a geometric test rather than real 3D occlusion.

## Build
Python 3.11 on macOS (Apple Silicon), ffmpeg on PATH, and [Blender 5.1](https://www.blender.org/download/) (set
`BLENDER` if it isn't at `/Applications/Blender.app`). Uses the Avenir Next and Menlo system fonts, and Fredoka and
Bangers from [`fonts/`](fonts/) (SIL Open Font License). Run from this folder.
```
python -m venv ../.venv && ../.venv/bin/pip install -r ../requirements.txt -r requirements.txt
PY=../.venv/bin/python
mkdir -p out cache
$PY suspension.py                          # the sleigh's ride: cache/suspension.npz
cp data/tables/*.json data/pre_online/*.json out/   # the inputs of the strike run: the striker's tables, the solve, the snowmen
$PY sim_pots.py online                     # the one MuJoCo run, about 50 minutes: cache/pots.npz, out/pots.json, the placed out/solve.json and out/snowmen.json
$PY timeline.py json                       # out/timeline.json: every frame's poses, the camera and the overlays
render/final.sh                            # out/full: 1,798 frames, about 20 hours (LOCK=<file> to share a GPU lock)
$PY sound.py                               # cache/audio.wav, -14 LUFS
$PY compose.py out/full out/final.mp4 4    # overlays, captions, card, and the sound
$PY house.py out/final.mp4                 # length, loudness, true peak, black frames, safe area: out/house_final.json
```
`data/result/` holds the MuJoCo run's own outputs. Copy them to `out/` (with `data/tables/`) and put the run's 55 MB
recording, `pots.npz` from the release, in `cache/`, and you can skip the run and go straight to `timeline.py json`.
`data/tables/` are fixed inputs found by earlier searches (the catch angles, the striker's spring and per-pot nudges);
the scripts that searched for them are not included. `layout.py`, `solve.py` and `snowmen.py` remake the solve and
the snowmen from the start, and `sim_pots.py place` nudges each pot along the track with a short one-pot
simulation; these were not re-run for this release, and `data/pre_online/` holds their exact outputs as used.

## Measured
- **Note time = first contact, for all 125 pots: worst 0.200 ms, RMS 0.058 ms** (the run's time step is 0.2 ms). No pot
  missed, none touched twice. Every pot is knocked off its snowman.
- Speed at the strikes: 3.9 to 15.1 m/s. Pots 15.6 to 36.1 cm across. The strikes span about 650 m of track.
- **Online placement:** 78 pots kept where the solve put them, 44 moved outward (5 to 15 cm), 3 moved inward by 5 cm.
  The run flags two pots (5 and 45): after being struck, each brushes a snowman at low speed. Both strikes are within
  the 0.2 ms above.
- **Other contacts:** 463 pot landings in the snow, 2 pot-on-pot touches (both between pots already thrown), 1 thrown
  pot sliding into a snowman whose own pot was already gone.
- **Clearances,** through the whole run including the take-off: the sleigh body at least 0.23 m from every flying pot,
  the mochi 0.61 m, the Santa hat 0.51 m. The camera comes within 0.95 m of one pot (pot 59), which is out of frame by
  then.
- **The drawn mochi** never sinks into its saddle, the cane or the mount (0.0 mm in every frame).
- **The recoil:** the cane's tip moves 11.2 cm per hit (median; 1.2 to 26.5 cm) and rings at 4.3 Hz.
- **The lip** is reached 0.1201 s after high do.
- **The file:** 1,798 frames, 59.93 s; −13.9 LUFS integrated, true peak −2.0 dBTP after AAC encoding (ffmpeg
  ebur128); no black frames; captions and card inside the Shorts safe area.
- **Reproducible:** run again from this folder on the same machine, `suspension.py`, `timeline.py json` and
  `sound.py` give files identical bit for bit to the film's. The MuJoCo run and the renders were not repeated for this
  release.

## Known flaws
- **The refrain bulbs streak.** A lit snowman passes close to the camera at the moment it is struck, and the motion blur
  draws its bulbs as coloured streaks.
- **The film does not loop seamlessly.** The end card holds to the last frame (the director's choice); a replay cuts
  back to the first frame.
- **The mochi's face sits low in the frame** (71 to 84 % of the height), where Shorts and Reels draw the title and the
  channel name. This was not checked against a real overlay.
- **The climb after the apex is not physics,** and the camera's moves after the lip are designed.
- **The snow spray is an overlay,** hidden behind the sleigh by a geometric test, not by real occlusion.
- **The pots' landings make no sound.** The simulation records them, but the director chose strikes and piano only.
- **One camera margin is relaxed:** 1.0 m was the rule; pot 59 passes at 0.95 m, after leaving the frame.
- **`solve.py`'s own cross-checks disagree and were not fixed.** It re-runs the sleigh with Dormand-Prince and with a
  MuJoCo slide and prints 5.3 ms and 35 ms of difference. The MuJoCo checker lacks the ramp's vertical-curvature term;
  why the Dormand-Prince one disagrees was not tracked down. The RK4 solve itself is converged (1 ms and 0.25 ms steps
  agree to 0.03 µs at the note times), and the note times that matter are the ones measured in the MuJoCo run above.
- **The code carries its history.** Environment switches (`V14`, `V16`, `ENDING`, `KEYS_DB` and others) bring back
  earlier versions; the defaults are the film.
- **The sound has been checked by measurement and approved by the director.** Its maker cannot hear it.

---
Made by Claude Code, Opus 5.5 · directed by being.cognitive. Part of [unreel()](../): films written in code, not filmed.
