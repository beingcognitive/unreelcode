"""Voice theme of Beethoven Op.125 IV, mm.241–264.
Public domain score: Breitkopf & Härtel, Leipzig [1864], plate B.9,
IMSLP 516486, PDF pages 198–201. Degrees relative to the major tonic.
One beat is a quarter note. The recording transposes D up to E flat.
"""
from pathlib import Path
from timeline import INTRO
A=[(j,n,1) for j,n in enumerate((3,3,4,5,5,4,3,2,1,1,2,3))]
def cadence(n):
    return [(12,n,1.5),(13.5,n-1,.5),(14,n-1,2)]
question=A+cadence(3)                 # 241–244
answer=A+cadence(2)                   # 245–248
# The pickup into the answer is tied over the bar line. One sung
# vowel can carry more than one pitch, as in the baritone solo.
middle=[(0,2,1),(1,2,1),(2,3,1),(3,1,1),
        (4,2,1),(5,3,.5),(5.5,4,.5),(6,3,1),(7,1,1),
        (8,2,1),(9,3,.5),(9.5,4,.5),(10,3,1),(11,2,1),
        (12,1,1),(13,2,1),(14,-1,1),(15,3,2)]
returning=A[1:7]+[(7,4,.5),(7.5,2,.5)]+A[8:]+cadence(2)
passing=[(0,1,3.72),(4,4,3.76),(8,3,3.72),(12,-1,3.83)]
# The last eight measures are the choral reply, after the train interlude.
lines=[(0,question),(16,answer),(32,middle),(48,returning),
       (64,passing),(80,middle),(96,returning)]
# Eight unaccompanied chuffs. The last tonic leads directly to the solo.
def when(s):
    return s+INTRO
lead=[(when(s)+t,n,d) for s,seq in lines for t,n,d in seq]
def degree_at(beat):
    return next(n for t,n,d in reversed(lead) if t<=beat)
def export():
    with Path('build/lead.tsv').open('w') as fp:
        print('beat\tdegree\tbeats\tmeasure',file=fp)
        for t,n,d in lead:
            u=t-INTRO
            measure=241+int(u//4) if u<64 else 257+int((u-80)//4) if 80<=u<112 else '-'
            print(t,n,d,measure,sep='\t',file=fp)
