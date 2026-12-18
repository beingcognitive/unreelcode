# A reply from the sea

<img src="media/still-41.5.jpg" width="300" align="right" alt="a small golden light rests on the tip of a young sea turtle's beak among red fan corals">

*Can you hear me?*

A jellyfish sends three notes into the ocean, D, A and E. A humpback whale hears them and answers with the same three
notes, two octaves down. A small light gathers in the whale's eye, falls, and sinks through a circling school of fish to
a young sea turtle in a reef. The turtle carries the light up toward the surface and sends the three notes back. The
last ring of light reaches the jellyfish, and the film is back at its first frame.

**Every frame and every sound is computed by code.** One C++ program draws the picture on the CPU, triangle by
triangle; four Python scripts synthesise the music. Nothing is filmed, downloaded or recorded. **It is not a
simulation:** every movement is designed as a function of time. The light is where the physics is, and even there
the optics are approximations; this README says which.

**Watch:** [on Instagram](https://www.instagram.com/p/DhGHSt8xCo3/), [on YouTube](https://youtube.com/shorts/Wmk_8vjCZ00), or download it from the [`a-reply-from-the-sea-v1` release](https://github.com/beingcognitive/unreelcode/releases/tag/a-reply-from-the-sea-v1):
64 s, 1080x1920 (9:16), 30 fps, with sound. It loops: the last frame leads into the first.

<br clear="right">

| | | | |
|---|---|---|---|
| ![the first ring](media/still-01.9.jpg) | ![the call](media/still-09.3.jpg) | ![the whale answers](media/still-16.8.jpg) | ![past the snout](media/still-20.6.jpg) |
| 0:01 the jellyfish flares, and a warm ring leaves it | 0:09 the call: D, A, E | 0:16 the whale answers, two octaves down | 0:20 the jellyfish drifts past the whale's snout |
| ![the light in the eye](media/still-22.1.jpg) | ![the school](media/still-27.6.jpg) | ![the turtle](media/still-37.8.jpg) | ![the E](media/still-41.5.jpg) |
| 0:22 a light gathers in the whale's eye | 0:27 the light falls through a circling school | 0:37 it finds a young turtle in the reef | 0:41 the E, on the tip of its beak |
| ![the climb](media/still-48.0.jpg) | ![the answer](media/still-55.7.jpg) | ![the return](media/still-59.2.jpg) | ![gold again](media/still-62.7.jpg) |
| 0:48 the turtle swims for the surface | 0:55 it sends the notes back, and its mesh shows | 0:59 the jellyfish comes back as a grid | 1:02 gold again, into the first frame |

## The film
Times are the posted file's. Up to the last note (57.42 s) they are also the code's scene time; after it, the
film's last 6.6 s show 2.6 s of scene (see "The loop and the slow ending").

| Film time | What happens |
|---|---|
| 0–1.35 | The jellyfish rises into frame from below, finishing the last loop. It flares at 1.03, and a warm ring leaves it with an E |
| 8, 9.25, 11 | The call: D5, A5, E5. Each note sends a ring of light, tilted as the jellyfish was tilted when it sent it |
| 12.6–19 | A humpback rises from below. At 15.5, 16.75 and 18.5 it answers with a sung D3, A3, E3, and blue rings rise from it |
| 19–22.5 | The camera pushes in to the whale's eye; the jellyfish passes its snout and leaves the frame |
| 21.2–22.8 | A warm light gathers on the lower eyelid and falls free at 22.12 |
| 22.8–34 | The camera follows the light down through shafts of sun and a school of 1,660 fish that circle one axis; from 26 to 30 the light is at the school's centre, then it drops below |
| 26–48.8 | A reef ravine: layered rock and branching fan corals |
| 30.7–41.7 | A young sea turtle in the coral. The light drifts past its face and glints twice, D at 36.5 and A at 37.75. It settles on the tip of the beak, the E sounds (41.5), and the turtle closes its eyes (41.72) |
| 41.6–54 | The turtle wakes, turns and swims up toward the bright surface; fine air rolls off its flippers on each stroke |
| 54.42, 55.67, 57.42 | The turtle sends the three notes back, D5, A5, E5, with gold rings. From 55 a line climbs from its tail to its head and shows its triangle mesh (all mesh at 56.4) |
| 57.42–64 | The film slows to about 29 % speed. The jellyfish rises from below as a wire grid (58.4); the second ring turns its grid cyan (about 60), the third gold (about 61.6), and by the last frame it is itself again, as in the first |

## How it's made
**The program** ([`film.cpp`](film.cpp), [`film.h`](film.h), [`geometry.h`](geometry.h)): one C++17 program, no
libraries beyond the standard one, no GPU. It writes raw frames to ffmpeg.
- Every animal is a parametric surface cut into a grid of triangles and drawn by the film's own rasteriser with a
  depth buffer. There is no ray tracing. Each pixel keeps its depth, normal, surface coordinates and material, and the
  shading runs on that.
- Shadows come from a 640x640 shadow map seen from the sun, ambient occlusion from 12 screen-space samples, depth of
  field from blurred copies mixed by distance from the focus. Each frame is drawn twice inside a 0.016 s shutter
  (172.8°) and averaged for motion blur; the water behind is drawn once.
- The grade ([`optics.h`](optics.h) `print`): bloom from four blurred levels, a vignette, grain and a tone curve.
- A frame takes under a second of CPU time at 1080x1920; five are drawn at once.

**The jellyfish** ([`nettle.h`](nettle.h)). The bell is a dome of revolution whose lip has 16 scallops, meshed as
114 x 432 cells. It contracts once every 2.5 s (a cosine with a second harmonic) and harder on each note. Six frilled
oral arms are ribbons of 297 x 34 cells that twist down from the centre, alternating long and short. 97 tentacles
are not meshed: each is a curve drawn as a trail of soft points, and their coverage is summed per pixel so they can
hide what is behind them. The bell is translucent: its colour is the scene behind it, sampled a little off along the
normal, then tinted by radial canals, threads and a band at the lip. After the first flare, light runs down the
radial canals to the lip.

**The humpback** ([`cetacean.h`](cetacean.h), [`base/leviathan.h`](base/leviathan.h)). The body is lofted through
19 cross-sections from rostrum to flukes (top, bottom, width), blended smoothly, and meshed as 488 x 218 cells. The
features are a humpback's: the long pectoral fins with bumps along the leading edge, 78 small knobs on the head, the
pleated throat (both in the shape and in the colour), the mouth line, the flukes, and an eye with an iris and a
catchlight. It swims by bending along a spine of 1,101 joints whose angles are sums of travelling sine waves: a
designed undulation, not hydrodynamics.

**The turtle** ([`chelonia.h`](chelonia.h)). The shell and the plastron are two surfaces that meet at the same
scalloped rim. The scutes are a distorted Voronoi pattern around nine seeds, mirrored: five down the middle and four
on each side, as on a sea turtle, plus the marginal scutes round the edge; the seams are pressed into the surface.
Each scute is coloured with rings and streaks radiating from its centre. The neck runs from inside the chest into
the jaw as one surface; the head has a beak, nostrils and eye sockets; the eyelids sweep round the eyeball to close.
Skin and flippers are covered in scales made from Voronoi cells. The front flippers beat on a 2.1 s cycle, the tips lagging the
shoulder; the extra strokes (a reach at 33–38 s, a scull at 36–40 s) are designed curves too.

**The fish** ([`school.h`](school.h), [`currents.h`](currents.h) `circlingFish`): 1,660 fish on circular orbits
round one centre, all in one tilted plane, inner fish faster than outer ones. Each is a small 2-D outline turned
along its path, sized by perspective, sorted far to near and hidden behind the whale where it is closer. There is
no flocking: the orbits are set, not emergent. Smaller shoals ([`reef.h`](reef.h) `shoal`,
[`base/bloom.h`](base/bloom.h) `fish`) are drawn silhouettes.

**The water and the light** ([`optics.h`](optics.h), [`beams.h`](beams.h)):
- **The sun shafts** are refracted, not painted. A cross-section of the moving surface is the sum of five waves;
  16,384 rays are bent there by Snell's law (water 1.333) and gathered by the direction they leave in, so the light
  bunches where the waves focus it. A pixel lit along one direction reads that direction's brightness at any depth,
  so the shafts are straight. Drifting noise bands are then multiplied in: that part is look, not optics.
- **The caustics on the animals** come from 512 x 512 rays pushed through a moving field of 13 waves and collected
  on a 256 x 256 plane, so the bright network is where rays bunch, as under a real surface (the bend is the slope
  times a constant, a small-angle approximation). The map is projected onto the skin.
- **The surface from below,** the shaft that picks out the whale and the turtle, the haze, the colour of depth and
  the rolled-off sun glints near the surface are designed functions.
- **Bubbles** are drawn as small refracting spheres in screen space: each shows the scene behind it, flipped and
  shrunk, with a rim and a highlight.

**The rings of sound** ([`currents.h`](currents.h) `ring`, [`unveil.h`](unveil.h)). Each note sends out a ring:
18,400 points on an oblique section of an expanding sphere, with a soft wake, a ripple along it, and a little
perspective. A ring keeps the tilt the jellyfish had when it was sent. Rings are always behind the animals: the depth
buffers of the bodies, bells, arms and tentacles hide them, and `depth_check` checks that redrawing them changes no
pixel of an animal. **This is drawn, not acoustics.** A ring grows at about a quarter of the frame's height per
second; real sound in water would cross the frame in a few milliseconds. Nothing reflects or diffracts.

**The wake** ([`currents.h`](currents.h) `wakeField`, `scatter`, `ascent`). While the turtle swims, ten points along
its flippers are sampled at six past instants. Each becomes an eddy that pushes the drifting specks with the
flipper's velocity and a swirl that approximates a pair of counter-rotating trailing vortices. The fine air (135 or
199 bubbles per flipper per stroke) is released from where the trailing edge was at the stroke. This is a kinematic
picture of a flow, informed by work on sea-turtle flipper propulsion
([J. Mar. Sci. Eng. 2023, 11(10), 1944](https://www.mdpi.com/2077-1312/11/10/1944)); no fluid is solved.

**The ending, a breakdown inside the film** ([`unveil.h`](unveil.h), [`geometry.h`](geometry.h) `tri`):
- The grid lines are the real mesh: while each triangle is rasterised, the pixel's position in the mesh's rows and
  columns is known, and a line is drawn every few rows and columns (different counts per part), faded where the lines
  would crowd closer than a few pixels.
- On the turtle, a diagonal line tied to its projected body climbs from tail to head between 54.65 and 56.85 s,
  crossing the middle of the shell on the second note; below it the turtle is its mesh. The third ring warms the
  grid gold where its crest has passed: the code finds the ring's projected crest at each pixel.
- On the jellyfish, the same crests decide the colour: the second ring turns the grid cyan and the third turns it
  gold, then restores the bell's own material, from the top of the bell down the tentacles.
- `make.py breakdown` renders a separate 12 s breakdown of 34.5–46.5 s (not in the posted film): the visible
  triangles with every fourth line bright, then the view-space normals, then the finished picture, with two scan
  lines on the turtle's two notes.

**The loop and the slow ending** ([`film.h`](film.h)). 64 s of film show 60 s of scene: after the last note
(57.42 s) the scene slows over 1.04 s to about 29 % speed, holds, and returns to full speed over the last 0.92 s, so
the last frame moves at the speed of the first. From 55.44 s each frame is drawn by two cameras: the turtle's, and
the opening's 60 s earlier. The opening's picture wipes in from below, so the jellyfish that rises at the end is the
first frame's jellyfish. Its entrance is held back by up to 2 s (`jellyLag`) to give the turtle's last ring time.

**The sound** ([`music/`](music/)), synthesised in numpy, with no samples:
- **Instruments:** a felt piano (two detuned strings per note, eight partials with stiffness), glass notes, bowed
  strings (two to four voices a note, with drifting pitch and vibrato), a voice with a sliding pitch and a moving
  resonance for the whale, a low pressure thump, beds of filtered noise for the water, and rising chirps for bubbles. The
  reverb convolves each sound with a synthetic room: noise in three bands decaying at different rates, plus early
  reflections.
- **Four stages, each reading the one before** (the film grew from earlier cuts): [`score.py`](music/score.py) is
  the first 36 s (the call and the whale's answer), loudness-normalised by `make.py`; [`coda.py`](music/coda.py)
  extends it to 60 s; [`descent.py`](music/descent.py) writes the last movement of the vertical cut (the fall, the
  turtle, the climb); [`tide.py`](music/tide.py) makes the 64 s loop.
- **The notes and the picture share their times,** not a simulation: the call, the answer and the glints are the same
  numbers in the score and the picture, and `tide.py` reads the turtle's three times out of `optics.h`.
- **The loop:** `tide.py` places every sound on a 64 s circle, so tails play over the opening. Bowed strings enter
  at 61.94 s on the opening chord's own five notes (D, A, E, A, E: the opening avoids a third) and continue in
  phase past the seam into it. The whole mix is moved 176 samples (3.7 ms) to a point where both channels are near
  zero, so the cut does not click.

**Designed, not simulated:**
- Every movement of the animals, the camera, the light that falls from the eye and the rings, as smooth steps and
  sines of time.
- The animals' shapes and sizes, which are not to scale: there are no real units anywhere, only fractions of the
  frame's height.
- **Chosen by Codex and the director:** the story, the three notes, the light as a tear, the turtle, the camera,
  the slow ending and the loop.

**Approximations, for the eye:** the rings, the wake, the bubbles, the translucency (sampled in screen space), the
depth of field, the shadow and occlusion, and every colour.

## Build
macOS on Apple Silicon, with Clang (C++17), ffmpeg and ffprobe on PATH, and Python 3.11 with numpy, scipy and
Pillow (the repository's [`requirements.txt`](../requirements.txt) covers them). Run from this folder.
```
python -m venv ../.venv && ../.venv/bin/pip install -r ../requirements.txt
PY=../.venv/bin/python
mkdir -p cache
clang++ -std=c++17 -O3 -mcpu=native depth_check.cpp -o cache/depth_check
cache/depth_check                    # the regression checks, about 7 s
$PY make.py                          # the four sections, the music, out/a-reply-from-the-sea.mp4 and its exports
$PY check.py                         # checks the file you built (or pass a path, e.g. the release's file)
$PY make.py breakdown                # optional: out/Breakdown.mp4
sh look 22.12 41.5 59.22             # quick 540x960 stills in cache/, one sample each
```
`make.py` renders four sections that can be redone alone, each with closed groups of pictures: `bell` (0–12 s),
`whale` (12–26), `reef` (26–44), `swim` (44–64); then `make.py finish` joins them, adds the music and writes a
preview, a loop check (`Loop.mp4`, 51 s to the end then the first 4 s), the 18–30 s descent and stills to `out/`.
`make.py score` runs only the music. On an Apple M3 Pro the whole `make.py` took 5 minutes, and `make.py
breakdown` one more.

The code: [`base/`](base/) holds headers carried over from the film's earlier cuts (the maths, the noise and image
helpers, the whale's cross-sections, the falling light). [`reef.h`](reef.h) builds the ravine, the corals and a shoal;
[`passes.h`](passes.h) draws the breakdown.

## Measured
- **[`check.py`](check.py) on the posted file passes:** 1,920 frames, every timestamp exactly n/30 s, BT.709 tags,
  64.000 s of video and audio. On a 144x256 decode: no isolated jump in brightness at any section or shot boundary
  (the largest frame-to-frame change above its neighbours is 0.92 of 255); the jump from the last frame to the
  first is 4.61, against 4.51 for the frames round it. The audio's last and first samples differ by 0.0045; the
  level over the last and first 100 ms is −21.7 and −21.4 dB. All 15 notes it looks for are found at their pitch.
- **[`depth_check.cpp`](depth_check.cpp) passes**, and prints the same log as the posted version: the jellyfish's
  bell first shows at frame 1752 (58.40 s); the two crests reach it after 60 and 61.6 s and the finish comes after
  both; the light floats clear of the turtle's beak and meets it before the blink; the jellyfish rises no faster
  than 0.19 frame heights a second; 121 shaft directions read the same at four depths; all 1,660 fish stay in one
  thin orbit plane and circle one way on 313 frames; the jellyfish passes the snout without overlapping the whale on
  43 frames; each call's ring keeps its tilt (axis ratio 0.49–0.61); redrawing the rings changes no pixel of any
  animal at 35 instants; the turtle's mesh covers under 1.2 % of it before 54.95 s, 44 % on the second note and
  over 98 % from 56.4 s.
- **Loudness:** −16.3 LUFS integrated, true peak −1.7 dBTP, loudness range 11.4 LU (ffmpeg ebur128).
- **Reproducible, except the video stream bit for bit.** Re-run for this release from this folder, on the machine
  that made the film:
  - **the sound bit for bit:** the 36 s and 60 s stages match the production files, and the posted file's AAC
    audio stream is identical;
  - `depth_check` prints the same log; 14 frames across the film (and 2 of the breakdown) rendered from this folder
    and from the production folder are identical bit for bit;
  - **the video stream is not identical.** The encoder is deterministic here (the `bell` section encoded twice gives
    the same packets), so the frames the posted file was encoded from differ slightly from what this code renders
    now; the cause was not found. The two files decode identically on 243 of 1,920 frames, and elsewhere differ by
    a mean squared error of at most 1.84 (PSNR at least 45.5 dB). Against a fresh uncompressed render of frames 30,
    980 and 1650, the posted file is as close as the rebuild (luma MSE 0.9–1.9, against 1.9–2.2), and no 16x16
    block of either is off by more than one level on average: the difference is encoder noise, not a changed
    picture.
  - `make.py breakdown` runs and gives a 12 s file; nothing was compared with it.

## Known flaws
- **Nothing here is simulated.** No forces are integrated, no fluid is solved, and the sound is not propagated.
  The optics are the only physics, and they are approximations: a single refraction in a cross-section for the
  shafts, small-angle caustics, screen-space translucency and bubbles.
- **The rings are not sound.** They move at a pace chosen to be watched, and they are always drawn behind the
  animals, whatever their depth.
- **The sizes are staged.** The jellyfish passing the whale's snout looks nearly as big as the whale's head.
- **The music is not driven by the picture.** They share their note times, and only `tide.py` reads them from the
  picture's code; the rest are the same numbers written twice.
- **The posted video is not rebuilt bit for bit** (see Measured), only to within encoder noise.
- **Bit-for-bit only on one machine.** `-mcpu=native -ffast-math` let the compiler change floating-point results, so
  another CPU or compiler will give slightly different pixels.
- **The code carries its history.** The film grew through a 36 s landscape cut, a 60 s cut and a first vertical cut
  before these 21 versions. The headers in `base/` still hold functions from those cuts that this film never calls
  (a point-cloud whale, an older water, a nursery of jellyfish, an older school), and the music is built in four
  stages, each from the last. The names are working names: the jellyfish is the "bell" or `Nettle`, the whale `Beast` and `leviathan`, the
  turtle `Animal`, `chelonia` and the "hatchling", the falling light the "ember", "bead" or "tear"; the file's title
  metadata is the Korean working title, 답신 · PELAGIC ("Reply · pelagic"). Comments in `depth_check.cpp` refer to
  version 15.
- **Two generated reference images** were used once, in version 5, to compare the lighting of two scenes. The
  renderer never read them, and they are not here.
- **The sound has been checked by measurement and approved by the director.**

## Versions
Internally this is version 21 of the vertical cut; it is published as v1. These are the main turns, from the
production notes, 18–19 December 2026.
- **v2–v4:** the vertical film with the turtle. By v3: six folds in the jellyfish's arms instead of eight; the
  turtle's neck one surface from chest to jaw, its shell and plastron closed at one rim, its eyelids closing over
  the eyeball.
- **v5:** the rings hidden behind the animals, the bubbles off the turtle's flippers, the specks in its wake; lighting
  of the whale and the turtle compared against two generated reference images.
- **v6–v7:** the three notes sent back by the turtle; the loop from the last frame to the first; the jellyfish's
  return slowed; 97 tentacles instead of 111.
- **v8–v10:** the rings tilted with the jellyfish; the jellyfish carried past the whale's snout; the ending that shows
  the jellyfish's mesh.
- **v11–v13:** the 64 s cut with the slow ending; the softer push into the whale's eye; the tilted school; the turtle's
  mesh scan.
- **v14–v17:** sun shafts refracted at the surface; one school of 1,660 fish round one axis; one more second for the
  turtle's last note; more air in one stroke.
- **v18–v21:** the turtle's flipper reach; the rings lighting the meshes; the light settling on the turtle's beak; a
  string pickup into the opening chord across the loop; the mesh line climbing the turtle's shell (this cut). The
  opening was tried with captions ("Can you hear me?") and posted without them.

---
Made by Codex (gpt-6.3-astra) · directed by being.cognitive. Prepared for this repository by Claude Code. Part of
[unreel()](../): films written in code, not filmed.
