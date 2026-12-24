"""Air between the swinging bell and the pink player's right hand, mallet and arm, on every frame.
The mallet may touch only where it strikes. Needs a compiled build/mochi."""
import subprocess,numpy as np
ps=[subprocess.Popen(['build/mochi','18',str(a),str(a+276),'1','--contacts'],stdout=subprocess.PIPE,text=True) for a in range(0,1656,276)]
o=''.join(p.communicate()[0] for p in ps)
r=np.array([list(map(float,l.split()[1:])) for l in o.splitlines() if l.startswith('air')]);r=r[np.argsort(r[:,0])]
print(len(r),'frames')
for i,n in((1,'hand'),(2,'mallet'),(3,'arm')):
    bad=r[r[:,i]<-.012];runs=[]
    for f,g in zip(bad[:,0],bad[:,i]):
        if runs and f-runs[-1][1]<=1:runs[-1][1]=f;runs[-1][2]=min(runs[-1][2],g)
        else:runs.append([f,f,g])
    print(n,[(int(a),int(b),round(g,3)) for a,b,g in runs])
print([l for l in o.splitlines() if l.startswith('mallet')])

assert len(r)==1656 and not (r[:,1]<-.012).any() and not (r[:,3]<-.012).any()
