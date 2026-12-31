// A lacquered music box, a midnight clock and a hillside of sugar pines.
const int metal=0xe8bf87, plum=0x683144, sapphire=0x213e57;
void pine(V p,float h,int id){
   if(!visible(p+Y*h*.5,h*.6f))return;
   tube(p,p+Y*(h*.36f),h*.043f,0x713f45);
   for(int k=0;k<4;k++){
      float r=h*(.248f-.036f*k);
      V b=p+Y*h*(.09f+.193f*k);
      int count=48;float H=h*(.44f-.03f*k);
      for(int l=0;l<2;l++){
         grid(count,8,[&](float a,int j){
            float q=j/8.f;
            V d=Z.yaw(a);
            float v=.07f*cosf(7*a+id+k);
            float rr=r*((1-q)*(1-.23f*q))*(1+v*.3f);
            float cap=l?.106f*r:0.f;
            float height=H*q+r*(v*(1-q)+(l?.235f:0));
            return proj(b+Y*height+d*(rr+cap*(1-q)),(d+Y*(.5f+.43f*(1-q))).unit());
         },l?0x91bedf:(k%2?0x145075:0x193f65),l?SOFT:SATIN);
      }
      for(int j=0;j<13;j++){
        float a=tau*j/13;
        V q=b+Z.yaw(a)*r*.991f+Y*(r*(.235f+.069f*cosf(7*a+id+k)));
        egg(q,{r*.23f,r*.09f,r*.136f},0xc3ddf2,SOFT,0,a);
        if(j%2==1)bulb(q+Z.yaw(a)*.135-Y*.124,r*.058f+.024f,j%3?0xffd585:0xff9677);
      }
   }
   star(p+Y*h*1.045f,h*.051,0xffd274,.13,true);
}
// Rounded wire numerals on the dial, and a mechanically turning year tile.
void digit(V p,int n,float size,int color,int material,float turn=0){
   V last;bool active=false;
   auto vertex=[&](float x,float y){
      V next=p+V{x*.332f,y*.5f*cosf(turn),y*.042f*sinf(turn)}*size;
      if(active)stick(last,next,.086f*size,color,material);
      active=true;last=next;
   };
   auto arc=[&](float x,float y,float a,float b,float d,float e){
      for(int i=0;i<=15;i++){
         float k=d+(e-d)*i/15;
         vertex(x+a*cosf(k),y+b*sinf(k));
      }
   };
   if(n==0){
      arc(0,.319,1,.681,0,PI);
      arc(0,-.319,1,.681,PI,tau);vertex(1,.319);
   }else if(n==1){
      vertex(-.66,.61);vertex(.12,1);vertex(.12,-1);
   }else if(n==2){
      arc(0,.425,1,.575,2.96f,-.77f);vertex(-.939,-1);vertex(1,-1);
   }else if(n==3){
      arc(-.03,.525,.946,.475,2.65f,-.5f*PI);
      arc(-.03,-.475,1,.525,PI*.5f,-2.7f);
   }else if(n==6){
      arc(1.04,-.411,2.02,1.411,1.8f,PI);
      arc(0,-.411,.98,.589,PI,3*PI);
   }else if(n==7){
      vertex(-1,1);vertex(1,1);vertex(-.435,-1);
   }else if(n==9){
      arc(-1.04,.411,2.02,1.411,4.94f,tau);
      arc(0,.411,.98,.589,0,2*PI);
   }
}
#include "lettering.h"
void calendar(V a){
    const int style=getenv("YEAR")?clamp(atoi(getenv("YEAR")),0,3):2;
    const float beat=56.f+yearBeat;
    if(style)parcel(a+V{0,-.471f,1.298f},{1.163f,.36f,.092f},0x15283d,.081f,SATIN);
    for(int j=0;j<4;j++){
       const float pitch=style==1?.495f:style==2?.493f:style==3?.478f:.549f;
       V p=a+V{(j-1.5f)*pitch,-.472f,1.307f};
       float f=j==3?smooth((beat-56.f)/.59f):0;
       float ring=bump((beat-56.78f-.072f*j)/.241f);
       p.y+=.065f*ring;
       int n=j==0||j==2?2:j==1?0:f<.5f?6:7;
       float angle=PI*(f-(f>.5f));
       if(!style){
           egg(p,{.306,.365,.086},0x122343,PLASTIC,0,0,.32f);
           digit(p+Z*.116f,n,.445f+.071f*ring,beat<56?0xffda91:0xffeea3,GLOW,angle);
       }else{
           const int color=style==1?(beat<56?0xffdfa3:0xffecb6):
                           style==2?(beat<56?0xffd495:0xffe4ad):(beat<56?0xffdeb4:0xffedc5);
           dateNumber(p+Z*.123f,n,.513f+.056f*ring,color,angle,style);
       }
       if(j==3&&beat>56.26f&&beat<57.84f){
           float u=(beat-56.26f)/1.58f;
           for(int side:{-1,1})for(int i=0;i<3;i++){
               V pos=a+V{side*(1.243f+.56f*u+.116f*i),-.43f+(i-1)*(.21f+.36f*u),1.38f};
               star(pos,(.076f+i*.018f)*sinf(PI*u),i==1?0xffa837:0xfff9c3,side*(u+.08f*i),true);
           }
       }
    }
}
void clockwork(){
   const float beat=56.f+yearBeat;
   V p={0,6.97,-3.29};
   float hit=beat<56?0:smooth((beat-56)/.091f)*expf(-(beat-56)*1.9f);
   float wobble=.24f*sinf(43*t)*hit;
   V button=p+Y*(1.878f-.088f*hit);
   tube(p+Y*1.592,button,.093,metal,BRASS);
   egg(button,{.367,.086,.211},look?valley.enamel:0xf54858,PLASTIC);
   egg(button-Y*.061,{.37,.061,.217},metal,BRASS);
   if(hit>.02f)for(int k=0;k<14;k++){
      V d=Y.rot((k-6.5f)*.26f);
      V pos=p+d*(2.35f+.78f*(1-hit));
      stick(pos,pos+d*(.324f*hit),.037*hit,cream,GLOW);
   }
   for(int i:{-1,1}){
      V a=p+V{1.31f*i,1.49f,-.13f};
      stick(p+(a-p)*.7f,a,.112,metal,BRASS);
      float tilt=-.68f*i+wobble;
      egg(a,{.664,.477,.422},look?valley.enamel:0xf25660,PLASTIC,tilt);
      V d=Y.rot(tilt);ring(a-d*.071,d,.585,.079,metal,BRASS);
      ball(a+d*.49,.1,metal,BRASS);
      stick(p+V{i*.87f,-1.13f,-.12f},p+V{i*1.5f,-2.31f,-.12f},.153,metal,BRASS);
   }
   tube(p-Z*.58,p,1.728,0x194456,PLASTIC);
   disc(p,Z,1.68,sapphire);
   ring(p,Z,1.679,.109,metal,BRASS);
   ring(p+Z*.07,Z,1.485,.045,metal,BRASS);
   disc(p+Z*.074,Z,1.427,0xffdeae,GLOW);
   for(int j=0;j<60;j++){
      V d=Y.rot(tau*j/60),m=p+d*1.325+Z*.098;
      if(j%5){
          ball(m,.022f,0xb66d53,PLASTIC);
          continue;
      }
      if(j==0){
        digit(m-d*.11-X*.101,1,.238,plum,VELVET);
        digit(m-d*.11+X*.089,2,.238,plum,VELVET);
      }else if(j%15==0){
        digit(m-d*.108,12-j/5,.241,plum,VELVET);
      }else stick(m,m-d*.132,.034,sapphire);
      bulb(p+d*1.577f+Z*.116f,.047f,0xffe594);
   }
   // The hour hand settles on twelve. The long hand moves once each second.
   float remain=max(0.f,MIDNIGHT-film());
   float n=floorf(remain)+smooth((remain-floorf(remain))/.145f);
   float sec=tau*n/60;
   V m=p+Z*.186;
   stick(m,m+Y.rot(sec/12)*.71,.084,sapphire);
   m=m+Z*.093;
   stick(m-Y.rot(sec)*.24,m+Y.rot(sec)*1.04,.043,plum);
   star(m+Y.rot(sec)*1.015,.133,0xec5b38,sec);
   ball(m+Z*.07,.146,metal,BRASS);
   ball(m+Z*.17,.077,red,PLASTIC);
   if(yearBeat>=0 && yearBeat<15.f){
      for(int j=0;j<12;j++){
         V v=Y.rot(tau*j/12+.1f*t);
         star(p+v*(1.974f+.265f*hit)+Z*.16,(.123f+.047f*hit)*(1-smooth((yearBeat-8)/7.f)),0xffdf82,beat*.37,true);
      }
   }
   // A snow-capped town hall. The year turns over in the eaves.
   V a={0,4.455,-2.1};
   parcel(a+V{0,-3.369,-.995},{1.874,2.993,1.272},look?valley.tower:0x689abb,.149,SATIN);
   parcel(a+V{0,-.661,-.634},{2.107,.347,1.381},look?valley.rail:0x375f7d,.124,PLASTIC);
   parcel(a+V{0,-.396,-.133},{2.271,.269,1.362},look?valley.rail:0x23506a,.115,PLASTIC);
   for(int s:{-1,1}){
      V post=a+V{s*1.70f,-3.223,.289};
      parcel(post,{.082,2.335,.075},look?valley.trim:0xb2d2eb,.041);
   }
   egg(a,{2.372,.318,1.39},snow,SOFT,0,0,.585);
   calendar(a);
}
void set(){
    village();
    clockwork();
}
