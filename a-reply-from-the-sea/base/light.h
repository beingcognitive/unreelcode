#pragma once
// The ember follows the resting pupil at first, then breaks free.
V fall(float t){
   float a=sm(21.28f,23.94f,t),b=sm(23.94f,27.8f,t),c=sm(27.8f,31.5f,t);
   float d=sm(31.5f,36.5f,t),e=sm(36.5f,40.3f,t);
   float x=.027f-.13f*a+.216f*b-.19f*c+.108f*d-.101f*e;
   float y=.152f-.248f*a+.158f*b-.205f*c+.34f*d-.034f*e;
   return {x+.031f*sinf((t-21.4f)*1.86f),y+.014f*cosf(2*t),0};
}
void spark(Sea& s,V pos,float exposure){
   float t=s.t;
   if(t<21||t>43.5f)return;
   float amp=sm(21.14f,21.73f,t)*sm(43.3f,41.7f,t);
   float flare=.91f+.32f*cosf(t*3.9f)+1.5f*pulse(t-31.5f)+3*pulse(t-41.5f);
   float r=.75f+1.21f*ga((t-28.1f)/1.58f)+.54f*sm(34,38,t);
   V gold{1,.33f,.03f},white{1,.84f,.4f};
   float f=amp*r*r*exposure;
   auto shine=[&](V p,V c,float rad){s.point(p.x,p.y,c*f,rad*r);};
   shine(pos,white*(flare*112),4.45f);
   shine(pos,gold*(flare*285),14);
   shine(pos,gold*(flare*480),45);
   shine(pos,gold*(flare*702),99);
   Rng g{141643};
   float fallSpeed=sm(21,24,t)*sm(40.3f,34,t);
   float flow=1.04f+ga((t-28)/2);
   for(int i=0;i<37;i++){
      float phi=g.f()*tau,wide=.012f+.086f*sq(g.f());
      float len=.29f+.35f*g.f(),swirl=5+g.f()*6;
      for(int j=0;j<615;j++){
         float v=j/615.f;
         float k=phi+swirl*v-3.4f*t+.5f*sinf(12*v-t*3);
         V p=pos+(fall(t-1.86f*v)-fall(t))*(.63f*fallSpeed);
         p.x+=wide*sinf(k)*v*flow+.002f*v*g.s();
         p.y+=v*(len*(.11f+.89f*fallSpeed)+wide*cosf(k))+.002f*g.s();
         float spec=ga((v-fmodf(t*.93f+phi,1.f))*32);
         shine(p,mix(gold,white,.5f+.5f*cosf(k))*(.018f*sq(1-v)*(.78f+spec*1.5f)*(.1f+.9f*fallSpeed)),.62f+v*1.42f);
      }
   }
   for(int i=0;i<2500;i++){
     float v=fmodf(g.f()+t*(.35f+.18f*g.f()),1.f),a=g.f()*tau;
     float w=(.016f+.158f*fallSpeed)*v*g.f();
     V p=pos+V{w*cosf(a+3*v),v*(.084f+.52f*fallSpeed)+w*sinf(a+3*v),0};
     float k=g.f();
     shine(p,mix(gold,white,k)*((1-v)*powf(k,5)*.77f),.64f+sq(v)*g.f()*3);
   }
}
// The descending camera passes through a rotating shoal.
void gyre(Sea& s){
 float t=s.t,v=sm(24,27,t)*sm(34.4f,31.35f,t);
 if(v<=0)return;
 for(int i=0;i<1350;i++){
    Rng g{unsigned(2112+97*i)};float a=i*2.39996f+t*.73f,depth=.1f+g.f()*2.8f;
    float z=depth+1.26f-.42f*(t-26);
    float opacity=sm(.03f,.45f,z)*sm(3.6f,1.75f,z)*v;
    if(opacity==0)continue;
    float r=(.33f+.17f*sinf(a*2+depth*4-t*.33f)+.12f*g.s())/z;
    float x=.024f+r*cosf(a),y=-.04f+r*sinf(a)*1.32f;
    float k=1.1f+.12f*cosf(t*8+i);
    float size=(.012f+.007f*g.f())/z;
    float shade=.07f+.55f*sm(.48f,1,sinf(t*3.2f+i));
    for(int j=0;j<48;j++){
      float u=(j-24)/24.f;
      V p=V{u,.16f*(1-u*u)*sinf(3*j+i)+.11f*sq(u)*cosf(t*9+i),0}.xy(a+pi/2+.1f*sinf(a*4));
      s.point(x+size*p.x,y+size*p.y,V{.11f,.56f,.68f}*(k*shade*opacity*(1-u*u)*.39f),.86f+.22f/z);
    }
 }
}
