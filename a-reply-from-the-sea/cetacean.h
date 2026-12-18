#pragma once
#include "nettle.h"
#include "base/leviathan.h"
struct Beast:Nettle{
 using Nettle::Nettle;
 V pupil,lowerLid,rostrum;
 float eyePush=0;
 struct Joint{float x,y,c,s;};
 Joint spine[1101];
 void leviathan(){
    if(t<12.6f||t>28.3f)return;
    float approach=sm(13,20,t),pass=sm(19.4f,27.28f,t);
    // Start travelling as the snout rises. Spread magnification over
    // a longer arc than the roll, matching the original before release.
    float turn=sm(19.8f,22.17f,t);
    float fromWide=powf(sm(18.94f,22.17f,t),1.61f);
    float macro=mix(fromWide,turn,sm(21.56f,22.1f,t))*sm(25.15f,22.33f,t);
    float rotation=mix(turn*sm(25.15f,22.33f,t),macro,.46f);
    float duet=sm(13.55f,18.44f,t)*sm(21.68f,19.28f,t);
    float L=.041f*duet+.36f+.222f*approach+1.02f*sm(18.86f,24.12f,t)+2.42f*macro;
    float angle=-1.329f-.035f*sinf(t*1.25f)+.18f*pass+.51f*rotation;
    float roll=.48f+.21f*sinf(.96f*t+2)-.37f*rotation;
    float yaw=.18f-.29f*pass;
    float wing=.078f*sinf(t*1.1f);
    float ax=0,ay=0;
    for(int i=0;i<=1100;i++){
      float u=i*.001f;
      float a=angle+duet*(.19f-.321f*u)+.126f*sinf(.93f*t-4*u)+.51f*u*u*sinf(t*1.39f-6*u);
      spine[i]={ax,ay,cosf(a),sinf(a)};
      ax+=cosf(a)*.001f;ay+=sinf(a)*.001f;
    }
    auto bend=[&](V p){
       float u=p.x;
       auto j=spine[max(0,min(1100,int(1000*u)))];
       float step=u-int(1000*u)*.001f;
       p=p.yz(roll*(.52f+.72f*sm(.53f,.99f,u)));
       return V{j.x+j.c*step-p.y*j.s,j.y+j.s*step+p.y*j.c,p.z}.xz(yaw);
    };
    V eye={.228f,-.013f,-.0819f};
    V head={.091f-.128f*approach-.37f*pass,-.332f+.498f*approach+1.52f*pass,0};
    V focusEye={-.043f+.025f*(t-22),.027f+.077f*(t-22),0};
    head.x-=duet*.019f;
    head=mix(head,focusEye-bend(eye)*L,macro);
    // A soft target removes the down-right excursion of the eye as
    // the head turns. Ease off tracking before the light gathers.
    float track=.51f*sm(19.08f,20.49f,t)*sm(22.10f,21.13f,t);
    V aim=mix(V{.012f,.016f,0},V{-.039f,.028f,0},sm(19.6f,22.12f,t));
    head=mix(head,aim-bend(eye)*L,track);
    auto to=[&](V p){return head+bend(p)*L;};
    pupil=to(eye);
    rostrum=to({0,.018f,0});
    eyePush=macro;
    // Attach the tear to the lower rim of the projected eyeball, keeping
    // the pupillary reflex independently visible throughout the shot.
    lowerLid=pupil+V{.00295f,-.0066f,-.0049f}*L;
    clearG();
    auto jaw=[&](float u,float a,V& uv){
       V r=section(u);
       float y=mix(r.y,r.x,.5f+.5f*cosf(a)),z=r.z*sinf(a);
       float lip=y-mouth(u);
       float chin=sm(.002f,-.002f,lip)*sm(.24f,.19f,u);
       float throat=(pi-abs(a))/(.4f+.6f*sm(0,.135f,u))*(1+sm(.17f,.68f,u)*.57f);
       float fold=ga(3.2f*sinf(32*throat+3.1f*u));
       float belly=max(chin,sm(1.92f,2.46f,abs(a)))*sm(.54f,.28f,u);
       z*=1+.053f*chin-.059f*ga(lip/.00178f)*sm(.23f,.21f,u);
       y+=.00095f*fold*belly;
       float d=sqrtf(sq((u-.228f)*.73f)+sq(y+.013f));
       z+=.00028f*ga(d*46)*sinf(d*901+1.4f*sinf(315*u)+.61f*sinf(634*y));
       float e=ga((d-.009f)/.0036f);
       z*=1+.043f*e-.022f*ga(d/.006f);
       y+=.044f*ga((u-.675f)/.021f)*ga(a/.251f);
       uv={u,a,lip};
       return V{u,y,z};
    };
    mesh(488,218,1,[&](float u,float v,V& uv){return to(jaw(u,(v-.5f)*tau,uv));},true);
    for(int side:{-1,1}){
       mesh(120,42,2,[&](float u,float v,V& uv){
          float a=v*tau;
          float span=.042f*powf(max(.00001f,sinf(pi*(.106f+.893f*powf(u,.69f)))),.61f);
          float bump=ga(sinf(33*u+1.1f*sinf(10*u))*1.8f);
          float x=.283f+.198f*u+.059f*u*u+span*cosf(a)*(1+.121f*bump)+u*wing*.31f;
          float y=-.021f-.191f*u-.032f*sinf(pi*u)+span*(.29f*sinf(a)-.72f*cosf(a))+u*(wing+.079f*(side>0));
          float z=side*(.064f+.163f*u+.28f*span*sinf(a));
          uv={u,cosf(a),sinf(a)};
          V fin=to({x,y,z});
          fin.x-=side*duet*L*(side<0?.096f:.06f)*u;
          fin.y-=duet*L*.035f*u;
          return fin;
       },true);
       mesh(105,32,3,[&](float u,float v,V& uv){
          float a=tau*v,b=.5f+.5f*cosf(a);
          float x=mix(.878f+.148f*powf(u,1.54f),.973f+.053f*u+.023f*sqrtf(pos(sinf(pi*u)))+.002f*sinf(u*60),b);
          float y=.021f*sinf(pi*u)+.009f*sinf(a)*(1-u)+.009f*cosf(t*1.46f)*b;
          uv={u,b,sinf(a)};return to({x,y,side*.154f*u});
       },true);
    }
    Rng g{17892};
    for(int k=0;k<78;k++){
       float u=.013f+.152f*g.f(),a=((k%3)-1)*.97f+g.s()*.14f;
       V uv,q=jaw(u,a,uv);
       float size=.0016f+.0023f*g.f();
       oval(4,q,{size*1.22f,size,size},to,8);
    }
    oval(5,eye,{.0066f,.0053f,.0063f},to,40);
    focus=pupil.z;
    float near=sm(12.7f,17.55f,t)*sm(28.3f,24.1f,t);
    float eyeShine=sm(18.5f,20.4f,t)*sm(23.75f,21.93f,t);
    shade([&](Hit q,V p,int i,int j){
       V n=q.n;
       float u=q.uv.x,v=q.uv.y,d=q.uv.z;
       float a=q.id==1?u*83:u*18;
       float b=q.id==1?v*4.8f:v*3;
       float m=fb(a,b,5),l=fb(4.9f*a,4.9f*b,4),g=fb(29*a,27*b,3);
       float flake=sm(.31f,.73f,m+.42f*l+.31f*g);
       float grooves=0,patch=0,seam=0;
       V albedo;
       if(q.id==1){
         float chin=sm(.001f,-.003f,d)*sm(.23f,.187f,u);
         float belly=max(chin,sm(1.71f,2.42f,abs(v)+.058f*m))*sm(.72f,.43f,u);
         float throat=(pi-abs(v))/(.4f+.6f*sm(0,.135f,u))*(1+sm(.17f,.68f,u)*.57f);
         grooves=ga(3.06f*sinf(32*throat+3.1f*u))*belly;
         seam=ga(d/.00183f)*sm(.23f,.212f,u);
         patch=belly*(.45f+.36f*sm(.24f,.09f,u)+.29f*m+.21f*l);
         float radius=sqrtf(sq((u-.228f)*.82f)+sq(d+mouth(u)+.013f));
         float wrinkle=ga(2.85f*sinf(760*radius+4.65f*m+.6f*g))*ga((radius-.011f)*77)*(.6f+.39f*l);
         float grain=fb(a*12+.71f*m,b*37+1.4f*l,4);
         float scratch=ga(17*sinf(v*41+49*u+1.18f*l+.4f*grain))*sm(.095f,.5f,m);
         float pores=sm(.28f,.6f,g+.39f*grain);
         float freckle=ga((l+.33f*m-.32f)*16)*sm(.17f,.55f,g);
         albedo=mix(V{.012f,.043f,.056f},V{.52f,.64f,.61f},sat(patch+.17f*flake+.16f*scratch));
         albedo=albedo*(1-.31f*pores+.14f*grain)+V{.048f,.071f,.079f}*freckle;
         n=(n+V{.04f*grain,.036f*(pores-.4f),0}).unit();
         albedo=albedo*((1-.87f*seam)*(1-.74f*grooves)*(1-.84f*wrinkle));
       }else if(q.id==5){
         float r=sqrtf(u*u+v*v);
         float iris=sm(.86f,.66f,r)*sm(.49f,.53f,r);
         V col=V{.001f,.0028f,.004f}+honey*(iris*(.084f+.106f*l));
         float dx=u+.19f+.18f*sinf(t*2),dy=v-.29f;
         float reflected=ga((sqrtf(dx*dx+sq(dy*1.27f))-.156f)*34)*sm(-.065f,.021f,dy);
         reflected+=.53f*ga(dx*8)*ga(dy*11)+.39f*ga(4*sinf(44*dx+10*dy))*ga(dx*9)*ga((dy+.16f)*9);
         V catchlight=white*(.93f*ga((u-.23f)*25)*ga((v-.39f)*20));
         return col+reflectance(p,n,194)*.82f+ice*(.17f*reflected)+catchlight;
       }else if(q.id==4){
         albedo=V{.093f,.127f,.127f}*(.63f+.51f*g+flake);
       }else{
         float pale=q.id==2?sm(.18f,.66f,u+.27f*m)+.32f*sm(.71f,.98f,abs(v)):sm(.51f,.86f,v+.22f*m);
         albedo=mix(V{.014f,.062f,.079f},V{.51f,.64f,.66f},sat(pale+.17f*flake));
       }
       n=(n+V{.049f*l,.078f*g,.02f*m}).unit();
       float sh=shadow(p,n),lam=pos(n.dot(light));
       float lit=(.25f+.46f*wet(p))*lam*sh;
       float rim=spec(1-abs(n.z),3);
       V c=albedo*(.95f+.31f*m+.16f*g)*(V{.046f,.176f,.26f}+V{.76f,1,1}*lit);
       c+=reflectance(p,n,52)*(.51f+.34f*sh);
       c+=ice*(rim*(.034f+.18f*lam));
       c=c*(ao(i,j,p)*(.69f+.31f*sh));
       c+=V{.001f,.024f,.039f}*(.35f+.62f*sat(2*p.z+.43f));
       // High, backlit edge and light filtering over the ridges.
       float crown=sm(.0f,.76f,n.y-.19f*n.x);
       float graze=spec(1-abs(n.z),2.25f);
       float edge=(.075f+graze)*(.09f+.91f*crown)*(.55f+.55f*wet(p));
       c=c*mix(white,V{.58f,.79f,.94f},duet);
       c+=V{.6f,.91f,1}*(edge*duet*.85f);
       if(q.id==2)c+=V{.26f,.58f,.75f}*(duet*(.04f+.39f*crown)*(.21f+graze));
       return c;
    },near,macro*2.8f);
    saveBody(near);
    // A cold catchlight stays on the cornea as the warm light falls.
    point(pupil.x-.001f*L,pupil.y+.0023f*L,white*(.41f*eyeShine),.43f*L);
 }
};
