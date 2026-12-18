#pragma once
#include "base/sea.h"
#include "base/light.h"
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
V white{1,1,1},honey{1,.365f,.062f},ice{.23f,.76f,1};
// The three glass notes also set the exact birth times of the crests.
constexpr float sendBack[]={54.42f,55.67f,57.42f};
float pos(float x){return max(0.f,x);}
float fract(float f){return f-floorf(f);}
float spec(float n,float k){return powf(sat(n),k);}
float hash(float x,float y){return at(int(floorf(x)),int(floorf(y)));}
V ripple(float x,float y,float t){
 float a=fb(x+t*.17f,y-.14f*t,4),b=fb(12-x*.71f+.24f*t,2*y+.35f*t,4);
 return {a+.52f*b,b-.45f*a,0};
}
// A periodic moving wave field. Each incident ray deposits energy on the receiving plane.
struct Focus{
 static const int N=256;
 vector<float> lum=vector<float>(N*N);
 float& cell(int x,int y){return lum[(x&255)+((y&255)<<8)];}
 void build(float t){
   static const int K=13;
   struct Wave{int x,y;float shift,ax,ay;};
   Wave waves[K];
   Rng g{3327};
   for(int i=0;i<K;i++){
     float a=g.f()*tau,k=3+i*.81f;
     int x=roundf(k*cosf(a)),y=roundf(k*sinf(a));
     waves[i]={x,y,56*g.f()+t*sqrtf(k)*.48f,11.f*x/(k*k),11.f*y/(k*k)};
   }
   float tr[1024];for(int i=0;i<1024;i++)tr[i]=cosf(i*tau/1024);
   for(int i=0;i<N*2;i++)for(int j=0;j<N*2;j++){
     float x=i*.5f,y=j*.5f;
     for(auto &a:waves){
       float z=tr[(2*(a.x*i+a.y*j)+int(a.shift*1024/tau))&1023];
       x+=z*a.ax;y+=z*a.ay;
     }
     int a=floorf(x),b=floorf(y);x-=a;y-=b;
     cell(a,b)+=.25f*(1-x)*(1-y);cell(a+1,b)+=.25f*x*(1-y);cell(a,b+1)+=.25f*(1-x)*y;cell(a+1,b+1)+=.25f*x*y;
   }
 }
 float get(float x,float y){
   x*=N;y*=N;int i=floorf(x),j=floorf(y);x-=i;y-=j;
   return mix(mix(cell(i,j),cell(i+1,j),x),mix(cell(i,j+1),cell(i+1,j+1),x),y);
 }
};
#include "beams.h"
struct Lens:Sea{
 float dive,rise,deep,source,roof,sky,focus;
 Focus lens;
 SunShafts shafts;
 Lens(int w,int h,float t):Sea(w,h,t){
    dive=sm(22,34,t);rise=sm(43,57,t);
    deep=.79f*sm(3,12,t)-.42f*sm(13,20,t)+.57f*dive-.91f*rise;
    source=.14f*cosf(.37f*t-.79f)-.065f*sm(15,21,t)+.066f*rise;
    roof=.65f+.37f*deep-.16f*rise;
    sky=.72f*sm(11,0,t)+sm(43,56,t);
    focus=0;
 }
 V surface(float x,float y){
    float dy=roof-y,dx=x-source;
    float drift=t*.1f;
    float d=SunShafts::direction(dx,dy);
    float n=fb(x*5+drift*.6f,y*4.5f-drift*.48f,4);
    float g=fb(x*13+n,y*9+.22f*drift,3);
    float sun=expf(-3.1f*dy-1.2f*d*d);
    // Suspended matter changes the brightness, never the ray direction.
    float rays=shafts.sample(d)*expf(.24f*n+.06f*g);
    float zone=sm(-.62f,.53f,y+.052f*n);
    V water=mix(V{.001f,.0058f,.015f},V{.005f,.084f,.113f},zone*zone)*(.41f+.23f*g+.19f*n);
    water+=V{.0004f,.048f,.125f}*expf(-sq((x-.084f)*3.36f)-sq((y+.038f)*2.25f)-1.55f*dy);
    water+=V{.021f,.22f,.28f}*(sun*(.36f+.73f*rays)) + V{.084f,.21f,.25f}*(sun*sun*rays*1.7f);
    water=water*V{1-.93f*deep,1-.84f*deep,1-.69f*deep};
    float duet=sm(13.55f,18.65f,t)*sm(22.36f,19.7f,t);
    float climb=sm(44,47.23f,t)*sm(56.2f,51.4f,t);
    float shaft=duet+climb;
    if(shaft>0){
       // A narrow shaft of high-angle light and secondary rippled rays.
       float axis=x-.049f*sinf(.8f*t)+.045f*(.5f-y);
       float beam=ga(axis/(.114f+.39f*(.5f-y)));
       float power=expf(3.82f*(y-.46f))*(.31f+.69f*rays);
       water=water*mix(white,V{.52f,.76f,.85f},shaft);
       water+=V{.048f,.41f,.46f}*(shaft*beam*power);
       water+=V{.17f,.83f,.93f}*(shaft*sm(.31f,.56f,y)*beam*beam*power);
    }
    if(sky>.001f&&y>-.03f){
       // Projection from below. Approaching the surface pitches the camera upwards.
       float z=.15f+y+.27f*rise;
       float u=x*2.4f/z,v=3.15f/z;
       V slope=ripple(u*2.68f,v*1.8f,t);
       float m=fb(19*u+.37f*t,8*v-.42f*t,3);
       float k=fb(51*u-t*.52f,23*v+t*.96f,3);
       float nx=slope.x*.24f+.045f*m+.021f*k,ny=slope.y*.24f+.03f*k;
       float theta=(y-.52f+rise*.222f)*1.26f;
       float radius=sqrtf(sq(dx+nx*.38f)+sq((theta+ny*.38f)*1.52f));
       float lookUp=sm(44,52.5f,t);
       float capillary=0;
       if(lookUp>0){
          float h=fb(u*23+.47f*t+1.6f*slope.y,v*13-k*2-.8f*t,4);
          float spec=fb(u*46+1.15f*t+h,v*32+2*k-.55f*t,3);
          nx+=lookUp*(.13f*h+.066f*spec);
          ny+=lookUp*(.12f*h+.034f*spec);
          capillary=lookUp*ga(18*(h+.27f*spec))*(.42f+.37f*m);
          radius=sqrtf(sq(dx+nx*.51f)+sq((theta+ny*.57f)*1.52f));
       }
       float window=sm(.36f-.012f*lookUp,.295f+.021f*lookUp,radius);
       float highlight=ga((dx+nx)/.087f)*ga((theta+ny)/.067f);
       float mirror=ga((ny+theta-.05f)*27)*(.44f+.36f*m);
       float f=sky*sm(-.03f,.34f,y+.042f*n);
       V surface=V{.003f,.057f,.107f}*(.77f+n*.42f+2*mirror);
       surface+=V{.041f,.36f,.41f}*(window*(.31f+.66f*mirror+.35f*ga((radius-.26f)*26)));
       surface+=V{1,.98f,.82f}*(window*((.32f-.156f*lookUp)*expf(-radius*6.5f)+3.5f*highlight));
       surface+=ice*(.42f*ga((radius-.33f)*91)+.033f*ga(k*8));
       surface+=V{.55f,.87f,1}*(capillary*(.16f+.53f*window));
       if(climb>0){
          // Project moving ridges along the receding surface. Keep
          // small capillary breaks inside the larger reflected bands.
          float ridge=fb(7*u+2.7f*slope.x+.34f*t,17*v+1.9f*slope.y-.47f*t,4);
          float fleck=sm(.055f,.56f,.66f*ridge+.34f*m+.13f*k);
          float glint=ga((ridge+.28f*m+.067f*k-.16f)*18)*sm(-.16f,.54f,slope.x);
          surface+=V{.37f,.85f,.92f}*(climb*(.21f+.69f*window)*glint);
          surface=surface*mix(white,V{.42f,.77f,.91f},climb);
          surface+=V{.024f,.39f,.52f}*(climb*(.31f+.46f*mirror));
          surface+=V{.86f,1,.91f}*(climb*fleck*fleck*2.16f);
       }
       water=mix(water,surface+water*(.39f-.21f*lookUp),f);
       water+=V{1,.85f,.56f}*(f*ga(dx*6.1f)*ga(theta*5.63f)*(.29f+.76f*rise));
    }
    // Roll off the strongest sun glints in linear light, before bloom.
    // Let small ripples through in the whites, with no screen-space mask.
    float surfacing=sm(46.4f,54.9f,t)*sm(59.92f,58.51f,t);
    if(surfacing>0){
       float peak=max(water.x,max(water.y,water.z));
       float high=pos(peak-.19f);
       float roll=1-.61f*high/(.64f+high);
       water=mix(water,water*V{.78f,.91f,.98f}*roll,surfacing*sm(.05f,.42f,peak));
    }
    return water;
 }
 void waterColumn(){
    shafts.build(t);
    Img b(w/2+2,h/2+2);
    for(int j=0;j<b.h;j++)for(int i=0;i<b.w;i++)b.o(i,j)=surface((2*i-w*.5f)/h,.5f-2*j/float(h));
    for(int j=0;j<h;j++)for(int i=0;i<w;i++)o(i,j)=b.sample(.5f*i,.5f*j);
 }
 void mote(V q,float r,V c){
   point(q.x,q.y,c,r);
 }
 vector<unsigned char> print(){
    Img b=half();b.blur();
    Img m=b.half();m.blur();
    Img l=m.half().half();l.blur();l.blur();
    Img xl=l.half().half();xl.blur();
    vector<unsigned char> a(3*w*h);
    
    for(int j=0;j<h;j++)for(int i=0;i<w;i++){
       int n=j*w+i;float x=i+.5f,y=j+.5f;
       float r=sq(2*x/w-1)+sq(2*y/h-1);
       float vignette=1-.188f*r;
       V c=p[n]*.875f+b.sample(x/2-.5f,y/2-.5f)*.104f+m.sample(x/4-.5f,y/4-.5f)*.087f+l.sample(x/16-.5f,y/16-.5f)*.139f+xl.sample(x/64-.5f,y/64-.5f)*.108f;
       c=c*vignette*1.08f;
       float grain=(hash32(n+unsigned(int(t*2400))*7199)/4294967296.f-.5f)*.016f;
       float peak=max(c.x,max(c.y,c.z));
       c=c+white*(pos(peak-1)*.13f);
       auto develop=[&](float f){
          f=pos(f);
          float v=(f*(2.22f*f+.93f))/(f*(2.21f*f+1.14f)+.68f);
          return (unsigned char)(sat((1.02f*sqrtf(v)-.014f+grain))*255+.5f);
       };
       a[n*3]=develop(c.x);a[n*3+1]=develop(c.y);a[n*3+2]=develop(c.z);
    }
    return a;
 }
};
