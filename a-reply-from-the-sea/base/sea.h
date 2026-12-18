#pragma once
#include <algorithm>
#include <vector>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <future>
#include <string>
#include <chrono>
using namespace std;
constexpr float pi=3.14159265f,tau=2*pi;
float sat(float a){return max(0.f,min(1.f,a));}
float sm(float a,float b,float c){float x=sat((c-a)/(b-a));return x*x*(3-2*x);}
float sq(float a){return a*a;}
float ga(float x){return expf(-x*x);}
float mix(float a,float b,float t){return a+(b-a)*t;}
struct V{
 float x=0,y=0,z=0;
 V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
 V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
 V operator*(V a)const{return {x*a.x,y*a.y,z*a.z};}
 V operator*(float a)const{return {x*a,y*a,z*a};}
 void operator+=(V a){*this=*this+a;}
 float dot(V a)const{return x*a.x+y*a.y+z*a.z;}
 float len()const{return sqrtf(dot(*this));}
 V unit()const{return *this*(1/max(.000001f,len()));}
 V xy(float a)const{return {x*cosf(a)-y*sinf(a),x*sinf(a)+y*cosf(a),z};}
 V xz(float a)const{return {x*cosf(a)-z*sinf(a),y,x*sinf(a)+z*cosf(a)};}
 V yz(float a)const{return {x,y*cosf(a)-z*sinf(a),y*sinf(a)+z*cosf(a)};}
};
V mix(V a,V b,float t){return a+(b-a)*t;}
unsigned hash32(unsigned i){i^=i>>16;i*=0x7feb352d;i^=i>>15;i*=0x846ca68b;i^=i>>16;return i;}
struct Rng{
 unsigned i;
 float f(){return float(hash32(++i)>>8)*(1.f/16777216);}
 float s(){return f()*2-1;}
 V v(){return {s(),s(),s()};}
};
float lut[512*512];
float at(int x,int y){return lut[(x&511)+((y&511)<<9)];}
float noise(float x,float y){
 int i=floorf(x),j=floorf(y);x-=i;y-=j;x*=x*(3-2*x);y*=y*(3-2*y);
 return mix(mix(at(i,j),at(i+1,j),x),mix(at(i,j+1),at(i+1,j+1),x),y);
}
float fb(float x,float y,int n=5){
 float a=.54f,s=0;
 while(n--){s+=a*noise(x,y);float k=x;x=1.72f*x+1.23f*y+23;y=1.72f*y-1.23f*k+76;a*=.51f;}
 return s;
}
struct Img{
 int w,h;
 vector<V> p;
 Img(int w,int h):w(w),h(h),p(w*h){}
 V &o(int i,int j){return p[j*w+i];}
 V sample(float x,float y)const{
   x=max(0.f,min(w-1.001f,x));y=max(0.f,min(h-1.001f,y));
   int i=int(x),j=int(y);auto a=&p[i+w*j];
   return mix(mix(*a,a[1],x-i),mix(a[w],a[w+1],x-i),y-j);
 }
 Img half()const{
    Img a(w/2,h/2);
    for(int j=0;j<a.h;j++)for(int i=0;i<a.w;i++){
      auto q=&p[2*(j*w+i)]; a.o(i,j)=(q[0]+q[1]+q[w]+q[w+1])*.25f;
    }
    return a;
 }
 void blur(){
   vector<V> dst(p.size());
   for(int k:{1,w}){
    for(int j=0;j<h;j++)for(int i=0;i<w;i++){
     int n=j*w+i,l=k==1?i:j,r=(k==1?w:h)-1-l;
     dst[n]=(p[n]*6+(p[n-min(1,l)*k]+p[n+min(1,r)*k])*4+p[n-min(2,l)*k]+p[n+min(2,r)*k])*.0625f;
    }
    p.swap(dst);
   }
 }
 void dot(float x,float y,V c){
    int i=int(x),j=int(y);
    if(x<0||y<0||i>=w-1||j>=h-1)return;
    V *a=&p[j*w+i];x-=i;y-=j;
    a[0]+=c*((1-x)*(1-y));a[1]+=c*(x*(1-y));a[w]+=c*((1-x)*y);a[w+1]+=c*(x*y);
 }
 // Each lens sample carries total radiance. The aperture spreads it over a disk.
 void splat(float x,float y,V c,float r){
    if(r<.84f){dot(x,y,c);return;}
    if(x<-r||x>w+r||y<-r||y>h+r)return;
    float u=1/(r*r);c=c*(u*.60f);
    for(int j=max(0,int(y-r));j<=min(h-1,int(y+r));j++){
     float f=1-sq(y-j)*u;
     for(int i=max(0,int(x-r));i<=min(w-1,int(x+r));i++){
       float v=f-sq(x-i)*u;
       if(v>0)o(i,j)+=c*v;
     }
    }
 }
};
const float calls[]={8,9.25f,11},reply[]={15.5f,16.75f,18.5f};
float pulse(float t){return sm(-.14f,.045f,t)*expf(-max(0.f,t-.045f)*3.9f);}
struct Sea:Img{
 float t,scale,night,sun,cx,cy,jr,beat,answer;
 Sea(int w,int h,float seconds):Img(w,h),t(seconds){
   scale=h/816.f;
   night=sm(1,12.8f,t)*(1-sm(14,23,t));
   sun=sm(22,33,t);
   cx=.235f-.85f*sm(-.75f,10,t)+.28f*sm(19,27,t)+.30f*sm(26,36,t)+.025f*sinf(.68f*t);
   cy=-.18f+.30f*sm(0,7,t)-.19f*sm(8,16,t)-.14f*sm(17,23,t)+.31f*sm(24,36,t);
   jr=.052f+.57f*expf(-.46f*t)+.078f*(1-sm(2,12,t))+.040f*sm(28,36,t);
   beat=pulse(t-31.5f);answer=0;
   for(float a:calls)beat+=pulse(t-a);
   for(float a:reply)answer+=pulse(t-a);
   cy+=.015f*sinf(t*2.55f-.38f)+beat*.009f;
 }
 void point(float x,float y,V c,float r=0){
    splat(.5f*w+h*x,.5f*h-h*y,c*(scale*scale),scale*r);
 }
 void water(float pan=0){
  int d=2;
  Img a(w/d+2,h/d+2);
  float top=.65f+.29f*night-.22f*sun;
  float srcX=.42f+.21f*cosf(.25f*t)+.17f*sun+pan;
  float srcY=top+.22f;
  for(int j=0;j<a.h;j++)for(int i=0;i<a.w;i++){
    float x=float(i*d-w/2)/h,y=float(h/2-j*d)/h;
    float dy=srcY-y,dx=x-srcX,k=dx/dy;
    float drift=t*.08f;
    float n=fb(x*2+drift*.2f,3*y+drift*.3f,5);
    float m=fb(4*x+n,6*y-drift*.3f,4);
    float r=k+.057f*n+.014f*m;
    float bands=fb(6*r+drift,1.7f+drift*.5f,6);
    float streak=fb(24*r+1.5f*drift,4+drift*.47f,5);
    float rays=expf(1.92f*bands+.87f*streak+.34f*m);
    float light=(.29f+.71f*rays)*expf(-1.2f*k*k-2.85f*dy);
    float region=expf(-1.25f*dx*dx-3.7f*dy+.51f*n);
    float upper=sat(.52f+y*.86f+.07f*n);
    V c=V{.0014f,.009f,.028f}*(.39f+upper+.26f*n)+V{.0001f,.022f,.028f}*sq(upper);
    c+=V{.014f,.32f,.42f}*region+V{.044f,.36f,.46f}*(light*(1+sun));
    c+=V{.18f,.41f,.50f}*(light*light*3);
    // Foreshortened underside of a wave train
    float z=max(.029f,y+.19f-.17f*night+.045f*sun);
    if(z>.038f){
      float u=dx/z*2,v=4/z;
      float f=fb(u*2+t*.22f,v-t*.42f,5);
      float b=fb(u*3+f*2,v*1.7f+t*.39f,5);
      float ca=ga((f+.33f*b+.05f)*7)+.42f*ga(b*15);
      float vis=sm(.04f,.73f,z)*expf(-4*dy-.73f*k*k);
      c+=V{.24f,.65f,.76f}*((ca+.42f)*vis*(.34f+light*3)*(1+sun*3));
    }
    c=c*(1-.86f*night);
    c+=V{.003f,.038f,.072f}*((.75f+answer)*ga((x-.45f)*1.52f)*ga((y-.09f)*3)*sm(13,17,t)*(1-sm(20,27,t)));
    float rr=sqrtf(sq(x-cx)+sq(y-cy));
    c+=V{.88f,.165f,.024f}*((.026f+.14f*beat)*expf(-rr/(jr*1.78f)));
    a.o(i,j)=c;
  }
  for(int j=0;j<h;j++)for(int i=0;i<w;i++)o(i,j)=a.sample(i*.5f,j*.5f);
 }
 void dust(){
   Rng g{45201};
   for(int i=0;i<13700;i++){
     float z=g.f(),f=.3f+2.6f*z*z*z;
     float x=1.6f*g.s()+.054f*sinf(t*.35f+i)*f+.054f*f*sinf(t*.17f);
     float y=.78f*g.s()+(.008f+.003f*g.s())*t*f+.021f*cosf(i*28+t*.57f);
     y-=1.56f*floorf(y/1.56f+.5f);
     float q=g.f(),r=.27f+q*q*.81f+12*powf(z,14.f)+1.6f*ga(z/.22f);
     float a=(.01f+.24f*powf(q,5))*sq(.76f+.46f*sinf(t*(.37f+g.f())+i));
     V c=mix(V{.22f,.73f,1},V{1,.54f,.27f},sm(.68f,1,g.f()));
     point(x,y,c*(a*(1+.21f*r*r)*(.83f-.65f*night+.38f*y)),r);
   }
 }
 void jelly(float turn=0, float cold=0, float alpha=1);
 void whale();
 void sonar();
 void fish();
 using School = bool (*)(Sea&,int,float,float&,float&,float&,float&,float&,V&);
 void choir(School move=nullptr);
 vector<unsigned char> develop(float startFade=34, float black=35.96f){
   Img b=half();b.blur();
   Img m=b.half();m.blur();
   Img l=m.half().half();l.blur();l.blur();
   Img xl=l.half().half();xl.blur();
   vector<unsigned char> a(3*w*h);
   float fade=1-sm(startFade,black,t);
   for(int j=0;j<h;j++)for(int i=0;i<w;i++){
     int idx=j*w+i;
     float x=(i+.5f),y=(j+.5f);
     V c=p[idx]*.84f+b.sample(x/2-.5f,y/2-.5f)*.21f+m.sample(x/4-.5f,y/4-.5f)*.19f+l.sample(x/16-.5f,y/16-.5f)*.28f+xl.sample(x/64-.5f,y/64-.5f)*.37f;
     float vig=1-.37f*(sq((x-w*.5f)/w*2)+sq((y-h*.5f)/h*1.5f));
     c=c*vig;
     c=V{c.x*1.08f,c.y*.97f,c.z*1.025f};
     float hi=max({c.x,c.y,c.z});
     c+=V{.11f,.066f,.026f}*(hi*sm(.65f,2.8f,hi));
     float grain=(hash32(idx+unsigned(t*2999)*7531)/4294967296.f-.5f)*.009f;
     auto curve=[&](float x){
       x=max(0.f,x);
       float u=x*(1.63f+.56f*x)/(1+x*(1.61f+.56f*x));
       return (unsigned char)(sat((sqrtf(u)*1.056f-.024f+grain)*fade)*255+.5f);
     };
     a[3*idx]=curve(c.x);a[3*idx+1]=curve(c.y);a[3*idx+2]=curve(c.z);
   }
   return a;
 }
};
