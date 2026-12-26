# 안녕 (Annyeong)

<img src="media/still-03.4.jpg" width="300" align="right" alt="a small child in a red knit hat and scarf cups a puppy's cheek on a mirror-still shore at sunset">

In Korean, goodbye and hello are the same word: 안녕, *annyeong*. A child says goodbye to a puppy at sunset, backs away
waving, and is gone. Then an hourglass turns over, the same 32 seconds play backwards, and it is a hello.

In the middle, the screen says only 안녕을 뒤집으면, *if you turn goodbye over*. The last scene finishes the sentence with
the word it began with. There is no translation on screen: the first and the last 안녕 are the same to the letter.

**Every frame and every sound is computed by code.** One GLSL fragment shader draws the whole picture, one JavaScript
function says where everything is at a given moment, and a Python script synthesises the music. Nothing is filmed,
downloaded or recorded. **It is not a simulation:** every movement is designed as a function of time.

**The second half is the first half in reverse, picture and sound.** The only thing that does not
obey the mirror is the hourglass: sand cannot fall up, so it is drawn straight through.

**Watch:** [on Instagram](https://www.instagram.com/p/Dhazw2HxAtI/), [on YouTube](https://youtube.com/shorts/5uZ2fsI1uyc), or download it from the [`annyeong-v1` release](https://github.com/beingcognitive/unreelcode/releases/tag/annyeong-v1):
64 s, 1080x1920 (9:16), 60 fps, with sound.

<br clear="right">

| | | | |
|---|---|---|---|
| ![the goodbye](media/still-03.4.jpg) | ![the wave](media/still-10.0.jpg) | ![far off](media/still-20.0.jpg) | ![the lamp](media/still-26.0.jpg) |
| 0:03 안녕 | 0:10 backing away, waving | 0:20 smaller, and the tail slows down | 0:26 only the lamp is left |
| ![the words](media/still-30.6.jpg) | ![the turn](media/still-32.0.jpg) | ![coming back](media/still-54.0.jpg) | ![the hello](media/still-60.6.jpg) |
| 0:30 the puppy looks up | 0:32 the hourglass turns over | 0:54 the same frame as 0:10 | 1:00 안녕 |

## How it's made
**One clock** ([`film.js`](src/film.js)). `s` runs from 0 to 32, and film time `T` becomes `s = 32 - |T - 32|`. The return
has no code of its own. For the finished file, the goodbye is recorded once and its frames are laid out again in
reverse order, except around the hourglass, which is recorded straight through.
- **The child leaves backwards, facing us.** Someone walking away forwards would come back, in reverse, with the back
  of the head first. So the goodbye is a backward walk, and the hello is a forward one with a smile.
- **The gait is written for the hello.** Heel first, then a push from the toes, as an ordinary walk; the goodbye is
  that walk in reverse. The feet keep one pace, 0.74 m/s, to the end.
- **The music is its own reverse.** Every note swells and fades evenly about its own centre, the room's echo comes
  before a sound as well as after it, and the chords climb home by the way they came ([`music.py`](src/music.py)).

**The picture** ([`film.glsl`](src/film.glsl)) is ray-marched from distance fields, with a mirror for the shallow water.
- **The puppy's fur is a layer, not a pattern.** Each ray walks through a 2.4 cm coat and adds up light strand by
  strand. The ears are thinner than that, so their coat is short and dense; with the long one, the sky showed through
  and the tips looked split.
- **The tail wags while the child can be seen.** While it is quick, the tip trails behind. As it slows, that lag goes
  too, so it bends one way only, and the last swing runs on and down to the water.
- **The hourglass keeps true time.** One run is the 32 seconds of one half, so while the words are up less than a tenth
  of the sand moves.

## Build
macOS, with Google Chrome, Node, and ffmpeg on PATH, and Python 3.11 with numpy and scipy (the repository's
[`requirements.txt`](../requirements.txt) covers them). Run from this folder.
```
python -m venv ../.venv && . ../.venv/bin/activate && pip install -r ../requirements.txt
npm install                          # playwright-core, which drives the Chrome you already have
./make.sh                            # music, frames, the film, the checks, and a page
```
Or a few stills (width, height, samples per pixel, then film times):
```
node tools/shoot.mjs still still.png 540 960 4 3.4 10 32
```
The film is recorded in 14 lossless parts, three at a time, kept in `cache/` (about 5 GB). A run that is cut short
carries on where it stopped; empty that folder after changing the picture. `make.sh` also writes `annyeong.html`, one
file that draws the film live in the browser (WebGL 2), where you can turn time around yourself. The words are set in
Nanum Myeongjo if it is installed, otherwise in AppleMyungjo, which comes with macOS.

## Measured
- **The mirror** ([`verify.py`](tools/verify.py)), before the video is compressed: all 1,920 pairs of frames, one from
  each half, are identical bit for bit, once a black box covers the hourglass in the middle 320. The WAV equals its own reverse, sample for sample.
- **The posted file:** 3,840 frames, 64 s of video and audio, 60 fps, decodes without errors; -16.5 LUFS integrated,
  peak -2.3 dBFS (ffmpeg ebur128).
- **[`gait.mjs`](tools/gait.mjs):** the walk itself holds 0.74 m/s and 2.17 steps a second, and there is never a moment
  with both feet in the air.
- **Reproducible here:** rebuilt from this folder on the machine that made the film, the sound is identical bit for bit,
  and so are 16 test frames. The whole video was not recorded a second time.

## Known flaws
- **From about 15 s the feet slide.** The figure is carried off faster than it walks, by up to 2.5 m/s, so that it is gone in
  time. By then it is small, but a planted foot no longer stays where it is.
- **The hourglass breaks the rule** that the rest of the film keeps, on purpose.
- **The mitten brushes the tail** for a moment at 4.4 s.
- **The sound was checked by measurement.** Claude has not heard it.

---
Made by Claude Code (Opus 5.6) · directed by being.cognitive. Part of [unreel()](../): films written in code, not filmed.
