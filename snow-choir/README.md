# Snow Choir

<img src="../media/snow-choir.jpg" width="286" align="right" alt="A pink conductor waves a star-tipped baton in front of a choir and a clock that reads 2027">

**Next stop, 2027.**

The first thing you hear is a little train, somewhere down to your right. Follow it to a snow globe.
On the other side of the glass, 25 tiny mochi are singing Beethoven's *Ode to Joy*. The conductor has a
short solo and a wave saved for you.

[Watch on Instagram](https://www.instagram.com/p/DhmI1cSRwTS/) · [YouTube Shorts](https://youtube.com/shorts/3cJmuAG90WI) · [Download the film](https://github.com/beingcognitive/unreelcode/releases/tag/snow-choir-v1)

52.4 seconds in one continuous shot. 1080 × 1920 at 60 fps, with English captions and 48 kHz stereo.
Try the first twelve seconds with headphones and your eyes closed. Can you tell when you pass through the glass?

<br clear="right">

| ![A small snow globe on a wooden shelf](media/globe.jpg) | ![Five rows of singers in the snow](media/village.jpg) | ![The left section sings](media/left.jpg) | ![The right section answers](media/right.jpg) |
| --- | --- | --- | --- |
| 4.8 s · Behind the glass | 13.4 s · The village | 16.2 s · Eleven on the left | 17.8 s · Eleven on the right |
| ![A train passes a pine tree](media/train.jpg) | ![A white heart over the clock at midnight](media/midnight.jpg) | ![Fireworks light up the snow](media/dawn.jpg) | ![The conductor jumps and waves](media/wave.jpg) |
| 33.3 s · The last train | 36.4 s · Midnight | 40.5 s · First light | 50.5 s · Happy New Year! |

## The camera has ears

At **9.6 seconds** the lens reaches the glass. A veil of scattered light clears, a short pop sounds and
the consonants of the choir come into focus. Both changes start on beat 24, counting from zero at 150 bpm.

- [One clock](src/timeline.py) writes the beat times into a C++ header. The [score](src/score.py) writes
  syllables and section cues that animate the mouths, little lifts and conductor's gestures. The
  [seating chart](src/phrasing.py) has rows of 3, 4, 5, 6 and 7. When the two sides trade lines,
  the three singers on the centre line listen.
- [The listener](src/listener.cpp) runs the actual camera and character code 60 times a second. It
  exports each sound source in coordinates relative to the lens. [The stereo renderer](src/ears.py)
  interpolates measured left and right ear responses, including the small difference in arrival times.
  The train has separate positions for its chimney, wheels and carriage. The accompaniment stays in stereo.
- [The camera](src/camera.h) follows the carriage windows, then shifts focus to the clock. At **35.2 seconds**
  the final digit rolls over. The [fireworks](src/optics.h) and their sound share the same 18 launch cues.
  During the last approach the conductor turns, hops and lands while the lens keeps coming closer.

## How the picture and music work

The [C++ renderer](src/studio.h) projects triangles on the CPU. It draws the full film at 2160 × 3840
before downsampling. Snowflakes at different depths move past the lens at different speeds. The globe
and its base share a geometric rim. [The glass](src/crystal.h) uses a ray–sphere intersection for the
silhouette and an image displacement, blur and reflected lights for the appearance of curved glass.

The keyboard, bells, train, fireworks and [individual voices](src/voices.py) are synthesised in Python.
We transposed the theme from D major to E-flat major. Four bars for the passing train
separate the opening statement from the reply. The clock bells follow the harmony of the singers.

The movement, light changes and timing are choreographed. Snow follows seeded paths. The glass and
[its effect on the sound](src/glass.py) are artistic approximations. The mix widens some directions and
compresses the range of distances to keep the miniature legible. Apparent height depends on the listener's
ears and headphones. The [cover](src/cover.py) restages the wave with a separate camera and deeper focus.
The eight pictures above come from the film itself.

## Run it

Tested on Apple Silicon with Python 3.11 and a C++17 compiler. Put `c++`, `ffmpeg` and `ffprobe` on your
PATH. FFmpeg needs libx264 and AAC. The three Python dependencies are NumPy, SciPy and Pillow.
The font and ear measurements are included. Run these commands from `snow-choir/`.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy scipy Pillow
WIDTH=216 FPS=30 JOBS=3 sh render.sh
```

This first pass makes the whole film at 216 × 384, with the full stereo mix, in
`preview/Mochi-Pop-2027-Hop-216p-30-EN.mp4`. Use `WIDTH=432 FPS=30 JOBS=3 sh render.sh` for a larger preview.

```sh
# Full render with captions, clean picture, WAV, short excerpts, stills and cover
JOBS=4 sh render.sh

# Check the first eight train sounds in the encoded film
python3 src/localize.py Mochi-Pop-2027-Hop.mp4
```

The full version is `Mochi-Pop-2027-Hop.mp4`. The render saves two-second pieces in `build/` and reuses
completed pieces when the picture inputs match. Run the same command to resume. Lower `JOBS` to use less
memory. [The excerpt script](src/share.sh) also makes a 720 × 1280 sharing copy at 30 fps.

## Checks and limits

- [Geometry](src/seam.cpp), [hands and feet](src/contacts.cpp), [left and right entrances](src/balance.cpp)
  and [camera motion](src/tracking.cpp) are checked during the build. From 43 seconds to the last frame
  the camera gets closer to a fixed mark at the conductor's position, even during the jump.
- [Score checks](src/verify.py) cover the melody, bell pitches, voice counts and the sound on either side
  of the glass. [Delivery checks](src/delivery.py) compare the decoded pictures, six caption intervals,
  audio streams, excerpts and stills. The release has 3,144 distinct frames, −14.0 LUFS integrated loudness
  and a true peak of −1.5 dBTP.
- A separate build produced the same WAV, cue sheets, cover and full-length 216-pixel-wide previews
  as the production build on this Mac. We also compared raw pixels at 18 points at the full 2160 × 3840
  render size. The full-size film was rendered once. Floating-point maths and video encoders can vary
  across machines. The reference run used NumPy 2.4.6, SciPy 1.17.1, Pillow 13.0.0 and FFmpeg 9.0.1.

## Credits

Made with **OpenAI Codex, Astra-6.3**. Directed by [being.cognitive](https://github.com/beingcognitive).

- **Music** · Ludwig van Beethoven, Symphony No. 9, Op. 125, fourth movement, bars 241–264.
  [The score](src/theme.py) uses the public-domain Breitkopf & Härtel edition, Leipzig, 1864,
  plate B.9, IMSLP 516486, pages 198–201 of the PDF. This performance was synthesised for the film.
- **Spatial audio** · [KEMAR HRTFs](https://sound.media.mit.edu/resources/KEMAR.html) by Bill Gardner
  and Keith Martin, MIT Media Laboratory, 1994. The [ears/](ears/) folder contains the original diffuse-field equalised measurements.
- **Lettering** · Fredoka, under the [SIL Open Font License](fonts/OFL-Fredoka.txt).
- **Code** · [MIT](../LICENSE). See [NOTICE](NOTICE) for the included assets and attribution.

Part of [unreel()](../).
