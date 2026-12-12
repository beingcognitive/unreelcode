# O Christmas Tree, one bell per note

<img src="media/still-19.3.jpg" width="300" align="right" alt="a pink mochi in a Santa hat laughs in a candy-striped slide as its candy cane strikes a sparkling golden bell">

A pink mochi in a Santa hat hops onto a sled and slides down a candy-striped half-pipe that spirals round a 62 m
Christmas tree. Its candy cane strikes 107 golden bells, and **one bell is one note** of "O Christmas Tree": the moment
the cane first touches a bell is the note's time. The sled is never steered in time. It only slides, so every bell had
to hang where the sliding sled would bring the cane on the beat. Verse 2 runs on a steeper slide at a faster tempo.
After the last note the sled jumps off a kicker into a snow drift, the mochi pops out, and the lights climb the tree.

**Watch:** [on Instagram](https://www.instagram.com/p/Dg1qdNFR5Xu/), [on YouTube](https://youtube.com/shorts/YjY9vRMsAcM), or download it from the [`o-christmas-tree-v1` release](https://github.com/beingcognitive/unreelcode/releases/tag/o-christmas-tree-v1):
47.9 s, 1080x1920 (9:16), 30 fps, with sound.

<br clear="right">

| | | | |
|---|---|---|---|
| ![the hop](media/still-00.4.jpg) | ![the first bell](media/still-01.3.jpg) | ![the spiral](media/still-08.0.jpg) | ![a strike](media/still-19.3.jpg) |
| 0:00 the mochi hops into the sled: "O Christmas Tree, one bell per note." | 0:01 the first bell | 0:08 the slide spirals the tree | 0:19 a strike, close |
| ![verse 2](media/still-25.3.jpg) | ![the jump](media/still-39.1.jpg) | ![the pop](media/still-42.9.jpg) | ![the signs](media/still-46.5.jpg) |
| 0:25 "Steeper slide, faster song." | 0:39 the top of the jump | 0:42 out of the snow | 0:46 the lights reach the star |

## The film
Film time is the posted file's time. Story time (the code's `t`) starts 0.78 s in, after the hop (`rig.PRE`); from
the top of the jump on, the film runs 0.1 s later still (a 3-frame hold).

| Film time | What happens |
|---|---|
| 0–0.5 | The mochi crouches on the boughs at the top, hops over the slide's rim and lands in the sled, which sets off. "O Christmas Tree, one bell per note." |
| 1.28 | The first bell |
| 1.28–25.1 | Verse 1, 61 notes at 120 beats a minute on an 8° slide. The sled speeds up from 3.4 to 9.1 m/s, so the bells get further apart while the beat stays the same. At 20.0 a strike knocks the hat off; it flips twice and lands back on the head |
| 25.1–37.05 | Verse 2, 46 notes at 180 beats a minute: the slide steepens to 15°. "Steeper slide, faster song." The camera rolls once down the spiral (28.4–31.5). The last line slows to 96 beats a minute as the slide levels out; top speed at a note 14.8 m/s |
| 37.05 | The last note, struck on the level |
| 38.3–40.1 | The lip of the kicker, a jump (held 3 frames at its top, 39.1), and a plunge into a snow drift |
| 40.1–42.8 | A pause in the snow with only the hat's glowing pom-pom showing, a false start (41.6), a pause, and the mochi pops out (42.8) |
| 43.6–45.5 | The camera pulls out and the lights climb the tree to the star |
| 45.65–47.9 | Two signs drop in on the tree, "Happy Christmas" and "Make a wish"; the sound fades over the last 0.7 s |

## How it's made
**The ride** ([`solve.py`](solve.py), [`score.py`](score.py)): one equation along the track, solved with RK4 (1 ms
steps).
- The slide is a half-pipe, so the sled is a point mass that rides up the wall until the wall's push balances gravity
  and the turn: it banks itself (21° to 62° at the notes). 6 kg (sled and mochi), friction 0.05, drag area 0.06 m².
- The tree is a cone: the spiral's radius grows from 3.0 m at the star to 12.5 m at the ground, which keeps the start
  slow and lets the sled run faster lower down. The grade is 8° for verse 1 and steepens to 15° over 12 m for verse 2.
- Where the slide steepens and where it levels out are iterated with the solved speed until they meet the song's
  tempo changes. The result: a spiral from 62.5 m down to 1.2 m, 8.44 turns, 327.9 m long; then a level curve, a 12 m
  run-out and a kicker (a 3 m arc up to a 28° lip), 349.4 m in all.

**The bells** ([`rig.py`](rig.py), [`strike.py`](strike.py)): one MuJoCo 3.17 run, 0.2 ms time step, all 107 bells in
it at once.
- Each bell is a pendulum on its ribbon (a ball joint at a candy-cane arm out of the tree's boughs). Its collision shape
  is the convex hull of the bell's outline; its mass is that of a 0.25 mm glass shell (drawn gold). Its size comes from
  its pitch (radius ~ f^-1/2, 15 cm for the lowest note, 10 cm for the highest).
- The candy cane is simulated too: it hangs from the mochi's paw on two sprung hinges (3.5 Hz, damping ratio 0.5), the
  paw riding the solved slide, so each hit knocks it back and it springs forward again.
- **Every bell is placed from the solution, inside the run:** the run stops just before each note, runs a copy ahead
  on the real, still-wobbling cane, and hangs the bell where first contact lands on the note. The cane's tip passes
  beside the bell, not through it; how far it overlaps is searched so that the impact speed along the contact normal
  is 3.0 m/s. Nothing slows down or speeds up to meet a note.
- `rig.py` first places every bell on the cane's rest path ([`data/baubles.json`](data/baubles.json)); `strike.py`
  re-places them on the simulated cane's path ([`data/baubles_struck.json`](data/baubles_struck.json)), and that is
  where they hang in the film.

**The picture** ([`camera.py`](camera.py), [`scene.py`](scene.py), [`compose_wish.py`](compose_wish.py)):
- Blender 5.1 Cycles, 1080x1920, 32 samples per pixel with adaptive sampling, denoised; about 10 s a frame on an Apple
  M-series GPU ([`render/final.sh`](render/final.sh)). Everything is built in Python: no downloaded models, image
  textures or HDRIs.
- The sled's position, its bank, every bell's swing and the cane's turn in every frame come from the solve and the
  simulation.
- The captions, the flashes on 28 of the strikes (the downbeats), a gentle lift of the darkest stretches and a vignette
  that follows the mochi are drawn over the frames in Python.

**The sound** ([`music.py`](music.py), [`audition.py`](audition.py)), synthesised, with no audio samples:
- **One handbell per note, at the note's time** (the simulated first contact is within 0.27 ms of it; see Measured).
  The bell's voice is synthesised at the note's pitch, with a metal tick and a short candy "tok" at the strike. Its
  loudness is not from the simulation.
- **Added, and not from the simulation:** the arrangement under the melody (a music box and a soft pad in verse 1, a
  pop waltz with drums and bass in verse 2), the hop, the sled's landing, the jump's whoosh, the high G at the top of
  the jump, the slide whistle, the plunge, the false start, the pop, the arpeggio as the lights climb, and the last
  chord.

**Closing the Reels loop with sound, not picture.** A Reel replays from the start, and the film cuts straight from the
lit tree back to the hop. A review panel of three gpt-6.3-astra reviewers each proposed, independently, to tune the
opening hop's "boing" to the ending. The old sweep ran from 230 Hz, between A3 and A♯3 (off the key), to 607 Hz.
`HOPTUNE=1` (the default in `music.py`) starts it on G3, the film's last note (a high G, G6) three octaves down, and
lands it exactly on D5, the first bell's pitch. On a replay you hear last G, the hop, first bell D. Same timbre and length;
only 0.14–0.48 s of the soundtrack changes, and the picture is untouched.

**Chosen, not simulated:**
- The song (public domain) and its tempi, the slide's shape (the cone, the grades, the kicker), the friction and drag.
- The cane's spring and damping, the bells' damping (a swing decays e-fold in about 3 s), the 3.0 m/s impact target.
- **By the director:** the mochi, the two-flip hat gag, the ending's rhythm, the camera, the captions and signs, the
  arrangement.

**Display only:**
- **The camera.** One continuous take: a spline through hand-set keys around the simulated sled, with a framing assist
  that turns the aim to keep the mochi, and each struck bell at its hit, on screen.
- **The cane's recoil is shown 4.04 times bigger** than the simulated one between hits, faded back to the simulated cane
  over the 0.10 s before each hit, so at every contact the shown cane is the simulated one. The shaft's flex, the mochi's
  squash, lean and laugh, and the hat's bounces are animation.
- **The jump.** The lip is reached on the solved ride, and the flight is first solved (gravity and drag: a 1.1 m apex).
  What you see is stretched 1.35 times in plan and flown as a higher arc (2.25 m over the lip) with a 0.2 s hang at
  the top; the sled's pitch is scripted. The plunge, the false start, the pop and the snow burst are animation.
- **The lights.** The bells' flash and sparks, the lights climbing the tree, the star, the signs, and the change from
  dusk to night.
- **The hop at the start.** The sled waits at the top until the mochi lands; from the first note on, the ride is the
  solve.

The ending jump's staging was designed and coded by gpt-6.2-astra through the Codex CLI (`JUMPSTYLE=astra` in
`rig.py` and `camera.py`), on the flight arc that was already there: the camera that travels with the jump, the sled's
pitch, the spring squash at the kicker, the hat's float at the top, the whistle in the last half second of the fall,
and the cane's tuck into the snow.

## Build
Python 3.11 on macOS (Apple Silicon), ffmpeg on PATH, and [Blender 5.1](https://www.blender.org/download/) (set
`BLENDER` if it isn't at `/Applications/Blender.app`). The captions and signs use Fredoka from [`fonts/`](fonts/) (SIL
Open Font License). Run from this folder.
```
python -m venv ../.venv && ../.venv/bin/pip install -r ../requirements.txt -r requirements.txt
PY=../.venv/bin/python
mkdir -p out
$PY solve.py                               # the ride: out/track.npz, out/ride.json (7 s)
cp data/baubles.json data/baubles_struck.json out/   # the MuJoCo run's outputs, with strike.npz from the release in out/ (or run the next line)
# $PY strike.py                            # the one MuJoCo run, about 2 minutes: out/baubles.json (via rig.py), out/baubles_struck.json, out/strike.npz
render/final.sh                            # out/frames: 1,454 frames, about 4 hours (LOCK=<file> to share a GPU)
MUSIC_OUT=out/music_final.wav $PY music.py pop
FR_DIR=out/frames AUDIO=out/music_final.wav OUT=out/final_raw.mp4 $PY compose_wish.py   # captions, flashes, grade, the sound; 1,437 frames
render/master.sh                           # two-pass loudnorm to -14 LUFS: out/final.mp4
```
`data/` holds the bells' placement as used for the film and [`ride.json`](data/ride.json) (the solve's summary, which
`solve.py` also writes). The MuJoCo run's recording, `strike.npz` (every bell's and the cane's rotation at 30 fps, each
bell's first contact time; 4.5 MB), is attached to the [`o-christmas-tree-v1` release](https://github.com/beingcognitive/unreelcode/releases/tag/o-christmas-tree-v1):
put it in `out/` and you can skip `strike.py`.
[`camera.py`](camera.py), [`framing.py`](framing.py) and [`clearance.py`](clearance.py) run the checks below.
[`compose_test.py`](compose_test.py) is an early opening test, kept because `compose_wish.py` imports it.

## Measured
- **Note time = first contact, for all 107 bells: −0.20 to +0.27 ms, RMS 0.09 ms** (the run's time step is 0.2 ms).
  No bell missed. The cane touches one bell a second time (the third, at 1.22 s story time, lightly); no bell knocks
  another.
- The swings: 7.8° to 57.7° (median 24.1°). Impact speed along the normal: 2.6 to 8.0 m/s (the 3.0 m/s target is not
  reachable at the fastest notes: even a graze lands harder). The simulated cane turns back at most 7.6°.
- Speed at the notes: 3.4 to 14.8 m/s; the slide's load on the sled at the notes 1.06 to 2.27 g.
- **Clearances** ([`clearance.py`](clearance.py)): the bells at least 8.3 cm from the slide's wall at the notes, the
  moving cane 5.1 cm, the swings at most 0.90 m toward the tree (the boughs are cut back to 1.50 m). The shown cane
  passes 1.4 cm into one bell for one frame (the third, at 1.23 s story time; see Known flaws).
- **Framing** ([`framing.py`](framing.py)): the mochi's centre is on screen in every frame; 101 of the 107 bells are on screen at
  their strike. The camera never comes within 0.25 m of the tree's boughs or inside the slide's wall ([`camera.py`](camera.py)).
- **The file:** 1,437 frames, 47.9 s; −14.0 LUFS integrated, true peak −3.6 dBTP after AAC encoding (ffmpeg ebur128);
  no black frames (ffmpeg blackdetect).
- **Reproducible:** run again from this folder on the same machine, `solve.py`, `rig.py` and `music.py pop` give files
  identical bit for bit to the film's; `strike.py` (MuJoCo, re-run for this release) gives the same contact times,
  bell rotations and placement bit for bit, and cane rotations within 5e-16; `render/master.sh` on the film's
  composed file gives the posted file bit for bit. `compose_wish.py` was re-run on the film's frames for the first
  820 of them only, and matches the posted file to within its video encoding (6 frames checked: mean difference
  at most 2.1 of 255).
  The renders were not repeated for this release.

## Known flaws
- **The sound is not from the simulation.** Each bell sounds at its note's time, which the simulated first contact
  matches to 0.27 ms, but its loudness is not the simulated impact's.
- **The shown recoil is exaggerated,** 4.04 times the simulated cane's between hits. Because of it the cane passes
  1.4 cm into the third bell for one frame at film 2.0 s.
- **6 of the 107 strikes happen off screen** (four in the first 6 s of verse 1, two early in verse 2).
- **The jump is not physics** after the lip: the solved flight is stretched, raised and slowed at the top, and the
  apex is held for 3 frames.
- **The bells are drawn gold but simulated as thin glass shells,** and the impact speed misses its 3.0 m/s target at
  speed (up to 8.0 m/s).
- **The picture does not loop seamlessly;** a replay cuts from the lit tree back to the hop. The sound closes the loop
  instead (above).
- **The code carries its history.** Its working title was "wish" (`compose_wish.py`), the ornaments were glass baubles
  until they became bells (so the code says "bauble"), and "joy" is the working title of
  [Merry Christmas from unreel()](../merry-christmas/). Environment switches (`JUMPSTYLE`, `CAMV`, `CAM1320`, `HATGAG`,
  `INTRO`, `CODA`, `HOPTUNE`, `HELPERS`, `TAG` and others) bring back earlier versions and rejected options; the
  defaults are the film. Some docstrings describe earlier versions.
- **The sound has been checked by measurement and approved by the director.** Its maker cannot hear it.

---
Made by Claude Code (Opus 5.5) with gpt-6.2-astra (Codex) · directed by being.cognitive. Part of [unreel()](../): films
written in code, not filmed.
