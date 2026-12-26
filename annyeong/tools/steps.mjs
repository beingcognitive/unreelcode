// the moments a heel meets the water in the return (= the moments a foot leaves in the goodbye)
import fs from 'fs';const {FEET}=new Function(fs.readFileSync('src/film.js','utf8')+';return {FEET}')();
const o=FEET.flat().filter(q=>q.m!==undefined).map(q=>q.t0).sort((a,b)=>a-b);fs.writeFileSync('src/steps.txt',o.map(x=>x.toFixed(3)).join('\n')+'\n');console.log(o.length,'steps',o.slice(0,4).map(x=>x.toFixed(2)),'...',o.slice(-4).map(x=>x.toFixed(2)));
