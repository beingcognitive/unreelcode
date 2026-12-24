// The golden sleigh bell on its candy cane, and who has been sleeping in it.
static constexpr float BELL=.70f,TAU=6.2831853f;
bool bellShot()const{
   return t<2.399f||(t>=10.799f&&t<11.999f)||(t>=20.699f&&t<27.599f)||(t>=46.799f&&t<47.999f)||(t>=51.599f&&t<52.799f)||t>=57.599f;
}
// The band holds its breath for the bell, easing in and out of the pause.
float hush()const{
   auto over=[&](float a,float b){return smooth((t-a+.25f)/.35f)*(1-smooth((t-b)/.40f));};
   return max({1-smooth((t-2.4f)/.40f),over(11.1f,11.9f),over(20.8f,28.1f),over(47.0f,47.7f),smooth((t-57.45f)/.4f)});
}
float bellSwing()const{
   float a=0;
   for(auto &e:*score){
      float d=ago(e.t);
      if((e.band!=17&&e.band!=18)||d<0||d>3)continue;
      float push=e.band==17?(e.n==0?.17f:.045f):(e.n==0?.40f:.15f*(lroundf(e.t/BEAT)%2?1:-1));
      a+=push*sinf(TAU*1.75f*d)*expf(-(e.band==17?3.4f:e.n==0?1.7f:3.0f)*d);
   }
   return a;
}
V bellAt()const{
   return pos[1]+V{2.12f,1.66f,.80f};
}
// 0 shut, 1 thrown back.
float bellLid()const{
   float a=t-27.3f;
   if(a<0)return 0;
   return smooth(a/.17f)*(1+.16f*sinf(26*a)*expf(-7*a))*(1-smooth((t-58.62f)/.16f));
}
// Somebody hits the house. Seconds since the last real blow, or 9.
float blow()const{
   float d=9;for(auto &e:*score)if(e.band==18&&e.n==0){float g=ago(e.t);if(g>=-1e-4f)d=min(d,max(0.f,g));}
   return d;
}
static float hop(float d,float from,float length){float u=(d-from)/length;return u>0&&u<1?4*u*(1-u):0;}
// The clapper. Asleep, one yawn, awake for the rest of the song, one yawn, asleep.
void clapper(V p,float r,float lean,float turn,float out){
   float wake=smooth((t-27.36f)/.10f)*(1-smooth((t-58.05f)/.35f));
   float yawn=smooth((t-57.80f)/.16f)*(1-smooth((t-58.20f)/.14f));
   float joy=0,sing=0;
   // The first real ring is a shock; by the later ones it is a ride.
   const bool first=film<36;const float hit=blow(),fright=1-smooth((hit-(first?1.02f:.62f))/.16f),shock=first?fright:0;
   turn+=.10f*shock*sinf(TAU*13*hit)*smooth((hit-.50f)/.08f);
   for(auto &e:*score)if(e.band==18&&e.n){float d=ago(e.t);if(d>=0&&d<.9f)joy=max(joy,.8f*(1-smooth((d-.25f)/.4f)));}
   for(auto &e:*score)if(e.band==7){float d=ago(e.t);if(d>-.05f&&d<.3f)sing=max(sing,smooth((d+.05f)/.07f)*(1-smooth((d-.09f)/.18f)));}
   if(t<28.8f)sing=0;
   for(float c:{27.6f,27.825f}){float d=t-c;if(d>0)sing=max(sing,bump((d-.07f)/.05f));}
   sing=max(sing,.9f*joy*(t>27.5f?1:0));
   if(fright>.01f){joy*=1-fright;sing=max(sing*(1-fright),.95f*fright);}
   float snooze=1-wake,breathe=.035f*sinf(TAU*t/1.5f)*snooze;
   float stretch=1+.13f*yawn+breathe+.05f*sing+.20f*bump((hit-.09f)/.07f)-.20f*bump((hit-.60f)/.055f);
   V radii=V{1/sqrtf(stretch),stretch,1/sqrtf(stretch)}*r;
   lean+=.16f*snooze*(1-yawn);
   auto at=[&](float x,float y,float z){return p+(V{x,y,z}*radii).rot(lean).yaw(turn);};
   egg(p,radii,snow,SOFT,lean,turn);
   float flap=wake*(.5f+.5f*cosf(TAU*t/(BEAT*.5f)))*(joy>.1f?1.f:.25f)*(1-fright)+.8f*yawn+fright*(1.15f+.22f*sinf(TAU*11*hit));
   for(int k:{-1,1}){
      V eye=at(.38f*k,.06f,.915f);
      if(yawn>.4f||(joy>.35f&&wake>.5f))arcEye(eye+Z*(r*.05f),1.55f*r,lean);
      else if(wake<.5f)arcEye(eye+Z*(r*.05f),1.55f*r,lean,false);
      else{
         float bl=bump((t-28.15f)/.03f);
         // Two plain dots, even in a fright: the bill and the body do the acting.
         bl*=1-fright;
         if(bl>.62f)shutEye(eye+Z*(r*.05f),1.30f*r,lean);
         else egg(eye,V{.068f,.080f*(1-.86f*min(1.f,bl)),.06f}*r,dot,VELVET,lean,turn);
      }
      egg(at(.60f*k,-.17f,.780f),V{.165f,.118f,.09f}*r,0xff8d9e,BLUSH,lean,turn+.52f*k);
      if(out>.05f)egg(at(k*(.62f+.33f*out),-.12f+.26f*flap,.16f),V{.42f,.20f,.18f}*(r*out),0xffdf94,SOFT,lean+k*(.95f*flap-.40f),turn);
   }
   float open=max(sing*.9f,1.35f*yawn);
   beak(at(0,-.12f-.05f*shock,.955f),(.215f-.060f*shock)*r,.72f*min(open,1.35f)+.62f*fright+.55f*shock,lean,turn,0xffbd38,0xff9634,.15f-.50f*shock);
   // Nightcap.
   const V loose=Y*(r*.62f*hop(hit,.13f,.52f));   // the cap leaves late and lands late
   V base=at(.0f,.80f,-.02f)+loose,bend=at(.20f,1.52f,-.05f)+loose,end=loose*1.25f+at(.86f+.10f*sinf(LOOP*50*air),1.42f-.22f*snooze,.12f);
   V dir=(bend-base).unit();
   ring(base,dir,.60f*r,.135f*r,white,SOFT);
   tube(base,bend,.61f*r,berryRed,SOFT,false,.30f*r);
   ball(bend,.302f*r,berryRed,SOFT);
   tube(bend,end,.300f*r,berryRed,SOFT,false,.07f*r);
   ball(end,.175f*r,white,SOFT);
}
V bellCentre()const{   // where the shell really is, swing included
   V c=bellAt(),hook=c+Y*(BELL+.36f);
   return hook+(c-hook).rot(bellSwing());
}
void goldenBell(){
   V c=bellAt();
   float swing=bellSwing(),lid=bellLid();
   V hook=c+Y*(BELL+.36f);
   {
      // Candy cane planted in the snow beside the stage.
      V foot={c.x+.95f,-.86f,c.z-.55f};
      float top=hook.y-.10f;V over=hook-V{foot.x,hook.y,foot.z};
      vector<V> path;
      for(int k=0;k<=12;k++)path.push_back({foot.x,foot.y+(top-foot.y)*k/12.f,foot.z});
      for(int k=1;k<=14;k++){float a=PI*k/14;path.push_back(V{foot.x,top,foot.z}+over*(.5f-.5f*cosf(a))+Y*(.55f*sinf(a)));}
      path.push_back(hook-Y*.02f);
      int n=0;
      for(size_t k=0;k+1<path.size();k++)for(int j=0;j<2;j++,n++){
         V a=mix(path[k],path[k+1],j*.5f),b=mix(path[k],path[k+1],j*.5f+.5f);
         tube(a,b,.115f,n%4<2?0xd42a3f:0xfff3e6,PLASTIC);
      }
      ball(path.back(),.115f,0xfff3e6,PLASTIC);
      egg({foot.x,-.84f,foot.z},{.62f,.24f,.52f},snow,SOFT);
   }
   // Everything below the hook swings as one piece.
   auto S=[&](V v){return hook+(v-hook).rot(swing);};
   auto D=[&](V n){return n.rot(swing);};
   V at=S(c);
   const int goldTop=0xffd640,goldLow=0xffc42e;
   float theta=1.95f*lid;
   for(int side:{-1,1}){
      float th=side>0?theta:0;
      auto rot=[&](V n){return V{n.x,n.y*cosf(th)+n.z*sinf(th),-n.y*sinf(th)+n.z*cosf(th)};};
      auto place=[&](V v){return at+D(side>0?rot(v+Z*BELL)-Z*BELL:v);};
      grid(96,30,[&](float a,int i){
         float b=PI*.5f*i/30;
         V n={cosf(a)*cosf(b),side*sinf(b),sinf(a)*cosf(b)};
         return proj(place(n*BELL),D(rot(n)));
      },side>0?goldTop:goldLow,PLASTIC);
      grid(96,12,[&](float u,int j){
         float a=j*tau/12;V rad={cosf(u),0,sinf(u)},n=rad*cosf(a)+Y*sinf(a);
         return proj(place(rad*(BELL*1.01f)+n*.036f+Y*(side*.030f)),D(rot(n)));
      },0xffd873,PLASTIC);
      // Hollow inside: a real inner wall that darkens towards the bottom. A flat
      // disc across the rim looks like something poured in.
      if(lid>.001f)for(int band=0;band<40;band++){
         float deep=smooth((band+.5f)/40);
         V tone=mix(side>0?V{232,160,62}:V{214,140,50},side>0?V{190,116,40}:V{92,50,28},deep);
         int col=(int)tone.x<<16|(int)tone.y<<8|(int)tone.z;
         grid(80,2,[&](float a,int i){
            float b=PI*.5f*(band+i*.5f)/40;
            V n={cosf(a)*cosf(b),side*sinf(b),sinf(a)*cosf(b)};
            const float flat=side>0?.62f:1.f;   // the lid's lining sits below the bow's knot
            return proj(place(V{n.x,n.y*flat,n.z}*(BELL*.965f)),D(rot(V{n.x,n.y/flat,n.z}.unit()*-1.f)));
         },col,VELVET);
      }
      if(side>0){
         V cap=place(Y*(BELL-.02f)),n=D(rot(Y));
         ring(cap+n*.10f,D(rot(Z)),.105f,.032f,0xffd873);
         if(lid<.5f||true)for(int k:{-1,1}){
            egg(cap+D(rot(V{.19f*k,.055f,.05f})),{.20f,.125f,.075f},berryRed,PLASTIC,swing+.32f*k);
            egg(cap+D(rot(V{.12f*k,-.09f,.12f})),{.065f,.17f,.035f},red,SATIN,swing+k*.55f);
         }
         ball(cap+D(rot(V{0,.05f,.09f})),.095f,0xff4354,PLASTIC);
      }
   }
   // A painted window of light, a short dash under it and warm bounce below.
   if(lid<.02f){
      auto gleam=[&](float a,float b,float y,float w,int col){
         for(int k=0;k<10;k++){
            float u=mix(V{a,0,0},V{b,0,0},k/10.f).x,v=mix(V{a,0,0},V{b,0,0},(k+1)/10.f).x;
            auto q=[&](float x){float c=sqrtf(1-y*y);return at+D(V{c*sinf(x),y+.10f*x*x*(y>0?-1:1),c*cosf(x)}*(BELL*1.0f));};
            float taper=sinf(PI*(k+.5f)/10);
            stick(q(u),q(v),w*(.45f+.55f*taper),col,GLOW);
         }
      };
      gleam(-.95f,-.35f,.52f,.040f,0xfff6d2);gleam(-.24f,-.12f,.55f,.034f,0xfff6d2);
      gleam(.35f,1.05f,-.70f,.020f,0xffe08a);
   }
   stick(hook+Y*.12f,S(c+Y*(BELL+.10f)),.018f,brass);
   float peek=0;
   auto window=[&](float a,float b){peek=max(peek,smooth((t-a)/.10f)*(1-smooth((t-b)/.10f)));};
   window(1.06f,1.98f);window(11.62f,11.93f);
   auto skin=[&](float x,float y,float out){float z=sqrtf(max(0.f,1-x*x-y*y));return at+D(V{x,y,z}*(BELL*out));};
   // The cut of a real sleigh bell: two round holes joined by a slot, one dark
   // opening with one rim. In the dark the holes read as eyes.
   {
      const float lat=-.368f,L=.396f,R=.212f,slot=.052f;
      auto on=[&](float u,float v){v+=lat;u/=cosf(lat);return V{sinf(u)*cosf(v),sinf(v),cosf(u)*cosf(v)};};
      auto half=[&](float u){                       // half height of the cut, with soft inner corners
         float d=abs(abs(u)-L),hole=d<R?sqrtf(R*R-d*d):0,mid=abs(u)<L?slot:0;
         return powf(powf(hole,7)+powf(mid,7),1/7.f);
      };
      auto edge=[&](float a,float in){float u=(L+R)*cosf(a);return on(u,(sinf(a)<0?-1.f:1.f)*half(u)*in);};
      grid(160,3,[&](float a,int i){V n=edge(a,i/3.f);return proj(at+D(n*(BELL*1.010f)),D(n));},0x2b1512,INK);
      // Whoever lives here is pressed up against the opening: white down.
      if(peek>.02f)grid(160,3,[&](float a,int i){
         V n=edge(a,i/3.f);float y=n.y+.36f;n.y=-.36f+y*peek-.10f*(1-peek);
         return proj(at+D(n*(BELL*1.016f)),D(n));
      },0xf3ece4,VELVET);
      for(int k=0;k<120;k++){
         V a=edge(TAU*(k+.02f)/120,1),b=edge(TAU*(k+1.02f)/120,1);
         stick(at+D(a*(BELL*1.012f)),at+D(b*(BELL*1.012f)),.019f,0xffd873,PLASTIC);
      }
   }
   // It looks like a mask, but the one inside is only fast asleep.
   if(peek>.35f)for(int k:{-1,1})shutEye(skin(k*.384f,-.365f,.990f)+D(Z*.050f),.66f,swing);
   // Snores leak out of the slot.
   for(auto s:{V{58.8f,1.12f,.17f}}){
      float a=(t-s.x)/s.y;
      if(a<=0||a>=1)continue;
      float grow=smooth(a/.42f)*(1-.32f*bump((a-.62f)/.16f))+.12f*smooth((a-.75f)/.25f);
      if(s.x>50)grow*=1-smooth((a-.86f)/.14f);
      float r=s.z*grow;
      ball(skin(.03f,-.36f,1.f)+V{.20f*r,-.25f*r,.95f*r},r,0xa9e8ff,BUBBLE);
   }
   float burst=(t-23.4f)/.24f;
   if(burst>0&&burst<1)for(int k=0;k<9;k++){
      V d=Y.rot(tau*k/9);V o=skin(.03f,-.36f,1.f)+V{.05f,-.07f,.3f};
      stick(o+d*(.26f+.22f*burst),o+d*(.36f+.26f*burst),.020f*(1-burst)+.002f,0xd9f5ff,GLOW);
   }
   if(lid>.02f){
      float up=smooth((t-27.32f)/.20f)*(1+.16f*bump((t-27.55f)/.09f))*(1-smooth((t-58.32f)/.30f));
      float bounce=verse()?.05f*sq(sinf(PI*t/BEAT)):0;
      for(auto &e:*score)if(e.band==18){float d=ago(e.t);if(d>=0&&d<.3f)bounce=max(bounce,(e.n==0?0:.09f)*sinf(PI*d/.3f));}
      bounce+=.86f*hop(blow(),0,.56f);
      V p=at+D(Y*(BELL*(-.14f+.60f*up)+bounce)+Z*.02f);
      clapper(p,.54f*(.84f+.16f*up),swing*1.3f,-.16f*smooth((t-26.9f)/.2f)*(1-smooth((t-27.45f)/.15f)),smooth((up-.55f)/.4f));
   }
   // A dead knock makes dust. A real one makes light.
   for(auto &e:*score){
      float d=ago(e.t);
      if(e.band==17&&e.n==0&&d>=0&&d<.45f){
         float v=d/.45f;V o=c+V{-BELL,.16f,.36f};
         for(int k=0;k<9;k++){float a=1.75f+2.8f*rnd(k+40);
            ball(o+V{cosf(a),sinf(a),.4f}*(.10f+.42f*(1-sq(1-v))*(.5f+rnd(k+51))),(.030f+.040f*rnd(k+8))*(1-v),0xd8c7a6,SOFT);}
      }
      if(e.band==18&&e.n==0&&d>=0){   // the chick's own jingling throws no sparks
         float life=e.n==0?.75f:.30f;if(d>=life)continue;
         float v=d/life,g=e.n==0?1.f:.42f;
         lamp(at+Z*.8f,(e.n==0?4.2f:1.9f),0xffc65a,(e.n==0?62.f:26.f)*sq(1-v));
         int count=e.n==0?18:8;
         for(int k=0;k<count;k++){
            V q=Y.rot(tau*(k+.5f)/count);
            float r0=BELL*(1.22f+1.25f*g*(1-sq(1-v)))+(k%2)*.12f;
            tube(at+q*r0-Z*.1f,at+q*(r0+.55f*g*(1-v))-Z*.1f,.012f,cream,GLOW,false,.036f*(1-v)+.003f);
            if(e.n==0&&k%2==0)star(at+q*(r0+.65f)+V{0,-.7f*v*v,.3f},.15f*sinf(PI*sqrtf(v)),k%4?0xffc654:cream,3*v+k,true);
         }
      }
   }
}
