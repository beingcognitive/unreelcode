// The night outside the box, glass shell, particles, and fireworks.
// Work in the supersampled buffer before the shutter is resolved.
V pixel(int i)const{
   return {float(out[3*i]),float(out[3*i+1]),float(out[3*i+2])};
}
V sample(float x,float y)const{
   x=clamp(x,0.f,w-1.001f);y=clamp(y,0.f,h-1.001f);
   int i=int(y)*w+int(x);float u=x-int(x),v=y-int(y);
   return mix(mix(pixel(i),pixel(i+1),u),mix(pixel(i+w),pixel(i+w+1),u),v);
}
static float filmCurve(float x){return x<221?max(x,0.f):255-34*expf((221-x)/34);}
void writePixel(int i,V c){
    out[i*3]=filmCurve(c.x);out[i*3+1]=filmCurve(c.y);out[i*3+2]=filmCurve(c.z);
}
void speck(vector<V>& layer,float x,float y,float r,V color,float opacity,float softness,float z=0,bool emit=false){
    if(x<-r||x>w+r||y<-r||y>h+r||opacity<.0005f)return;
    float fade=min(1.f,r*r); r=max(1.f,r);
    int y0=max(0,int(y-r)),y1=min(h-1,int(y+r)+1),x0=max(0,int(x-r)),x1=min(w-1,int(x+r)+1);
    for(int v=y0;v<=y1;v++)for(int u=x0;u<=x1;u++){
       int i=v*w+u;
       if(z>buf[i].z+.01f)continue;
       float d=(sq(u-x)+sq(v-y))/sq(r);
       if(d>1)continue;
       float mask=softness>1?sq(sq(1-d)):smooth((1-d)/softness);
       float f=fade*opacity*mask;
       layer[i]=emit?layer[i]+color*f:mix(layer[i],color,f);
    }
}
void snowing(){
    // The same particles drift through the front, the stage, and the trees.
    // As the lens comes close the flakes spread into circles of confusion.
    float travel=smooth((t-1.713f)/1.43f)*(1-smooth((t-3.192f)/1.186f));
    for(int j=0;j<1125;j++){
       float size=rnd(j*71+8),v=.56f+.72f*rnd(j*97+334);
       float z=-6.6f+14.1f*rnd(j*41+60);
       float x=(rnd(j*73+811)-.5f)*15;
       float y=10.65f-13.48f*(rnd(j*31+560)+t*v/13.48f-floorf(rnd(j*31+560)+t*v/13.48f));
       x+=.34f*sinf(y*.9f+j)+.44f*sinf(.73f*t+j)+travel*.57f*cosf(j*1.39f);
       V p={x,y,z+.22f*sinf(t+j*.472f)};
       float boundary=max(smooth((t-3)/.85f),smooth((radius-(inRoom(p)-centre).len())/.72f));
       if(boundary<=0)continue;
       V q=projectWorld(p,Y).p;
       if(q.z<.25f)continue;
       float k=focal/q.z;
       float defocus=min(.071f*w,w*(.059f+.026f*travel)*abs(q.z-focus)/(focus*q.z));
       float r=k*(.011f+.031f*size*size),R=sqrtf(r*r+defocus*defocus);
       float a=boundary*smooth((q.z-.25f)/.72f)*(.57f+.42f*size)*min(1.f,sqrtf(r/R));
       if(p.z>1.37f&&q.z<focus+1.1f){
          a*=.49f+.32f*travel;
          if(q.y>h*.285f&&q.y<h*.649f&&abs(q.x-w*.5f)<w*.29)a*=.61f;
       }
       a*=flakeVisibility(q,R);
       V tint=j%11?V{248,254,255}:V{255,225,161};
       speck(frame,q.x,q.y,R,tint,a,.33f+.67f*sat(defocus/(r+.01f)),q.z);
    }
}
// The fourteen large shells answer the choir from the two hills.
// Four short shells rise higher and farther back in the gaps.
// Position in village coordinates, delay in seconds, radius, dye.
struct Shell {V at;float delay,spread;int dye;};
static constexpr Shell salvo[]={
    {{-4.45f,10.24f,-5.59f},0.f,   1.045f,0xffc071},
    {{ 4.31f,10.56f,-5.59f},.204f, .928f,0xffbb98},
    {{-4.24f,11.24f,-5.59f},.8f,   1.02f,0xffeabb},
    {{ 5.48f,14.09f,-5.92f},1.004f,.905f,0xffc46c},
    {{-5.18f,15.09f,-6.36f},1.6f, .934f,0xa2d8ff},
    {{ 5.27f,11.67f,-5.7f}, 1.804f,.987f,0xc7eaff},
    {{-3.39f,13.16f,-5.61f},2.4f, .898f,0xffc280},
    {{ 5.63f,15.68f,-6.6f}, 2.604f,.896f,0xf5c7a0},
    {{-4.46f,11.42f,-5.59f},3.2f, 1.019f,0xffe9ba},
    {{ 5.05f,11.79f,-5.66f},3.404f,.948f,0xffbe70},
    {{-4.83f,15.19f,-6.54f},4.f,   .92f,0xffc485},
    {{ 4.01f,14.65f,-6.21f},4.204f,.943f,0xb1e1ff},
    {{-4.23f,10.68f,-5.33f},4.8f, 1.047f,0xffbf6b},
    {{ 3.93f,10.77f,-5.26f},5.004f,.93f,0xffcb84},
    {{  .33f,12.42f,-7.96f},.504f, .583f,0xffd087},
    {{ 1.24f,14.86f,-7.51f},1.399f,.521f,0xa4e2ff},
    {{  .61f,16.16f,-7.28f},2.986f,.673f,0xffc270},
    {{ -.47f,12.94f,-6.84f},4.443f,.591f,0xffdb96}
};
static constexpr int nBursts=sizeof(salvo)/sizeof(Shell);
V burstPoint(int index)const{return salvo[index].at;}
void fireworks(){
    // Streaks travel along radiating paths in depth. A little drag slows
    // them, then gravity pulls them down. Hearts keep a legible outline.
    const float time=film()-MIDNIGHT;
    if(time<-.39f||time>7.05f)return;
    for(int index=0;index<nBursts;index++){
       const Shell& shell=salvo[index];
       float age=time-shell.delay;
       if(age<-.39f||age>1.94f)continue;
       const bool distant=index>=14;
       const bool heart=index==2||index==5||index==8;
       V center=shell.at;
       const float side=center.x<0?-1.f:1.f;
       const float open=smooth((shell.delay+.384f)/1.364f);
       const float scale=(1.f+open*.562f)*shell.spread;
       const float breadth=distant?.77f:1.f;
       const V color=rgb(shell.dye);
       const V c=projectWorld(center,Y).p;
       const float k=focal/c.z;
       if(c.z<.01f)continue;
       if(age<0){
          float fade=smooth((age+.39f)/.15f);
          for(int l=0;l<32;l++){
              float a=age-l*.004f;
              V q=projectWorld(center+V{a*2.1f*side,7.4f*a-7.3f*a*a,0},Y).p;
              speck(frame,q.x,q.y,k*.041f*breadth,color,breadth*fade*(1-l/32.f),.91f,q.z,true);
          }
          continue;
       }
       // A warm, brief wash through the haze at ignition. Avoid a
       // hard-edged disc at the centre when the band of sparks expands.
       speck(frame,c.x,c.y,k*(1.88f+age)*breadth,color,.69f*expf(-age*3.85f),2,c.z,true);
       const int grains=heart?60:distant?40:56;
       for(int i=0;i<grains;i++){
           float rndA=rnd(i+17+index*9859);
           float az=tau*(i+rndA*.48f)/grains+index*1.917f;
           float speed=(i%3?2.52f:1.48f)*(.83f+.39f*rnd(i+1173*index));
           float depth=(rnd(i*8587+133+733*index)-.5f)*(i%3?.84f:1.5f);
           const float drag=2.39f+.24f*rndA;
           V d={sinf(az)*speed,cosf(az)*speed,depth*speed};
           if(heart){
              float a=tau*i/grains;
              d=V{1.65f*powf(sinf(a),3.f),.103f*(13*cosf(a)-5*cosf(2*a)-2*cosf(3*a)-cosf(4*a)),.084f*d.z};
           }
           float life=heart?1.36f:distant?.64f+.43f*rnd(i*347+index):.90f+.85f*rnd(i*347+index);
           int tails=heart?6:distant?14:21;
           float fade=smooth((life-age)/(distant?.43f:.59f));
           if(fade<.009f)continue;
           for(int j=0;j<tails;j++){
              float a=age-.0135f*j;if(a<=0)break;
              float lum=fade*(1-j/float(tails));
              if(lum<.008f)continue;
              float growth=1-expf(-a*(heart?2.8f:drag));
              V point=center+d*(growth*scale)-Y*((heart?1.09f:distant?1.21f:1.53f)*a*a);
              V q=projectWorld(point,Y).p;
              if(q.z<.01f)continue;
              V hot=mix(color,{255,246,218},j==0?.82f:.102f);
              float radius=(j==0?(heart?.055f:.044f):.027f)*(1+open*.54f)*breadth;
              // The visible head outlives the tail. Local scattering is
              // soft and round, including as a spark passes out of focus.
              float pixels=focal/q.z;
              speck(frame,q.x,q.y,pixels*radius,hot,lum*(heart?1.13f:1.f),.79f,q.z,true);
              if(!j)speck(frame,q.x,q.y,pixels*.183f*breadth,color,.39f*lum,2,q.z,true);
           }
       }
    }
}
#include "pedestal.h"
#include "crystal.h"
// A very light ribbon of polar light behind the clock after midnight.
void dawn(){
    float glow=.19f*smooth((yearBeat+.09f)/1.3f)*(1-firstLight);
    if(glow<.001f)return;
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
       int i=y*w+x;
       if(buf[i].z<998)continue;
       V ray=right*((x-w*.5f)/focal)+up*((h*.5f-y)/focal)-back;
       float u=ray.x,v=ray.y;
       float wave=.339f+.065f*sinf(13*u+t*.87f)+.039f*cosf(15*u-t*.34f);
       float f=expf(-sq((v-wave)*10.2f))*(.59f+.41f*cosf(u*24+t*.637f));
       frame[i]=frame[i]+(V{9,51,57}*f+V{74,13,52}*bump((v-wave+.081f)*7.4f))*glow;
    }
}
#include "winter.h"
#include "snow_air.h"
// Grade once, after the glass reflections, flare and falling snow.
// Violet in the toe, amber in the shoulder. Strong pigments roll off
// faster than the difference between rose, butter and blue rice dough.
V winterPrint(V c){
   float y=c.dot({.239f,.647f,.114f});
   float chroma=max({c.x,c.y,c.z})-min({c.x,c.y,c.z});
   float toe=1-smooth((y-8.f)/105.f);
   float light=smooth((y-119.f)/131.f);
   float pigment=smooth((chroma-55.f)/141.f);
   float blue=smooth((c.z-c.x-11.f)/101.f);
   float density=.809f+.167f*light+.036f*toe;
   V dye=c-W*y;
   c=W*(y*density)+dye*(.863f-.213f*pigment-.071f*blue);
   c=c+V{5,8,14}*toe+V{7,2,-5}*light+V{-5,2,-3}*blue;
   return c;
}
void atmosphere(){
   for(int i=0;i<w*h;i++)frame[i]=pixel(i);
   dawn();starsAndFlurries();fireworks();chimneys();
   snowing();betweenGlassAndSquare();
   if(film()<ENTRY+.25f){
      for(int i=0;i<w*h;i++)writePixel(i,frame[i]);
      V smallEye=eye;
      eye=inRoom(smallEye);
      glass();
      eye=smallEye;
   }
   for(int y=0;y<h;y++)for(int x=0;x<w;x++){
      int i=y*w+x;
      V c=frame[i];
      float s=(x-.5f*w)/w,v=(y-.5f*h)/h;
      float vign=1-.392f*(s*s+v*v);
      writePixel(i,winterPrint(c*vign)+W*((rnd(i*334u+16u)-.5f)*3.5f));
   }
}
