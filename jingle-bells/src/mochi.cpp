#include "studio.h"
#include "bottles.h"
struct Hit{float t;int band,n;};
vector<Hit> music;
struct Turn{float start,stop;int who,gag;};
vector<Turn> turns;
const int cream=0xffefc4,red=0xf63754,pink=0xff8096,coral=0xff5961,yellow=0xffc332,
 aqua=0x46dfce,mint=0x85efd0,ink=0x301730,navy=0x23224a,purple=0x6b4ab5,gold=0xffaf26,
 white=0xfffbec,green=0x39c260,blue=0x2495b5;
const int rainbow[]={0xff5777,0xffad25,0x55dbb9,0x59bcff,0xc387ff};
const V places[]={{-1.85f,1.63f,.02f},{0,0,3.29f},{1.85f,1.63f,.02f}};
const float BAR=1.2f, BEAT=.3f;   // 200 bpm, 36 and 9 frames
float wrap(float t,float len=18.f){return t-floorf(t/len)*len;}

struct Show:Studio{
 V pos[3]={places[0],places[1],places[2]};
 V seat(int b)const{return pos[b]-Z*(b==2?.663f:b==0?.255f:.164f)+Y*(b==1?.23f:0);}
 const vector<Hit>* score=&music;
 bool probe=false,probing=false;
 float t,beat,kick,boom;
 // film: seconds on screen. t: the story, which skips 21.6 to 26.4. air: idle motion, unbroken.
 float film=0,air=0;
 static constexpr float LENGTH=55.2f;
 void clock(float f){film=f;t=f<21.5999f?f:f+4.8f;air=f*60/LENGTH;}
 // Screen seconds since a story moment, across the gap as well.
 float ago(float s)const{return film-(s>26.39f?s-4.8f:s);}
 bool verse()const{return t>=28.799f&&t<38.399f;}
 // One bar of bells before the first line, already on the singer.
 bool pickup()const{return t>=27.599f&&t<28.799f;}
 // Five bottles, do re mi fa sol. The row leans left to leave the bell its air.
 V bottleAt(int j)const{float x=(j-2)*.62f-.12f;return pos[1]+V{x,0,1.279f-.052f*sq(x)};}
 float since(int band,int id=-1){
    float d=65;for(auto a:*score)if(a.band==band&&(id<0||id==a.n)){float g=ago(a.t);d=min(d,g>=-1e-5f?max(0.f,g):65.f);}return d;
 }
 float pulse(int b,int id=-1,float len=.16f){return expf(-since(b,id)/len);}
 void stick(V a,V b,float r,int c,int m=PLASTIC){tube(a,b,r,c,m,true);}
 void star(V p,float r,int c,float roll=0,bool four=false){
    // Tiny faceted five-point lights, also on the instruments.
    if(r<.0006f)return;
    auto corner=[&](int j){return p+Y.rot(roll+j*PI*.2f)*(r*(j%2?.498f:1.f));};
    for(int j=0;j<10;j++){
       V a=corner(j),b=corner(j+1),q=p+Z*r*.26f;
       V n=(a-q).cross(b-q).unit();
       tri(proj(a,n),proj(b,n),proj(q,n),rgb(c),four?GLOW:PLASTIC);
    }
 }
 #include "performance.h"
 #include "winter.h"
 #include "beak.h"
 #include "bell.h"
 // Acting table. Eyes: 0 open, 1 smiling, 2 squeezed, 3 wide, 4 put out.
 // Mouth: 0 smile, 1 oh, 2 grin, 3 frown, 4 flat. gx, gy steer the eyes. Nobody has brows: the mouth does it.
 struct Look{float a,b;int who,eyes;float gx,gy;int mouth;};
 Look look(int b)const{
   static const Look cues[]={
     {0,.60f,1,0,.35f,.1f,2},      {.63f,1.18f,1,3,.9f,-.2f,1}, {1.18f,2.55f,1,4,.45f,.1f,3},
     // Plays the whole first line still put out, with a dry look at the bell. No smile until the camera is away.
     {2.55f,3.45f,1,4,0,-.25f,4},  {3.45f,4.22f,1,4,1.f,0,4},   {4.22f,7.60f,1,4,.1f,-.1f,4},
           {6.15f,6.70f,0,1,0,0,2},     {8.55f,8.85f,2,2,0,0,0},
     {10.80f,11.40f,1,0,.6f,0,2},  {11.43f,12.0f,1,4,.9f,-.2f,3},
     {20.4f,20.97f,1,0,.6f,0,2},   {21.0f,21.22f,1,2,0,0,3},    {21.22f,21.62f,1,4,.45f,.1f,3},
     {26.3f,27.29f,1,0,1.f,-.2f,1},
     {27.29f,27.95f,1,3,1.f,-.1f,1},
     {37.40f,37.78f,1,0,.6f,0,2},  {37.78f,38.4f,-1,1,0,0,2},   {46.8f,47.38f,1,0,.6f,0,2},  {47.38f,48.0f,1,1,0,0,2},
     {56.95f,57.62f,-1,1,0,0,2},   {57.62f,58.55f,1,1,0,0,0},   {58.55f,59.25f,1,0,.9f,-.2f,0},
     {59.25f,60.1f,1,0,.35f,.1f,2}};
   for(auto &c:cues)if(t>=c.a&&t<c.b&&(c.who<0||c.who==b))return c;
   return {0,0,b,0,0,0,-1};
 }
 // The band sings the verse itself.
 float vowelOf(int b)const{
   if(!verse())return 0;
   const int line=b==1?7:b==2?8:9;
   float v=0;
   for(auto &n:*score)if(n.band==line){
     float a=t-n.t;if(a<-.06f||a>1.1f)continue;
     float hold=1.05f;                    // sing until the next syllable
     for(auto &m:*score)if(m.band==line&&m.t>n.t+.01f)hold=min(hold,m.t-n.t);
     float full=1-.45f*smooth((a-.13f)/.24f);
     v=max(v,smooth((a+.06f)/.08f)*full*(1-smooth((a-hold+.17f)/.13f)));
   }
   return v;
 }
 // Body and arms are one piece of dough: a smooth union, meshed as one surface
 // around each arm, so there is no seam at the shoulder. The melt fades along the
 // arm and the paw stays free, even when it rests against the belly.
 struct Dough{
   struct Arm{V a,z;};
   const Show &o;V c,s;float roll,yaw;Arm arm[2];
   static constexpr float thin=.149f,paw=.228f;
   static float mixf(float a,float b,float u){return a+(b-a)*u;}
   static float limit(float x,float a,float b){return x<a?a:x>b?b:x;}
   float level(V p)const{
     V q=(p-c).yaw(-yaw).rot(-roll);float h=limit(q.y/s.y,-.97f,.97f);
     return sqrtf(q.x*q.x/(s.x*s.x)+q.z*q.z/(s.z*s.z))/max(.05f,o.radial(h))-1;
   }
   float body(V p)const{                          // near enough to a distance at the flanks
     const float e=.006f;float f=level(p);
     V g=V{level(p+X*e)-f,level(p+Y*e)-f,level(p+Z*e)-f}*(1/e);
     return f/max(.35f,g.len());
   }
   // A straight stick and a round paw, only pressed together at the joints.
   float reach(const Arm &m,V p,float &x)const{
     V d=m.z-m.a;float len=d.len(),u=limit((p-m.a).dot(d)/(len*len),0,1);x=u*len/.40f;
     float rod=(p-m.a-d*u).len()-thin,ball=(p-m.z).len()-paw,w=.13f,h=max(0.f,w-abs(rod-ball))/w;
     return min(rod,ball)-h*h*w*.25f;
   }
   static float melt(float v){v=limit(v,0,1);v=v*v*(3-2*v);return mixf(.17f,.075f,v);}
   float field(V p,int only=-1)const{
     float f=body(p);
     for(int k=0;k<2;k++)if(only<0||only==k){
       float x,d=reach(arm[k],p,x),w=melt(x),h=max(0.f,w-abs(f-d))/w;
       f=min(f,d)-h*h*w*.25f;
     }
     return f;
   }
 };
 void doughy(const Dough &m,int color){
   auto r=[&](float u){return radial(sinf(u));};
   grid(132,84,[&](float u,int j){
     float a=PI*(j/84.f-.5f),h=sinf(a),k=r(a);
     float dr=(r(min(PI*.5f,a+.001f))-r(max(-PI*.5f,a-.001f)))*500,dy=max(.001f,cosf(a));
     V p=m.c+V{cosf(u)*m.s.x*k,h*m.s.y,sinf(u)*m.s.z*k}.rot(m.roll).yaw(m.yaw);
     V n=V{cosf(u)*dy/m.s.x,-dr/m.s.y,sinf(u)*dy/m.s.z}.unit().rot(m.roll).yaw(m.yaw);
     float x,near=9;
     if(abs(h)<.93f)for(auto &arm:m.arm)near=min(near,m.reach(arm,p,x)-Dough::melt(x));
     if(near<0)p=p-n*.05f;                        // the arm's own mesh takes over here
     return proj(p,n);
   },color,SKIN);
   for(auto &arm:m.arm)melted(m,arm,color);
 }
 // Marching tetrahedra on the common field, only in the thin band that holds the surface.
 void melted(const Dough &m,const Dough::Arm &arm,int color){
   const float px=focal/max(.1f,(eye-arm.a).dot(back)),cell=clamp(9.f/px,.030f,.060f);
   V lo,hi;{
     auto low=[](V a,V b){return V{min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};};
     auto high=[](V a,V b){return V{max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};};
     lo=low(arm.a-W*.66f,arm.z-W*.36f);hi=high(arm.a+W*.66f,arm.z+W*.36f);
   }
   const int B=4;auto count=[&](float d){return ((int)(d/cell)/B+1)*B;};
   const int nx=count(hi.x-lo.x),ny=count(hi.y-lo.y),nz=count(hi.z-lo.z),sx=nx+3,sy=ny+3,sz=nz+3;
   static thread_local vector<float> val;val.assign((size_t)sx*sy*sz,1e9f);
   auto at=[&](int i,int j,int k){return lo+V{(float)i,(float)j,(float)k}*cell;};
   auto f=[&](int i,int j,int k){float &v=val[((size_t)(k+1)*sy+j+1)*sx+i+1];if(v>1e8f)v=m.field(at(i,j,k));return v;};
   const V rgbc=rgb(color);
   struct Corner{V p,n;float f;};
   for(int K=0;K<nz;K+=B)for(int J=0;J<ny;J+=B)for(int I=0;I<nx;I+=B){
     if(abs(m.field(lo+V{I+B*.5f,J+B*.5f,K+B*.5f}*cell))>cell*B*1.5f)continue;
     for(int k=K;k<K+B;k++)for(int j=J;j<J+B;j++)for(int i=I;i<I+B;i++){
       int in=0;for(int q=0;q<8;q++)in+=f(i+(q&1),j+(q>>1&1),k+(q>>2))<0;
       if(in==0||in==8)continue;
       float x,d=m.reach(arm,at(i,j,k)+W*(cell*.5f),x);
       if(d>Dough::melt(x)+.13f)continue;
       Corner c[8];
       for(int q=0;q<8;q++){
         int a=i+(q&1),b=j+(q>>1&1),e=k+(q>>2);
         c[q]={at(a,b,e),V{f(a+1,b,e)-f(a-1,b,e),f(a,b+1,e)-f(a,b-1,e),f(a,b,e+1)-f(a,b,e-1)},f(a,b,e)};
       }
       static const int tet[6][4]={{0,1,3,7},{0,3,2,7},{0,2,6,7},{0,6,4,7},{0,4,5,7},{0,5,1,7}};
       for(auto &t4:tet){
         int A[4],na=0,O[4],no=0;for(int q:t4)if(c[q].f<0)A[na++]=q;else O[no++]=q;
         if(!na||!no)continue;
         auto cut=[&](int a,int b){float u=c[a].f/(c[a].f-c[b].f);return proj(mix(c[a].p,c[b].p,u),mix(c[a].n,c[b].n,u).unit());};
         auto put=[&](Vertex a,Vertex b,Vertex e){tri(a,b,e,rgbc,SKIN);};
         if(na==1)put(cut(A[0],O[0]),cut(A[0],O[1]),cut(A[0],O[2]));
         else if(na==3)put(cut(A[0],O[0]),cut(A[1],O[0]),cut(A[2],O[0]));
         else{Vertex a=cut(A[0],O[0]),b=cut(A[0],O[1]),e=cut(A[1],O[1]),g=cut(A[1],O[0]);put(a,b,e);put(a,e,g);}
       }
     }
   }
 }
 void face(int b,V c,V s,float roll,float yaw){
   auto loc=[&](float x,float y,float z=0.f){
     y+=(b==2?.171f:b==0?.221f:.252f);float a=x/s.x,h=y/s.y;
     float d=s.z*sqrtf(max(0.f,sq(radial(h))-a*a));
     return c+V{x,y,d+z}.rot(roll).yaw(yaw);
   };
   auto ob=[&](float x,float y,float z,V r,int col,int m,float a=0){
      egg(loc(x,y,z),r,col,m,roll+a,yaw+x*.41f);
   };
   Look l=look(b);
   float vowel=vowelOf(b);
   float blink=smooth((.083f-abs(remainderf(t+.7f*b+.5f,3.75f)))/.055f);
   if(l.eyes==3)blink=0;
   if(t>=1.18f&&t<2.4f&&b==1)blink=max(bump((t-1.52f)/.045f),bump((t-1.71f)/.045f));
   for(int side:{-1,1}){
     float x=side*s.x*.378f+.075f*l.gx,y=s.y*.065f+.05f*l.gy;
     ob(side*s.x*.61f,-s.y*.14f,-.007f,V{.158f,.108f,.046f},0xff8595,BLUSH);
     if(l.eyes==1)arcEye(loc(x,y,.04f),1.26f,roll);
     else if(l.eyes==2){
       V mid=loc(x-side*.08f,y,.032);
       for(int a:{-1,1})stick(mid,loc(x+side*.083f,y+a*.081f,.027),.0265f,dot,VELVET);
     }else if(blink>.62f)shutEye(loc(x,y,.030f),1.26f,roll);
     else{
       // Plain dark ovals. Size and place do the acting.
       float r=l.eyes==3?.112f:.098f,h=r*1.16f*(1-.86f*blink);
       ob(x,y,.010,{r,h,.060},dot,VELVET);
       if(blink<.45f)ball(loc(x-r*.27f,y+r*.36f,.066f),r*.21f,white,GLINT);   // one small light keeps them alive
     }
   }
   if(b==2){
     float a=.20f*pulse(b)+.95f*vowel+(l.mouth==2?.75f:0);
     beak(loc(0,-.085f,.020f),.172f,min(a,1.f),roll,yaw,0xffa53a,0xff8433);
   }else if(l.mouth==2){
     laugh(loc(.03f*l.gx,-.085f,.030f),1.35f,roll,.8f);
   }else if(l.mouth==1){
     ob(.03f*l.gx,-.112f,.019f,{.071f,.085f,.033f},ink,INK);
     ob(.03f*l.gx,-.150f,.044f,{.040f,.030f,.012f},0xff8c9c,SATIN);
   }else if(l.mouth==3){
     auto lip=[&](int k){return loc(.03f*l.gx+k*.021f,-.105f-.0062f*k*k,.022f);};
     for(int k=-3;k<3;k++)stick(lip(k),lip(k+1),.029f,dot,VELVET);
   }else if(l.mouth==4){
     auto lip=[&](int k){return loc(.03f*l.gx+k*.022f,-.128f,.020f);};
     for(int k=-3;k<3;k++)stick(lip(k),lip(k+1),.030f,dot,VELVET);
   }else if(vowel>.12f){
     ob(0,-.115f,.018f,{.070f+.062f*vowel,.045f+.105f*vowel,.045f},ink,INK);
     ob(0,-.130f-.050f*vowel,.060f,{.040f+.034f*vowel,.018f+.034f*vowel,.014f},0xff8c9c,SATIN);
   }else{
     for(int k=-5;k<5;k++)stick(loc(k*.033f,-.165f+.0036f*k*k,.018),loc((k+1)*.033f,-.165f+.0036f*(k+1)*(k+1),.018),.031,dot,VELVET);
   }
 }
 void actor(int b){
   V p=seat(b);
   beanAge=since(b);impulse=b==0?1.f:b==1?.51f:.68f;
   float land=0;
   float strike=jiggle(b);
   // Low drum accents carry the weight. Keep the fast cymbal subdivisions in the wrists.
   if(b==2){
       impulse=.065f;beanAge=since(2,0);
       strike=0;
       for(auto ev:*score)if(ev.band==2&&ev.n<2){
           float dt=ago(ev.t);
           if(abs(dt)<.36f)strike+=(ev.n==0?1.f:.32f)*(bump((dt-.038f)/.091f)-.29f*bump((dt-.181f)/.108f));
       }
   }
   // Sway across two beats, dip on every beat. Still while the bell is on stage.
   float dance=1-hush();
   float wave=sinf(PI*t/(2*BEAT)+b*1.7f)*dance,hop=dance*sq(sinf(PI*t/(2*BEAT)));
   if(b==2){
       wave=.81f*sinf(PI*t/BAR+1.17f)*dance;
       hop=.39f*sq(sinf(PI*t/(2*BEAT)+.15f))*dance;
   }
   float cheers=smooth((t-56.98f)/.14f)*(1-smooth((t-57.45f)/.14f));
   float startle=b==1?.8f*bump((t-27.40f)/.07f):0, flinch=b==1?bump((t-21.05f)/.07f)+bump((t-.66f)/.07f)+bump((t-11.46f)/.07f):0;
   float tip2toe=b==1?smooth((t-26.4f)/.24f)*(1-smooth((t-27.30f)/.10f))*(t>26.3f):0;
   float glee=t>57.f&&t<57.6f?sq(sinf(PI*(t-57.f)/BEAT)):0;
   float proud=b==1?smooth((t-59.0f)/.45f)+(t<.61f?1-smooth((t-.44f)/.12f):0):0;
   float own=b==0?.188f:b==1?.089f:.056f;
   float squeeze=own*strike+.16f*land;
   squeeze+=.10f*flinch-.09f*startle-.06f*proud-.05f*glee;
   float h0=b==2?.925f:1.03f,h=h0+.093f*hop-squeeze;
   float r=(b==2?1.10f:1.228f)*sqrtf(h0/h);
   float roll=(b==2?.159f:.094f)*wave-.084f*land;
   roll+=-.17f*tip2toe+.07f*proud+.10f*startle+.05f*flinch;
   float yaw=.126f*wave+(b==0?.04f:-.043f);
   if(b==1)yaw+=.09f*(pulse(1,4)+.6f*pulse(1,3)-.6f*pulse(1,1)-pulse(1,0))+.24f*tip2toe;
   float leap=.34f*startle+.20f*glee;
   if(b==2)leap+=.03f*sq(sinf(PI*t/(2*BEAT)+.15f))*dance;
   if(verse())leap+=.24f*bump((t-38.05f-.03f*b)/.10f);
   if(t>38)leap+=.22f*bump((t-56.52f-.03f*b)/.11f);
   V c=p+V{.105f*wave+.20f*tip2toe-.05f*startle,.173f+h+.081f*hop+leap,0},s={r,h,.922f*sqrtf(h0/h)};
   int color=b==0?mint:b==1?0xffdbce:0xffd347;
   for(int side:{-1,1}){
     // The sole rides the stage. The heel articulates inside the lower body.
     V foot=p+V{.596f*side+.044f*wave,.192f+leap,.451f};
     V heel=c+V{side*.435f*s.x,-.694f*h,.271f*s.z}.rot(roll).yaw(yaw);
     V ankle=mix(foot,heel,.27f);
     int toe=b==2?0xff8627:color;
     tube(ankle,heel,.165f,toe,SOFT,true,.185f);
     egg(foot,{.303,.193,.368},toe,SOFT,side*.081f);
   }
   if(b==1){
     egg(p-Y*.10f,{.98f,.17f,.86f},0xb52a45,SOFT);ring(p-Y*.10f,Y,.93f,.030f,brass);
   }
   Dough dough{*this,c,s,roll,yaw,{}};   // drawn once the arms are placed
   face(b,c,s,roll,yaw);
   V top=c+Y.rot(roll).yaw(yaw)*h;
   float lag=b==2?.022f*strike:.077f*sinf(42*beanAge)*expf(-beanAge*8);
   
   if(b==0){
     for(int side:{-1,1}){
       V a=c+V{side*r*.981f,.044,.023}.rot(roll).yaw(yaw);
       egg(a,{.249,.45,.446},navy,PLASTIC,roll,yaw);
       egg(a+X*(side*.126),{.231,.404,.396},coral,PLASTIC,roll,yaw);
       egg(a+X*(side*.231)+Z*.051,{.162,.26,.263},gold,PLASTIC,roll,yaw);
     }
     for(int j=0;j<24;j++){
       auto band=[&](int k){return c+V{1.31f*r/1.23f*cosf(k*PI/24),1.085f*h*sinf(k*PI/24),-.10}.rot(roll);};
       stick(band(j),band(j+1),.087,red);
     }
     V stem=top+V{-.159f*wave+lag,.37f+lag,-.089f};
     stick(top,stem,.046,green);
     bow(top+V{.004,.137,.211},.11f);
     for(int side:{-1,1})egg(stem+V{side*.201f,.102,.0},{.298,.114,.157},side==1?0x7dd934:0x44cb75,SOFT,side*.44+wave*.21);
   }else if(b==1){
     V berry=top+V{.055f+lag,.18f+lag,.04}.rot(roll);
     egg(berry,{.398,.387,.374},red,PLASTIC,roll);
     for(int j=0;j<5;j++)for(int k=0;k<3;k++){
        float a=(j-2)*.51f+.19f*(k%2),y=(k-1)*.146f,l=sqrtf(1-sq(y/.387f));
        egg(berry+V{.39f*l*sinf(a),y,.375f*l*cosf(a)},{.024,.042,.02},0xffdc87,SATIN,-.24*sinf(a));
     }
     for(int j=0;j<5;j++)egg(berry+V{.155,.323,0}.yaw(tau*j/5),{.242,.077,.111},green,SOFT,-.29,tau*j/5);
     stick(berry+Y*.34,berry+V{.059,.51f,0},.045,0x60ce53);
     wreath(top+V{-.371f,.073f,.08f},.278f);
   }else{
     auto local=[&](V d){return d.rot(roll).yaw(yaw);};
     auto point=[&](float x,float y){
       return c+local(V{x,y,sqrtf(max(0.f,sq(radial(y))-x*x))}*s);
     };
     for(int j=-1;j<=1;j++){
        V comb=top+local({.16f*j+lag,.070f-.037f*abs(j),-.018f});
        egg(comb,{.137,.24,.149},coral,PLASTIC,roll-.38f*j,yaw);
     }
     // Parametric pin on the dumpling. Rotate all five bow pieces in the
     // same tangent plane instead of letting the head slide under them.
     float bx=.433f, by=.753f;
     V tx=(point(bx+.002f,by)-point(bx-.002f,by)).unit();
     V normal=tx.cross(point(bx,by+.002f)-point(bx,by-.002f)).unit();
     V ty=normal.cross(tx);
     V pin=point(bx,by)+normal*.056f;
     auto ribbon=[&](float x,float y,V radii,float angle,int tint){
        V center=pin+tx*x+ty*y;
        V U=tx*cosf(angle)+ty*sinf(angle),B=ty*cosf(angle)-tx*sinf(angle);
        grid(36,18,[&](float u,int j){
           float a=PI*(j/18.f-.5f);
           V l={cosf(u)*cosf(a),sinf(a),sinf(u)*cosf(a)};
           V v=l*radii;
           V n=U*(l.x/radii.x)+B*(l.y/radii.y)+normal*(l.z/radii.z);
           return proj(center+U*v.x+B*v.y+normal*v.z,n.unit());
        },tint,PLASTIC);
     };
     for(int k:{-1,1}){
       ribbon(.084f*k,-.093f,{.055f,.119f,.041f},k*.61f,red);
       ribbon(.129f*k,.033f,{.148f,.106f,.076f},k*.34f,berryRed);
     }
     ball(pin+normal*.051f,.091f,0xff4354,PLASTIC);
   }
   for(int side:{-1,1}){
     V shoulder=c+V{side*r*.82f,-.29,.415};
     V rest=pos[b]+V{side*1.388f,(b==1?1.48f:1.68f)+.109f*wave+leap,.81f},tip=rest;
     // At rest the bell-side mallet waits over the bottles. Near the bell it reads as a blow.
     if(b==1&&side==1)rest=rest+V{-.36f,-.03f,.36f};
     if(b==1&&side==1)rest=rest+V{-.05f,1.42f,.0f}*cheers;   // straight up, clear of face and bell
     else{rest.y+=.62f*cheers;rest.x+=side*.10f*cheers;}tip=rest;
     float strength=0,prev=10,next=10;V lastPoint{},nextPoint{};
     int hand=0;
     for(auto ev:*score)if(ev.band==b||(b==1&&(ev.band==17||(ev.band==18&&ev.n==0)))){
       int n=ev.n;
       bool gold=ev.band>=17;
       int who=gold?1:b==2?(n==0?-1:1):b==1?(n<2?-1:n>2?1:(hand++%2?1:-1)):n<1?-1:n>1?1:(hand++%2?1:-1);
       if(who!=side)continue;
       float dt=ago(ev.t);
       float weight=smooth(1-abs(dt)/(dt>0?.175f:.205f));
       if(abs(dt)>.37f)continue;
       V target;
       if(b==0)target=pos[b]+V{(n-1)*1.001f,1.143f-.119f*pulse(0,n),1.21f};
       if(b==1)target=bottleAt(n)+V{0,1.313f,-.121f};
       if(b==2)target=pos[b]+(n>=2?V{1.262f,1.456f,1.065f}:V{n==0?-.636f:.636f,n==0?.807f:.956f,1.175f});
       if(gold&&probe&&abs(dt)<.001f)probing=true;
       if(gold)target=bellAt()+V{-(BELL+.011f),.16f,.36f};
       if(dt>=0&&dt<prev){prev=dt;lastPoint=target;}
       if(dt<0&&-dt<next){next=-dt;nextPoint=target;}
       if(weight>strength){
          strength=weight;
          tip=mix(rest,target,weight)+Y*((b==1?.064f:.154f)*sinf(weight*PI));
       }
     }
     if(prev+next<.37f){
       float u=prev/(prev+next);
       tip=mix(lastPoint,nextPoint,smooth(u))+Y*((b==1?.044f+.096f*(prev+next):.18f+.76f*(prev+next))*sinf(PI*u));
       strength=1-.36f*sinf(PI*u);
     }
     // The grand swing. Mallet held high over the shoulder, then all the way in.
     if(b==1&&side==1){
        float up=smooth((t-58.95f)/.62f)+(t<.61f?1-smooth((t-.36f)/.235f):0);
        up=max(up,smooth((t-46.86f)/.30f)*(1-smooth((t-47.18f)/.215f)));
        up=max(up,.8f*smooth((t-10.95f)/.25f)*(1-smooth((t-11.18f)/.215f)));
        up=max(up,.8f*smooth((t-56.62f)/.18f)*(1-smooth((t-56.80f)/.195f)));
        up=max(up,.8f*smooth((t-37.32f)/.20f)*(1-smooth((t-37.58f)/.215f)));
        V high=pos[1]+V{1.02f,3.02f+.03f*sinf(LOOP*60*air),1.12f};
        tip=mix(tip,high,up);strength=max(strength,up);
     }
     V handp=mix(shoulder,tip,.407f)+V{side*.18f,.059,.162};
     if(b==1){
        // Aim at the far edge of the rolled lip. Solve back to the palm with a
        // rigid shaft and rotate the wrist as it sweeps from outside to centre.
        float toward=sat(1.f-abs(tip.x)/1.389f);
        float out=-.125f+1.066f*(1-sq(1-toward));
        float up=-.039f-.248f*smooth((tip.y-pos[1].y-leap-1.276f)/.234f);
        // Overhead the shaft swings upright, on the bell it comes in from the side.
        float over=side>0?smooth((tip.y-pos[1].y-1.95f)/.8f):0;
        float reach=side>0?smooth((tip.x-1.30f)/.25f)*(1-over):0;
        V shaft={side*out,up,-sqrtf(1-out*out-up*up)};
        shaft=mix(mix(shaft,V{-.62f,-.34f,-.55f},reach),V{.30f,-.90f,-.25f},over).unit();
        handp=tip+shaft*.783f;
     }
     if(b==2&&side==1){
        // Arc over the inside edge rather than through the cymbal post.
        float over=smooth((tip.x-p.x-.795f)/.436f);
        handp.x-=.298f*over;
        handp.y+=(pos[2].y+1.487f-handp.y)*over;
        handp.z-=.143f*over;
     }
     if(b==1&&side==1){
        // The bell swings. The hand gives way to it, and so does the mallet unless
        // it is busy striking. The shaft keeps its length.
        const V m=bellCentre();
        auto away=[&](V q,float r,float air){
           V d=q-m;float over=BELL*1.045f+r+air-d.len();
           return V{d.x,.35f*d.y,d.z}.unit()*(.5f*(over+sqrtf(over*over+.0009f)));
        };
        for(int k=0;k<8;k++){
           V push=away(handp,.228f,.015f);
           handp=handp+push;tip=tip+(push+away(tip,.114f,.015f))*(1-strength);
           handp=tip+(handp-tip).unit()*.783f;
        }
     }
     if(probing&&side==1){
        // The swing starts at zero on the blow, so the shell is still at rest.
        V d=tip-bellAt();float shellGap=d.len()-BELL-.114f;
        printf("mallet to bell, frame %d  %.4f units\n",(int)lroundf(t*30),fabsf(shellGap));probing=false;
     }
     if(probe&&b==1&&side==1){   // air between the bell and the hand, the mallet head and the arm
        V m=bellCentre();auto gap=[&](V a,V z,float r){V d=z-a;float u=d.dot(d)>1e-9f?sat((m-a).dot(d)/d.dot(d)):0;return (a+d*u-m).len()-BELL*1.045f-r;};
        printf("air %d %.4f %.4f %.4f\n",(int)lroundf(film*30),gap(handp,handp,.228f),gap(tip,tip,.114f),gap(shoulder,handp,.149f));
     }
     dough.arm[side>0]={shoulder,handp};
     stick(handp,tip,b==2?.035:.048,b==2?0xffba65:0xf39a53);
     if(b==0){
       egg(tip,{.366,.069,.324},yellow,PLASTIC,side*(1-strength)*.62);
       egg(tip+Y*.052,{.269,.049,.239},coral,PLASTIC,side*(1-strength)*.62);
     }else ball(tip,b==1?.114:.079,b==1?coral:cream,PLASTIC);
   }
   doughy(dough,color);
 }
 void ping(V p,float age,int col){
   float u=age/.39f;
   if(u>=1)return;
   for(int k=0;k<5;k++){
     float a=(k-2)*.71f;
     V dir={sinf(a),cosf(a),.37};
     stick(p+dir*(.16f+u*.6f),p+dir*(.3f+u*.46f),.029f*(1-u)+.002f,col,GLOW);
   }
 }
 void pipes(){
   for(int j=0;j<3;j++){
    float hit=pulse(0,j),d=since(0,j),h=1.013f-.11f*hit;
    V p=pos[0]+V{(j-1)*1.001f,0,1.21f};
    int col=j==1?0xb63142:j==0?0x198671:0xc04a39;
    // Corrugated rubber bends through 90 degrees into flared bells.
    // Mi flat, la flat, si flat: the air column is as long as the note is low.
    static const float column[]={1.f,.7492f,.6674f};
    float R=.364f,L=1.385f*column[j]-(1.013f-.819f)-R*PI*.5f;
    shadows.push_back({p+Z*.29,.92,.65});V base=p+Y*.819,elbow=base+Z*R;
    tube(base,p+Y*h,.306,col,PLASTIC);
    for(int i=0;i<6;i++)ring(base+Y*((h-.819f)*i/6),Y,.302,.039,col);
    ring(p+Y*h,Y,.317,.058,cream);disc(p+Y*h,Y,.273,navy);
    auto path=[&](float a){return elbow-Y*(R*sinf(a))-Z*(R*cosf(a));};
    for(int k=0;k<12;k++){
      V a=path(PI*k/24),b=path(PI*(k+1)/24);
      tube(a,b,.313,col,PLASTIC);ring(a,b-a,.306,.037,col);
    }
    V q=path(PI/2),lip=q+Z*(L+.103f*sinf(31*d)*hit);
    tube(q,lip,.321,col,PLASTIC,false,.388);
    ring(lip,Z,.376f+.026f*hit,.066,col);ring(lip+Z*.037,Z,.339,.028,yellow);
    disc(lip,Z,.342,0x180e30,VELVET);
    for(int k=1;k<4;k++)ring(lip+Z*.006,Z,k*.083,.019,k==3?0x55215c:0x381a4a);
    if(d<.29){
      float u=d/.29;ring(lip+Z*(u*.54f+.07f),Z,.27f+u*.41f,.032f*(1-u)+.003f,0xffe765,GLOW);
    }
    ping(p+Y*h,d,cream);
   }
 }
 void bottles(){
   for(int j=0;j<5;j++){
     float d=since(1,j),hit=pulse(1,j,.115),liquid=fillDepth[j];
     V p=bottleAt(j);
     shadows.push_back({p+V{.083,0,-.057},.54,.65});
     const int paint[]={0xed2942,0xe99224,0x00885b,0x2a7fc4,0x8a56c2};int col=paint[j];
     // A small tilt about the centre conserves the metered dose throughout the strike.
     float slope=.071f*sinf(38*d)*hit;
     V surface=p+Y*(liquid+.05f), normal=V{-slope,1,0}.unit();
     grid(64,1,[&](float a,int top){
       V n={cosf(a),0,sinf(a)};
       return proj(p+Y*(.05f+top*(liquid+slope*n.x*innerRadius))+n*innerRadius,n);
     },0x56222a,PLASTIC);
     disc(surface,normal,innerRadius,0x823b26,SATIN);
     ring(p+Y*.055,Y,.208,.035,0x9f4e22);
     ring(surface,normal,innerRadius-.008f,.009f,0xe08f40);
     for(int k=0;k<17;k++){
       float y=fmodf(rnd(k+j*21)+t*.5f,1.f)*(liquid-.052f);
       ball(p+V{.221f,.071f+y,0}.yaw(-PI*rnd(k+j*302)),.009f+.01f*rnd(k+j*11),0xffc56d,PLASTIC);
     }
     // Blown glass, a rolled lip and a color-coded paper collar.
     tube(p+Y*.05,p+Y*.80,.258,0x98f4ea,GLASS);
     ring(p+Y*.05,Y,.221,.04,0x98e0e0,GLASS);
     tube(p+Y*.798,p+Y*.889,.258,0x97e4dd,GLASS,false,.131);
     tube(p+Y*.889,p+Y*1.162,.131,0x9bebdf,GLASS,false,.119);
     ring(p+Y*1.162,Y,.121,.037,0xd6f8ea,GLASS);
     ring(p+Y*1.163,Y,.127,.014,0xfff2c9,PLASTIC);
     tube(p+Y*.099,p+Y*.267,.265,col,PLASTIC);
     ring(p+Y*.10,Y,.263,.011,cream);ring(p+Y*.268,Y,.263,.011,cream);
     star(p+V{0,.184,.273},.078,0xfff7d5,.055);
     if(d<.201f){
       float u=d/.201f;
       ring(p+Y*(1.18f+.113f*u),Y,.11f+.14f*u,.013f*(1-u)+.001f,cream,GLOW);
     }
     ring(p+Y*.983,Y,.13,.023,col);
     bow(p+V{0,.973,.139},.069);
     if(d<.19)bulb(p+V{0,.184,.295},.043f*(1-d/.19f));
     ping(p+Y*1.163,d,cream);
     if(d<.52)for(int k=0;k<4;k++){
       float a=d/.52;
       V q=p+V{(.16f*k-.28f)*a,1.23f+a*(1.13f+.14f*k)-1.22f*a*a,.23f*a};
       ball(q,(.058f+k*.012f)*(1-a)+.006,col,BUBBLE);
     }
   }
 }
 float plateSwing(){
    return .128f*sinf(since(2,2)*48)*pulse(2,2,.083f);
 }
 void drums(){
   for(int j=0;j<2;j++){
    float d=since(2,j),ht=(j?.909f:.76f)-.049f*pulse(2,j);
    V p=pos[2]+V{j?.636f:-.636f,0,1.175};
    shadows.push_back({p,.94,.66});drum(p,.55,ht,j?0x397c83:0xba4344,SILVER);
    for(int k:{0,1,2,3,4}) ring(p+Y*(.069f+k*(ht-.14f)/4),Y,.55,.017,0xe2b878,SILVER);
    for(int k=0;k<10;k++){
      V a=p+V{.55,0,0}.yaw(k*tau/10);
      tube(a+Y*.06,a+Y*(ht-.04),.031,gold,PLASTIC);
    }
    disc(p+Z*.56f+Y*(ht*.5f),Z,.239,j?0x1b4788:0xaa2345,PLASTIC);
    ring(p+Z*.569f+Y*(ht*.5f),Z,.226,.023,gold);
    star(p+Z*.59f+Y*(ht*.5f),.127,cream,.08);
    disc(p+Y*(ht+.018),Y,.55,cream);ring(p+Y*ht,Y,.534,.039,0xf3d597,SILVER);
    ping(p+Y*ht,d,cream);
   }
   V q=pos[2]+V{1.61,0,.929};stick(q,q+Y*1.49,.041,navy);
   egg(q+Y*1.335,{.534,.059,.534},yellow,SILVER,plateSwing());
   egg(q+Y*1.39,{.142,.072,.142},gold,SILVER);
   ping(q+V{-.348f,1.383f,.136f},since(2,2),yellow);
 }

 #include "onetake.h"
 void render(float at){
   clock(at);beat=t/BEAT;kick=pulse(2,0,.084);boom=pulse(0,-1,.068);
   for(int b=0;b<3;b++)pos[b]=places[b];
   treeRoot.z=-6.89f;solo=-1;
   start(camera());lightBeat=kick;festive=opening();
   // One place, one lens. Everything is always there.
   night();tree();ground();
   for(int b=0;b<3;b++){
      baseplate(b);actor(b);
      if(b==0)pipes();else if(b==1){bottles();goldenBell();}else drums();
   }
   flurry();finish();
 }
};
#include <mutex>
#include <condition_variable>
// mochi WIDTH FIRST END WORKERS [PREFIX]   renders at 2x and box filters.
// With a prefix it writes PPM stills, otherwise raw rgb24 frames in order on stdout.
int main(int argc,char** argv){
 if(argc<5){fprintf(stderr,"usage: mochi width first end workers [still prefix]\n");return 1;}
 int W=atoi(argv[1]),H=W*16/9;width=2*W;height=2*H;
 int begin=atoi(argv[2]),end=atoi(argv[3]),workers=atoi(argv[4]);
 string prefix=argc>5?argv[5]:"";bool probe=prefix=="--contacts";
 if(prefix=="--moves"){Show s;int total=0;for(int j=begin;j<end;j++){int n=s.exposures(j);total+=n;printf("%d %d\n",j,n);}printf("total %d\n",total);return 0;}
 if(prefix=="--marks"){   // where the bell and the tree star sit in the picture, for the captions
   ifstream f("build/notes.txt");Hit a;while(f>>a.t>>a.band>>a.n)music.push_back(a);
   Show s;for(int j=begin;j<end;j++)s.marksAt(j);return 0;
 }
 ifstream f("build/notes.txt");Hit a;
 while(f>>a.t>>a.band>>a.n){music.push_back(a);}
 if(music.empty())return 2;
 ifstream cues("build/turns.txt");Turn item;
 while(cues>>item.start>>item.stop>>item.who>>item.gag)turns.push_back(item);
 if(turns.empty())return 3;
 atomic<int> next{begin};int turn=begin;bool failed=false;
 mutex lock;condition_variable ready;vector<thread> pool;
 for(int k=0;k<workers;k++)pool.emplace_back([&]{
   Show s;s.probe=probe;vector<unsigned char> small(W*H*3);
   for(int j=next++;j<end;j=next++){
     if(probe){s.render(j/30.f);continue;}
     // Fast camera moves are averaged over the shutter. It opens on the frame:
     // players snap on the beat, and before and after must not share an exposure.
     const int n=s.exposures(j);
     vector<unsigned> sum(n>1?s.out.size():0);
     for(int e=0;e<n;e++){
       s.render(j/30.f+(n>1?(e+.02f)/n/120.f:0.f));
       if(n>1)for(size_t i=0;i<sum.size();i++)sum[i]+=s.out[i];
     }
     if(n>1)for(size_t i=0;i<sum.size();i++)s.out[i]=(sum[i]+n/2)/n;
     for(int y=0;y<H;y++)for(int x=0;x<W;x++)for(int c=0;c<3;c++){
       int i=(2*y*s.w+2*x)*3+c;
       small[(y*W+x)*3+c]=(s.out[i]+s.out[i+3]+s.out[i+s.w*3]+s.out[i+s.w*3+3]+2)/4;
     }
     if(!prefix.empty()){
       char tail[16];snprintf(tail,sizeof(tail),"%04d.ppm",j);
       FILE *fp=fopen((prefix+tail).c_str(),"wb");if(!fp){failed=true;return;}
       fprintf(fp,"P6\n%d %d\n255\n",W,H);fwrite(small.data(),1,small.size(),fp);fclose(fp);
     }else{
       unique_lock<mutex> hold(lock);ready.wait(hold,[&]{return turn==j;});
       if(fwrite(small.data(),1,small.size(),stdout)!=small.size())failed=true;
       turn++;ready.notify_all();
     }
   }
 });
 for(auto &th:pool)th.join();
 return failed||fflush(stdout)?4:0;
}
