#include "rows.h"
// World-space Christmas set, ornaments and practical lighting.
const int snow=0xe7f6ff,berryRed=0xd71439,evergreen=0x087763,brass=0xc8944b;
const float LOOP=tau/60;   // every idle motion completes whole cycles in the film
float opening(){return smooth((t-11.86f)/.5f)*(1-smooth((t-59.1f)/.7f));}
bool visible(V p,float r){
  V v=p-eye;float z=-v.dot(back);
  return z>0&&abs(v.dot(up))<h*.5f*z/focal+1.4f*r&&abs(v.dot(right))<w*.5f*z/focal+1.4f*r;
}
void bulb(V p,float r,int col=0xffdc81){
   if(!visible(p,r))return;
   lamp(p,r*5.2f,col,13);
   ball(p,r*.88f,col,GLOW);
   ball(p+back*r*.65f,r*.46f,0xffecbc,GLOW);
}
enum Topper {Soft,Original,Bare};
Topper topper=Soft;
// A padded five-point star. Each corner is filleted by a quadratic
// curve. Nested rings roll the silhouette into the domed centre.
void softStar(V tip){
    float chime=bump((t-(rowCue[4]+.099f))/.187f);
    float size=.554f+.026f*chime;
    V c=tip+Y*(size*.534f)+Z*.092f;
    float angle=.026f*sinf(LOOP*21*air);
    auto corner=[&](int i){
       return Y.rot(PI*.2f*i+angle)*(i%2?.548f:1.f);
    };
    auto outline=[&](int j){
       int k=(j+100)%100, i=k/10;
       float u=(k%10)/10.f;
       V a=corner(i),b=corner(i+1);
       float f=i%2?.206f:.228f;
       V left=mix(a,corner(i-1),f),right=mix(a,b,f);
       if(u<.6f){
          u/=.6f;
          return mix(mix(left,a,u),mix(a,right,u),u);
       }
       return mix(right,mix(b,a,i%2?.228f:.206f),(u-.6f)/.4f);
    };
    // The side and front share the same normal at the rolled edge.
    for(int side:{1,-1})grid(100,16,[&](float u,int j){
       int i=lroundf(u*100/tau);
       V p=outline(i);
       V out=(outline(i+1)-outline(i-1)).cross(Z).unit();
       float v=j*(.5f*PI/16.f), h=sinf(v),r=cosf(v);
       V point=c+(p*r+Z*(side*.278f*h))*size;
       V n=(out*(r*.278f)+Z*(side*h*p.dot(out))).unit();
       return proj(point,n);
    },0xffc158,SOFT);
    // A single glint when the bottom row joins. No halo or spinning rays.
    float u=(t-(rowCue[4]+.006f))/.54f;
    if(u>0&&u<1){
       V q=c+V{-.68f+.28f*u,.51f+.32f*u,.29f}*size;
       star(q,size*.15f*sq(sinf(u*PI)),0xffe9ad,.52f+u,true);
    }
}
void topStar(V p,float radius,float rotation){
    auto pt=[&](int i){
       V d=Y.rot(i*PI*.2f+rotation);
       return p+d*(radius*(i%2?.493f:1.f));
    };
    for(int i=0;i<10;i++){
       V a=pt(i),b=pt(i+1),center=p+Z*(radius*.37f);
       V norm=(a-center).cross(b-center).unit();
       tri(proj(a,norm),proj(b,norm),proj(center,norm),rgb(i%2?0xffac22:0xffdd47),PLASTIC);
       stick(a,b,.034f*radius,0xffda56,GLOW);
    }
    ball(p+Z*(radius*.381f),radius*.086f,0xffefbb,GLOW);
}
void parcel(V p,float r,int c,int ribbon){
    auto edge=[&](int i,float y){return p+V{(i%4==1||i%4==2)?1.f:-1.f,y,i%4>=2?1.f:-1.f}*r;};
    V q=p+Y*(r*1.74f);
    for(int k=0;k<4;k++){
       V a=edge(k,0),b=edge(k+1,0),v=Y*(r*1.74f),n=(b-a).cross(v).unit();
       if(n.dot(a-p)<0)n=n*(-1);
       auto panel=[&](float l,float right,float lo,float hi,int color,float z){
          auto at=[&](float x,float y){return proj(mix(a,b,x)+v*y+n*z,n);};
          tri(at(l,lo),at(right,lo),at(right,hi),rgb(color),SATIN);
          tri(at(l,lo),at(l,hi),at(right,hi),rgb(color),SATIN);
       };
       panel(0,1,0,1,c,0);panel(.408f,.592f,0,1,ribbon,.008);
       stick(a+v,b+v,.047f,c);
       tri(proj(a+v,Y),proj(b+v,Y),proj(q,Y),rgb(c),SATIN);
    }
    for(V dir:{X,Z})stick(q-dir*r,q+dir*r,.085f,ribbon);
    for(int k:{-1,1})ring(q+V{.246f*k,.23f,0}*r,Z,r*.214f,.066f,ribbon);
    ball(q+Y*.091,.106f,ribbon);
}
void ground(){
    disc({0,-.86f,0},Y,22,0x789eb6,SATIN);
    for(int j=0;j<26;j++){
       V p={rnd(j+61)*20-10,-.92f,-2-8*rnd(j+2)};
       if(visible(p,3))egg(p,{2.47f,.62f+1.3f*rnd(j),2.52f},0xa2c5d9,SOFT);
    }
    for(int k:{-1,1}){
      parcel({k*3.26f,-.83f,2.52},.57f,k<0?0xc91b40:0xffaa28,k<0?0xffaf33:0xe52743);
      parcel({k*2.66f,-.83f,3.48},.384f,k<0?0x158375:0xce1740,0xffd05b);
      for(int j=0;j<6;j++){
        V q={k*(2.45f+.442f*j),-.87f,4.43f-.23f*j};
        egg(q,{.62,.28,.59},0xddecff,SOFT);
      }
    }
    drum(treeRoot-Y*1.72f,.69f,6.07f,0x572d36);
    for(int j=0;j<7;j++){
       V q=treeRoot+V{0,.02f+.53f*j,0};
       ring(q,Y,.701f,.043f,brass);
       for(int k=-3;k<=3;k++)bulb(q+Z.yaw(.38f*k)*.75f,.057f);
    }
}
void night(){
   disc(eye-back*52.f,back,90,0x64859b,SKY);
   // Stars belong to the place, so they slide past when the camera flies.
   for(int k=0;k<420;k++){
     V q={rnd(3*k)*52-26,rnd(k+31)*36-5,-13.f-9*rnd(k+101)};
     if(!visible(q,.15f))continue;
     if(k%9==0)star(q,.11f+.05f*cosf(LOOP*38*air+k),cream,.04,true);
     else ball(q,.018f+.064f*rnd(k+32),k%3==0?0xffdf96:0x7cc4ef,GLOW);
   }
   // Small fir silhouettes behind the stage.
   for(int k=0;k<18;k++){
     float x=(k%2?1:-1)*(3.1f+.49f*(k/2));
     V base={x,-2,-7.f-rnd(k*3+9)*5};
     float height=5.f+6.f*rnd(81+k);
     for(int j=0;j<5;j++){
       float radius=(1-j*.164f)*1.75f;
       V a=base+Y*(height*j*.17f),b=a+Y*(height*.32f);
       if(!visible(a,radius+3))continue;
       tube(a,b,radius,k%2?0x254358:0x365667,VELVET,false,.027);
       tube(mix(a,b,.18f),b+Y*.12f,radius*.87f,0x507185,VELVET,false,.018);
     }
   }
}
void flurry(){
   // Two little fountains of gold move outwards from the lit tree.
   // Clear the foreground sparkles at the cut to the bell close-ups.
   if(t>12&&(t<18.0f||t>=38.4f)&&t<46.8f)for(int k=0;k<64;k++){
      float a=t-(t>38?38.4f:12.05f)-3.87f*rnd(k+913);
      if(a<=0||a>1.89f)continue;
      int sg=k%2?1:-1;
      V q={sg*(1.25f+a*(1.17f+2.43f*rnd(512+k))),5.58f+a*(9.5f+3*rnd(k+45))-5.7f*a*a,-2.22f+3*rnd(k)};
      if(!visible(q,.24f))continue;
      float r=.092f*sinf(a*PI/1.89f);
      if(k%3==1)star(q,r*1.68f,cream,a*3.43f,true);
      else ball(q,r*.51f,0xffc646,GLINT);
   }
   for(int j=0;j<530;j++){
     float depth=rnd(430+j)*12-5.5f;
     float x=17*rnd(j+820)-8.5f+.32f*sinf(j+air*LOOP*12);
     float y=16.f*wrap(air*roundf(60*(.048f+.033f*rnd(j+77)))/60+rnd(21+j),1.f);
     V q={x,14-y,depth};
     float r=(.011f+rnd(j+63)*.027f)*(depth>3?.77f:1.f);
     if(!visible(q,r))continue;
     float near=(q-eye).len();
     r*=smooth((near-2.2f)/2.f);if(r<.002f)continue;   // nothing pops on the lens
     if(depth>-.6f&&r>.027f&&abs(x)<1.2f)r*=.56f;
     if(j%23==0&&depth<-1.8f)star(q,.067f,snow,j+t,true);
     else ball(q,r,0xbfe1ff,GLOW);
   }
}
void bow(V p,float r){
   for(int side:{-1,1}){
      egg(p+V{side*.97f,.15,0}*r,V{1.1f,.75f,.41f}*r,berryRed,PLASTIC,.36f*side);
      egg(p+V{side*.69f,-.8f,-.11f}*r,V{.41f,1.05f,.21f}*r,red,SATIN,side*.6f);
   }
   ball(p+Z*(r*.27f),.63f*r,0xff4354,PLASTIC);
}
void wreath(V p,float r){
   for(int k=0;k<8;k++){
     float a=k*PI/4;
     egg(p+Y.rot(a)*r*.57f,V{.224,.551,.201}*r,k%2?0x04714f:0x16a462,SATIN,a);
   }
   for(int j=0;j<3;j++)ball(p+(Y.rot(j*tau/3)*.29f+Z*.28f)*r,.28f*r,red,PLASTIC);
}
void baseplate(int b){
   V p=pos[b]-Z*(b==1?.04f:.0f);
   float r=b==1?2.4f:1.849f;
   if(b==0)p=p+Z*.555f;else if(b==2)p=p+Z*.215f;
   drum(p-Y*2.5,r,2.42f,b==1?0x96344a:0x1f5054,SATIN);
   drum(p-Y*.153f,r,.151f,0xd5e5f3,FLOOR);
   ring(p-Y*.064f,Y,r,.093f,snow,SOFT);
   for(int n=0;n<3;n++)ring(p-Y*(.21f+n*.31f),Y,r,.044f,n==1?0xf59b45:0xf4bc63,PLASTIC);
   for(int j=0;j<34;j++){
     V q=p+Z.yaw(tau*j/34)*(r+.018f);
     if(!visible(q,.4f))continue;
     bulb(q-Y*.342f,.043f);
     if(j%2==0)star(q-Y*.665,.071f,0xffbc61,0,true);
   }
   V ground=pos[b]-Z*(b==2?.663f:b==0?.255f:.164f);
   shadows.push_back({ground+V{.19,0,-.14},1.94,.66});
   for(int k:{-1,1})shadows.push_back({ground+V{k*.596f,0,.451},.55,.55});
}
void alcove(int b){
   // Pine ropes, candles and glass lanterns behind the soloists.
   V center=pos[b]+V{0,3.42,-2.56};
   for(int i=0;i<2;i++){
     auto garland=[&](int j){float x=j*.196f;return center+V{x,.35f+i*.67f-.54f*cosf(x*1.12f+i*2+air*LOOP*3),-i*.97f};};
     for(int j=-32;j<=32;j++){
        V p=garland(j);
        if(!visible(p,.35f))continue;
        tube(p,garland(j+1),.023f,brass,PLASTIC);
        if(j%2==0){
          bulb(p-Y*.079f,.087f,j%6?0xffc653:0xff5a55);
        }
        if(i==0&&abs(j)%10==4){
          float d=.36f+.43f*rnd(j+93);
          stick(p,p-Y*d,.012f,brass);
          ball(p-Y*(d+.21f),.234f,j%3?0xb43f48:0xb7863d,PLASTIC);
          drum(p-Y*(d+.027f),.068f,.09f,brass);
        }
     }
   }
   for(int k=0;k<13;k++){
     if(b==1&&bellShot()&&k>=7&&k<=10)continue;   // keep the air under the bell clear
     V a=pos[b]+V{k*.77f-4.62f,-.48f,-2.96f};
     V p=a+Y*(.88f+rnd(k+6)*1.22f);
     tube(a,p,.184f,cream,SOFT);
     const float f=1;
     if(f>.03f){
       egg(p+Y*(.03f+.166f*f),V{.092f,.215f*f,.09f},0xffa62e,GLINT,.14f*sinf(LOOP*76*air+k));
       egg(p+Y*(.02f+.120f*f),V{.054f,.128f*f,.10f},0xfff0b0,GLINT,.14f*sinf(LOOP*76*air+k));
       lamp(p+Y*.17f,1.25f,0xff9c3a,(56+5*sinf(LOOP*124*air+k*2))*f);
       lamp(p+Y*.17f,.42f,0xffe2a0,70*f);
     }
   }
}
// Rear riser: the lowest baubles must stay behind the players' headphones.
V treeRoot{0,.82f,-6.23f};
float rowDownbeat(int row)const{return rowCue[row];}
float choirFormation()const{
    return smooth((t-36.f)/1.37f)*(1-smooth((t-58.75f)/1.0f));   // back to bed, so the end meets the start
}
V ornament(int layer,int k){
    float r=3.86f-layer*.68f;
    float a=(k-(6-layer)*.5f)*(1.055f/r);
    if(layer==1 && (k==1||k==4))a*=.907f;
    if(layer==1 && (k==2||k==3))a*=.714f;
    if(layer==1 && (k==0||k==5))a*=1.069f;
    V seat=treeRoot+V{(r+.144f)*sinf(a),4.21f+layer*1.418f+.139f*cosf(a*6+layer*PI),(r+.144f)*cosf(a)};
    float reveal=choirFormation();
    float x=(k-(6-layer)*.5f);
    V row=treeRoot+V{x*1.039f,4.21f+layer*1.418f+.037f*x*x,r+.14f-.072f*x*x};
    return mix(seat,row,reveal);
}
#include "peek.h"
void tree(){
   if(focus>10&&focus<14){
      drum(treeRoot-Y*8.9f,.68f,13.32f,0x592635);
      for(int j=-6;j<10;j++){
        V q=treeRoot+Y*(.01f+.457f*j);
        ring(q,Y,.711f,.026f,brass);
        for(int k=-3;k<4;k++)bulb(q+Z.yaw(.39f*k)*.746f,.047f);
      }
   }
   const int pine[]={0x163e42,0x1e524d,0x1b494a,0x23594f,0x275451};
   for(int layer=0;layer<5;layer++){
      V pivot=treeRoot+Y*(3.91f+layer*1.418f);

      float glow=1.26f*bump((t-rowDownbeat(4-layer)-.064f)/.245f);
      glow+=.9f*pulse(18,0,.35f);
      float r=3.86f-layer*.68f;
      if(!visible(pivot,r+2))continue;
      float height=layer==4?2.08f:2.545f;
      tube(pivot,pivot+Y*height,r,pine[layer],SATIN,false,.113f);
      disc(pivot,Y*(-1),r,pine[layer],VELVET);
      int count=23-3*layer;
      for(int j=-count;j<=count;j++){
         float a=1.69f*j/count;
         V dir=Z.yaw(a);
         V q=pivot+dir*(r-.29f)+Y*(.015f+.059f*cosf(a*11));
         if(!visible(q,.91f))continue;
         egg(q,{.375,.217,.395},j%2?0x2d665a:0x305854,SATIN,0,a);
         egg(q+Y*.114f,{.329,.138,.354},0x9dc1c5,SOFT,0,a);
         V b=q+dir*.374f-Y*.074f;
         bool lit=t>=11.90f+.052f*layer&&t<59.05f+.13f*layer;
         if(lit||j%4==1)bulb(b,lit?.058f+.021f*glow:.043f,j%4?0xffda68:0xff7551);
         else ball(b,.051f,0xa55428,PLASTIC);
      }
      for(int j=-36;j<=36;j++){
         float a=j*.042f;
         V dir=Z.yaw(a);
         float h=.971f+.146f*cosf(a*5+layer);
         V q=pivot+Y*h+dir*(r*(1-h/height)+.16f);
         if(!visible(q,.22f))continue;
         ball(q,.046f,brass,PLASTIC);
         if(j%3==0){
             float on=smooth((t-11.92f-.048f*layer)/.19f)*(1-smooth((t-59.03f-.13f*layer)/.12f));
             if(on<.01f&&j%9!=0)ball(q+dir*.05,.057f,0x74513a,PLASTIC);
             else bulb(q+dir*.05,.041f+.025f*on,j%2?0xffdb68:0xffad45);
         }
      }
      if(t>36.f){
          float open=smooth((t-36.f)/1.34f)*(1-smooth((t-58.75f)/.95f));
          for(int n=0;n<=4*(6-layer);n++){
             float x=n*.25f-(6-layer)*.5f;
             V q=treeRoot+V{x*1.04f,3.996f+1.418f*layer+.037f*x*x,r-.25f-.074f*x*x};
             egg(q,V{.37,.189,.331}*open,0x2d6660,SATIN);
             if(n%4==2)bulb(q+Z*.36f,(.045f+.052f*glow)*open);
          }
      }
      for(int k=0;k<7-layer;k++){
         V q=ornament(layer,k);
         if(visible(q,1.72f))singer(q,layer,k);
      }
   }
   V tip=treeRoot+Y*11.662f;
   if(topper!=Original){
      if(visible(tip,1.44f)){
         egg(tip+Y*.014f,{.138,.086,.138},snow,SOFT);
         if(topper==Soft)softStar(tip);
         lamp(tip+Y*.3f+Z*.4f,2.5f,0xffb84a,30);
      }
      return;
   }
   V top=treeRoot+Y*12.069f;
   if(visible(top,1.3f)){
     if(t>12.25f)for(int j=0;j<8;j++){
        float a=j*tau/8+t*.19f;
        V d=Y.rot(a);
        float l=.25f+.22f*cosf(t*6+j);
        stick(top+d*.74f,top+d*(.79f+l),.012f,0xffdf8c,GLINT);
     }
     float chime=bump((t-(rowCue[4]+.07f))/.141f);
     topStar(top,.814f+.079f*chime,.055f*sinf(t*3)+.098f*chime);
     for(int i=0;i<18;i++){
        float u=(t-(rowCue[4]+.02f)-.045f*rnd(i+44))/.985f;
        if(u<=0||u>=1)continue;
        float a=i*tau/18;
        V q=top+Y.rot(a)*(.7f+u*(1.2f+1.25f*rnd(i+52)))-Y*(u*u*3.5f);
        star(q,.102f*sinf(u*PI),i%2?0xffc654:cream,a+2*u,true);
     }
     for(int j=0;j<12;j++){
       float a=j*tau/12+.3f*t;
       V v=Y.rot(a);float k=.04f*sinf(t*8+j);
       stick(top+v*.865f,top+v*(1.024f+k),.017f,0xffd67a,GLOW);
     }
   }
}
