#pragma once
#include "chelonia.h"
struct Habitat:Animal{
 using Animal::Animal;
 // Five layers move with the optical axis. Position and lighting are evaluated
 // in reef coordinates so the texture stays attached to each outcrop.
 void ravine(){
   if(t<26.1f||t>48.8f)return;
   float enter=sm(26.1f,35,t),exit=sm(40,48.8f,t);
   float visible=sm(26.1f,31,t)*sm(48.8f,44,t);
   float glide=sm(33,40.42f,t);
   float drift=(.42f*(enter-1)-.42f*exit);
   Img scene=half();
   int W=scene.w,H=scene.h;
   for(int layer=0;layer<4;layer++){
     float z=layer/3.f;
     float lift=drift*(.6f+1.21f*z)-.065f*glide*z;
     float X=.015f+.035f*sinf(t*.54f)*z-.071f*glide*z;
     float k=1+.48f*glide*z;
     for(int j=0;j<H;j++)for(int i=0;i<W;i++){
        float x=(i-.5f*W)/H,y=.5f-j/float(H);
        float u=(x-X)/k,v=(y-lift)/k;
        if(v>.11f&&abs(u)<.16f)continue;
        float a=7*u+layer*46,b=6*v+layer*15;
        float r=fb(a,b,6);
        float h1=-.344f+3.1f*u*u+.105f*r-.086f*z;
        float cliff=abs(u)-.232f-.024f*z+.076f*fb(b,a,5)-.16f*v;
        float dist=max(h1-v,cliff);
        if(dist<-.018f)continue;
        float rock=fb(a*5.2f+r,b*5.1f,5);
        float grit=fb(a*28,b*31,3);
        float d=dist+.019f*rock+.006f*grit;
        if(d<0)continue;
        float ledge=sm(.09f,.008f,d);
        float polyps=sm(.21f,.57f,rock+.58f*grit);
        float caustic=lens.get(.31f*a,.24f*b);
        float lum=(.16f+.8f*ledge)*(.55f+.45f*pos(rock)+.37f*grit)*(.65f+.67f*caustic);
        V color=mix(V{.007f,.036f,.040f},V{.091f,.096f,.035f},polyps)*lum;
        color+=V{.003f,.015f,.023f}*(1-.89f*z);
        V& pixel=scene.o(i,j);
        pixel=mix(pixel,color,sat(.49f+.49f*z));
     }
     if(layer==0)continue;
     Rng random{unsigned(76194+2597*layer)};
     auto stroke=[&](V q,float r,V c){
       float x=.5f*W+H*(X+q.x*k),y=H*(.5f-lift-q.y*k);
       if(x<0||y<0||x>W||y>H)return;
       float rad=max(.72f,H*r*k);
       for(int j=max(0,int(y-rad));j<=min(H-1,int(y+rad));j++)
       for(int i=max(0,int(x-rad));i<=min(W-1,int(x+rad));i++){
           float d=(sq(i-x)+sq(j-y))/sq(rad);
           if(d<1)scene.o(i,j)=mix(scene.o(i,j),c,sm(1,.31f,d)*.89f);
       }
     };
     auto branch=[&](auto&& self,V p,float len,float angle,int depth,V coral)->void{
        float phase=random.f()*tau;
        for(int j=0;j<12;j++){
           float bend=angle+.23f*sinf(phase+j*.53f)+.06f*cosf(t*1.56f+9*p.x+4*p.z);
           p+=V{sinf(bend),cosf(bend),.25f*sinf(phase)}*(len/12);
           float r=(.00031f+.048f*len)*(.73f+.4f*random.f());
           V c=coral*(.64f+.46f*random.f()+.72f*(depth<2));
           stroke(p,r,c);
           if(depth<=2)stroke(p+V{r,.0007f,0},r*.72f,c*2);
        }
        if(depth>0)for(int side:{-1,1}){
           float direction=.77f*angle+side*(.31f+.42f*random.f());
           self(self,p,len*(.57f+.26f*random.f()),direction,depth-1,coral);
        }
     };
     for(int i=0;i<26;i++){
        int side=i%2?1:-1;
        float x=side*(.16f+random.f()*.18f);
        float v=-.415f+2.02f*x*x+.17f*random.s();
        V c=mix(V{.012f,.064f,.067f},V{.122f,.033f,.007f},random.f())*(.24f+.58f*z);
        branch(branch,V{x,v,0},.021f+.043f*random.f(),-.41f*side,6,c);
     }
     for(int side:{-1,1}){
        V c=V{.15f,.039f,.008f}*(.39f+.16f*z);
        float v=side<0?-.244f:-.28f;
        branch(branch,V{side*(.261f+.03f*z),v+.065f*layer,0},.043f+.018f*z,-side*.84f,8,c);
     }
   }
   // Background blur opens with the close focus on the eye.
   Img blur=scene.half();blur.blur();blur.blur();
   for(int j=0;j<h;j++)for(int i=0;i<w;i++){
      V a=scene.sample(i*.5f,j*.5f),b=blur.sample(i*.25f,j*.25f);
      o(i,j)=mix(o(i,j),mix(a,b,.28f+.67f*glide*sm(48,43,t)),visible);
   }
 }
 void shoal(){
    float show=sm(28.4f,32,t)*sm(41.5f,37,t)+sm(44,49,t)*sm(56.5f,54,t);
    if(show==0)return;
    for(int k=0;k<158;k++){
       Rng g{unsigned(k*1711+4)};
       float f=g.f(),z=.48f+g.f()*.51f;
       float x=.43f*g.s()+.204f*cosf(.48f*t)+.027f*z*sinf(2*t+k);
       float y=.145f+.074f*g.s()+.17f*f+.043f*sinf(11*x+.52f*t)+.025f*sinf(.82f*t+k);
       float a=.19f*cosf(11*x+.52f*t)+.07f*sinf(3*t+k);
       float len=h*(.0043f+.0092f*powf(z,5));
       float tail=.37f+.43f*sin(14*t+k);
       float direction=sinf(.48f*t)<0?-1:1;
       float X=.5f*w+x*h,Y=(.5f-y)*h;
       float alpha=show*(.23f+.69f*z)*sm(0,.49f,abs(sinf(.48f*t)));
       for(int j=max(0,int(Y-len));j<=min(h-1,int(Y+len));j++)
       for(int i=max(0,int(X-len));i<=min(w-1,int(X+len));i++){
          float u=(i-X)/len*direction,v=(Y-j)/len-a*u*direction;
          float d=sq((u+.174f)*1.34f)+sq((v+.062f*tail*u)*4.45f);
          if(d>1&&!(u>.44f&&u<.9f&&abs(v)<.64f*(u-.44f)))continue;
          float strip=ga((v+.068f)*14)*ga((u+.19f)*2.1f);
          V c=V{.002f,.011f,.020f}+ice*(.096f*strip*tail*tail);
          o(i,j)=mix(o(i,j),c,alpha);
       }
    }
 }
};
