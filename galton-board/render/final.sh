#!/bin/zsh
# The final render: 1080 x 1920, 96 samples, 2,511 frames in 8 shots (22-36 s a frame on an M-series GPU: about 20 hours).
# Frames that exist are skipped, so it can be stopped and run again. LOCK=<file> takes that lock for every Blender session, to share a GPU.
cd "$(dirname "$0")/.."
R=${REC:-out/h42_s4.npz}; export RES=1.0; O=out/final; N=96
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; [ -n "$LOCK" ] && B="lockf $LOCK $B"; export BLENDER=$B
LOOK="--back wood --metal steel --shutter 0.5 --gold 1 --ball 1"
if [ "$1" = test ]; then            # a few consecutive frames of three kinds of picture, to look at before the long run
  render/clip.sh $R feed 0 8     $O/o_feed $N "$LOOK --t0 6.8"
  render/clip.sh $R wide 0 8     $O/o_wide $N "$LOOK --t0 12.6"
  render/clip.sh $R tour 780 788 $O/c_tour $N "$LOOK --t0 32.0 --tour 52,54,64,66"
  exit
fi
render/clip.sh $R feed  0 33    $O/o_feed  $N "$LOOK --t0 6.8"                      # 6.8 - 7.9    the brass ball leaves the wheel
render/clip.sh $R one   0 141   $O/o_one2  $N "$LOOK --t0 7.9 --tour 10.7,12.6"     # 7.9 - 12.6   with it through the pins, then back to the whole machine
render/clip.sh $R wide  0 141   $O/o_wide  $N "$LOOK --t0 12.6"                     # 12.6 - 17.3  one ball in one bin, the next ones landing
render/clip.sh $R feed  315 456 $O/a_feed  $N "$LOOK --t0 6.8"                      # 17.3 - 22.0  the wheel speeds up
render/clip.sh $R wide  0 345   $O/d_end   $N "$LOOK --t0 70.0"                     # 70.0 - 81.5  the last balls
render/clip.sh $R feed  0 210   $O/g_feed  $N "$LOOK --t0 70.5"                     # 70.5 - 77.5  inset: the hopper runs empty
render/clip.sh $R macro 0 360   $O/e_macro $N "$LOOK --t0 40.0"                     # 40.0 - 52.0  inset: among the pins
render/clip.sh $R tour  0 1140  $O/c_tour  $N "$LOOK --t0 32.0 --tour 52,54,64,66"  # 32.0 - 70.0  the long take
