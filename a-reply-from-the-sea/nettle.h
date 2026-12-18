#pragma once
#include "geometry.h"
#include "unveil.h"
struct Nettle:Stage{
 using Stage::Stage;
 // The filaments use point splats, so their coverage is not present in
 // the triangle depth buffer. Accumulate optical coverage along each strand.
 vector<float> strands;
 void fiberMask(V p,float strength,float width){
    V c=screen(p);
    float r=max(1.15f,width*scale),k=1/(r*r);
    if(c.x<-r||c.x>w+r||c.y<-r||c.y>h+r)return;
    for(int y=max(0,int(c.y-r));y<=min(h-1,int(c.y+r));y++)
    for(int x=max(0,int(c.x-r));x<=min(w-1,int(c.x+r));x++){
       float f=1-k*(sq(c.x-x)+sq(c.y-y));
       if(f>0)strands[y*w+x]+=strength*f;
    }
 }
 // The bell and its outgoing pulses share the same two orientation angles.
 static float bellBank(float at){
    return -.235f-.174f*sinf(.59f*at)-.39f*sm(10,17,at);
 }
 static float bellTilt(float at){return .54f*cosf(.46f*at+.21f)-.08f;}
 void medusa(float motion){
    // The second camera is evaluated at negative time across the seam.
    Unveil layers(t,cx,cy,jr);
    if(layers.on)wire.resize(w*h);
    float phase=motion*2.49f;
    float angle=bellBank(motion);
    float yaw=.26f*motion+.38f*sinf(.68f*motion);
    float tilt=bellTilt(motion);
    float press=.12f*cosf(phase)-.046f*sinf(2*phase)+beat*.097f;
    float lit=.72f*sm(18.55f,19.29f,motion);
    auto project=[&](V q){
       V a=q.yz(tilt).xy(angle)*jr;
       return V{cx,cy,-.19f}+a*(1/max(.54f,1+.42f*a.z));
    };
    auto shell=[&](float u,float a){
       float lobe=.58f*cosf(16*a)+.34f*cosf(8*a)+.08f*cosf(48*a);
       float e=powf(u,6);
       float v=u*(1.855f+.05f*cosf(8*a)+.1f*press);
       float w=.035f*sinf(3*a+motion)+.019f*sinf(7*a-motion);
       float r=sinf(v)*(1-press*u+u*w+.042f*lobe*e+.013f*e*sinf(48*a+phase));
       float y=.713f*cosf(v)*(1+press)+e*(.096f*lobe+.022f*cosf(48*a)+.032f*cosf(5*a+motion));
       return V{r*cosf(a+yaw),y,r*sinf(a+yaw)};
    };
    if(layers.on){
       // Fit the point of contact to the moving crown in both shutter samples.
       // Blend near-equal candidates across angular cells so the source
       // never jumps sideways when the highest vertex changes.
       V pole=project(shell(0,0)),offset{};
       float mass=0;
       for(int j=0;j<32;j++)for(int i=1;i<=18;i++){
          V p=project(shell(i/30.f,tau*j/32));
          float weight=i*expf(145.f*(p.y-pole.y)/jr);
          offset+=(p-pole)*weight;
          mass+=weight;
       }
       V top=pole+offset*(1.f/mass);
       top.y+=jr/145.f;
       layers.crest(top);
    }
    auto wave=[&](V q,float d){
       float u=sm(0,2,d);
       return q+V{.24f*sinf(d*1.73f-motion*1.57f)*u-.192f*d*sinf(.73f*motion-.58f*d),0,.29f*cosf(d*1.53f-.8f*motion)*u};
    };
    V flame=mix(V{1,.174f,.033f},V{.12f,.61f,1},lit);
    V ivory=mix(V{1,.69f,.36f},V{.45f,1,1},lit);
    float macro=sm(.09f,.24f,jr);
    Rng rng{7628};
    if((motion<5 || motion>=8) && motion<22.17f)strands.assign(w*h,0.f);
    auto fibers=[&](bool near){
       for(int i=0;i<111;i++){
          float a=tau*i/111,f=rng.f(),b=rng.f(),seed=rng.f()*tau;
          float len=1.83f+4.91f*b;
          V root=shell(1,a);
          float v=sm(-.13f,.13f,sinf(a+yaw));
          float alpha=near?1-v:v;
          int steps=220+int(2.9f*jr*len*h);
          float size=.27f+.97f*powf(f,4);
          // Thin the fringe only after sampling the strand, to preserve
          // the paths and length variation of the remaining filaments.
          if(i%8==3)continue;
          for(int k=0;k<steps;k++){
             float u=float(k)/steps,d=len*u;
             float th=a+yaw+.076f*sinf(4*d+seed-phase);
             float r=.92f-.3f*sm(0,1.6f,d)+.13f*sinf(d*3.9f+seed-phase)+.021f*sinf(12*d+seed-motion);
             V q=mix(root,V{r*cosf(th),root.y,r*sinf(th)},sm(0,.69f,d));
             q.y-=d*(1-.028f*sinf(phase-d));
             V p=project(wave(q,d));
             float m=.055f+size*.32f;
             float amp=alpha*m*(1-u*u)*jr*816*len/steps*(.61f+.52f*ga(sinf(d*19+seed)*4)+.5f*beat);
             float lensBlur=macro*abs(p.z+.31f)*8;
             if(!strands.empty() && alpha>0)
                fiberMask(p,alpha*(.37f+.27f*size)*(1-u*u),1.52f+size*.59f);
             V strand=mix(flame,ivory,.2f+.49f*f);
             if(layers.on)strand=layers.filament(p,strand,near,seed,d);
             point(p.x,p.y,strand*amp,.74f+size*.43f+lensBlur);
          }
       }
    };
    fibers(false);
    clearG();
    // Narrow the bundle inside the bell. Let the arms spread naturally
    // as they trail below the lip, keeping their length and motion.
    constexpr float core=.66f;
    constexpr int arms=6;
    for(int l=0;l<arms;l++){
       float a=l*tau/arms+yaw;
       float length=l%2?1.65f+.24f*cosf(motion+l):2.46f+.42f*sinf(2*l+motion*.67f);
       mesh(297,34,2,[&](float u,float v,V& uv){
          float d=length*u,b=v*2-1;
          float k=a+.79f*sinf(d*2.4f-.39f*phase)+.93f*d;
          float f=15*d+1.95f*sinf(9*d)+.66f*sinf(43*d+2*b)+.22f*sinf(113*d+b*3)+2*a-phase*.68f;
          float r=.27f+.088f*sinf(7*d-phase+a);
          float edge=powf(abs(b),3);
          V q=V{r+(.155f*b+.067f*sinf(f))*(1-u*.74f),
              .067f-d+.084f*b*cosf(f)+.022f*edge*cosf(153*d+11*b+phase)+.054f*edge*cosf(53*d+4*b-motion),
              (.093f*sinf(f+b*2)+.062f*edge*sinf(71*d+6*b+a))*(1-.64f*u)}.xz(k);
          float span=mix(core,.89f,sm(.26f,1.64f,d));
          q.x*=span;q.z*=span;
          uv.z=a;
          return project(wave(q,d));
       },false,false);
       oval(3,{.42f*core*cosf(a),.168f,.42f*core*sinf(a)},{.179f*core,.174f,.176f*core},project,22);
    }
    // Keep the depth of the oral arms and stomach when the bell gets its own
    // depth buffer. Smaller projected z is closer to the lens.
    bellVisible=true;
    innerZ.resize(w*h);
    for(int i=0;i<w*h;++i)innerZ[i]=hits[i].z;
    focus=-.21f;
    shade([&](Hit q,V a,int i,int j){
       float e=abs(2*q.uv.y-1),u=q.uv.x;
       float g=fb(u*112,q.uv.y*12+q.uv.z);
       float f=ga(9*sinf(231*u+4*g+q.uv.y));
       float l=pos(q.n.dot(light));
       float rim=spec(1-abs(q.n.z),2);
       float pale=sat(.08f+.59f*powf(e,4)+.17f*g+.3f*f+.33f*rim);
       V c=mix(flame,ivory,pale)*(.089f+.28f*l+.27f*rim+.14f*g+.21f*beat);
       if(q.id==3)c=flame*(.36f+.29f*g+.79f*beat)+ivory*(rim*.15f);
       if(q.id==2)c=c*.87f+ivory*(.058f+.041f*rim);
       float transmission=q.id==3?.5f:mix(.61f,.37f,sm(.14f,.64f,u));
       V finalColor=c+reflectance(a,q.n,72)*.36f+o(i,j)*transmission;
       if(!layers.on)return finalColor;
       return layers.surface(a,q,wire[j*w+i],o(i,j),finalColor);
    },.67f,2.7f*macro);
    rng.i=7628;fibers(true);
    clearG();
    mesh(114,432,1,[&](float u,float v,V&){return project(shell(u,tau*v));},true,false);
    // The bell is open below. In the opening the nearest bell triangle
    // can be the far rim, behind the oral arms. Cull before refraction/DOF.
    for(int i=0;i<w*h;++i)
       if(hits[i].z>innerZ[i])hits[i].id=0;
    Img behind(w,h);behind.p=p;
    focus=-.19f-.72f*jr;
    shade([&](Hit q,V a,int i,int j){
       float u=q.uv.x,b=q.uv.y*tau;
       V n=q.n;
       float x=u*cosf(b),y=u*sinf(b);
       float wr=fb(x*9+1,y*9,5),g=fb(89*x,89*y,4);
       float fleck=sm(.34f,.68f,g);
       float vein=abs(sinf(8*b+.151f*sinf(15*u+16*b)+.13f*wr));
       float ribbon=ga(vein*(3.14f+.53f*sinf(u*11)))*sm(.085f,.29f,u);
       float thread=ga(17*sinf(32*b+.78f*cosf(13*u+8*b)+.51f*wr))*sm(.07f,.62f,u);
       float rim=spec(1-abs(n.z),2.4f);
       float lip=ga((u-.988f)*114);
       float band=sm(.87f,1,u);
       float pigment=sat(.026f+.38f*ribbon+.21f*thread+.42f*band+.51f*lip+.19f*fleck);
       float off=jr*h*(.074f+.031f*wr+.013f*g);
       V thru=behind.sample(i+n.x*off,j-n.y*off);
       V c=thru*mix(V{.81f,.72f,.68f},V{.63f,.28f,.16f},pigment);
       float l=sat(n.dot(light)*.68f+.35f);
       float bright=.56f+.57f*l+.22f*wet(a)+.44f*beat;
       c+=mix(flame,ivory,.35f*fleck+.39f*lip+.3f*thread)*(pigment*bright*.71f);
       c+=ivory*((.072f+.083f*wr+.067f*g)*l+.29f*rim+.16f*lip+.055f*fleck);
       c+=flame*((.16f+.51f*beat)*ga((u-.21f)*2));
       n=(n+V{.031f*wr,.046f*g,.02f*wr}).unit();
       V finalColor=c+reflectance(a,n,108)*1.44f+ice*(.38f*rim*rim);
       // Light runs down the radial canals, reaches the scalloped lip
       // as the first ring clears it, then drains away.
       if(t>.56f && t<2.28f){
          float charge=ga((t-.83f-.59f*u-.048f*cosf(8*b))/.155f)*sm(.56f,.76f,t);
          finalColor+=ivory*(charge*(.22f*ribbon+.36f*thread+.73f*lip+.11f*band+.22f*fleck));
       }
       if(!layers.on)return finalColor;
       return layers.surface(a,q,wire[j*w+i],behind.o(i,j),finalColor);
    },1,2.16f*macro);
    Rng g{95};for(int i=0;i<2200;i++){
      float b=tau*g.f(),u=sqrtf(g.f());
      if(i<450)u=.988f;
      V q=project(shell(u,b));float size=powf(g.f(),4);
      V pixel=screen(q);
      int x=int(pixel.x+.5f),y=int(pixel.y+.5f);
      if(x>=0&&x<w&&y>=0&&y<h){
         int idx=y*w+x;
         if(q.z>innerZ[idx])continue;
         if(q.z>hits[idx].z+.02f*jr)size*=.17f;
      }
      float gleam=layers.on?layers.finish(q):1.f;
      point(q.x,q.y,ivory*(gleam*(.09f+1.38f*size)*sq(jr/.181f)),.91f+size*1.09f);
    }
 }
};
