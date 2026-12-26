const DX=-.41, CX=.20;
// One clock. s runs 0 -> 32 (the goodbye). The second half never gets its own code: T -> s = 32-|T-32|.
const HALF=32, FULL=64, V=(x,y,z)=>[x,y,z], ss=(a,b,x)=>{x=Math.min(1,Math.max(0,(x-a)/(b-a)));return x*x*x*(x*(x*6-15)+10)}, mix=(a,b,k)=>a+(b-a)*k, mx=(a,b,k)=>a.map((v,i)=>mix(v,b[i],k));
const fold=T=>{T=((T%FULL)+FULL)%FULL;return HALF-Math.abs(T-HALF)};
const elev=s=>{const P=[[0,6.6],[8,5.2],[13,2.2],[17,-1.2],[21,-5.5],[25,-10.5],[28.5,-15.5],[32,-16]];let i=0;while(i<P.length-2&&s>P[i+1][0])i++;const a=P[i],b=P[i+1],m=j=>j<=0||j>=P.length-1?0:(P[j+1][1]-P[j-1][1])/(P[j+1][0]-P[j-1][0]),h=b[0]-a[0],t=(s-a[0])/h,t2=t*t,t3=t2*t;return (2*t3-3*t2+1)*a[1]+(t3-2*t2+t)*h*m(i)+(-2*t3+3*t2)*b[1]+(t3-t2)*h*m(i+1)};
// One steady stroll from the first steps to the last. The body covers exactly the ground the feet give it: every foot is
// planted at a fixed place in the world, and the body passes over it.
const FARV=2.5, STR=.68, NS=3200, pace=t=>ss(7.2,8.7,t)*(1-ss(28.9,31.2,t));
const WALK=(()=>{const A=[0];for(let i=0;i<NS;i++)A.push(A[i]+.01*pace((i+.5)/100));const n=Math.round(.74*A[NS]/(STR/2)),v=n*STR/2/A[NS];return {n,v,A:A.map(x=>x*v)}})();
const walked=s=>{const x=Math.min(NS-1e-6,Math.max(0,s*100)),i=x|0;return mix(WALK.A[i],WALK.A[i+1],x-i)};
const when=w=>{let a=0,b=NS;while(b-a>1){const m=(a+b)>>1;WALK.A[m]<w?a=m:b=m}const d=WALK.A[b]-WALK.A[a];return (a+(d>0?(w-WALK.A[a])/d:0))/100};
const pathX=w=>mix(CX,.58,ss(0,11,w))+.0248*Math.log(1+Math.exp((w-8)/.8)), pathZ=w=>4.56+w, YAW0=-1.62, YAW1=-Math.PI+.04;
// moves of one foot: {t0,t1} in the air, then planted at x,z facing yaw. side -1 left, +1 right.
const FEET=[-1,1].map((side,k)=>{const at=(w,yaw,fwd)=>({x:pathX(w)+side*.080*Math.cos(yaw)+fwd*Math.sin(yaw),z:pathZ(w)-side*.080*Math.sin(yaw)+fwd*Math.cos(yaw),yaw});
  const L=[{t0:-9,t1:-9,...at(0,YAW0,k?.02:.10)}]; // kneeling
  L.push({t0:k?5.55:6.35,t1:k?6.30:7.05,h:.055,turn:1,...at(0,YAW1,0)}); // turning round takes two small steps
  for(let i=k?1:2;i<=WALK.n;i+=2){const m=i*STR/2,t0=i===1?when(.012):when(m-.7*STR),t1=when(m-.3*STR);L.push({t0,t1,m,...at(m,YAW1,0)})}
  const e=WALK.n*STR/2;if((WALK.n%2===1)!==!!k){const t0=when(e-.2*STR);L.push({t0,t1:t0+.62,m:e,h:.05,last:1,...at(e,YAW1,0)})}
  return L});
function ik(a,b,l1,l2,hint){let d=b.map((v,i)=>v-a[i]),L=Math.hypot(...d),m=Math.min(L,(l1+l2)*.999);const u=d.map(v=>v/L),x=(l1*l1-l2*l2+m*m)/(2*m),h=Math.sqrt(Math.max(0,l1*l1-x*x));let k=hint[0]*u[0]+hint[1]*u[1]+hint[2]*u[2],p=hint.map((v,i)=>v-k*u[i]);const n=Math.hypot(...p)||1;return a.map((v,i)=>v+u[i]*x+p[i]/n*h)}
function frame(yaw,pitch=0,roll=0){ // columns: right, up, forward
  const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch),cr=Math.cos(roll),sr=Math.sin(roll);
  const R=[cy,0,-sy],U=[sy*sp,cp,cy*sp],F=[sy*cp,-sp,cy*cp]; return [R.map((v,i)=>v*cr+U[i]*sr),U.map((v,i)=>v*cr-R[i]*sr),F];}
function pose(s){
  // The child leaves walking backwards. The gait is written as an ordinary forward walk in the time of the return: psi grows as s falls.
  const up=ss(4.7,6.6,s), c=1-up, turn=ss(5.4,7.2,s), w=walked(s), go=ss(7.3,8.6,s)*(1-ss(29.7,31.1,s)), tau=2*Math.PI, cos=Math.cos, sin=Math.sin;
  const X=pathX(w), Z=pathZ(w), psi=.3-w/STR, dogX=DX, dogZ=4.46;
  const yaw=mix(YAW0,YAW1,turn), toDog=Math.atan2(dogX-X,dogZ-Z), pet=1-ss(4.0,5.5,s), st=sin(s*2.4);
  const foot=k=>{const L=FEET[k];let i=L.length-1;while(i>0&&s<L[i].t0)i--;const q=L[i],p=L[i-1],nx=L[i+1];let y=0,a=0,x=q.x,z=q.z,yw=q.yaw,air=0; // a>0: toe down
    if(p&&s<q.t1){const g=(s-q.t0)/(q.t1-q.t0),e=g*g*(3-2*g),b=1-g;air=1;x=mix(p.x,q.x,e);z=mix(p.z,q.z,e);yw=mix(p.yaw,q.yaw,e); // b runs in the time of the return
      y=q.h?q.h*sin(Math.PI*g)**2:.105*sin(Math.PI*Math.pow(b,.86))**2;a=q.h?(p.m===undefined?0:-.36*(1-ss(0,.5,g))):.50*(1-ss(0,.45,b))-.36*ss(.5,1,b)*(p.m===undefined?ss(0,.3,g):1)}
    else if(q.m!==undefined&&!q.last){const f=.3-(w-q.m)/STR;a=-.36*(1-ss(0,.12,f))+.50*ss(.42,.6,f)}
    a*=go;return {p:[x,.066+y+.085*a*a,z],a,yw,air}};
  const fl=foot(0),fr=foot(1), sideL=cos(tau*(psi-.3)); // +1 when the left leg carries the weight
  const bob=(.013*cos(2*tau*(psi-.30))-.007)*go, waddle=.048*sideL*go, B=frame(yaw,.15*c+.045*go*(1-ss(18,24,s)),-waddle);
  const W=(x,y,z)=>{const r=B[0],f=B[2],q=x-waddle*y*.9;return [X+q*r[0]+z*f[0],y,Z+q*r[2]+z*f[2]]}, H=(x,y,z)=>[x*B[0][0]+z*B[2][0],y,x*B[0][2]+z*B[2][2]];
  const py=mix(.38,.222,c)+bob, ny=py+mix(.335,.300,c), lean=.060*c+.018*go+-0.015*pet;
  const pel=W(0,py,0), neck=W(0,ny,lean), hem=W(0,mix(.235+bob*.9,.062,c),-.015*c-.012*go);
  const face=yaw+.80*Math.tanh((toDog-yaw)/.80)*mix(.95,.55,ss(9,15,s)), hyaw=mix(-2.12,face,ss(4.9,7.0,s));
  const hp=.20*c+.035*sin(s*2.4+.6)*pet+.10*up*(1-ss(10,17,s))+.030*cos(2*tau*(psi-.42))*go, hr=-.10*c+waddle*.9+.06*sin(s*1.1+.5)*up;
  const Hd=frame(hyaw,hp,hr), head=W(0,ny+.285+0.020*pet,lean+.045*c+.010*go-0.025*pet);
  const ftL=fl.p, ftR=fr.p, hipL=W(-.072,py-.02,0),hipR=W(.072,py-.02,0);
  const shL=W(-.135,ny-.085,lean*.8+0.060*pet), shR=W(.135,ny-.085,lean*.8), sw=-.135*cos(tau*(psi-.05))*go;
  // stroke the puppy, let go, wave from a bent elbow
  // The left arm is posed by its angles, never by dragging the hand: the elbow bends before the arm goes up and straightens only after it is down, so it is never a straight bar.
  const AU=.190, AF=.268, // AF runs to the middle of the mitten, so it must be the longer one for the two halves of the sleeve to look alike
     unit=v=>{const l=Math.hypot(...v);return v.map(x=>x/l)}, slerp=(a,b,k)=>{const o=Math.acos(Math.max(-1,Math.min(1,a[0]*b[0]+a[1]*b[1]+a[2]*b[2])));return o<1e-4?a:a.map((v,i)=>(v*sin((1-k)*o)+b[i]*sin(k*o))/sin(o))};
  const rU=ss(8.5,10.3,s)*(1-ss(15.1,17.2,s)), rF=ss(8.0,9.7,s)*(1-ss(15.8,17.8,s)), osc=sin((s-12.1)*5.2), oscU=sin((s-12.1)*5.2-.55), rad=Math.PI/180;
  const thU=mix(24,92+3.5*oscU,rU)*rad, thF=mix(7,156+14*osc,rF)*rad, swF=-.300*cos(tau*(psi-.09))*go;
  const loc=(th,z)=>unit([-sin(th),-cos(th),z]), dirU=loc(thU,(sw*1.9-.05)*(1-rU)+.10*rU), dirF=loc(thF,(swF+.24)*(1-rF)+.16*rF), toW=d=>H(d[0],d[1],d[2]);
  // the palm really lies on the puppy: it cups the cheek on our side and strokes up to the ear, from below, so that no face is covered
  const q=.5+.5*st, pn=unit([0.620-0.280*q,-.36+.36*q,-1]), top=[dogX-.021+.045*pet+pn[0]*.262,.565-.018*pet+pn[1]*.230,dogZ+.093+pn[2]*.236], pe=ik(shL,top,AU,AF,H(0,-1,.05)), pU=unit(pe.map((v,i)=>v-shL[i])), pF=unit(top.map((v,i)=>v-pe[i]));
  const kU=1-ss(4.0,5.7,s), kF=1-ss(4.0,5.5,s), off=(d,k)=>{const b=Math.sin(Math.PI*k);return unit([d[0]+.25*b,d[1]-.10*b,d[2]-.35*b])}, dU=off(slerp(toW(dirU),pU,kU),kU), dF=off(slerp(toW(dirF),pF,kF),kF), // the hand comes away towards us, not through the puppy
     elL=shL.map((v,i)=>v+AU*dU[i]), haL=elL.map((v,i)=>v+AF*dF[i]);
  const haR=mx(W(.290,ny-.345,.105-sw*.35),W(.30,.375,.10),c), elR=ik(shR,haR,.205,.205,H(.35,-.2,-.9));
  const sg=.030*cos(tau*(psi-.20))*go, sv=H(sg*.5,0,sg), lan=[haR[0]+sv[0],Math.max(.105,haR[1]-.212),haR[2]+sv[2]];
  const J=[pel,neck,head,hipL,ftL,hipR,ftR,elL,haL,elR,haR,lan,shL,shR,hem,[fl.a,fr.a,0]];
  // one scarf tail down the front, one over the shoulder; both follow the body a beat late, in the time of the return
  const bz=sin(s*1.3)*.010+.034*cos(tau*(psi-.48))*go, hop=.020*cos(2*tau*(psi-.50))*go;
  const S=[W(.072,ny-.060,.165+lean),W(.088+bz*.5,ny-.185,.226+lean-.045*c),W(.098+bz*1.7,ny-.340+hop,.258+lean-.115*c+.012*sin(tau*psi)*go),[fl.yw,0,0],W(-.060,ny-.055,-.165),W(-.085+bz*.5,ny-.160,-.235+.045*c),W(-.105+bz*1.5,ny-.270+hop,-.262+.075*c),[fr.yw,0,0]];
  const blink=[2.9,5.6,8.75,11.9,15.2].reduce((m,b)=>Math.max(m,ss(b-.11,b-.02,s)*(1-ss(b+.03,b+.14,s))),0), shut=blink; // never a grin: this very frame is both the parting and the meeting
  // the puppy
  const base=[dogX,0,dogZ], dyaw=-.22, P=1-.22*ss(19.5,22.5,s),
    // The wag tires: every swing is slower than the last but still goes all the way over. The last one, from the far left, never turns back: it runs on to the right and down on the water.
    wd=4.105, slow=ss(18.6,20.3,s), lag=.34*(1-slow), /* while it is quick the tip trails behind, a ripple; as it slows the whole tail bends one way only, a plain C, also while it sinks */ wu=Math.min(1,Math.max(0,(s-18.9)/wd)), wp=tau*2.1*(Math.min(s,18.9)+wd*(wu-wu**3+wu**4/2)), wag=P*Math.sin(wp), tl=Math.min(1,Math.max(0,(s-21.2)/4.4)), br=.005*Math.sin(s*2.2);
  const lq=Math.atan2(head[0]-base[0],head[2]-base[2])+.75*c, lk=lq<1.2?lq:1.2+.85*Math.tanh((lq-1.2)/.85), near=1-ss(7,11,s), droop=ss(20.8,25.6,s)*(1-ss(28.7,30.9,s)), stars=ss(28.7,31.1,s); // the head sinks as the walker dims, and lifts once the words are there
  const hy=mix(lk,lk*.8,ss(9,15,s))+dyaw+0.400*pet, dp=.24*near-.64*droop+.54*stars+.03*Math.sin(s*1.1), roll=.14*c+.05*st*pet+.10*near*up;
  const D=[base,[.045*pet,.565-.018*pet+br-.075*droop,.095+.04*droop],[0,.135,-.19],mx([.060+wag*.05,.265,-.275],[.13,.085,-.29],tl),mx([.055+wag*.120,.385,-.285],[.27,.078,-.26],tl),mx([-.055+wag*.130,.400,-.275],[.365,.066,-.17],tl)];
  // the tail: a tapering plume that stands on the middle line and swings evenly to both sides, the tip trailing; later let down on the water.
  // It must never hook to one side: a hooked tail that rocks looks like a hand beckoning.
  // Up or down it is the same tail: only the directions of its six joints turn, their lengths never change.
  const down=[[.55,-.45,-.70],[.85,-.35,-.40],[.97,-.15,-.10],[.98,-.05,.15],[.93,0,.35],[.85,0,.50]], tail=[[0,.120,-.19]];
  for(let i=0;i<6;i++){const a=P*(.34+.075*i)*Math.sin(wp-lag*i), b=[1.05,.75,.45,.25,.12,.05][i], k=ss(i*.03,.85+i*.03,tl), l=[.058,.063,.063,.059,.056,.056][i];
    const d=unit(mx([Math.sin(a)*mix(1,Math.cos(b),slow),Math.cos(a)*Math.cos(b),-Math.cos(a)*Math.sin(b)],unit(down[i]),k)); tail.push(tail[i].map((v,n)=>v+l*d[n]))}
  D.splice(2,4,...tail);
  while(D.length<12)D.push([0,0,0]);
  const ear=mix(1,.42,ss(20.8,25,s)*(1-.75*stars))-.25*pet*(.55+.45*st);
  { const e=FAR(s), k=X*e/Z; for(const L of [J.slice(0,15),[0,1,2,4,5,6].map(i=>S[i])])for(const v of L){v[0]+=k;v[2]+=e} }
  const n=ss(17,30,s), cam=[0,mix(.86,.72,n),mix(-.13,-.30,n)];
  return {feet:[fl,fr],J:J.flat(),D:D.flat(),C:S.flat(),HM:Hd.flat(),BM:B.flat(),look:[-hy,-dp,ear,-dyaw],dx:[roll,ss(0,.35,pet),shut,c],cam,el:elev(s),cap:[ss(1.1,2.3,s)*(1-ss(3.9,5.0,s)),ss(27.2,28.6,s)]};
}
// From about 15 s the evening carries the walker off faster than the feet do: the beat of the steps stays the same, the figure keeps growing smaller.
const FAR=(()=>{const A=[0];for(let i=0;i<NS;i++)A.push(A[i]+.01*FARV*ss(14.2,22,(i+.5)/100));return s=>{const x=Math.min(NS-1e-6,Math.max(0,s*100)),i=x|0;return mix(A[i],A[i+1],x-i)}})();
function film(canvas){
  const g=canvas.getContext('webgl2',{antialias:false,preserveDrawingBuffer:true,alpha:false}); if(!g)throw Error('WebGL2'); g.getExtension('EXT_color_buffer_float'); g.getExtension('EXT_float_blend');
  const VS='#version 300 es\nvoid main(){vec2 p=vec2(gl_VertexID%2,gl_VertexID/2)*4.-1.;gl_Position=vec4(p,0,1);}';
  const mk=f=>{const P=g.createProgram();for(const [t,x] of [[g.VERTEX_SHADER,VS],[g.FRAGMENT_SHADER,f]]){const h=g.createShader(t);g.shaderSource(h,x);g.compileShader(h);if(!g.getShaderParameter(h,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(h));g.attachShader(P,h)}g.linkProgram(P);return P};
  const A=mk(GLSL), B=mk('#version 300 es\nprecision highp float;uniform sampler2D a;uniform float n;out vec4 o;float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}void main(){vec3 c=texelFetch(a,ivec2(gl_FragCoord.xy),0).rgb/n;c=pow(c,vec3(1./2.2));o=vec4(c+(h(gl_FragCoord.xy)+h(gl_FragCoord.yx*1.7)-1.)/255.,1);}');
  const U=(p,n)=>g.getUniformLocation(p,n), tex=g.createTexture(), acc=g.createTexture(), F=g.createFramebuffer(); let W,H;
  const par=t=>{g.bindTexture(g.TEXTURE_2D,t);for(const k of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,k,g.CLAMP_TO_EDGE)};
  function size(w,h){ if(w===W&&h===H)return; W=canvas.width=w;H=canvas.height=h; const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');x.fillStyle='#000';x.fillRect(0,0,w,h);x.globalCompositeOperation='lighter';x.textAlign='center';
    const FN='"Nanum Myeongjo","AppleMyungjo","Noto Serif KR",serif'; x.fillStyle='#f00';x.font=`${h*.046}px ${FN}`;x.fillText('안녕',w/2,h*.215); x.fillStyle='#0f0';x.fillText('안녕을 뒤집으면',w/2,h*.352); /* the words stop here: the film itself says the rest */
    par(tex);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR);g.texImage2D(g.TEXTURE_2D,0,g.RGBA,g.RGBA,g.UNSIGNED_BYTE,c);
    par(acc);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);g.texImage2D(g.TEXTURE_2D,0,g.RGBA16F,w,h,0,g.RGBA,g.HALF_FLOAT,null);g.bindFramebuffer(g.FRAMEBUFFER,F);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,acc,0); }
  function draw(times){ if(times.length>1&&times[0]>HALF)times=[...times].reverse(); // the moments inside one frame are added up in the order of s, so that a frame and its mirror image are equal to the last bit
   g.viewport(0,0,W,H);g.bindFramebuffer(g.FRAMEBUFFER,F);g.clearColor(0,0,0,0);g.clear(g.COLOR_BUFFER_BIT);g.enable(g.BLEND);g.blendFunc(g.ONE,g.ONE);g.useProgram(A);g.bindTexture(g.TEXTURE_2D,tex);g.uniform2f(U(A,'R'),W,H);
    times.forEach((T,i)=>{const s=fold(T),p=pose(s),n=times.length;g.uniform1f(U(A,'s'),s);g.uniform1f(U(A,'el'),p.el);g.uniform3fv(U(A,'J'),p.J);g.uniform3fv(U(A,'D'),p.D);g.uniform4fv(U(A,'look'),p.look);g.uniform3fv(U(A,'cam'),p.cam);g.uniform2fv(U(A,'cap'),p.cap);g.uniform1f(U(A,'clk'),p.cap[1]);g.uniform1f(U(A,'hgT'),((T%FULL)+FULL)%FULL);g.uniform3fv(U(A,'C'),p.C);g.uniformMatrix3fv(U(A,'HM'),false,p.HM);g.uniformMatrix3fv(U(A,'BM'),false,p.BM);g.uniform4fv(U(A,'dx'),p.dx);
      g.uniform2f(U(A,'jit'),n<2?0:((i*.7548776662+.5/n)%1)-.5,n<2?0:((i*.5698402910+.5/n)%1)-.5);g.drawArrays(g.TRIANGLES,0,3)});
    g.disable(g.BLEND);g.bindFramebuffer(g.FRAMEBUFFER,null);g.useProgram(B);g.uniform1f(U(B,'n'),times.length);g.bindTexture(g.TEXTURE_2D,acc);g.drawArrays(g.TRIANGLES,0,3); }
  return {size,draw,g};
}
