"""Fireworks in dialogue with the choir. Times here are crotchets from 00:00."""
from pathlib import Path
import numpy as np
from theme import degree_at, lead
from timeline import B, MIDNIGHT_BEAT as FIRST

# The last flash is over the tonic. Use Bb at the top of *all* four
# cascades. It can ring across both Eb and Bb without a major seventh.
flashes=(
    (0, (77,82,86,89,94)),
    (4, (77,82,86,89,94)),
    (8, (77,82,86,89,94)),
    (12,(75,79,82,87,94)),
)
# Clock tower. The little answer at +2 is on the tonic chord.
tower=((0,70,.139,6),(.11,82,.058,4),(.33,77,.058,5),(2,63,.063,2))
# Both little bells over the clock play through the first two beats.
clock=((0,94,.091,-.27),(.5,89,.082,.27),(1,94,.055,-.27),(1.5,89,.044,.27))
def stop_at(start,pitch,parts):
    """First choral change at which this note ceases to be a chord tone."""
    if not FIRST<=start<FIRST+16:return None
    for beat,degree,_ in lead:
        if beat<=start+1.e-8:continue
        if pitch%12 not in {i%12 for i in parts[degree]}:return beat
    return None

def damper(t,start,pitch,parts):
    end=stop_at(start,pitch,parts)
    if end is None:return 1.
    budget=(end-start)*B
    # Use the available attack-to-change time for a soft felt release.
    length=min(.129,.61*budget)
    u=np.clip((budget-.006-t)/max(.009,length),0,1)
    return u*u*(3-2*u)

def bell_modes(pitch):
    # Tune the strong tierce to the current chord instead of a fixed
    # minor third. Keep two close bronze modes for a living decay.
    colour,upper=(5,9) if pitch%12==5 else (4,7)
    third=2**(colour/12)
    fifth=2**(upper/12)
    return [(.5,.38,.76),(1,.92,.81),(1.0031,.35,.72),
            (third,.155,.171),(fifth,.222,.248),(2.002,.31,.395),
            (2*third,.089,.171),(2*fifth,.091,.162),(4.02,.13,.096),(5.44,.062,.051)]

def write_ledger(events,parts):
    """Actual handoff from the score to the render, not just the design table."""
    records=[(b,i,n,d) for b,i,n,g,d in events if i in ('tower','carillon')]
    records.extend((FIRST+b,'clockpair',n,.955/B) for b,n,g,p in clock)
    f=Path('build/bells.tsv')
    with f.open('w') as out:
        print('seconds\ttrack\tmidi\tstop_seconds\tdegree',file=out)
        for b,i,n,d in sorted(records):
            end=stop_at(b,n,parts)
            duration=min(d,end-b if end is not None else d)
            print(f'{b*B:.6f}\t{i}\t{n}\t{(b+duration)*B:.6f}\t{degree_at(b)}',file=out)
