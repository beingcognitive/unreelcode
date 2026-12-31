// A small perspective triangle renderer. Coordinates are Y-up, +Z faces the audience.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
#include <string>
#include <fstream>
#include <thread>
#include <atomic>
#include <cstdlib>
using namespace std;
const float PI=M_PI, tau=2*PI;
float sat(float x){return max(0.f,min(x,1.f));}
float sq(float x){return x*x;}
float smooth(float x){x=sat(x);return x*x*(3-2*x);}
float rnd(unsigned k){unsigned x=k*291813283u+719; x^=x>>16; x*=0x7feb352d; x^=x>>15;return (x&65535)/65535.f;}
struct V{
 float x=0,y=0,z=0;
 V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
 V operator*(float s)const{return{x*s,y*s,z*s};}
 V operator*(V b)const{return{x*b.x,y*b.y,z*b.z};}
 float dot(V a)const{return x*a.x+y*a.y+z*a.z;}
 V cross(V a)const{return{y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}
 float len()const{return sqrtf(dot(*this));}
 V unit()const{return *this*(1/max(1.e-7f,len()));}
 V rot(float a)const{return{x*cosf(a)-y*sinf(a),y*cosf(a)+x*sinf(a),z};}
 V yaw(float a)const{return{x*cosf(a)+z*sinf(a),y,z*cosf(a)-x*sinf(a)};}
};
V X{1,0,0},Y{0,1,0},Z{0,0,1},W{1,1,1};
V mix(V a,V b,float t){return a+(b-a)*t;}
V rgb(int h){return{float(h>>16&255),float(h>>8&255),float(h&255)};}
#include "valley.h"
enum Mat{FLOOR,SATIN,PLASTIC,GLOW,SILVER,INK,VELVET,SOFT,SKIN,SKY,BLUSH,GLINT,WOOD,BRASS,IRIS,ROSE,POWDER};
struct Vertex{V p,n;};
struct Pixel{float z=1000; V n,c; int m=0;};
struct Cam{V aim;float height,yaw,pitch,dist;};
int width=540,height=960;
struct Studio {
 // Per-camera state. The render pool may straddle the glass at one time.
 int look=stageLook;
 Valley valley=stock[stageLook];
 int w=width,h=height;
 V eye,right,up,back;
 float focal=0,focus=0; int solo=-1; float lightBeat=0,festive=0;
 V soloCenter{},soloSize{},headlight{};
 bool headlit=false;
 struct Shadow{V p; float r,opacity;};vector<Shadow> shadows,footprints;
 // Soft additive light around practicals.
 struct Lamp{V p;float r;V c;};vector<Lamp> lamps;
 void lamp(V p,float r,int col,float gain){if(gain>.2f)lamps.push_back({scaled(p),r*scaleModel,rgb(col)*(gain/255)});}
 #include "dots.h"
 vector<Pixel> buf;
 vector<V> frame;
 vector<unsigned char> out;
 Studio():buf(w*h),frame(w*h),out(w*h*3){}
 void start(Cam c){
   fill(buf.begin(),buf.end(),Pixel());
   headlit=false;dots.clear();soloSize={};focus=c.dist; shadows.clear();footprints.clear();lamps.clear();right=X.yaw(c.yaw);back=V{0,sinf(c.pitch),cosf(c.pitch)}.yaw(c.yaw);up=back.cross(right);
   eye=c.aim+back*c.dist;focal=h*c.dist/c.height;
 }
 float scaleModel=1;
 V scaleFoot={0,-1.57,.32};
 V scaled(V p)const{return scaleModel==1?p:scaleFoot+(p-scaleFoot)*scaleModel;}
 V pivot{};
 float turnSin=0,turnCos=1;
 void turnAt(V anchor,float angle){
   pivot=anchor;turnSin=sinf(angle);turnCos=cosf(angle);
 }
 V swivel(V a)const{
   return {a.x*turnCos+a.z*turnSin,a.y,a.z*turnCos-a.x*turnSin};
 }
 Vertex proj(V p,V n){
   if(turnSin!=0){
      p=pivot+swivel(p-pivot);
      n=swivel(n);
   }
   return projectWorld(scaled(p),n);
 }
 Vertex projectWorld(V p,V n){
   p=p-eye;float z=-p.dot(back),s=focal/z;
   return {{w*.5f+p.dot(right)*s,h*.5f-p.dot(up)*s,z},{n.dot(right),n.dot(up),n.dot(back)}};
 }
 bool moonlit=false,ridgeLayer=false;
 float outside=0;
 float firstLight=0,sunUp=0,fireGlow=0;
 void tri(Vertex a,Vertex b,Vertex c,V col,int m){
   // The camera can be inside the footprint of the snow bed. Some of its
   // broad triangles then straddle the lens plane. Clip these to the near
   // plane in camera coordinates, preserving the visible snow.
   if(m==POWDER&&min({a.p.z,b.p.z,c.p.z})<.12f){
      constexpr float nearZ=.121f;
      Vertex ring[]={a,b,c,a}, polygon[4];
      int count=0;
      for(int k=0;k<3;k++){
         const Vertex &u=ring[k],&v=ring[k+1];
         bool keep=u.p.z>=nearZ;
         if(keep)polygon[count++]=u;
         if(keep!=(v.p.z>=nearZ)){
            float f=(nearZ-u.p.z)/(v.p.z-u.p.z);
            V q=(u.p*(u.p.z*(1-f))+v.p*(v.p.z*f))*(1/nearZ);
            polygon[count++]={{q.x,q.y,nearZ},mix(u.n,v.n,f)};
         }
      }
      for(int k=2;k<count;k++)tri(polygon[0],polygon[k-1],polygon[k],col,m);
      return;
   }
   V d=b.p-a.p,e=c.p-a.p;
   float det=d.x*e.y-d.y*e.x;
   if(fabsf(det)<.0001f||min({a.p.z,b.p.z,c.p.z})<.12f)return;
   int x0=max(0,(int)ceilf(min({a.p.x,b.p.x,c.p.x}))),x1=min(w-1,(int)floorf(max({a.p.x,b.p.x,c.p.x})));
   int y0=max(0,(int)ceilf(min({a.p.y,b.p.y,c.p.y}))),y1=min(h-1,(int)floorf(max({a.p.y,b.p.y,c.p.y})));
   if(x1<x0||y1<y0)return;
   float ux=e.y/det,uy=-e.x/det,vx=-d.y/det,vy=d.x/det;
   float za=1/a.p.z,zb=1/b.p.z-za,zc=1/c.p.z-za;
   Pixel *px=buf.data();
   for(int y=y0;y<=y1;y++){
     float u=ux*(x0-a.p.x)+uy*(y-a.p.y),v=vx*(x0-a.p.x)+vy*(y-a.p.y);
     for(int x=x0;x<=x1;x++,u+=ux,v+=vx){
       if(u<-.0001f||v<-.0001f||u+v>1.0001f)continue;
       auto &p=px[y*w+x];float z=1/(za+u*zb+v*zc);
       if(z>=p.z)continue;
       p={z,a.n*(1-u-v)+b.n*u+c.n*v,col,m+(moonlit?32:0)+(ridgeLayer&&look>=6?64:0)};
     }
   }
 }
 template<typename F> void grid(int a,int b,F point,int color,int mat){
   if(a>160)abort();Vertex r[2][161];V col=rgb(color);
   for(int j=0;j<=b;j++)for(int i=0;i<=a;i++){
     auto &t=r[j%2],&u=r[1-j%2];t[i]=point(i*tau/a,j);
     if(i&&j){tri(u[i-1],t[i-1],t[i],col,mat);tri(t[i],u[i],u[i-1],col,mat);}
   }
 }
 void egg(V p,V s,int color,int mat=SATIN,float roll=0,float yaw=0,float power=1,float hinge=0){
   float size=max({s.x,s.y,s.z})*scaleModel*focal/max(.1f,(eye-scaled(p)).dot(back));
   int a=size>160?80:size>60?48:size>20?28:size>8?18:10,b=a/2;
   V ex=X.rot(roll).yaw(yaw),ey=Y.rot(roll).yaw(yaw),ez=Z.yaw(yaw);
   if(hinge!=0){V axis=ey;
      ey=axis*cosf(hinge)+ez*sinf(hinge);
      ez=ez*cosf(hinge)-axis*sinf(hinge);
   }
   grid(a,b,[&](float u,int j){
      float v=PI*(j/(float)b-.5f),l=cosf(v);
      V q{cosf(u)*l,sinf(v),sinf(u)*l},n=q;
      if(power!=1){
         auto sp=[](float x,float f){return copysignf(powf(abs(x),f),x);};
         n={q.x*sp(l,1-power),sp(q.y,2-power),q.z*sp(l,1-power)};
         q={cosf(u)*sp(l,power),sp(q.y,power),sinf(u)*sp(l,power)};
      }
      return proj(p+ex*(s.x*q.x)+ey*(s.y*q.y)+ez*(s.z*q.z),(ex*(n.x/s.x)+ey*(n.y/s.y)+ez*(n.z/s.z)).unit());
   },color,mat);
 }
 void ball(V p,float r,int c,int m=SATIN){egg(p,W*r,c,m);}
 void tube(V p,V q,float rad,int c,int m=SATIN,bool caps=false,float end=-1){
   V dir=(q-p).unit();V a=dir.cross(abs(dir.y)>.92?Z:Y).unit(),b=dir.cross(a);
   if(end<0)end=rad;
   grid(rad>.6?80:rad>.14?36:16,1,[&](float u,int j){
    V n=a*cosf(u)+b*sinf(u);
    return proj((j?q:p)+n*(j?end:rad),(n+dir*((rad-end)/(q-p).len())).unit());
   },c,m);
   if(caps){ball(p,rad,c,m);ball(q,end,c,m);}
 }
 void ring(V p,V dir,float r,float rad,int c,int mat=PLASTIC,float arc=tau,float offset=0){
   dir=dir.unit();V a=dir.cross(abs(dir.y)>.92?Z:Y).unit(),b=dir.cross(a);
   int steps=r>1?112:r>.18?56:28;
   grid(steps,12,[&](float u,int j){
    float t=u/tau*arc+offset;V d=a*cosf(t)+b*sinf(t);
    V n=d*cosf(j*tau/12)+dir*sinf(j*tau/12);return proj(p+d*r+n*rad,n);
   },c,mat);
 }
 void disc(V p,V dir,float r,int c,int m=SATIN){
   dir=dir.unit();V a=dir.cross(abs(dir.y)>.92?Z:Y).unit(),b=dir.cross(a);
   grid(r>1?96:40,1,[&](float u,int j){return proj(p+(a*cosf(u)+b*sinf(u))*(r*j),dir);},c,m);
 }
 void drum(V p,float r,float ht,int c,int m=PLASTIC){
    tube(p,p+Y*ht,r,c,m);disc(p+Y*ht,Y,r,c,m);
 }
 V light(Pixel &p,V ray,float ao,float y){
   V n=p.n.unit();float edge=1-sat(n.dot(ray)),f=sq(edge);
   float k=n.dot({-.64,.615,.455}),l=sat(.48f+.55f*k),rim=sat(n.x*.76f+n.y*.56f-n.z*.34f);
   V color=p.c;
   if(p.m==GLOW)return color*1.025f;
   if(p.m==WOOD||p.m==BRASS){
      V ref=n*(2*n.dot(ray))-ray;
      float top=smooth((ref.y+.075f)/.12f),strip=expf(-sq((ref.y-.66f)/.18f));
      float softbox=sq(sat(1-sq((ref.x+.5f)/.34f)))*sat(ref.z*4)*smooth((ref.y+.8f)/.45f);
      float edgeLight=smooth((abs(ref.x)-.79f)/.14f);
      if(p.m==BRASS){
         return color*(.43f+top*.29f+l*.18f+strip*.16f+f*.23f)+V{142,116,94}*(softbox+strip*.61f+edgeLight*.78f)+V{31,2,6}*sat(-ref.y);
      }
      return color*(.34f+.55f*l+.11f*top)+V{77,43,24}*(softbox*.59f+edgeLight*.33f+strip*.63f+f*.37f)+V{16,1,17};
   }
   if(p.m==GLINT)return color*1.22f;
   if(p.m==SKY){
      V sky=mix({24,37,66},color,smooth(.04f+1.1f*y/h));
      return sky+V{9,6,18}*(lightBeat*.15f+.3f);
   }
   float sh=.49f+.507f*l+.042f*n.y;
   V base=color*sh+V{21,8,21}*sq(1-l)+V{11,8,17}*sat(-n.y);
   float spec=sat(n.dot({-.37,.46,.808}));
   float bright=sq(sq(spec));bright=sq(bright);
   base=base+V{54,79,80}*sq(rim)+V{37,26,22}*f+V{20,17,13}*bright;
   if(p.m==INK)base=color*(.75f+.26f*l)+V{19,12,22}*f;
   if(p.m==PLASTIC||p.m==SILVER||p.m==SATIN||p.m==FLOOR){
      // Painted wood and brushed brass. Soft steps, no reflected studio windows.
      float value=color.dot({.3,.56,.14});
      V tint=mix(color,W*value,.16f);
      float wash=.46f+.22f*l+.17f*smooth((l-.25f)/.43f)+.095f*smooth((l-.67f)/.26f);
      base=tint*wash+mix({18,19,32},{17,12,5},l)+V{24,34,48}*sq(rim)+V{31,25,19}*sq(bright);
      if(p.m==SILVER)base=base+V{16,11,5}*sq(spec)+V{8,6,4}*f;
      if(p.m==FLOOR)base=base*V{.91,.935,.986};
   }
   if(p.m==IRIS){
     float under=smooth((-n.y+.25f)/1.15f);
     base=mix({29,16,32},{117,51,47},under)+V{12,4,9}*sq(spec);
     base=mix(base,{32,14,31},smooth((edge-.235f)*2.4f));
     ao=0;
   }
   if(p.m==ROSE){
     base=mix(color,V{255,155,162},smooth((.69f-l)*2.3f)*.42f+sat(edge)*.53f);
     base=base*(.89f+.178f*l);ao*=.37f;
   }
   if(p.m==VELVET)base=color*(.84f+.16f*l)+V{8,4,7}*f;
   if(p.m==SOFT||p.m==POWDER){
     // Wrapped key, peach bounce, cool grazing light and a milky transmission edge.
     float wrap=smooth((k+.84f)*.607f), g=sat(n.y*.81f-n.x*.54f);
     float bounce=sq(sat(-n.y*.96f+n.x*.21f));
     V fill=mix(V{.69,.53,.665},V{.99,.98,.954},wrap);
     base=color*fill+V{18,2,7}*(1-wrap)+V{55,23,12}*bounce;
     base=base+V{99,126,156}*(sq(rim)*(.75f+.16f*lightBeat))+V{25,18,13}*sq(g);
     base=base+V{55,37,24}*f+V{9,9,8}*bright;
     ao*=.802f;
   }
   if(p.m==SKIN){
     // A wide warm source above the left cheek. Keep the turning plane
     // in shadow, with the snow reflecting onto the chin from below.
     V L={-.658f,.701f,.274f};
     float key=smooth(.433f+.629f*n.dot(L));
     float turn=1-smooth((n.dot(ray)-.061f)/.705f);
     float fresnel=1-sat(n.dot(ray));
     float chin=sq(sat(n.dot({.187f,-.964f,.167f})));
     float wrap=sat(n.dot({.864f,.383f,-.339f}));
     float glint=sat(n.dot({-.438f,.549f,.713f}));
     float pearl=sq(sq(sq(glint)));
     float sheen=sq(sq(sq(pearl)));
     V ambient=color*V{.431f,.391f,.484f}+V{15,20,38};
     V day=color*V{.978f,.937f,.895f}+V{6,3,2};
     base=mix(ambient,day,key)*(1-.129f*turn);
     float plush=sat((1-p.n.len())/.53f);
     float glimmer=sat(1.f-sq((n.y-.513f)/.171f)-sq((n.x+.415f)/.258f));
     base=base+V{61,62,63}*(sq(glimmer)*sat(n.z*2)*(1-.96f*plush));
     base=base+V{62,36,28}*chin+V{9,9,14}*(1-key);
     base=base+V{127,146,169}*sq(wrap)+V{39,39,56}*sq(fresnel);
     base=base+V{18,16,15}*pearl+V{20,21,22}*sheen;
     // Rice starch softens very small forms. Light from the snow
     // can travel through a thin hand and fill the crook of the arm.
     base=mix(base,color*V{.86f,.792f,.825f}+V{9,5,16},.267f*plush);
     ao*=.26f;
   }
   if(p.m==BLUSH)base=color*(.775f+.232f*l)+V{19,8,17}*edge;
   if(p.m==INK){
     float pool=sq(sat(-n.y+.12f));
     base=base+V{69,25,22}*pool+V{33,25,39}*bright;
   }
   return base*V{1-ao*.76f,1-ao*.89f,1-ao*.8f};
 }
 #include "gouache.h"
 void finish(){
   int bw=(w+7)/8,bh=(h+7)/8;
   auto skyFall=[](float u){return expf(-u*u);};
   const V sun=V{.143f,.075f+.118f*sunUp,-1.f}.unit();
   const V source={sun.dot(right),sun.dot(up),sun.dot(back)};
   const V sideSun=V{.65f,.41f,-.64f}.unit();
   const V key={sideSun.dot(right),sideSun.dot(up),sideSun.dot(back)};
   vector<V> bloom(bw*bh),tmp(bw*bh);
   for(int y=0;y<h;y++)for(int x=0;x<w;x++){
     int i=y*w+x;Pixel &p=buf[i];
     bool summit=p.m>=64;if(summit)p.m-=64;
     bool far=p.m>=32;if(far)p.m-=32;
     V ray=V{(w*.5f-x)/focal,(y-h*.5f)/focal,1}.unit(),c;
     if(p.z>=999){
        float dir=up.y*ray.y+back.y*ray.z;
        V night=mix({13,15,57},{50,85,151},smooth(.81f+dir*1.51f));
        c=mix(night,mix({9,13,46},{44,98,148},smooth(.42f+dir*1.66f)),outside);
        if(look){
            float arch=smooth((dir+.254f)*3.2f);
            c=mix(rgb(valley.zenith),rgb(valley.horizon),.044f+.956f*arch);
            if(look>=6)c=winterSky(back*(-ray.z)-up*ray.y-right*ray.x);
            c=c*(1-.124f*outside);
        }
        if(firstLight>0){
            // The light travels up the valley, low apricot into powder blue.
            // Keep the aurora and early stars visible behind the first bursts.
            V d=back*(-ray.z)-up*ray.y-right*ray.x;
            float nearSun=1+ray.dot(source);
            float wave=.148f+.032f*sinf(d.x*12.8f+.8f)+.014f*sinf(d.x*38.4f);
            V high=mix(V{87,81,163},V{100,167,224},sunUp);
            V rose=mix(V{255,155,124},V{251,203,177},sunUp);
            V sky=mix(rose,high,smooth((d.y-.049f)/.276f));
            if(look==6||look==9||look==10){
                float blue=look==10?.45f:1.f;
                V apricot=mix(V{255,193,142},V{255,217,163},sunUp);
                V day=mix(V{120,129,159},V{140,188,202},sunUp);
                day=mix(V{193,184,167},day,blue);
                sky=mix(apricot,day,smooth((d.y-.017f-.106f*sunUp)/.203f));
                if(look==6){
                    // The winter sun rises into the blue edge of the
                    // existing afterglow. Keep hue continuity through midnight.
                    V softSun=mix(V{255,201,150},V{255,227,174},sunUp);
                    V winterBlue=mix(V{72,92,148},V{118,187,221},sunUp);
                    sky=mix(softSun,winterBlue,smooth((d.y-.038f-.113f*sunUp)/.202f));
                }
            }
            float streamer=skyFall((d.y-wave)*44)*(.37f+.22f*cosf(d.x*39.f));
            sky=sky+V{28,13,22}*streamer;
            sky=sky+V{41,21,6}*skyFall(nearSun*61.f);
            sky=sky+V{56,64,57}*skyFall(nearSun*333.f);
            sky=mix(sky,{366,349,306},smooth((.000701f-nearSun)/.00019f));
            float opening=smooth((firstLight-.23f*d.y)/.92f);
            c=mix(c,sky,opening);
        }
     }
     else {
       float ao=0;
       if(p.m!=GLOW&&p.m!=SKY){
        float scale=p.z/focal;
        static const V taps[]={{1,0},{-.6,.8},{0,-1.7},{1.4,1.6},{-2.8,-.5},{2.7,-2.1},{-1.1,4.1},{-2.8,-4.4},{6,.8},{-6,3},{2,-9},{4,9},{-12,-4},{13,-7},{-5,16},{-11,-17}};
        float a=rnd(x+y*w)*tau,cs=cosf(a)*(.017f/scale),sn=sinf(a)*(.017f/scale);
        for(V t:taps){
         int dx=roundf(t.x*cs-t.y*sn),dy=roundf(t.x*sn+t.y*cs);
         if(unsigned(x+dx)>=unsigned(w)||unsigned(y+dy)>=unsigned(h))continue;
         float dz=p.z-buf[i+dy*w+dx].z;
         if(abs(dz)>.6f)continue;
         V dv={dx*scale,-dy*scale,dz};float d=dv.len();
         ao+=sat((dv.dot(p.n)-.002f)/(d+.0001f)-.065f)*sat(1-d*1.7f);
        }
       }
       c=light(p,ray,min(.65f,ao*.088f),y);
       if(p.m==SKIN||p.m==SOFT){
          // Powder grain with fine, sparsely distributed rice starch flecks.
          float seed=rnd(i*17+3),grain=seed+rnd(i*7+529)-1;
          float flour=sq(sat((seed-.968f)*31))*sat(p.n.y+.45f);
          c=c+V{1,.94,.91}*(grain*8.f+flour*21);
       }
       if(p.m==PLASTIC||p.m==SILVER||p.m==SATIN){
          float tooth=(rnd(i*7+391)-.5f)*7.f+(rnd(x/3+y/3*w)-.5f)*3.f;
          c=c+V{1,.93,.86}*tooth;
       }
       if(p.m==WOOD){
         V pt=eye+(right*((x-w*.5f)/focal)+up*((h*.5f-y)/focal)-back)*p.z;
         float g=pt.y*59+2*sinf(pt.x*2.1f+pt.y*6)+sinf(pt.z*3+pt.x*4+pt.y*2);
         c=c+V{1,.62,.46}*(4*sinf(g)+3*sinf(g*1.91f)+6*(rnd(i)-.5f));
       }
       // Soft occlusion follows the bases as they squash and spring back.
       if((p.m==POWDER&&p.n.y>.11f)||(p.m==SKIN&&p.n.y<-.085f)){
          // One small patch of ambient occlusion under each load-bearing
          // half. On a raised heel the snow gets its light back.
          const bool underside=(p.m==SKIN);
          V pt=eye+(right*((x-w*.5f)/focal)+up*((h*.5f-y)/focal)-back)*p.z;
          float occlusion=0;
          for(const auto& print:footprints){
              V delta=print.p-pt;
              if(underside){
                  if(delta.y<-.524f*print.r||delta.y>.14f*print.r)continue;
                  float dist=(sq(delta.x)+sq(delta.z))/(print.r*print.r);
                  float low=1-smooth((.05f-delta.y/print.r)*1.81f);
                  occlusion=max(occlusion,.54f*low*sat(1-.51f*dist));
              }else{
                  if(delta.y<-.23f*print.r||delta.y>1.1f*print.r)continue;
                  float dist=(sq(delta.x)+sq(delta.z))/(print.r*print.r);
                  float lift=smooth(1-delta.y/print.r)*smooth((delta.y/print.r+.23f)*5.5f);
                  occlusion+=print.opacity*sq(sat(1-dist))*lift;
              }
          }
          float shade=min(.69f,occlusion)*smooth(underside?-p.n.y:p.n.y+.12f);
          c=c*V{1-.712f*shade,1-.786f*shade,1-.635f*shade};
       }
       if(soloSize.x>0&&soloSize.x<1.18f&&
          (p.m==SKIN||p.m==POWDER||p.m==FLOOR||p.m==SOFT||p.m==PLASTIC||p.m==BRASS||p.m==SATIN)){
          V pt=eye+(right*((x-w*.5f)/focal)+up*((h*.5f-y)/focal)-back)*p.z;
          V delta=pt-soloCenter;
          float fall=-delta.y-soloSize.y;
          if(fall>-.068f&&fall<1.54f*soloSize.x){
              float h=max(0.f,fall);
              float width=soloSize.x*.859f+h*.864f;
              float spot=sq(sat(1-(sq(delta.x-.175f*h)+sq(delta.z+.112f*h))/(width*width)));
              float v=.728f*spot*sat(1-h/(1.54f*soloSize.x))*smooth(p.n.y+.11f);
              c=c*V{1-.353f*v,1-.651f*v,1-.455f*v};
          }
       }
       if(p.m==FLOOR){
          V pt=eye+(right*((x-w*.5f)/focal)+up*((h*.5f-y)/focal)-back)*p.z;
          float dim=0;
          for(auto &v:shadows){
            if(fabsf(pt.y-v.p.y)>.35f)continue;
            // Locate the shadow on the stage surface.
            // Meet the floor plane along the ray instead.
            V dir=pt-eye;
            V u=eye+dir*((v.p.y-eye.y)/dir.y)-v.p;
            dim+=v.opacity*sq(sat(1-(sq(u.x)+sq(u.z))/(v.r*v.r)));
          }
          dim=min(.69f,dim);
          c=c*V{.935f-.62f*dim,.935f-.86f*dim,.945f-.56f*dim};
       }
     }
     if(look>=6&&far&&p.m==GLOW){
        float z=eye.z+p.z*((x-w*.5f)*right.z/focal+(h*.5f-y)*up.z/focal-back.z);
        c=mix(c,rgb(valley.veil),smooth((-z-1.f)/9.f)*.37f);
     }
     if(far&&p.m!=GLOW&&p.m!=GLINT){
        // Indigo skylight in the village. The singers, train and windows
        // receive their own warm practical lighting.
        const bool ice=p.m==SOFT||p.m==POWDER;
        float bridge=smooth((p.z-12.f)*.077f);
        float shade=.5f+.5f*sat(p.n.y);
        if(look){
            V world=eye+(right*((x-w*.5f)/focal)+up*((h*.5f-y)/focal)-back)*p.z;
            float distance=smooth((-world.z+2.f)/18.f);
            V iceTint=valley.frost*mix({.59,.62,.74},{1.05,1.04,1.02},shade);
            c=c*(ice?iceTint:valley.dusk)+valley.air;
            c=c*(1-.111f*outside);
            // Aerial perspective is measured in world space so that it
            // stays with the distant ridges through the entrance shot.
            float transfer=(.064f+valley.depth*distance)*(.92f+.21f*outside);
            c=mix(c,rgb(valley.veil),transfer);
            if(ice){
                float stage=sq(sat(1-sq(world.x/6.5f)-sq((world.z-3.6f)/7.65f)));
                c=c+V{30,25,18}*(stage*(1-.58f*firstLight));
            }
            if(look>=6)c=landscape(c,world,p.n,p.m,summit);
        }else{
        V tint=ice?mix(V{.429,.56,.767},V{.714,.8,.946},shade):V{.77,.737,.848};
        c=c*tint+V{8,11,29};
        c=c*V{1-.129f*outside,1-.112f*outside,1-.068f*outside};
        c=mix(c,V{74,108,166},(.26f+.083f*outside)*bridge);
        }
        if(p.m==POWDER){
           V q=eye+(right*((x-w*.5f)/focal)+up*((h*.5f-y)/focal)-back)*p.z;
           float road=smooth((q.z-4.55f)/1.88f)*(1-smooth((q.z-11.24f)/1.39f));
           float center=q.x-.42f*sinf(q.z*1.184f);
           float lane=(.5f+.35f*sinf(q.z*1.03f))*sat(1-sq(center/2.24f))*road;
           float rail=abs(hypotf(q.x,q.z+5.52f)-18.6f);
           float shade=sat(1-sq(rail/1.531f))*.47f;
           float lit=0;
           auto disk=[&](float x,float z,float r){
              return sq(sat(1-(sq(q.x-x)+sq(q.z-z))/(r*r)));
           };
           shade+=.056f*disk(0,3.28f,4.28f);
           if(q.z<8.2f&&q.z>-.65f&&abs(q.x)<5.4f)for(const auto &spot:shadows){
              if(abs(spot.p.z-q.z)>spot.r||abs(spot.p.x-q.x)>spot.r)continue;
              shade+=spot.opacity*disk(spot.p.x,spot.p.z,spot.r);
           }
           shade+=.41f*(disk(-2.516f,7.28f,1.03f)+disk(2.969f,9.284f,1.1f));
           shade+=.38f*(disk(-2.63f,10.38f,.91f)+disk(3.31f,8.385f,.98f));
           lit=.92f*(disk(-2.63f,10.38f,2.19f)+disk(3.31f,8.385f,2.26f));
           lit+=.226f*disk(0,5.47f,1.857f);
           lit+=.49f*disk(abs(q.x),5.79f,3.21f);
           if(headlit&&rail<4.5f){
               // A soft pool of lamplight on the snow just ahead of the engine.
               float lens=sq((q.x-headlight.x)/2.45f)+sq((q.z-headlight.z)/1.747f);
               c=c+V{64,39,12}*sq(sat(1-lens));
           }
           float glint=sq(sat((rnd(i*71+406)-.98f)*50.f));
           c=c*(1.f-.53f*shade-.156f*lane)+V{83,42,4}*lit+W*(glint*32);
        }
     }
     if(p.z<999&&(firstLight>0||fireGlow>0)){
        // The snow and the east-facing roof slopes catch the light before
        // the soft skin does. No exposure change on the eyes or smile.
        float angle=sat(.18f+.86f*p.n.dot(key));
        float upFace=sat(p.n.dot({right.y,up.y,back.y}));
        float side=sat(.73f-p.n.dot(ray));
        if(far&&p.m!=GLOW&&p.m!=GLINT){
            bool snow=p.m==SOFT||p.m==POWDER;
            V ambient=snow?V{18,12,4}:V{12,7,5};
            V warmth=snow?V{49,25,6}:V{39,20,7};
            float front=smooth((p.z-focus*.71f)/11);
            float direction=.27f+.62f*angle+.32f*upFace;
            if(look==6){
                // A travelling pool of sunrise climbs from the mountain tips.
                V q=eye+(right*((x-w*.5f)/focal)+up*((h*.5f-y)/focal)-back)*p.z;
                float receive=smooth((firstLight-.015f-.316f*sat((q.z+11.f)/23.f))/.61f);
                float localLight=.33f*firstLight+.67f*receive;
                float room=1-.66f*smooth((c.dot({.26f,.66f,.08f})-174.f)/66.f);
                c=c+(ambient+warmth*direction)*(localLight*room);
                c=c+V{11,11,4}*(sat(q.y/7.f)*localLight);
            }else c=c+(ambient+warmth*direction)*firstLight;
            c=mix(c,V{251,197,182},.29f*smooth((p.z-focus-11)/11)*firstLight);
            c=c+V{39,22,16}*(fireGlow*direction*(.69f+.31f*front));
        }else if(p.m==SKIN||p.m==SATIN||p.m==BRASS||p.m==SOFT||p.m==PLASTIC){
            float warm=firstLight*(.8f+.25f*sunUp);
            c=c+(V{9,5,0}+V{34,15,2}*angle+V{33,22,9}*(side*upFace))*warm;
            c=c+V{22,12,8}*(fireGlow*angle);
        }
     }
     frame[i]=c;
   }
   roundEyes();
   for(int y=0;y<h;y++)for(int x=0;x<w;x++){
     int i=y*w+x;V c=frame[i];
     auto curve=[](float x){return x>214?214+41*(1-expf(-(x-214)/49)):x;};
     c={curve(c.x),curve(c.y),curve(c.z)};
     V b=c*sat((c.x+c.y+c.z-587)/105);
     bloom[(y/8)*bw+x/8]=bloom[(y/8)*bw+x/8]+b*(1.f/64);
     int j=i*3;
     out[j]=sat(c.x/255)*255;out[j+1]=sat(c.y/255)*255;out[j+2]=sat(c.z/255)*255;
   }
   // Thin lens. The blur disc grows as |z-focus|/z, so it is zero on the subject,
   // gentle just behind it and never more than a softening far away. Edges spread
   // with their own disc: a soft thing has a soft outline, a sharp one stays sharp.
   const float APERTURE=.234f;
   {
     // Stratify large discs more finely than those around the plane of focus.
     static const auto pattern=[](int n){
       vector<V> positions;
       for(int k=0;k<n;k++){
         float r=sqrtf((k+.5f)/n),a=k*2.39996323f;
         positions.push_back({r*cosf(a),r*sinf(a),r});
       }
       return positions;
     };
     static const auto small=pattern(21),large=pattern(37);
     static thread_local vector<float> depth,coc;depth.resize(w*h);coc.resize(w*h);
     const float most=.030f*w;
     for(int i=0;i<w*h;i++){
       float z=buf[i].z;depth[i]=z;
       coc[i]=min(most,APERTURE*w/focus*max(0.f,abs(z-focus)-1.24f)/z);
     }
     // A distant sky tile must not spread the lens samples of a nearer
     // brass rim over the sky's much larger disc. Surfaces behind the
     // current point already have their accepted radius clipped below.
     // Only blur in front of the focus plane can grow *towards* us.
     const int tw=w/16+1,th=h/16+1;
     vector<float> foreground(tw*th),reach(tw*th);
     for(int y=0;y<h;y++)for(int x=0;x<w;x++){
         const int i=y*w+x;
         if(depth[i]>=focus)continue;
         float &a=foreground[(y/16)*tw+x/16];
         a=max(a,coc[i]);
     }
     int ring=(int)ceilf(most/16);
     for(int y=0;y<th;y++)for(int x=0;x<tw;x++)
       for(int v=max(0,y-ring);v<=min(th-1,y+ring);v++)for(int u=max(0,x-ring);u<=min(tw-1,x+ring);u++)
         reach[y*tw+x]=max(reach[y*tw+x],foreground[v*tw+u]);
     for(int y=0;y<h;y++)for(int x=0;x<w;x++){
       int i=y*w+x;V center={float(out[i*3]),float(out[i*3+1]),float(out[i*3+2])};
       const float R=max(coc[i],reach[(y/16)*tw+x/16]);
       if(R<.7f){frame[i]=center;continue;}
       float own=max(.7f,coc[i]);
       V total=center*(1/(own*own));float wt=1/(own*own);
       float spin=tau*rnd(i*13+7),cs=cosf(spin)*R,sn=sinf(spin)*R;
       const auto& disk=R<=6.f?small:large;
       float share=R*R/disk.size();
       for(auto d:disk){
         int u=clamp((int)lroundf(x+d.x*cs-d.y*sn),0,w-1),v=clamp((int)lroundf(y+d.x*sn+d.y*cs),0,h-1);
         int j=v*w+u;
         // Something behind this pixel cannot spill over it further than its own disc.
         float c=depth[j]>depth[i]+.25f?min(coc[j],coc[i]):coc[j];
         c=max(.7f,c);
         float cover=sat(c-d.z*R+.5f);
         if(cover<=0)continue;
         float weight=cover*share/(c*c);
         total=total+V{float(out[j*3]),float(out[j*3+1]),float(out[j*3+2])}*weight;wt+=weight;
       }
       frame[i]=total*(1/wt);
     }
     // Average neighbouring aperture samples where the image is already
     // optically soft. Exclude in-focus geometry, including the dot eyes,
     // so bright distant edges cannot bleed back over the foreground.
     for(int y=0;y<h;y++)for(int x=0;x<w;x++){
       const int i=y*w+x;
       V q=frame[i];
       if(coc[i]>2.f && x>=2 && x+2<w && y>=2 && y+2<h){
          float mixIn=smooth((coc[i]-2.f)/5.f);
          V total={};float count=0;
          for(int a=-2;a<=2;a++)for(int b=-2;b<=2;b++){
              int j=i+a*w+b;
              float weight=(4.f-abs(a))*(4.f-abs(b))*sat((coc[j]-1.5f)*.7f);
              total=total+frame[j]*weight;count+=weight;
          }
          q=mix(q,total*(1.f/count),mixIn);
       }
       out[i*3]=clamp(q.x,0.f,255.f);out[i*3+1]=clamp(q.y,0.f,255.f);out[i*3+2]=clamp(q.z,0.f,255.f);
     }
   }
   for(int pass=0;pass<4;pass++){
    for(int y=0;y<bh;y++)for(int x=0;x<bw;x++){
     V c{};for(int k=-2;k<=2;k++)c=c+bloom[pass%2?clamp(y+k,0,bh-1)*bw+x:y*bw+clamp(x+k,0,bw-1)]*(3-abs(k));
     tmp[y*bw+x]=c*(1.f/9);
    }
    bloom.swap(tmp);
   }
   float gainBack=1/(.067f+.033f*festive);
   for(auto &l:lamps){
     V q=l.p-eye;float z=-q.dot(back);if(z<.5f)continue;
     float s=focal/z,cx=w*.5f+q.dot(right)*s,cy=h*.5f-q.dot(up)*s,R=l.r*s;
     int seen=0;
     for(int k=0;k<9;k++){
       int px=lroundf(cx+(k%3-1)*R*.09f),py=lroundf(cy+(k/3-1)*R*.09f);
       if(px>=0&&py>=0&&px<w&&py<h)seen+=buf[py*w+px].z>z-.3f;
       else seen++;
     }
     if(!seen)continue;
     float amp=gainBack*seen/9.f;
     int x0=max(0,int((cx-R)/8)),x1=min(bw-1,int((cx+R)/8)+1),y0=max(0,int((cy-R)/8)),y1=min(bh-1,int((cy+R)/8)+1);
     for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
       float d=(sq(x*8+4-cx)+sq(y*8+4-cy))/(R*R);
       if(d<1)bloom[y*bw+x]=bloom[y*bw+x]+l.c*(amp*sq(1-d)*sq(1-d));
     }
   }
   for(int y=0;y<h;y++)for(int x=0;x<w;x++){
    float u=x*.125f,v=y*.125f;int a=u,b=v,d=min(a+1,bw-1),e=min(b+1,bh-1);
    V c=mix(mix(bloom[b*bw+a],bloom[b*bw+d],u-a),mix(bloom[e*bw+a],bloom[e*bw+d],u-a),v-b);
    float vig=.998f-.155f*(sq(float(x)/w-.5f)+sq(float(y)/h-.5f))*2;
    int i=y*w+x;float noise=2.6f*(rnd(i)-.5f);
    float g[3],lum=0;
    for(int j=0;j<3;j++){g[j]=out[3*i+j]*vig+(&c.x)[j]*(.067f+.033f*festive);lum+=g[j]*(j==0?.3f:j==1?.59f:.11f);}
    for(int j=0;j<3;j++){
      // A little more chroma and a gentle S. Highlights roll off, blacks stay blue.
      float q=lum+(g[j]-lum)*1.11f,n=sat(q/255);
      q=255*(n+.16f*n*(1-n)*(2*n-.92f));
      out[3*i+j]=clamp(q+noise,0.f,255.f);
    }
   }
 }
};
