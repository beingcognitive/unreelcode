// Does the walk hold together? pace, planted-foot slip in the world, height and side of the body against the supporting foot.
import fs from 'fs';const {pose,walked,WALK,FEET}=new Function(fs.readFileSync('src/film.js','utf8')+';return {pose,walked,WALK,FEET}')();
const F=240,v=(p,i)=>p.J.slice(3*i,3*i+3);let slip=0,sAt=0,both=[],one=[],side=[0,0],prev=null,air2=0;
for(let i=0;i<=32*F;i++){const s=i/F,p=pose(s);if(prev)for(const k of[0,1])if(!p.feet[k].air&&!prev.feet[k].air){const a=v(p,k?6:4),b=v(prev,k?6:4),d=Math.hypot(a[0]-b[0],a[2]-b[2]);if(d>slip){slip=d;sAt=s}}
 if(p.feet[0].air&&p.feet[1].air)air2++;
 if(s>9&&s<28.5){const n=p.feet[0].air+p.feet[1].air,y=v(p,0)[1];if(n===0)both.push(y);else{one.push([y,Math.min(...FEET.flat().filter(q=>s>=q.t0&&s<q.t1).map(q=>Math.abs((s-q.t0)/(q.t1-q.t0)-.5)))]);const st=p.feet[0].air?1:0,ft=v(p,st?6:4),ot=v(p,st?4:6),pe=v(p,0),nk=v(p,1),mid=(ft[0]+ot[0])/2;side[(nk[0]-mid)*(ft[0]-mid)>0?0:1]++}}prev=p}
const m=a=>a.reduce((x,y)=>x+y,0)/a.length;console.log('speed',WALK.v.toFixed(3),'m/s  strides/s',(WALK.v/.68).toFixed(3),' steps/s',(2*WALK.v/.68).toFixed(3),' distance',walked(32).toFixed(2),'m');
for(const s of[9,12,16,20,24,28])console.log('  at',s,'s',((walked(s+.05)-walked(s-.05))/.1).toFixed(3),'m/s');
console.log('planted foot, largest slip in one 1/240 s:',(slip*1000).toFixed(6),'mm @',sAt.toFixed(2),'  frames with both feet in the air:',air2);
console.log('pelvis height: both feet down',m(both).toFixed(4),' lowest',Math.min(...both).toFixed(4),'| mid single support',m(one.filter(x=>x[1]<.06).map(x=>x[0])).toFixed(4),' highest',Math.max(...one.map(x=>x[0])).toFixed(4));
console.log('upper body over the standing foot in single support:',(100*side[0]/(side[0]+side[1])).toFixed(1)+'%');
const e=pose(32);console.log('at rest: feet',v(e,4).map(x=>x.toFixed(3)),v(e,6).map(x=>x.toFixed(3)),'body',v(e,0).map(x=>x.toFixed(3)));
