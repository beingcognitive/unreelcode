#version 300 es
precision highp float;
uniform vec2 R,jit; uniform float s,el; uniform vec3 J[16],D[12],cam; uniform vec4 look; // look: headYaw headPitch ear dogYaw
uniform sampler2D txt; uniform float clk,hgT; // hgT: film time 0..64, for the hourglass only
 uniform vec2 cap; out vec4 o;
#define S(a,b,x) smoothstep(a,b,x)
float h1(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h2(vec2 p){return vec2(h1(p),h1(p+71.7));}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+1.),f.x),f.y);}
float fbm(vec2 p,int n){float a=.5,v=0.;for(int i=0;i<n;i++){v+=a*ns(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.3;a*=.5;}return v;}
mat2 rot(float a){float c=cos(a),d=sin(a);return mat2(c,d,-d,c);}
vec3 sunD(){float a=radians(el);return normalize(vec3(.035*cos(a),sin(a),cos(a)));}
vec3 key(vec3 a,vec3 b,vec3 c,vec3 d,vec3 e){vec3 r=mix(a,b,S(8.,1.,el));r=mix(r,c,S(1.,-4.,el));r=mix(r,d,S(-4.,-9.,el));return mix(r,e,S(-9.,-15.,el));}
vec3 sunC(){return mix(vec3(1.7,.32,.06),vec3(1.7,.70,.20),S(-1.,8.,el))*S(-7.,1.,el);}
float isl(float x){float a=.034*exp(-pow((x+.42)/.17,2.))+.022*exp(-pow((x+.2)/.07,2.))+.03*exp(-pow((x-.38)/.13,2.))+.018*exp(-pow((x-.62)/.2,2.));return a*(.8+.45*fbm(vec2(x*28.,3.),4))-.0025;}
vec3 sky(vec3 d,float soft){
 float h=max(d.y,0.); vec3 sd=sunD(); float mu=dot(d,sd), az=exp(-pow(d.x-sd.x,2.)*2.2);
 vec3 Z=key(vec3(.055,.125,.30),vec3(.045,.085,.26),vec3(.022,.05,.19),vec3(.008,.018,.075),vec3(.0028,.006,.024)),
 M=key(vec3(.36,.25,.27),vec3(.46,.19,.25),vec3(.23,.11,.29),vec3(.035,.05,.16),vec3(.006,.014,.046)),
 H=key(vec3(.86,.43,.15),vec3(1.12,.34,.09),vec3(.85,.22,.12),vec3(.17,.085,.17),vec3(.014,.028,.066));
 vec3 c=mix(mix(H,M,1.-exp(-h*mix(9.,6.,az))),Z,S(.04,.62,h)); c*=mix(.72,1.12,az);
 float ang=acos(clamp(mu,-1.,1.)); vec3 sc=sunC();
 c+=sc*(.26*exp(-ang*7.)+.6*exp(-ang*30.));
 // stars and the milky way
 float nt=S(-5.,-13.,el);
 if(nt>0.){ vec3 q=d; q.xy*=rot(s*.006); q.yz*=rot(.55); vec2 g=q.xy/(.55+.45*max(q.z,0.));
  float band=g.x*.84+g.y*.54-.42+.07*(fbm(g*3.,3)-.5), b=exp(-band*band*22.), core=exp(-band*band*130.), f=fbm(g*9.+3.,7), f2=fbm(g*23.+5.,5);
  float dust=S(.44,.62,fbm(g*vec2(8.,8.)+band*vec2(9.,4.)+11.,7)*.72+.30*exp(-pow((band-.025)/.05,2.)));
  c+=nt*(b*(.010+.10*f*f)+core*(.035+.26*f*f*(.4+1.2*f2)))*mix(vec3(.62,.70,1.05),vec3(1.15,.80,.62),clamp(core*.7+f-.35,0.,1.))*(1.-.90*dust);
  for(int k=0;k<4;k++){ float m=k==0?14.:k==1?34.:k==2?80.:170.; vec2 u=g*m,i=floor(u),r=h2(i+float(k)*31.); float a=h1(i+9.1+float(k)); vec2 e=(fract(u)-.2-.6*r)/m;
   float w=(.00075+soft*.0011)*(k==0?1.35:1.), p=pow(a,k==0?9.:k<3?8.:7.)*(k==0?5.:k==1?2.2:k==2?1.:.2+b*1.5); p*=.8+.2*sin(s*(2.+4.*r.x)+r.y*40.); p*=S(0.,.12,h);
   vec3 tc=mix(vec3(1.,.72,.5),vec3(.62,.78,1.),r.y); c+=nt*tc*p*exp(-dot(e,e)/(w*w))*(soft>0.?.55:1.); if(k==0)c+=nt*tc*p*.02*exp(-length(e)/.004);} }
 // clouds, lit from below by the low sun
 vec2 cp=d.xz/(h+.09); cp=cp*vec2(1.,.62)+vec2(s*.012,s*.004); float n=fbm(cp*1.15+4.,soft>0.?5:7), n2=fbm(cp*1.15+4.+vec2(.02,-.13),5);
 float wis=fbm(cp*vec2(.55,2.6)+n*1.4,5), cv=S(.47,.80,n*.72+wis*.36), lit=clamp((n-n2)*4.5+.5,0.,1.);
 vec3 dk=mix(M*.55,Z*1.3,.45), br=sc*(.34+.75*exp(-ang*2.6))+M*.55; float cl=cv*S(.015,.16,h)*mix(.9,.10,nt); c=mix(c,mix(dk,br,lit),cl);
 // sun disc
 float disc=S(.0225,.0205,ang); c+=sc*vec3(5.,5.5,5.)*disc*(1.-cl*.8);
 // islands
 float x=d.x/max(d.z,.01), y=d.y; float i1=S(-.0012,.0012,isl(x)-y), i2=S(-.0012,.0012,isl(x*1.35+.31)*.62-y);
 c=mix(c,H*.62+M*.1,i2*.7*S(.0,.1,abs(x-.035))); c=mix(c,H*.20+Z*.5,i1*.93);
 return c;}
uniform mat3 HM,BM; uniform vec3 C[8]; uniform vec4 dx; // dx: dog head roll, eyes closed, -, crouch
int M; // 1 coat 2 knit red 3 cream wool 4 mitten 5 boot 6 skin 7 hair 8 fur 9 metal 10 light 11 nose 12 leg
float cap_(vec3 p,vec3 a,vec3 b,float r1,float r2){vec3 q=p-a,e=b-a;float h=clamp(dot(q,e)/max(dot(e,e),1e-5),0.,1.);return length(q-e*h)-mix(r1,r2,h);}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);vec2 a=i.xy+i.z*vec2(37.,17.),b=a+vec2(37.,17.);return mix(mix(mix(h1(a),h1(a+vec2(1,0)),f.x),mix(h1(a+vec2(0,1)),h1(a+1.),f.x),f.y),mix(mix(h1(b),h1(b+vec2(1,0)),f.x),mix(h1(b+vec2(0,1)),h1(b+1.),f.x),f.y),f.z);}
float smn(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
float smx(float a,float b,float k){return -smn(-a,-b,k);}
float ell(vec3 p,vec3 r){float a=length(p/r),b=length(p/(r*r));return a*(a-1.)/max(b,1e-4);}
void put(inout float d,float e,int m){if(e<d){d=e;M=m;}}
float person(vec3 p){
 float d=1e9; M=1; float cr=dx.w;
 // coat
 vec3 ax=J[14]-J[1]; float L=length(ax); ax/=L; vec3 q=(p-J[1])*BM; float an=atan(q.x,q.z), al=dot(p-J[1],ax);
 float c=cap_(p,J[1]+ax*.05,J[14]+ax*.07,.125,mix(.262,.285,cr)); c+=.007*cos(an*8.)*S(.12,.42,al); c=smx(c,al-L,.035);
 float sl=min(cap_(p,J[12],J[7],.080,.084),cap_(p,J[13],J[9],.080,.084)); sl=min(sl,min(cap_(p,J[7],J[8],.084,.080),cap_(p,J[9],J[10],.084,.080)));
 sl=smx(sl,-min(length(p-J[8])-.083,length(p-J[10])-.083),.012); c=smn(c,sl,.035); put(d,c,1);
 // mittens
 vec3 mL=p-J[8],mR=p-J[10]; float mt=min(ell(mL,vec3(.070,.078,.070)),ell(mR,vec3(.068,.075,.068))); vec3 tL=mL-HM*vec3(0)-BM*vec3(.05,.02,.035),tR=mR-BM*vec3(-.05,.02,.035); mt=smn(mt,min(length(tL),length(tR))-.032,.03); put(d,mt,4);
 // legs and boots
 put(d,min(cap_(p,J[3],J[4],.07,.066),cap_(p,J[5],J[6],.07,.066)),12);
 for(int i=0;i<2;i++){vec3 f=p-(i==0?J[4]:J[6]); float fy=i==0?C[3].x:C[7].x, fc=cos(fy), fs=sin(fy); f=vec3(f.x*fc-f.z*fs,f.y,f.x*fs+f.z*fc); f.yz*=rot(i==0?-J[15].x:-J[15].y); float b=smn(cap_(f,vec3(0,.10-.075*cr,0),vec3(0,.0,0),.083,.085),ell(f-vec3(0,-.012,.045),vec3(.088,.072,.125)),.05); b=smx(b,-f.y-.066,.02); put(d,b,5); vec2 t=vec2(length(f.xz)-.078,f.y-.112); put(d,length(t*vec2(1.,.85))-.024+.05*S(.15,.7,cr),3);}
 // head
 vec3 h=(p-J[2])*HM; float ha=atan(h.x,h.z);
 float s=ell(h,vec3(.268,.250,.250)); vec3 a=vec3(abs(h.x),h.yz); s=smn(s,length(a-vec3(.118,-.095,.115))-.128,.07); s=smn(s,ell(h-vec3(0,-.178,.13),vec3(.085,.05,.075)),.07); put(d,s,6);
 float r=ell(h-vec3(0,.0,-.028),vec3(.305,.29,.292)); r+=.0030*cos(ha*24.+2.*sin(h.y*7.))*S(.2,-.05,h.y)*S(.8,1.5,abs(ha)); 
 r=smx(r,-ell(h-vec3(0,-.115,.30),vec3(.245,.176-.040*abs(sin(ha*3.3+.95)),.30)),.030); r=smx(r,-(h.y+.225+.006*cos(ha*5.)+.05*S(.0,.25,h.z)),.03); put(d,r,7);
 // hat, tipped back over the hair
 vec3 k=h; k.yz*=rot(-.13); float hat=ell(k-vec3(0,.095,-.015),vec3(.335,.315,.330)); hat=smx(hat,-(k.y-.095),.02); hat-=.0035*cos(ha*36.); put(d,hat,2);
 float rr=length(k.xz-vec2(0,-.015)); vec2 bb=vec2(rr-.312,k.y-.108); float br=length(max(abs(bb)-vec2(.008,.040),0.))-.034-.006*cos(ha*36.); put(d,br*.8,2);
 vec3 pp=k-vec3(0,.455,-.03); float po=length(pp)-.098; if(po<.06)po-=.013*(n3(pp*38.)-.4)+.013*(n3(pp*120.)-.5); put(d,po*.8,3);
 // scarf: a fat double roll and two tails
 vec3 n=(p-J[1]-vec3(0,.012,0))*BM; float w1=length(vec2(length(n.xz*vec2(.92,1.))-.142,(n.y-.030)*1.05))-.070, w2=length(vec2(length((n.xz-vec2(.01,-.005))*vec2(.92,1.))-.158,(n.y+.045)*1.1))-.060; float sc=min(w1,w2)-.004*cos(an*30.);
 float ta=min(min(cap_(p,C[0],C[1],.050,.050),cap_(p,C[1],C[2],.050,.054)),min(cap_(p,C[4],C[5],.048,.048),cap_(p,C[5],C[6],.048,.052))); ta=smx(ta,-min(dot(p-C[2],normalize(C[1]-C[2])),dot(p-C[6],normalize(C[5]-C[6])))-.02,.015); put(d,smn(sc,ta,.03)*.92,2);
 return d;}
float lantern(vec3 p){vec3 q=(p-J[11])/.92;float d=max(length(q.xz)-.050,abs(q.y)-.070)-.012;d=min(d,max(length(q.xz)-.066,abs(abs(q.y)-.078)-.006)-.004);d=min(d,ell(q-vec3(0,.092,0),vec3(.045,.026,.045)));d=min(d,length(vec2(length(q.xy-vec2(0,.118))-.045,q.z))-.006);return d*.92;}
// thin at the root, fullest halfway up, drawn out to a point
float tail(vec3 q){float a=cap_(q,D[2],D[3],.036,.054); a=smn(a,cap_(q,D[3],D[4],.054,.066),.02); a=smn(a,cap_(q,D[4],D[5],.066,.062),.01); a=smn(a,cap_(q,D[5],D[6],.062,.047),.01); a=smn(a,cap_(q,D[6],D[7],.047,.026),.01); return smn(a,cap_(q,D[7],D[8],.026,.003),.01);}
// the tail's own coordinates (across, along, across), so that its fur is carried with it and not painted on the air it moves through
vec3 tailc(vec3 q){float b=1e9,y=0.; vec3 r=q; for(int i=2;i<8;i++){vec3 a=D[i],v=D[i+1]-a; float L=length(v); v/=L; float t=dot(q-a,v),c=clamp(t,0.,L); vec3 w=q-a-v*c; float d=dot(w,w); if(d<b){b=d; vec3 x=normalize(cross(v,vec3(.2,.3,-1.))),z=cross(x,v); r=vec3(dot(w,x),y+(i==2?min(t,L):i==7?max(t,0.):c),dot(w,z));} y+=L;} return r;}
float dog(vec3 p){
 vec3 q=p-D[0]; q.xz*=rot(look.w); vec3 a=vec3(abs(q.x),q.yz);
 float d=ell(q-vec3(0,.165,-.045),vec3(.205,.178,.205)); d=smn(d,ell(a-vec3(.135,.095,.045),vec3(.085,.10,.145)),.06); d=smn(d,ell(a-vec3(.135,.035,.16),vec3(.052,.038,.075)),.03);
 d=smn(d,cap_(q,vec3(0,.20,.0),vec3(0,.38,.05),.178,.155),.09);
 d=smn(d,cap_(a,vec3(.072,.26,.13),vec3(.07,.045,.17),.060,.050),.05); d=smn(d,ell(q-vec3(0,.31,.125),vec3(.125,.125,.085)),.05);
 vec3 H=D[1]; vec3 e=q-H; e.xz*=rot(look.x); e.yz*=rot(look.y); e.xy*=rot(dx.x); vec3 f=vec3(abs(e.x),e.yz);
 float h=ell(e,vec3(.212,.180,.186)); h=smn(h,ell(f-vec3(.118,-.052,.045),vec3(.100,.090,.105)),.06);
 h=smn(h,ell(e-vec3(0,-.052,.175),vec3(.082,.062,.095)),.045); h=smn(h,ell(f-vec3(.03,-.075,.195),vec3(.045,.040,.06)),.025);
 // small, wide-set ears whose tips fold over
 float k=look.z*(e.x<0.?.12:1.); vec3 b0=vec3(.120,.112,-.015), b1=b0+mix(vec3(.092,.078,-.020),vec3(.042,.158,-.010),k), b2=b1+mix(vec3(.052,-.105,.028),vec3(.004,.012,.012),k);
 float er=smn(cap_(f,b0,b1,.080,mix(.036,.006,k)),cap_(f,b1,b2,mix(.036,.006,k),mix(.012,.002,k)),.02); er=smx(er,abs(dot(f-b0,normalize(vec3(.35,.05,-1.))))-.022,.02); h=smn(h,er,.030);
 d=smn(d,h,.05); 
 float t=tail(q); if(t<.1){vec3 k=tailc(q)+3.; t-=.020*(n3(k*vec3(30.,22.,30.))-.45)+.008*(n3(k*vec3(90.,60.,90.))-.5);}
 d=smn(d,t,mix(.095,.018,S(.07,.21,length(q-D[2]))))*.94; // the root grows out of the back, only the far end stands clear of it
  M=8; 
 float no=ell(e-vec3(0,-.022,.262),vec3(.032,.023,.022)); if(no<d){d=no;M=11;}
 vec3 ey=f-vec3(.094,.022,.176); ey.y+=dx.y*ey.x*ey.x*3.; no=ell(ey,mix(vec3(.021,.025,.026),vec3(.0225,.0105,.0265),dx.y)); if(no<d){d=no;M=11;}
 vec3 cl=q-vec3(0,.415,.060); cl.yz*=rot(-.22); vec2 cc=vec2(length(cl.xz)-.176,cl.y); no=length(max(abs(cc)-vec2(.004,.015),0.))-.011; if(no<d){d=no;M=2;}
 no=length(cl-vec3(0,-.035,.20))-.030; if(no<d){d=no;M=9;} return d;}
vec2 sph(vec3 ro,vec3 rd,vec3 c,float r){vec3 q=ro-c;float b=dot(q,rd),h=b*b-dot(q,q)+r*r;if(h<0.)return vec2(-1);h=sqrt(h);return vec2(-b-h,-b+h);}
float mp(vec3 p,int w){return w==0?min(person(p),lantern(p)):dog(p);}
float ink(float d,float w){return S(w,w*.35,d);}
float bow(vec2 p,float R,float A,float up){ // a short round-ended stroke of even weight: R radius, A half angle, up +1 smiles with the eyes, -1 with the mouth
 p.y=p.y*up+R*(.5+.5*cos(A)); p.x=abs(p.x); vec2 e=vec2(sin(A),cos(A)); return e.y*p.x>e.x*p.y?length(p-e*R):abs(length(p)-R);}
float arc(vec2 p,float k,float hw){ // a smiling, closed eye
 p.x/=hw; float y=p.y-k*(1.-p.x*p.x); return abs(y)+max(abs(p.x)-1.,0.)*.06;}
vec3 matl(vec3 p,int w,int m,float t){
 float near=S(16.,6.,t);
 if(w==0){ vec3 q=(p-J[1])*BM; float an=atan(q.x,q.z);
  if(m==1){ vec3 c=vec3(.060,.095,.185); c*=1.+near*.38*(n3(p*150.)-.5)+near*.25*(n3(p*42.)-.5); float al=dot(J[14]-p,normalize(J[14]-J[1])); c*=1.-near*.45*S(.006,.0,abs(al-.045)); c*=1.-near*.5*S(.007,.002,abs(q.x)); if(q.z>0.)for(int i=0;i<3;i++){float b=length(q.xy-vec2(-.030,-.190-.088*float(i))); c=mix(c,vec3(.86,.72,.52)*(1.-.5*S(.006,.003,abs(abs(b)-.0045))),S(.0195,.0165,b));} return c;}
  if(m==2){ vec3 h=(p-J[2])*HM; bool hat=dot(p-J[2],HM[1])>.02; float u=hat?atan(h.x,h.z)*36./6.2832:an*30./6.2832, v=hat?h.y*30.:(p.y*30.);
   float st=abs(fract(u)-.5); float kn=fract(v+st*1.1); vec3 c=vec3(.66,.085,.060); c*=mix(1.,.62+.55*S(.0,.3,kn)*S(1.,.72,kn)*S(.0,.10,.5-abs(st-.25)*2.),near);
   if(hat){float y=dot(p-J[2],HM[1]);} else { float e=min(length(p-C[2]),length(p-C[6])); if(e<.14&&e>.075&&p.y<J[1].y-.09)c=vec3(.86,.74,.58)*(.75+.35*kn); }
   return c;}
  if(m==3)return vec3(.88,.77,.62); if(m==4)return vec3(.70,.10,.07)*(1.+near*.4*(ns(p.xy*120.+p.z*80.)-.5)); if(m==5)return vec3(.27,.135,.07); if(m==12)return vec3(.13,.12,.17);
  if(m==7){vec3 h=(p-J[2])*HM; float a=atan(h.x,h.z); return vec3(.125,.062,.042)*(1.+near*.7*(ns(vec2(a*34.,h.y*3.))-.5));}
  if(m==6){vec3 h=(p-J[2])*HM; vec3 c=vec3(1.18,.86,.68); vec2 u=vec2(abs(h.x),h.y);
   vec2 bl=(u-vec2(.158,-.122))/vec2(.052,.036); c=mix(c,vec3(1.02,.42,.34),.50*exp(-dot(bl,bl)));
   if(h.z>0.){ c=mix(c,vec3(1.08,.52,.40),.55*exp(-dot(h.xy-vec2(0,-.106),h.xy-vec2(0,-.106))/.00011)); vec3 dk=vec3(.085,.040,.034); float E=dx.z; vec2 k=u-vec2(.106,-.078);
    float e=bow(k*vec2(1.,mix(.84,1.,E)),.0270,mix(.04,1.05,E),1.)-mix(.0188,.0052,E); // a dot that stretches into a smile, round at every moment
    c=mix(c,dk,S(.0014,-.0014,e));
    vec2 g=vec2(h.x-.106*sign(h.x),k.y)-vec2(-.0055,.0085); c=mix(c,vec3(1.6),S(.0062,.0044,length(g))*S(.35,.05,E));
    float mo=bow(h.xy-vec2(0,-.143),.0210,.95,-1.)-.0044; c=mix(c,vec3(.36,.11,.09),S(.0014,-.0014,mo)); }
   return c;}
  return vec3(.2);
 }
 if(m==11)return vec3(.03,.022,.025);
 vec3 q=p-D[0]; q.xz*=rot(look.w); vec3 e=q-D[1]; e.xz*=rot(look.x); e.yz*=rot(look.y); e.xy*=rot(dx.x); vec3 f=vec3(abs(e.x),e.yz);
 vec3 tan_=vec3(.84,.50,.25), cr=vec3(1.05,.93,.76); float hd=S(.235,.19,length(e));
 float pale=S(-.02,.10,q.z-.02)*S(.42,.30,q.y)*(1.-hd); pale=max(pale,hd*S(.10,.02,length((f-vec3(.085,-.075,.15))/vec3(1.1,1.,1.3))-.05));
 float tl=tail(q); bool tal=tl<.062&&q.z<-.19&&(tl<.034||ell(q-vec3(0,.165,-.045),vec3(.205,.178,.205))>.03); vec3 tk=tal?tailc(q):q; if(tal)pale=.10+.90*S(.13,.27,tk.y+.05*(n3(tk*60.+5.)-.5)); else pale=max(pale,S(.09,.05,q.y));
 vec3 c=mix(tan_,cr,pale); c=mix(c,vec3(.50,.26,.12),.7*hd*S(.15,.25,f.y)*S(.06,.11,f.x));
 c*=1.+near*(tal?.34:.22)*(mix(n3(q*vec3(44.,16.,44.)),n3((tk+7.)*vec3(44.,16.,44.)),tal?S(.08,.18,length(q-D[2])):0.)-.5); if(!tal&&q.z<-.05)c*=mix(1.,mix(.66,1.,S(.0,.085,tl-.02)),S(.09,.24,length(q-D[2]))); // the tail shades the back behind it
 if(hd>.5&&e.z>0.){ vec2 u=f.xy-vec2(.092,.014); 
  float mo=abs(e.y+.092-.35*abs(e.x))+max(abs(e.x)-.055,0.); if(e.z>.1)c=mix(c,vec3(.10,.05,.04),.8*ink(mo,.007)); }
 return c;}
// the evening mist: it gathers on the far water and takes the walker in; the lamp is the last thing to go out
float lamp(){return 1.-S(28.1,29.7,s);}
float seen(float h){return 1.-S(0.,1.,(s-19.5)/7.6*1.08-h*.08);} // h: 0 feet, 1 head
vec4 mist(vec3 rd,float t,float near){ // t: distance over the water, negative for the sky
 float k=S(15.5,25.5,s); if(k<=0.)return vec4(0); float x=rd.x/max(rd.z,.01);
 float w=.55*ns(vec2(x*5.+s*.05,rd.y*34.+3.))+.45*ns(vec2(x*13.-s*.07,rd.y*70.));
 float top=.030+.050*w; float a=t<0.?exp(-pow(max(rd.y,0.)/top,1.6)):S(near,near*2.6,t*(.72+.56*w));
 vec3 H=key(vec3(.86,.43,.15),vec3(1.12,.34,.09),vec3(.85,.22,.12),vec3(.17,.085,.17),vec3(.014,.028,.066)),M=key(vec3(.36,.25,.27),vec3(.46,.19,.25),vec3(.23,.11,.29),vec3(.035,.05,.16),vec3(.006,.014,.046));
 vec3 c=mix(H,M,.45)*(.80+.35*exp(-x*x*3.))+vec3(.020,.027,.042)*S(-7.,-14.,el);
 return vec4(c,a*k*.86);}
vec4 fig(vec3 ro,vec3 rd,float px){
 vec3 sd=sunD(),sc=sunC(); vec4 best=vec4(0); float bt=1e9; float haze=S(26.,95.,J[0].z);
 for(int w=0;w<1;w++){ if(seen(1.)<.004)continue; vec2 b=sph(ro,rd,vec3(mix(J[0].x,J[2].x,.5),.74,J[0].z),.88); if(b.y<0.)continue; float t=max(b.x,0.),d=1.; float ep=max(.0008,px*t*.35); bool hit=false;
  for(int i=0;i<110;i++){d=mp(ro+rd*t,w); if(d<ep){hit=true;break;} t+=d*.86; if(t>b.y)break;}
  if(!hit&&t<b.y&&d<.012)hit=true;
  if(hit&&t<bt){ bt=t; vec3 p=ro+rd*t; mp(p,w); int m=M; float ld=w==0?lantern(p):1.; vec2 e=vec2(max(.003,ep),0);
   vec3 n=normalize(vec3(mp(p+e.xyy,w)-mp(p-e.xyy,w),mp(p+e.yxy,w)-mp(p-e.yxy,w),mp(p+e.yyx,w)-mp(p-e.yyx,w)));
   vec3 al=matl(p,w,m,t); bool wool=m==2||m==3||m==4||m==8;
   float ao=clamp(.35+.65*min(mp(p+n*.05,w)/.05,mp(p+n*.13,w)/.13),.25,1.);
   float oc=1.; for(int i=1;i<9;i++){float g=.05*float(i);oc=min(oc,S(-.02,.03,mp(p+n*.02+sd*g,w)));}
   float fr=1.-max(dot(n,-rd),0.), f=pow(fr,wool?1.9:2.8)*oc;
   vec3 am=key(vec3(.31,.28,.34),vec3(.24,.18,.27),vec3(.10,.075,.155),vec3(.030,.036,.082),vec3(.012,.017,.038));
   vec3 warm=sc*vec3(.12,.115,.10); // light the still water throws back up
   vec3 c=al*(am*(.62+.38*n.y)+warm*(.7-.45*n.y))*(m==3?.35+.65*ao:ao)*1.02;
   c+=al*sc*(m==6?.13:.07)*S(-.8,.6,dot(n,sd))*ao; // soft light creeping round
   if(m==6)c+=al*(am*.42+sc*.035)*(.6-.4*n.z);
   c+=f*(sc*(wool?2.4:2.0)*S(-.5,.75,dot(n,sd))+am*.45)*mix(vec3(1),al*1.9,.45);
   if(m==7)c+=vec3(.9,.55,.35)*sc*.10*pow(max(0.,1.-abs(dot(normalize(n+vec3(0,.5,0)),rd))),4.)*ao;
   vec3 Lg=J[11]-p; float l2=dot(Lg,Lg); c+=al*vec3(1.,.52,.19)*.20*max(dot(n,normalize(Lg))*.75+.25,0.)/(l2+.06)*S(8.,-3.,el);
   c+=al*vec3(1.,.58,.32)*(m==6?.115:.022)*S(4.,-7.,el); // the lantern's glow, thrown back up by the water, evens out the face
   if(w==0&&ld<.004){vec3 q=(p-J[11])/.92; c=abs(q.y)<.071&&length(q.xz)<.075?vec3(2.6,1.45,.5)*mix(.5,1.3,S(8.,-3.,el))*(.75+.35*S(.07,.0,abs(q.y+.01))):vec3(.10,.07,.05)*(am*2.+f*sc*3.);}
   if(w==0)c=mix(c,sky(normalize(vec3(rd.x,.012,rd.z)),1.),haze*.92);
   best=vec4(c,seen(clamp(p.y/1.05,0.,1.)));} }
 vec2 b=sph(ro,rd,D[0]+vec3(0,.40,0),.64); if(b.y<0.)return best;
 const float FL=.024; float t=max(b.x,0.),d=1.; float ep=max(.0008,px*t*.4); bool hit=false;
 for(int i=0;i<90;i++){d=dog(ro+rd*t);d-=M==8?FL:0.; if(d<ep){hit=true;break;} t+=d*.9; if(t>b.y||t>bt)break;}
 if(!hit||t>bt)return best;
 vec3 am=key(vec3(.31,.28,.34),vec3(.24,.18,.27),vec3(.10,.075,.155),vec3(.030,.036,.082),vec3(.012,.017,.038));
 vec3 acc=vec3(0); float A=0.; vec3 n=vec3(0,1,0),al=vec3(0); float ao=1.,oc=1.; vec2 e=vec2(.004,0); float fine=S(9.,4.,t);
 for(int i=0;i<22;i++){ vec3 p=ro+rd*t; d=dog(p); int m=M; bool hard=m!=8; vec3 e_=p-D[0]; e_.xz*=rot(look.w); e_-=D[1]; e_.xz*=rot(look.x); e_.yz*=rot(look.y); e_.xy*=rot(dx.x); float ew=S(.0,.035,ell(e_,vec3(.212,.180,.186)))*S(.02,.07,e_.y)*S(.03,.07,abs(e_.x)), sk=FL*mix(.06,.61,ew); // the ears are thin: their coat is short and dense, or the sky shows between the strands
  float h=clamp((d-sk)/(FL-sk),0.,1.);
  if(i%7==0){ n=normalize(vec3(dog(p+e.xyy)-dog(p-e.xyy),dog(p+e.yxy)-dog(p-e.yxy),dog(p+e.yyx)-dog(p-e.yyx))+1e-6); ao=clamp(.45+.55*dog(p+n*.11)/.11,.4,1.); oc=1.; for(int k=1;k<7;k++){float g=.06*float(k);oc=min(oc,S(-.02,.03,dog(p+n*.03+sd*g)));} al=matl(p,1,m,t);}
  if(d>(hard?.003:FL*1.15)){ t+=max(d-(hard?.002:FL),.003); if(t>b.y)break; continue; }
  vec3 q=p-D[0]; q.xz*=rot(look.w); vec3 g=q+n*vec3(.0,h*FL*1.3,.0); // strands lean downwards, on the tail towards its tip; near the root one coat passes into the other
  float st=.62*n3(g*vec3(210.,46.,210.))+.38*n3(g*vec3(95.,24.,95.)+3.); if(q.z<-.17&&tail(q)<.034+FL){float rw=S(.07,.17,length(q-D[2])); g=tailc(q)+vec3(3.,3.-h*FL*1.6,3.); st=mix(st,.62*n3(g*vec3(210.,46.,210.))+.38*n3(g*vec3(95.,24.,95.)+3.),rw);} st=mix(.55,st,(.4+.6*fine)*mix(1.,.75,ew));
  float a=hard?1.:h<=.02?1.:S(h*.62+.10,h*.62+.30,st)*.55;
  vec3 a2=m==11?vec3(.035,.025,.03):m==2?vec3(.62,.07,.05):m==9?vec3(.75,.50,.16):al*(.62+.55*h)*(.86+.3*st);
  float fr=1.-abs(dot(n,rd)); vec3 c=a2*(am*(.68+.34*n.y)+sc*vec3(.12,.115,.10)*(.7-.4*n.y))*ao*1.08+a2*sc*.09*S(-.8,.6,dot(n,sd))*ao;
  c+=pow(fr,1.7)*oc*(sc*1.35*S(-.5,.75,dot(n,sd))+am*.4)*mix(vec3(1),a2*1.7,.6)*(.35+.75*h);
  vec3 Lg=J[11]-p; float l2=dot(Lg,Lg); c+=a2*vec3(1.,.52,.19)*.20*max(dot(n,normalize(Lg))*.75+.25,0.)/(l2+.06)*S(8.,-3.,el);
  if(m==11)c+=(am*.5+sc*.1)*pow(max(n.y,0.),6.);
  acc+=(1.-A)*a*c; A+=(1.-A)*a; if(A>.985)break; t+=.0036; if(t>bt)break; }
 if(A<.004)return best; float W=A+(1.-A)*best.w; return vec4((acc+(1.-A)*best.w*best.rgb)/W,W);}
vec3 glow(vec3 ro,vec3 rd,float k){vec3 q=J[11]-ro;float t=dot(q,rd);float d=length(q-rd*t),z=length(q);float a=d/z;float on=mix(.10,1.,S(6.,-6.,el));
 float far=S(12.,60.,z); return vec3(1.,.52,.18)*on*k*lamp()*(.020/(d*d*7.+.03)*exp(-d*2.2)*(1.-far*.8)+far*.0+ (1.6*exp(-a*a/3.2e-6)+.10*exp(-a/.007))*S(9.,30.,z));}
// An hourglass that runs out just before the turning point, is turned over on it, and runs again. This is the one thing in the film that does not obey the mirror. x: glass, y: sand
vec2 hourglass(vec2 k,float T){
 const float a=.0235; float turn=S(0.,1.,(T-31.45)/1.1), th=3.14159265*turn, c=cos(th), n=sin(th); vec2 l=vec2(c*k.x+n*k.y,-n*k.x+c*k.y), gr=vec2(n,c); // l: in the glass, before the turn; gr: down, seen from the glass
 float y=abs(l.y)/a, W=.0010+.0128*S(.02,.80,y), x=abs(l.x), e=.0007;
 float d=y<1.?S(.0013,.0005,abs(x-W)/sqrt(1.+pow(.0256*S(0.,.2,y)*S(.8,.6,y)/a*.8,2.))):0.; d=max(d,S(.0014,.0007,length(vec2(max(x-.0150,0.),abs(l.y)-a-.0010))));
 float in_=S(W-.0016,W-.0024,x)*step(y,.95), sand=0.;
 if(turn>0.&&turn<1.){ float h=turn<.5?mix(.33*a,-.0062,S(0.,.5,turn)):mix(-.0062,-.80*a,S(.5,1.,turn)); sand=in_*step(0.,l.y)*S(-e,e,dot(l,gr)-h-x*.42*S(.12,0.,turn)); }
 else { vec2 m=vec2(l.x,turn<1.?l.y:-l.y); float rem=turn<1.?clamp((31.35-T)/32.,0.,1.):clamp(1.-(T-32.62)/32.,0.,1.); // true to the clock: one run is the 32 s of one half, so under the words less than a tenth of the sand moves
  float sf=-a*.80*pow(rem,.30)-.10*x*rem, pl=a*(.95-.62*pow(1.-rem,.7))+x*.42; m.y=k.y;
  sand=in_*(m.y<0.?S(-e,e,m.y-sf)*step(.0001,rem):S(-e,e,m.y-pl)*step(rem,.9999));
  sand=max(sand,S(.0011,.0005,x)*step(-.001,m.y)*step(m.y,pl)*S(0.,.02,rem)*step(rem,.9999)*(.45+.55*S(.25,.45,abs(fract(m.y*170.-T*5.)-.5)))); }
 return vec2(d,sand*(.80+.35*(h1(floor(l*1500.))-.5))*.96);}
void main(){
 vec2 u=((gl_FragCoord.xy+jit)-.5*R)/R.y*2.; float px=1./R.y; vec3 ro=vec3(cam.x,cam.y,0); vec3 rd=normalize(vec3(u.x,u.y-cam.z,2.05)); vec3 c;
 vec4 f=fig(ro,rd,px);
 if(f.w>.995)c=f.rgb; else { if(rd.y>=-.0004){c=sky(rd,0.); vec4 mi=mist(rd,-1.,9.); c=mix(c,mi.rgb,mi.a);} else {
  float t=-ro.y/rd.y; vec3 p=ro+rd*t; vec2 q=p.xz; vec2 g=vec2(0); float w=s*1.; float dt=1./(1.+t*t*.0012);
  for(int i=0;i<9;i++){float fi=float(i),a=fi*2.4+.6,k=1.6*pow(1.52,fi);vec2 v=vec2(cos(a),sin(a));float fd=exp(-k*t*t*px*.35); g+=v*cos(dot(v,q)*k+sqrt(k*3.)*w+fi*4.+2.*ns(q*.4+fi))*.0046*fd;}
  float wp=S(.42,.75,fbm(q*vec2(.22,.10)+vec2(s*.02,0),4)); g*=(.45+1.6*wp)*mix(1.,.34,S(-3.,-12.,el)); 
  // the water still trembles where someone stands
  for(int i=0;i<3;i++){vec2 fp=i==0?J[4].xz:i==1?J[6].xz:D[0].xz; vec2 r=q-fp; float l=length(r)+.001; g+=r/l*sin(l*34.)*sin(s*5.)*.02*exp(-l*3.4)*(i==2?.35:seen(0.));}
  vec3 n=normalize(vec3(-g.x,1.,-g.y)); vec3 rr=reflect(rd,n); rr.y=abs(rr.y); vec3 re=sky(rr,1.); vec4 rf=fig(p+vec3(0,.002,0),rr,px*1.5); re=mix(re,rf.rgb*.85,rf.w); re+=glow(p,rr,.8);
  float F=mix(.42,1.,pow(1.-max(dot(-rd,n),0.),2.6)); vec3 am=key(vec3(.34,.27,.24),vec3(.24,.15,.16),vec3(.08,.05,.09),vec3(.016,.018,.04),vec3(.005,.008,.018));
  float rp=sin(q.y*26.+3.5*fbm(q*2.2,3)*3.+q.x*3.); vec3 sand=am*vec3(.55,.44,.36)*(.55+.28*rp+.3*fbm(q*30.,3)); vec3 L=J[11]-p; sand+=vec3(1.,.5,.17)*.05*(.7+.4*rp)/(dot(L,L)+.12)*S(8.,-3.,el)*lamp();
  c=mix(sand,re,F); c=mix(c,sky(normalize(vec3(rd.x,.004,rd.z)),1.),S(60.,900.,t)*.75);
  vec4 mi=mist(rd,t,9.); c=mix(c,mi.rgb,mi.a);
 }
 c=mix(c,f.rgb,f.w); }
 c+=glow(ro,rd,1.); 
 vec2 v=gl_FragCoord.xy/R; c*=1.-.33*pow(length((v-.5)*vec2(1.,1.1))*1.35,3.);
 vec4 tx=texture(txt,vec2(v.x,1.-v.y)); float ta=tx.r*cap.x+tx.g*cap.y;
 float au=0.; if(clk>0.){ vec2 k=vec2((v.x-.5)*R.x/R.y,1.-v.y-.426); vec2 q=hourglass(k,hgT); ta=max(ta,q.x*clk); au=q.y*clk; }
 c*=mix(1.,.985,0.); c=c*1.12; c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14); c=clamp(c,0.,1.); c=mix(c,vec3(1.,.965,.90),ta*.94); c=mix(c,vec3(1.,.66,.27),au); // sand the colour of the lamp that has just gone out
 o=vec4(c,1);} // display-linear
