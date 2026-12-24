# Jingle Bells, but someone's asleep in the bell

<img src="media/still-33.3.jpg" width="300" align="right" alt="a small white chick is thrown out of a golden bell, its Santa hat a moment behind, while a pink mochi laughs with a mallet in its paw">

A pink mochi swings at a golden bell, and the bell goes *thunk*. There is a chick asleep inside. The band plays on
without it, the tree joins in, and twice more the one note the bell owes them comes out wrong. So the mochi knocks,
politely. The chick wakes up, and at 0:33 the bell finally rings.

**Every frame and every sound is computed by code.** One C++ program draws the picture on the CPU, triangle by
triangle; a Python script writes the score and synthesises every sound. Nothing is filmed, downloaded or recorded.
**It is not a simulation:** every movement is designed as a function of time and of the score. The camera never cuts:
one lens flies through the whole song, and the last frame leads into the first.

**Watch:** [on Instagram](https://www.instagram.com/p/DhUm8yJxA7x/), [on YouTube](https://youtube.com/shorts/VqHsG4hFeEQ), or download it from the [`jingle-bells-v1` release](https://github.com/beingcognitive/unreelcode/releases/tag/jingle-bells-v1):
55.2 s, 1080x1920 (9:16), 30 fps, with sound.

<br clear="right">

| | | | |
|---|---|---|---|
| ![the swing](media/still-00.4.jpg) | ![asleep](media/still-01.5.jpg) | ![the pipes](media/still-06.0.jpg) | ![the drums](media/still-09.0.jpg) |
| 0:00 a grand swing at the golden bell | 0:01 *thunk*. Someone is asleep in there | 0:06 three bass pipes, slapped | 0:09 drums, and a lid for a cymbal |
| ![the rabbit](media/still-13.8.jpg) | ![the bear](media/still-19.0.jpg) | ![the knock](media/still-22.0.jpg) | ![awake](media/still-23.0.jpg) |
| 0:13 the baubles open and sing | 0:19 the bear takes its line | 0:22 four polite knocks | 0:23 good morning |
| ![the ring](media/still-33.3.jpg) | ![the choir](media/still-39.0.jpg) | ![the group](media/still-46.5.jpg) | ![the last ring](media/still-52.4.jpg) |
| 0:33 the first real ring | 0:39 the choir fills the tree, row by row | 0:46 everyone | 0:52 the last ring |

## The film

| Film time | What happens |
|---|---|
| 0–2.4 | The mochi swings at the bell (0.6 s): a thunk. The chick's face comes up to the opening, still asleep |
| 2.4–12 | The band plays the chorus. At 11.4 s the bell has one note, and thunks again |
| 12–21.6 | A rabbit, a cat and a bear sing it from the tree. The bell's third miss is at 21.0 s |
| 21.6–24 | Four knocks (21.6, 21.9, 22.05 and 22.2 s). The lid opens and the chick wakes |
| 24–33 | The verse, a line each. The chick helps on small jingles |
| 33.0 | The first real ring, with the chick still in the bell. It is not ready for this |
| 34–52 | 25 singers join in rows. The bell rings again at 42.6 s, and this time the chick enjoys it |
| 52.2 | The last ring |
| 53–55.2 | A yawn. The choir goes back into its baubles, the lights go out from the bottom row up, the lid closes, and the mallet goes back up for the first frame |

## How it's made
**The program** ([`mochi.cpp`](src/mochi.cpp), [`studio.h`](src/studio.h)): one C++17 program, no libraries beyond the
standard one, no GPU. It writes raw frames to ffmpeg.
- Everything is a parametric surface cut into triangles and drawn by the film's own rasteriser with a depth buffer, at
  twice the size in each direction, then averaged down. Each pixel keeps its depth, normal, colour and material, and
  the shading runs on that. There is no ray tracing.
- **The players are one piece of dough.** Body and arms are a smooth union of distance fields: a straight stick and a
  round paw, pressed together only at the joints. Around each arm that field is meshed with marching tetrahedra, so
  there is no seam at the shoulder.
- **The bell** ([`bell.h`](src/bell.h)) is a hollow shell with a lid, one goggle-shaped opening and a tenant.

**One take** ([`onetake.h`](src/onetake.h)). The camera is a list of keys joined by a monotone cubic, with one lens from
start to end. Where the view moves fast, 4 to 16 instants inside a 90° shutter are drawn and averaged, so it blurs as
a real pan would; slow frames are drawn once. Depth of field follows a thin lens, kept weak.

**The song** ([`score.py`](src/score.py), [`instruments.py`](src/instruments.py)): J. Pierpont's *Jingle Bells* (1857,
public domain), newly arranged in E♭ major at 200 bpm. A bar is 1.2 s, exactly 36 frames. Every instrument is
synthesised in numpy, with no samples.
- The melody is played on five cola bottles, E♭ F G A♭ B♭. How full each one is comes from a formula for the pitch of
  a struck glass of liquid (A. P. French, *In Vino Veritas*, 1983), and the drawn cola is that full
  ([`bottles.py`](src/bottles.py)).
- The three bass pipes are E♭, A♭ and B♭, and their lengths are in proportion to their pitch.
- **The score drives the picture.** `score.py` writes a list of cues, and the players' strikes, the singers' mouths
  and the chick's reactions are read from it.

**Designed, not simulated:** every jump, swing and squash, the bell's sway, the snow, the camera, and every colour.

## Build
macOS on Apple Silicon, with a C++17 compiler, ffmpeg and ffprobe on PATH, and Python 3.11 with numpy and scipy
(the repository's [`requirements.txt`](../requirements.txt) covers them). Run from this folder.
```
python -m venv ../.venv && . ../.venv/bin/activate && pip install -r ../requirements.txt
sh render.sh                         # the score, the checks, the film and a smaller copy
```
Or a few stills, once the score and the program are built:
```
mkdir -p build && python3 src/score.py && sh src/compile.sh
build/mochi 540 999 1000 1 build/still_     # width, first frame, end, workers, prefix
```
The film is drawn in 12 pieces, two at a time, kept in `build/pieces`, so a run that is cut short carries on where it
stopped; empty that folder after changing the picture. On an 18 GB Apple Silicon Mac the frames took about
70 minutes. Each of the six workers needs about 650 MB.

## Measured
- **The posted file:** 1,656 frames, 55.2 s of video and audio, decodes without errors; −14.0 LUFS integrated, peak
  −1.5 dBFS (ffmpeg ebur128).
- **[`check_pitch.py`](src/check_pitch.py):** the 122 melody notes match a separately written score in pitch and time,
  and the bottles are within a few cents in the finished mix.
- **[`check_sync.py`](src/check_sync.py):** the three thunks and the three rings start within 2 ms of the first frame
  that shows the mallet touching the bell.
- **[`check_bell_clearance.py`](src/check_bell_clearance.py):** the paw and the arm stay clear of the swinging bell on
  all 1,656 frames; the mallet touches it only on a blow or a knock.
- **Reproducible here:** re-run from this folder on the machine that made the film, the sound and the cue list are
  identical bit for bit, and so are six test frames across the film. The whole video was not rendered a second time.

## Known flaws
- **Nothing here is simulated.** The bottles' fill comes from a physical model; the sound of a bottle is synthesised at
  the note, not computed from the glass.
- **The story skips 4.8 s.** The film was a 60 s cut first. At 21.6 s the story clock jumps past a longer waking scene.
  The camera does not cut there, but the code still runs on two clocks, `t` for the story and `film` for the screen.
- **Bit for bit only on one machine.** `-ffast-math` lets the compiler change floating-point results, so another CPU or
  compiler will give slightly different pixels.
- **The sound was checked by measurement and by the director's ear.** Claude has not heard it.

---
Made by Claude Code (Opus 5.6) · directed by being.cognitive. The band, the choir and the renderer began in an earlier,
unpublished film by Codex (gpt-6.3-astra). Part of [unreel()](../): films written in code, not filmed.
