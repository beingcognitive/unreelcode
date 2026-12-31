"""The same seating chart feeds the voice tracks, mouths and conductor."""
# Cue times in quarter notes, relative to the film. 1 is house right as
# seen by the audience, -1 is house left. Include all rows in either half.
rows=(3,4,5,6,7)
positions=tuple((r,j,j-(size-1)/2) for r,size in enumerate(rows) for j in range(size))
from timeline import INTRO, MIDNIGHT_BEAT
# Group changes belong to the music, irrespective of the approaching camera.
verse=[(0,"seven"),(4,"twelve"),(8,"eighteen"),(12,"twelve"),
       (16,"all"),(24,"left"),(28,"right"),
       (32,"left"),(36,"right"),(40,"eighteen"),(44,"all"),
       (52,"twelve"),(56,"eighteen"),(60,"all"),(64,"hum")]
# Let the first pair trade lines quietly. On the repeat, the same
# pattern becomes visible in the movement of the singers themselves.
lift_cues=tuple(INTRO+t for t,q in verse if q in ("left","right"))[-2:]
gates=[(0,"rest")]+[(INTRO+t,q) for t,q in verse]
gates+=[(MIDNIGHT_BEAT+t,q) for t,q in [
    (0,"all"),(8,"left"),(12,"right"),(17,"all"),(24,"eighteen"),
    (28,"all"),(32,"rest")]]
def singers(name):
    def include(i,r,k,x):
        if name=="all":return True
        if name=="rest":return False
        if name=="left":return x<0
        if name=="right":return x>0
        if name=="hum":return i in {0,2,4,5,7,9,11,13,16,19,21,23}
        return i<dict(seven=7,twelve=12,eighteen=18)[name]
    return tuple(i for i,(r,k,x) in enumerate(positions) if include(i,r,k,x))
groups={name:singers(name) for _,name in gates}
def who(beat):
    return groups[next(name for onset,name in reversed(gates) if beat>=onset)]
def direction(ids):
    if not ids:return 0
    if all(positions[i][2]<0 for i in ids):return -1
    if all(positions[i][2]>0 for i in ids):return 1
    return 0
