#pragma once
#include "sea.h"
// Tiny backlit fusiliers under the sun.
void Sea::fish(){
 float v=sm(1,4.5f,t)*(1-sm(7,10,t));if(v==0)return;
 Rng g{564};
 for(int i=0;i<420;i++){
   float z=g.f(),k=g.s(),l=g.s();
   float x=1.25f-.163f*t+k*.69f+.053f*sinf(i+t*.82f);
   float y=.29f+.077f*sinf(x*5+t*.39f)+l*(.057f+.062f*sinf(3*x+1.3f))+.018f*cosf(t*1.21f+i);
   float slope=.24f*cosf(x*5+t*.39f)+.10f*sinf(i+t*.7f);
   float r=(.003f+.010f*z*z)*h;
   float amp=sin(t*13+i);
   float a=x*h+w*.5f,b=h*(.5f-y);
   for(int j=max(0,int(b-r));j<=min(h-1,int(b+r));j++){
     for(int m=max(0,int(a-r));m<=min(w-1,int(a+r));m++){
       float u=(m-a)/r,q=(j-b)/r+slope*u-amp*.075f*sq(u+.4f);
       float shape=max(1-sq((u+.18f)/.72f)-sq(q/.22f),min((u-.36f)*3-7*abs(q),(.91f-u-abs(q)*.27f)*4));
       float shade=sat(.32f+shape*.87f)*v*(.18f+.46f*z);
       o(m,j)=o(m,j)*(1-shade)+V{.17f,.52f,.59f}*(shade*ga((q+.10f)*19)*ga((u+.21f)*3)*sq(.5f+.5f*amp));
     }
   }
 }
}
// The wake becomes a nursery. Near and far medusae pulse at different rates.
void Sea::choir(School move){
 if(t<25)return;
 Rng g{7331};
 for(int i=0;i<225;i++){
    float z=g.f(),seed=g.f()*tau;
    float x=1.30f*g.s(),y=.64f*g.s(),age=t-(26+g.f()*4.71f+1.38f*y);
    float R=.007f+.033f*powf(z,5);
    if(i==0){x=.23f;y=-.06f;R=.058f;age=t-27.65f;z=1;}
    if(i==1){x=-.72f;y=.165f;R=.046f;age=t-28.6f;z=.99f;}
    float phase=t*(1.65f+.88f*z)+seed;
    x+=.041f*sinf(.77f*t+seed)+.02f*age*cosf(seed);
    y+=age*(.021f+.022f*z)-.091f+.005f*sinf(phase);
    float dist=sqrtf(sq(x-cx)+sq(y-cy));
    if(age<=0)continue;
    float ease=sm(0,1.8f,age),press=.14f*cosf(phase);
    float light=ease*sm(.16f,.33f,dist)*(.57f+.43f*z);
    float chime=ga((t-31.55f-dist*.92f)/.31f);
    light*=.64f+.25f*sinf(phase)+1.85f*chime;
    float rot=.35f*sinf(seed+.49f*t);
    V color=mix(V{.105f,.70f,1},V{1,.40f,.11f},sm(.4f,.83f,sinf(seed*23)));
    if(i==0)color={.13f,.76f,1};
    if(move&&!move(*this,i,z,x,y,R,rot,light,color))continue;
    if(light<=0||x<-1.27f||x>1.27f||y<-.59f||y>.76f)continue;
    float power=light*sq(R*816)/1750;
    float blur=.84f+sq(1-z)*2.14f;
    auto add=[&](V p,V c){
       p=p.xy(rot);point(x+R*p.x,y+R*p.y,c*power,blur);
    };
    Rng dots{unsigned(i*10003)};
    for(int k=0;k<1650;k++){
      float a=tau*dots.f(),b=k<320?1:sqrtf(dots.f());
      float rad=sinf(1.84f*b)*(1-press*b+.037f*cosf(8*a));
      float h=cosf(1.84f*b)*.68f+.07f*sinf(12*a)*b+.27f*rad*sinf(a)*sinf(seed+t*.5f);
      float v=k<320?.72f:.26f+.67f*ga(9*sinf(7*a));
      if(k%4==0){rad*=.53f;h=h*.62f-.20f;v=.79f;}
      add({rad*cosf(a),h,0},mix(color,V{1,.92f,.81f},dots.f()*.31f)*v);
    }
    for(int k=0;k<18;k++){
      float a=tau*k/18,L=1.7f+3*dots.f();
      float rad=cosf(a)*(1-press);
      for(int j=0;j<92;j++){
        float v=j/92.f,s=v*L;
        float xx=rad*(1-.45f*v)+.17f*sinf(4*s+seed+a-t*2)+.33f*sinf(2*s-t*.88f)*s*.58f;
        add({xx,-.14f-s,0},color*(.14f*(1-v)));
      }
    }
 }
}
