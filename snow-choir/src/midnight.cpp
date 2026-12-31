#include "studio.h"

struct Hit{float t;int band,n;float duration;};
vector<Hit> music;
const int cream=0xffefc4,red=0xd9666b,pink=0xec9e9d,coral=0xf48a7a,yellow=0xf6cc84,
 ink=0x301730,navy=0x23224a,gold=0xffaf26,
 white=0xfffbec,green=0x39c260;

int fps=30;
const string wardrobe=getenv("COSTUME")?getenv("COSTUME"):"winter";
#include "timeline.h"
const float endOfShow=CURTAIN;
const string ensemble=getenv("MOCHI")?getenv("MOCHI"):"mixed";
// One absolute clock, independent zero points for the opening, new year and coda.
constexpr float ORIGIN=INTRO+3.2f;
const V centre={0.f,15.914f,.32f};
constexpr float radius=26.207f;
const float rimDepth=radius*.721f;
const float seat=centre.y-rimDepth;
const float cutRadius=sqrtf(radius*radius-rimDepth*rimDepth);
constexpr float footHeight=6.17f;
const float tableY=seat-footHeight;
// The snowfield, choir and faces stay in miniature coordinates. Only
// glass, walnut and the room live in room space. A similarity transform
// carries the same camera ray across the boundary without a cut.
constexpr float villageScale=.478f;
const V snowPivot={0,1.46f,.32f};
V inRoom(V p){return snowPivot+(p-snowPivot)*villageScale;}
V miniature(V p){return snowPivot+(p-snowPivot)*(1.f/villageScale);}
const float bedBase=miniature(V{0,seat-.32f,.32f}).y;
const float bedWidth=(cutRadius+1.27f)/villageScale;
const float bedDepth=-1.173f-bedBase;
void readMusic(){
    ifstream f("build/notes.txt");Hit a;
    while(f>>a.t>>a.band>>a.n>>a.duration){
        a.t-=ORIGIN;
        music.push_back(a);
    }
}
struct Show:Studio{
 const vector<Hit>* score=&music;
 bool extraExposure=false;
 int rememberedMood[26]{};
 float rememberedBlink[26]{};
 float t,beat,yearBeat,kick;
 float film()const{return t+ORIGIN;}
 void seek(float sec){
    t=sec-ORIGIN;
    beat=72.f+(sec-FINALE)/BEAT;
    yearBeat=(sec-MIDNIGHT)/BEAT;
 }
 float trainTime()const{
    float sec=film();
    return sec-(sec<.5f*(ENGINE_A+ENGINE_B)?ENGINE_A:ENGINE_B);
 }
 float ago(float s)const{return t-s;}
 float poseTime()const{
    if(shutterStart>=0 && abs(film()-shutterStart)<.01f)return shutterStart-ORIGIN;
    return t;
 }
 // Read the same sides that were used to write the parts. Start with
 // the preparatory gesture, then hold the chosen side through the phrase.
 float cueSide()const{
    float v=0.f;
    for(const Hit& a:music){
        if(a.t>t+.324f)break;
        if(a.band==7)v+=(a.n-v)*smooth((t-a.t+.324f)/.411f);
    }
    return v;
 }

 float since(int band,int id=-1){
    float d=65;for(auto a:*score)if(a.band==band&&(id<0||id==a.n)){float g=ago(a.t);d=min(d,g>=-1e-5f?max(0.f,g):65.f);}return d;
 }
 float pulse(int b,int id=-1,float len=.16f){return expf(-since(b,id)/len);}
 void stick(V a,V b,float r,int c,int m=PLASTIC){tube(a,b,r,c,m,true);}
 void star(V p,float r,int c,float roll=0,bool four=false){
    // Tiny faceted five-point lights, including the tip of the baton.
    if(r<.0006f)return;
    auto corner=[&](int j){return p+Y.rot(roll+j*PI*.2f)*(r*(j%2?.498f:1.f));};
    for(int j=0;j<10;j++){
       V a=corner(j),b=corner(j+1),q=p+Z*r*.26f;
       V n=(a-q).cross(b-q).unit();
       tri(proj(a,n),proj(b,n),proj(q,n),rgb(c),four?GLOW:PLASTIC);
    }
 }
 #include "performance.h"

 #include "details.h"
 #include "acting.h"
 #include "puff.h"
 #include "kawaii.h"
 #include "village.h"
 #include "caps.h"
 #include "singers.h"
 #include "solo.h"
 #include "set.h"
 #include "camera.h"
 #include "optics.h"
 float shutterStart=-99.f;
 void light(float at,const Cam* fixedCamera,int palette){
   look=palette;valley=stock[look];
   seek(at);kick=pulse(2,0,.084);
   start(fixedCamera?*fixedCamera:camera());outside=1-smooth((t-1.79f)/1.665f);lightBeat=kick;festive=.63f;
   const float morning=at-MIDNIGHT;
   // Fireworks light the valley briefly. The sun does not rise with the
   // first shell. Its own clock starts with the final tonic at 40 seconds.
   const float sunrise=morning-12.f*BEAT;
   firstLight=.59f*smooth((sunrise+.09f)/.99f)+.41f*smooth((sunrise-.37f)/1.64f);
   sunUp=smooth((sunrise-.12f)/1.73f);
   fireGlow=0;
   if(morning>=0)for(int i=0;i<4;i++){
       float dt=morning-1.60f*i;
       fireGlow+=smooth(dt/.12f)*bump((dt-.16f)/.37f)*(.91f+.03f*i);
       fireGlow+=smooth((dt-.78f)/.16f)*bump((dt-1.025f)/.30f)*.45f;
   }
   set();
   slope();choristers();conductor();
   finish();
 }
 void render(float at,const Cam* fixedCamera=nullptr){
   // One instant, one camera, two lighting states for the *same* objects.
   // Reveal warmth first along the horizon, then on the roofs and snow.
   // The physical reflection, airborne flakes and grain are exposed once.
   const float dt=at-ENTRY;
   const float night=smooth((at-28.86f)/3.58f)*(1.f-smooth((at-39.88f)/1.55f));
   if(night>0.f && stageLook!=8){
      // Both lighting setups share the same lens, shutter, snowfield
      // and geometry. Warm coach windows remain lit during the change.
      light(at,fixedCamera,8);
      if(night<1.f){
          const auto blue=out;
          light(at,fixedCamera,stageLook);
          for(int j=0;j<int(out.size());j++)
              out[j]=out[j]+night*(float(blue[j])-out[j])+.5f;
      }
   }
   else if(stageLook==doorLook || dt>=.886f)light(at,fixedCamera,stageLook);
   else if(dt<-.037f)light(at,fixedCamera,doorLook);
   else{
      light(at,fixedCamera,doorLook);
      const auto blue=out;
      light(at,fixedCamera,stageLook);
      for(int y=0;y<h;y++){
         const float sweep=smooth((float(y)/h-.148f)/.567f);
         float a=.579f*smooth((dt+.037f-.041f*sweep)/.161f)+.421f*smooth((dt-.048f-.267f*sweep)/.57f);
         if(a>=1)continue;
         for(int j=y*w*3;j<(y+1)*w*3;j++)out[j]=blue[j]+a*(float(out[j])-blue[j])+.5f;
      }
   }
   atmosphere();
 }
};
#include <mutex>
#include <condition_variable>
// film RASTER_WIDTH FIRST END WORKERS [PREFIX]. Resolve at encode time.
// With a prefix it writes PPM stills, otherwise raw rgb24 frames in order on stdout.
int main(int argc,char** argv){
 if(argc<5){fprintf(stderr,"usage: mochi width first end workers [still prefix]\n");return 1;}
 if(getenv("FPS"))fps=atoi(getenv("FPS"));
 if(fps!=60&&fps!=30)return 2;
 width=atoi(argv[1]);height=width*16/9;
 int begin=atoi(argv[2]),end=atoi(argv[3]),workers=atoi(argv[4]);
 string prefix=argc>5?argv[5]:""; readMusic();
 if(music.empty())return 2;
 atomic<int> next{begin};int turn=begin;atomic<bool> failed{false};
 mutex lock;condition_variable ready;vector<thread> pool;
 for(int k=0;k<workers;k++)pool.emplace_back([&]{
   Show s;
   Cam held;
   const Cam* tripod=nullptr;
   if(const char *lockTime=getenv("LOCK_VIEW")){
       s.seek(atof(lockTime));held=s.camera();tripod=&held;
   }
   for(int j=next++;j<end;j=next++){

     // Fast camera moves are averaged over the shutter. It opens on the frame.
     // Players snap on the beat. The next beat is outside this exposure.
     const int n=s.exposures(j);
     vector<unsigned short> sum(n>1?s.out.size():0);
     s.shutterStart=j/float(fps);
     for(int e=0;e<n;e++){
       s.extraExposure=e>0;
       s.render(j/float(fps)+(n>1?e/(n-1.f)*s.shutterSpan(j):0.f),tripod);
       if(n>1)for(size_t i=0;i<sum.size();i++)sum[i]+=s.out[i];
     }
     if(n>1)for(size_t i=0;i<sum.size();i++)s.out[i]=(sum[i]+n/2)/n;
     if(!prefix.empty()){
       char tail[16];snprintf(tail,sizeof(tail),"%04d.ppm",j);
       FILE *fp=fopen((prefix+tail).c_str(),"wb");if(!fp){failed=true;return;}
       fprintf(fp,"P6\n%d %d\n255\n",width,height);fwrite(s.out.data(),1,s.out.size(),fp);fclose(fp);
     }else{
       unique_lock<mutex> hold(lock);ready.wait(hold,[&]{return turn==j;});
       if(fwrite(s.out.data(),1,s.out.size(),stdout)!=s.out.size())failed=true;
       turn++;ready.notify_all();
     }
   }
 });
 for(auto &th:pool)th.join();
 return failed||fflush(stdout)?4:0;
}
