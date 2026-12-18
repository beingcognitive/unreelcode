#pragma once
#include "sea.h"
// Surface coordinates run from rostrum (0) to flukes (1).
struct Station{float u,top,bottom,width;};
Station body[]={
 {0,.020f,.016f,.003f},{.005f,.028f,.002f,.021f},{.016f,.031f,-.016f,.037f},
 {.042f,.039f,-.039f,.054f},{.090f,.047f,-.060f,.069f},{.144f,.061f,-.075f,.077f},
 {.192f,.084f,-.085f,.081f},{.254f,.092f,-.092f,.085f},{.347f,.089f,-.093f,.086f},
 {.421f,.082f,-.089f,.079f},{.506f,.072f,-.076f,.064f},{.589f,.059f,-.056f,.050f},
 {.664f,.051f,-.041f,.038f},{.723f,.043f,-.034f,.030f},{.809f,.033f,-.026f,.021f},
 {.875f,.025f,-.023f,.016f},{.94f,.015f,-.014f,.019f},{.98f,.005f,-.004f,.009f},{1,0,0,0}};
V section(float u){
 int i=0;while(i<17&&body[i+1].u<u)i++;
 auto at=[](int k){auto s=body[k];return V{s.top,s.bottom,s.width};};
 int l=max(i-1,0),r=min(18,i+2);
 float d=body[i+1].u-body[i].u,x=(u-body[i].u)/d;
 return mix(at(i),at(i+1),sm(0,1,x))+(at(i+1)-at(l))*(sq(1-x)*x*d/(body[i+1].u-body[l].u))-(at(r)-at(i))*(sq(x)*(1-x)*d/(body[r].u-body[i].u));
}
float mouth(float u){return .016f+.003f*sinf(u*24)-.046f*sm(.028f,.226f,u)+.011f*sm(.19f,.24f,u);}
struct Star{V pos,c;float spark,phase,flow;int part;};
vector<Star> skin;
void initWhale(){
 Rng g{12000};
 V frost{.41f,.92f,1},sea{.009f,.18f,.41f}, ice{.025f,.58f,.87f};
 for(int i=0;i<648000;i++){
   float u=g.f(),a=pi*g.s();
   V P=section(u);
   float y=mix(P.y,P.x,.5f+.5f*cosf(a)),z=P.z*sinf(a);
   float n=fb(u*12+4.6f*z,y*20+6*z), grain=fb(u*85,y*105+z*51,4);
   float rim=ga(sinf(a)*4);
   float chin=sm(mouth(u)+.002f,mouth(u)-.003f,y)*(1-sm(.218f,.31f,u));
   float lower=max(chin,sm(1.81f,2.4f,abs(a)));
   float ventral=lower*(1-sm(.31f,.62f,u));
   float lip=ga((y-mouth(u))/.0018f)*(1-sm(.208f,.236f,u));
   float throat=(pi-abs(a))/(.35f+.65f*sm(0,.14f,u))*(1+sm(.18f,.58f,u)*.35f);
   float groove=ga(sinf(throat*33+u*4)*3.5f)*ventral;
   float edge=ga((y-mouth(u)+.0036f)/.002f)*(1-sm(.21f,.243f,u));
   z*=1+.059f*chin-.105f*lip-.01f*groove;
   y+=.0013f*grain;
   float back=sm(.95f,.08f,abs(a));
   float seams=ga(6*sinf(a*32+u*12+2*n+.48f*grain));
   float mottled=sm(.09f,.65f,n+.5f*grain);
   float stars=g.f();
   float flakes=sm(.968f,1,stars)*(.36f+3*mottled);
   float patterns=ga((n+.25f*grain)*21);
   V c=sea*(.073f+.19f*mottled+.09f*seams);
   c+=ice*(.29f*back+.65f*rim+.24f*mottled+.15f*seams+.18f*patterns);
   c+=frost*(.09f*back+.22f*ventral+.38f*edge+.26f*groove+.13f*rim);
   c=c*(.86f+.85f*n+.30f*grain)*(1-.99f*lip);
   float eye=sqrtf(sq((u-.228f)*.84f)+sq(y+.014f));
   c=c*(.19f+.81f*sm(.004f,.010f,eye))+ice*(.37f*ga((eye-.006f)*810));
   if(eye<.0027f)c=V{1,.62f,.21f}*(2.4f*sm(.0027f,.001f,eye));
   if(eye<.00115f)c=V{.07f,.12f,.135f};
   float w=.45f+P.z*6;
   skin.push_back({{u,y,z},c*w,flakes*(1-lip),g.f()*tau,g.f(),0});
 }
 // Pectorals with tubercles along the leading edge
 for(int side:{-1,1})for(int i=0;i<82000;i++){
   float u=g.f(),a=tau*g.f(),span=.041f*powf(max(0.f,sinf(pi*powf(u,.72f))),.60f);
   float edge=ga(sinf(a)*5);
   float b=ga(sinf(37*u+1.21f*sinf(9*u))*2);
   float x=.282f+.189f*u+.054f*u*u+span*cosf(a)*(1+.09f*b);
   float y=-.016f-.183f*u-.036f*sinf(pi*u)+.29f*span*sinf(a)-span*cosf(a)*.59f;
   float z=side*(.073f+.158f*u+.28f*span*sinf(a));
   float n=fb(x*25,y*42+z*9);
   V c=mix(ice,frost,sm(.2f,.82f,u+n*.68f))*(.092f+.44f*edge+.37f*sm(.28f,.78f,u+n))*(side>0?.36f:1.f);
   skin.push_back({{x,y,z},c,sm(.946f,1,g.f())*1.3f,g.f()*tau,g.f(),side});
 }
 for(int side:{-1,1})for(int i=0;i<49500;i++){
   float u=g.f(),v=g.f();
   float lead=.874f+.152f*powf(u,1.54f);
   float end=.971f+.055f*u+.023f*sqrtf(sinf(pi*u))+.002f*sinf(u*60);
   float x=mix(lead,end,v),z=side*.154f*u;
   float y=.019f*sin(pi*u)+.006f*sinf(pi*v)*g.s();
   V c=mix(ice,frost,v)*(.083f+.29f*powf(abs(2*v-1),7)+.13f*ga(9*sinf(54*u+8*v)));
   skin.push_back({{x,y,z},c,sm(.955f,1,g.f()),g.f()*tau,g.f(),2});
 }
 for(int i=0;i<11000;i++){
   float u=g.f(),v=g.f();
   float y=.045f+.044f*u,x=.57f+.136f*u+v*(.17f-.136f*u-.049f*sinf(pi*u));
   skin.push_back({{x,y,g.s()*(1-u)*.013f},ice*(.15f+.44f*sq(v)),sm(.95f,1,g.f()),g.f()*tau,g.f(),0});
 }
}
void Sea::whale(){
 if(t<13.1f||t>33.5f)return;
 float approach=sm(12,21.5f,t);
 float glide=max(t-20.f,0.f);
 float X=.425f-1.047f*approach-.041f*glide*glide/(1+.056f*glide);
 float Y=-.041f+.060f*approach+.45f*sm(19,25,t)+.56f*sm(24,31,t);
 float L=.80f+.775f*approach+1.32f*sm(19,27,t);
 float angle=.185f-.094f*approach-.39f*sm(19,26,t);
 float roll=.5f+.38f*sinf((t-17)*.61f);
 float yaw=.34f-.57f*sm(17,26,t);
 // Three cool wavefronts travel back to the caller.
 for(float at:reply){
    float age=t-at;
    if(age>0&&age<2.6f){
       Rng g{451};
       float start=.425f-1.047f*sm(12,21.5f,at);
       float radius=.05f+.45f*age;
       for(int k=0;k<15400;k++){
         float a=g.s()*1.66f, r=radius*(1+.021f*cosf(a*8+t)+.013f*cosf(a*18-t)-.15f*powf(g.f(),6))+.007f*g.s();
         point(start-r*cosf(a),-.02f+r*sinf(a),V{.11f,.72f,1}*(.29f*powf(g.f(),3)*sm(0,.24f,age)*sm(2.55f,.18f,age)*sm(1.66f,.22f,abs(a))),1.1f);
       }
    }
 }
 float inc=L*816;
 float light=sm(13.1f,17.9f,t)*(1-sm(26,31.5f,t));
 Img mist(w,h);
 vector<float> density(w*h);
 float sp=inc*inc/160000;
 float wing=.54f*sinf(t*1.01f-1.2f);
 V glow{.13f,.82f,1},spark{.57f,.96f,1};
 // Integrate the travelling curvature of the spine, preserving arc length.
 struct Joint{float x,y,c,s,ring;};
 Joint spine[1101];float ax=0,ay=0;
 for(int i=0;i<=1100;i++){
   float u=i*.001f;
   float a=angle+.052f*sinf(t*1.15f-4*u)+.48f*sq(u)*sinf(t*1.42f-6*u);
   float k=0;for(float at:reply)k+=ga((t-at-u*1.78f-.08f)/.16f);
   spine[i]={ax,ay,cosf(a),sinf(a),k};
   ax+=cosf(a)*.001f;ay+=sinf(a)*.001f;
 }
 for(const auto &s:skin){
   V q=s.pos;
   float u=q.x;
   auto j=spine[int(u*1000)];
   float step=u-floorf(u*1000)*.001f;
   if(abs(s.part)==1){
      float f=sm(.072f,.24f,abs(q.z));
      q.y+=wing*.12f*f+.07f*f*(s.part>0);
      q.x+=.038f*wing*f;
   }
   q=q.yz(roll*(.52f+.72f*sm(.53f,.99f,u)));
   V pos=V{j.x+j.c*(q.x-u+step)-q.y*j.s,j.y+j.s*(q.x-u+step)+q.y*j.c,q.z}.xz(yaw);
   float x=X+L*pos.x,y=Y+L*pos.y;
   float dissolve=sm(22.85f,27.9f,t-u*3.2f+s.flow*2.f-1.15f);
   float gather=1-sm(12.75f,17.1f,t-u*1.45f+s.flow*1.5f);
   float drift=dissolve+gather;
   if(drift>0){
     float f=s.phase,v=s.flow;
     x+=gather*(.43f*sinf(f+v*10+t*.44f)+.37f*cosf(v*15+t*.65f)+.35f);
     y+=gather*(.23f*cosf(f+u*8-t*.58f)+.14f*sinf(21*v+t*.76f)+.09f);
     if(dissolve>0){
       // A separate curling wake for each family of points.
       float family=floorf(v*31),k=family*2.39996f;
       float lane=.24f*sinf(k)+.074f*cosf(2*k+u*tau+t*.51f);
       float xx=x+(.34f+1.84f*dissolve+.21f*cosf(f)+.32f*cosf(k))*dissolve;
       float a=xx*3.7f+t*.81f+lane*5;
       float yy=.144f+.125f*sinf(a)+lane+.047f*cosf(a*2+lane*8)+.016f*cosf(f+k*8)+.021f*sinf(f*34+u*15);
       yy+=.28f*sm(27,32,t);
       x=xx;y=mix(y,yy,sm(0,.89f,dissolve));
     }
   }
   float px=.5f*w+h*x,py=.5f*h-h*y;
   if(px<1||py<1||px>w-2||py>h-2)continue;
   float front=sm(.026f,-.046f,q.z);
   float opacity=(.11f+.89f*front)*sp*(1-.84f*gather)*expf(-4.5f*dissolve);
   float r=j.ring;
   V c=s.c*(.67f+1.24f*r+.45f*answer)+glow*(.33f*r);
   float twinkle=.56f+.44f*cosf(s.phase+t*2.6f);
   c+=spark*(s.spark*(.21f+1.35f*twinkle+r));
   c=c*(1-.71f*drift)+mix(glow,V{1,.46f,.14f},sm(.8f,.95f,s.flow))*(drift*s.spark*3.1f);
   float weight=opacity*scale*scale;
   int i=int(px),k=int(py),n=k*w+i;px-=i;py-=k;
   auto put=[&](int idx,float f){density[idx]+=f*weight;mist.p[idx]+=c*(f*weight);};
   put(n,(1-px)*(1-py));put(n+1,px*(1-py));put(n+w,(1-px)*py);put(n+w+1,px*py);
 }
 for(int i=0;i<w*h;i++)if(density[i]>0){
   float rho=density[i];
   float d=light*(1-expf(-rho*.42f));
   p[i]=p[i]*(1-.88f*d)+mist.p[i]*(d*(.84f+.07f*logf(1+rho))/rho);
 }
 // A small warm reflection where the eye meets the caller.
 {
   auto j=spine[228];
   V q=V{.228f,-.014f,-.083f}.yz(roll*.52f);
   V pos=V{j.x-q.y*j.s,j.y+q.y*j.c,q.z}.xz(yaw);
   float k=sm(18.45f,19.5f,t)*sm(23,21,t);
   V color=V{1,.28f,.038f}*k;
   float x=X+L*pos.x,y=Y+L*pos.y;
   point(x,y,color*29,3.7f);
   point(x,y,color*85,13);
   point(x,y,color*285,48);
 }
 // A second population of free-swimming lights catches the bow wave.
 for(int i=0;i<37000;i++){
   const Star &s=skin[i*17];
   float u=s.pos.x;
   auto j=spine[int(u*1000)];
   float f=s.phase,z=s.flow;
   float x=X+L*(j.x*cosf(yaw)+.05f*sinf(f+t*.48f));
   float y=Y+L*(j.y+s.pos.y+(.02f+.19f*sq(z))*cosf(f+t*.39f+u*4));
   float b=powf(.5f+.5f*cosf(t*2+f*7+45*z),5);
   point(x,y,mix(glow,spark,z)*(light*sp*.134f*b*(1-sm(23,26,t))*(.19f+j.ring+.7f*sm(21,26,t))),.84f+1.53f*b);
 }
}

