#pragma once
#include "reef.h"
#include "school.h"
// All depths use the same sign convention as Stage: -Z toward the lens.
struct WaterFX:Habitat{
 using Habitat::Habitat;
 // Sample the swept foil at several span positions and instants. Move
 // suspended motes already in the frame instead of emitting gas at the tips.
 struct Eddy { V center,velocity; float radius,weight; int side; };
 vector<Eddy> wakeField(){
    vector<Eddy> eddies;
    if(t<=44||t>=58.3f)return eddies;
    float active=sm(44,45.48f,t)*sm(58.3f,54.2f,t);
    for(int sample=0;sample<6;++sample){
       float age=.124f*sample;
       Pose pose(t-age),prev(t-age-.045f);
       for(int side:{-1,1}){
          for(int segment=0;segment<5;++segment){
             float u=.255f+.163f*segment;
             V p=pose.wing(u,pi*.78f,side);
             V velocity=(p-prev.wing(u,pi*.78f,side))*(1/.045f);
             float stroke=sm(.065f,.44f,velocity.len());
             float radius=pose.zoom*(.128f+.13f*age);
             p+=V{.038f*side,-.54f,.064f}*(age*pose.zoom)+velocity*(.104f*age);
             eddies.push_back({p,velocity,radius,active*stroke*expf(-2.98f*age),side});
          }
       }
    }
    return eddies;
 }
 void circlingFish(){
    float show=sm(23.84f,26.18f,t)*sm(34.4f,31.35f,t);
    if(show<=0)return;
    CirclingShoal school(t);
    vector<CirclingShoal::Minnow> visible;
    visible.reserve(CirclingShoal::count);
    V ember=fall(t);
    for(int i=0;i<CirclingShoal::count;++i){
       auto fish=school.fish(i,t);
       if(fish.alpha<=0 || abs(fish.q.x)>.5f*w/h+fish.span*2 ||
          abs(fish.q.y)>.5f+fish.span*2)continue;
       visible.push_back(fish);
    }
    // Sort the full school together so nearer bodies occlude farther ones.
    sort(visible.begin(),visible.end(),[](const auto& a,const auto& b){return a.q.z>b.q.z;});
    for(const auto& fish:visible){
       auto [q,span,axis,side,flick,glint,alpha]=fish;
       float near=sm(.32f,-.32f,q.z);
       float c=cosf(axis),s=sinf(axis);
       float length=h*span*(.25f+.75f*side);
       float width=.46f+.215f*h*span;
       float dist=sqrtf(sq(q.x-ember.x)+sq(q.y-ember.y));
       float haze=show*alpha*sm(.022f,.078f,dist);
       float amber=ga(dist*9)*ga((q.z+.16f)*4);
       V p0=screen(q);
       int r=int(length*1.5f+width+2);
       for(int y=max(0,int(p0.y)-r);y<=min(h-1,int(p0.y)+r);++y)
       for(int x=max(0,int(p0.x)-r);x<=min(w-1,int(p0.x)+r);++x){
          float dx=x-p0.x,dy=p0.y-y;
          float u=(dx*c+dy*s)/length;
          if(u< -1.35f||u>1)continue;
          float v=(dy*c-dx*s)/width+.34f*sq(u)*flick;
          float body=sm(1.18f,.54f,sq((u-.1f)*1.13f)+v*v);
          float fin=sm(-.51f,-1.05f,u)*sm(-1.35f,-1.13f,u)*ga((abs(v)-1.24f*(-u-.58f))*2.8f);
          float coverage=max(body,fin);
          if(coverage<=0)continue;
          int k=y*w+x;
          float vis=through(k,q.z,.012f);
          V silver=V{.048f,.24f,.31f}*(.22f+.26f*near+.85f*glint)
                +V{.38f,.77f,.86f}*(ga(3*(v-.1f))*(.082f+.58f*glint)*side);
          silver=silver*(1-.67f*ga(13*(u-.57f))*ga(4*(v-.13f)));
          silver=mix(silver,honey*(.14f+.59f*glint),.72f*amber);
          p[k]=mix(p[k],silver,haze*coverage*vis);
       }
    }
 }
 void scatter(){
    auto flow=wakeField();
    Rng g{1277};
    for(int i=0;i<11490;i++){
       float s=g.f(),f=.22f+2.2f*powf(s,4);
       float x=.38f*g.s()+.022f*sinf(t*.81f+i)*f;
       float dy=.019f*t+.38f*sm(-.5f,5,t)+1.44f*dive-2.28f*rise;
       float y=g.s()*.74f+dy*f+.02f*f*sinf(t*.26f+i);
       y-=1.48f*floorf(y/1.48f+.5f);
       float q=g.f(),r=.59f+q*.79f+12.0f*powf(s,14);
       float v=sq(.7f+.48f*cosf(i+t*(.56f+q)))*(.007f+.198f*powf(q,5))*(1+.09f*r*r);
       float depth=.52f-1.08f*s;
       if(!flow.empty()&&abs(depth)<.52f){
          V mote={x,y,depth},shift;
          float strength=0;
          for(auto &e:flow){
             V d=mote-e.center;
             if(abs(d.y)>2.5f*e.radius||abs(d.x)>2.5f*e.radius)continue;
             float d2=(sq(d.x)+sq(d.y)+.55f*sq(d.z))/sq(e.radius);
             if(d2>6)continue;
             float f=e.weight*expf(-d2);
             // Approximate a counter-rotating pair of trailing vortices.
             V swirl=V{d.z,-.48f*e.radius,-d.x}*float(e.side);
             shift+=(e.velocity*.034f+swirl*.26f)*f;
             strength+=f;
          }
          mote+=shift*(1/(1+.28f*strength));
          x=mote.x;y=mote.y;depth=mote.z;
          v*=1+4.3f*sm(0,1.62f,strength);
       }
       int X=int(.5f*w+x*h),Y=int(h*(.5f-y));
       if(X>=0&&Y>=0&&X<w&&Y<h)
          v*=through(X+Y*w,depth,.012f);
       point(x,y,mix(ice,white,q)*((.75f+.44f*y-.36f*deep)*v),r);
    }
 }
 // A bubble is a small refracting sphere. Sample the scene that was visible
 // before adding the reflection, so the glint cannot feed back into itself.
 void bubble(V q,float size,float alpha,float phase){
    V s=screen(q);
    float r=size*h;
    if(s.y < -r || s.y>h+r || s.x < -r || s.x>w+r)return;
    float macro=sm(19.4f,21.56f,t)*sm(26.54f,23.04f,t);
    float defocus=sm(.14f,.56f,abs(q.z-focus))*(.48f+.52f*macro);
    float tilt=.11f+.07f*sinf(phase+t*4);
    float R=r*(1+.42f*defocus);
    int x0=max(0,int(s.x-R-1)),x1=min(w-1,int(s.x+R+1));
    int y0=max(0,int(s.y-R-1)),y1=min(h-1,int(s.y+R+1));
    int span=x1-x0+1;
    if(span<=0||y1<y0)return;
    vector<V> plane(span*(y1-y0+1));
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++)plane[(y-y0)*span+x-x0]=o(x,y);
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
       float u=(x-s.x)/R,v=(s.y-y)/R*(1+tilt);
       float d=u*u+v*v;if(d>=1)continue;
       float cosi=sqrtf(1-d);
       float vis=through(y*w+x,q.z-size*cosi,.001f);
       if(vis<.001f)continue;
       float blur=.062f+.29f*defocus+.51f/max(1.f,r);
       float rim=ga((d-.782f)/blur)*(.62f-.29f*v);
       float specular=ga((u+.34f)/(blur+.052f))*ga((v-.69f)/(blur+.041f));
       float sun=ga((v-.55f+.44f*u*u)/(blur+.053f))*sm(.86f,.36f,abs(u));
       float warm=0;
       if(t>21&&t<25)warm=ga((q.x-pupil.x)*10)*ga((q.y-pupil.y)*10);
       V edge=mix(ice,honey,warm);
       V glint=edge*(.24f*rim+.19f*sun)+white*(1.76f*specular);
       int tx=max(x0,min(x1,int(s.x-.68f*(x-s.x)+.5f)));
       int ty=max(y0,min(y1,int(s.y-.64f*(y-s.y)+.5f)));
       V c=plane[(ty-y0)*span+tx-x0]*(.53f+.36f*d)+glint;
       float op=alpha*(1-.74f*defocus)*sm(1,.94f-.38f*defocus,d);
       o(x,y)=mix(o(x,y),c,sat(op*vis));
    }
 }
 // A pocket of fine air in the current is swept into the wake with each
 // power stroke. Evaluate from the historical pose, not the present tip.
 void ascent(){
    if(t<44||t>57.9f)return;
    for(int cycle=0;cycle<7;cycle++){
       float crest=44.25f+(cycle*tau-.72f)/3.03f;
       for(int k=0;k<3;k++)crest+=(cycle*tau-.72f-Pose(crest).phase)/3.03f;
       if(t<crest-.41f||t>crest+2.5f)continue;
       for(int side:{-1,1}){
          Rng seed{unsigned(5789+cycle*1213+side*427)};
          float lag=.104f*seed.s();
          float mass=.65f+.34f*seed.f();
          // A little more suspended air in the stroke just below the surface.
          // Keep the original seeds and let the extra pocket roll off the
          // trailing edge, slightly later and closer to the body.
          const int count=cycle==4?199:135;
          for(int i=0;i<count;i++){
             bool pocket=i>=135;
             Rng g{unsigned(36283+cycle*13421+side*2145+i*31)};
             float u=pocket?.18f+.64f*g.f():.13f+.84f*powf(g.f(),.81f);
             float birth=crest+lag+.17f*(u-.5f)+.27f*g.s()+.11f;
             if(pocket)birth+=.105f;
             float age=t-birth;
             float life=.76f+1.16f*g.f();
             if(age<0||age>=life||birth<44)continue;
             Pose stroke(birth);
             float chord=pi*(.63f+.69f*g.f());
             V base=stroke.wing(u,chord,side);
             V vel=(base-Pose(birth-.04f).wing(u,chord,side))*25.f;
             float force=.48f+.52f*sm(.015f,.265f,vel.z);
             float r=stroke.zoom;
             float a=g.f()*tau, size=powf(g.f(),3.7f);
             float spin=a+side*age*(3.6f+.9f*g.s());
             float spread=(.016f+.112f*age)*(.31f+.81f*g.f());
             if(pocket)spread*=1.22f;
             float drift=1-expf(-2.9f*age);
             V center=base+vel*(.118f*drift);
             center.x+=r*(side*(.06f+.11f*g.s())*drift+spread*cosf(spin)+.026f*g.s());
             center.z+=r*(.08f*drift+spread*sinf(spin)+.037f*g.s());
             center.y+=r*(-(.34f+.082f*g.s())*drift-.157f*age+.145f*size*age+
                           .54f*spread*sinf(spin)+.03f*g.s());
             if(pocket){
                center.x-=r*side*.065f*drift;
                center.z+=r*.085f*drift;
                center.y-=r*.09f*drift;
             }
             float env=sm(0,.148f,age)*sm(life,.31f*life,age)*sm(44,44.54f,t)*sm(57.9f,53.92f,t);
             float fade=mass*force*env;
             float radius=(.00061f+.00372f*size)*sm(.0f,.118f,age)*sqrtf(r/.36f);
             if(radius*h>.35f)bubble(center,radius,.96f*fade,a);
             // Small bright pinpoints catch intermittent light from above.
             int x=int(w*.5f+h*center.x),y=int(h*(.5f-center.y));
             if(x<0||x>=w||y<0||y>=h)continue;
             float tr=through(y*w+x,center.z,.004f);
             float spec=.25f+.82f*sq(cosf(5*age+a));
             V silver=mix(ice,white,.27f+.58f*size);
             point(center.x,center.y,silver*(fade*tr*spec*(.18f+.55f*size)),.68f+1.76f*size);
          }
       }
    }
 }
 void air(){
    ascent();
    Rng g{487011};
    float macro=sm(19.8f,21.6f,t)*sm(26.5f,23.37f,t);
    // The macro lens looks past a few soft foreground bubbles. The main
    // column of bubbles rises on the far side of the passing animal.
    for(int lane=0;lane<2;lane++){
       // A short column behind the rostrum gives the camera move a depth cue.
       if(lane==0&&t>18.65f&&t<21.5f){
          float visible=sm(18.65f,19.32f,t)*sm(21.5f,20.81f,t);
          for(int j=0;j<7;++j){
             float age=t-19.5f-j*.134f;
             float x=.049f+.023f*sinf(j*3.7f+age*1.74f)-.031f*age;
             float y=.109f+.166f*age+.013f*cosf(3*j);
             bubble({x,y,.105f+.04f*cosf(j)},.002f+.0045f*sq(cosf(7*j)),.72f*visible,j);
          }
       }
       g.i=487011;
       for(int i=0;i<560;i++){
          float z=g.f(),r=.00058f+.0057f*powf(z,6);
          float a=g.f()*tau;
          float y0=g.f(),x0=g.s();
          bool near=i%9==4;
          if(int(near)!=lane)continue;
          float depth=near?-.47f-.13f*z:.48f-.355f*z;
          float y=fract(y0+t*(.082f+.105f*z)+dive*.48f-rise*.43f)*1.38f-.69f;
          float x=.37f*x0+.013f*cosf(2*t+a)+.03f*y;
          if(near){x+=.102f*sinf(.8f*t+a)+.058f*macro;r*=1.63f;}
          float op=.18f+.63f*ga((t-23.8f)/2.5f)+.56f*ga((t-51.7f)/4.6f)+.18f*ga((t-1)/1.6f);
          if(near)op*=.54f*(1-.83f*macro);
          bubble({x,y,depth},r,op,a);
       }
    }
 }
 // The call and reply occupy a dedicated layer behind both animals.
 // Clip both the crest and diffuse wake, even while the whale is fading in.
 float behindAnimals(int idx)const{
    if(!solidZ.empty()&&solidZ[idx]<9)return 0;
    if(bellVisible && (hits[idx].id || innerZ[idx]<9))return 0;
    return strands.empty()?1.f:expf(-strands[idx]);
 }
 void wavelet(V q,V light,float width){
    V c=screen(q);
    float r=max(.91f,width*scale),k=1/(r*r);
    if(c.x<-r||c.y<-r||c.x>w+r||c.y>h+r)return;
    for(int y=max(0,int(c.y-r));y<=min(h-1,int(c.y+r));y++)
    for(int x=max(0,int(c.x-r));x<=min(w-1,int(c.x+r));x++){
       float d=1-k*(sq(c.x-x)+sq(c.y-y));
       if(d<=0)continue;
       float tr=behindAnimals(y*w+x);
       o(x,y)+=light*(d*k*.63662f*scale*scale*tr);
    }
 }
 // Use the pose at emission, never the pose at the current frame. Give
 // the projected wave some thickness even when the bell is edge-on.
 static float callIncline(float at){
    constexpr float thickness=.45f;
    float tilt=bellTilt(at),ratio=abs(sinf(tilt));
    ratio=sqrtf(thickness*thickness+(1-thickness*thickness)*ratio*ratio);
    return copysignf(acosf(ratio),tilt);
 }
 void ring(V origin,float at,bool up,bool returning=false){
    float age=(returning && t<5?t+60:t)-at;
    if(age<=0||age>=(returning?4.42f:3.66f))return;
    float phase=(at-8)*.86f;
    float r=.012f+age*(up?.252f:.261f);
    float envelope=sm(0,.21f,age)*sm(3.66f,.66f,age);
    V color=up?V{.079f,.62f,1}:V{1,.318f,.055f};
    if(returning){
       r=ReturnArc::radius(age);
       envelope=sm(0,.24f,age)*sm(4.42f,1.49f,age)*2.62f;
       color=V{1,.48f,.084f};
    }
    // Give the first call a broad warm core at phone scale. The existing
    // occlusion mask keeps the crest on the far side of the jelly.
    bool opening=!returning && !up && at<2;
    if(opening)color={1,.41f,.068f};
    // An oblique section of an expanding shell. A small perspective shift,
    // a soft wake and grazing highlights distinguish near and far arcs.
    float incline=ReturnArc::tilt(phase);
    float bank=ReturnArc::roll(phase,up);
    if(!up && !returning && at>=calls[0]){
       bank=bellBank(at);
       incline=callIncline(at);
    }
    Rng g{unsigned(at*757)};
    for(int i=0;i<18400;i++){
       float a=tau*(i+g.f())/18400.f;
       float A=cosf(a),B=sinf(a);
       float flow=ReturnArc::flow(a,age,phase);
       float bend=ReturnArc::bend(a,age,phase,flow);
       float scatter=powf(g.f(),5);
       float wake=g.f();
       float trail=(.004f+.073f*scatter)*wake;
       float rad=r*(1+bend-trail);
       float height=r*(ReturnArc::ripple(a,age,flow)+trail*g.s());
       V offset=V{B*rad,A*rad,height}.yz(-incline).xy(bank);
       float perspective=1/(1+.5f*offset.z);
       V q=origin+V{offset.x*perspective,offset.y*perspective,offset.z};
       float facing=sm(.64f,-.66f,offset.z/r);
       float direction=up?A:-A;
       float caustic=.66f+.22f*flow+.21f*cosf(a*5.f+phase);
       float linger=up?0:sm(1.55f,2.61f,age)*sm(3.61f,3.02f,age)*.37f;
       float power=(envelope+linger)*(.37f+.52f*facing)*(.73f+.29f*direction)*caustic;
       float k=powf(g.f(),3)*(.27f+.41f*sqrtf(r))*(.73f+.65f*wake);
       V glow=mix(color,white,.062f+.15f*facing);
       if(opening){
          float flare=.78f+.22f*cosf(5*a-2.8f*age);
          float drive=power*sm(.07f,.52f,age)*flare;
          wavelet(q,V{1,.52f,.14f}*(drive*(.24f+1.82f*k)),1.85f+.65f*facing);
          if(i%3==0)wavelet(q,color*(drive*(1.3f+scatter)),6.f+4.f*facing);
       }
       if((up||returning) && i%7==0){
          V spark=q+V{g.s(),g.s(),0}*(r*.032f*sq(g.f()));
          wavelet(spark,(returning?V{1,.72f,.26f}:V{.12f,.86f,1})*(power*.73f*powf(g.f(),5)),.68f);
       }
       wavelet(q,glow*(power*k),.78f+.84f*scatter+.57f*facing);
       if(i%5==0)wavelet(q,color*(power*(.175f+.34f*scatter)),2.4f+4.1f*facing);
    }
 }
 // A crescent of warm light collects on the lower eyelid. After release
 // the rising whale leaves the bead behind in the water.
 void release(){
    if(t>=24.2f){spark(*this,fall(t),1);return;}
    float born=sm(21.22f,21.96f,t);
    if(born<=0)return;
    float loose=sm(22.12f,22.83f,t);
    float age=max(0.f,t-22.12f);
    V bead=lowerLid+V{.005f,-.006f,-.004f}*born;
    V drift={-.018f+.021f*age,.007f-.087f*age*age,-.36f};
    bead=mix(bead,drift,loose);
    V target=fall(t);target.z=-.38f;
    bead=mix(bead,target,sm(22.65f,23.64f,t));
    float trail=sm(22.84f,23.61f,t);
    float pool=born*sm(22.56f,22.09f,t);
    for(int k=-26;k<=26 && pool>0;k++){
       float u=k/26.f;
       V q=lowerLid+V{.015f*u,.006f*u*u+.005f*u,0};
       point(q.x,q.y,honey*(.37f*pool*(1-u*u)),1.42f);
    }
    // The skin picks up warm reflected light while the bead is close.
    // Its screen-space halo stays bright as the footprint on the skin dies.
    V s=screen(bead);
    int ix=int(s.x+.5f),iy=int(s.y+.5f);
    if(!solidZ.empty() && ix>=0&&iy>=0&&ix<w&&iy<h){
       float skinZ=solidZ[iy*w+ix];
       bead.z=min(bead.z,skinZ-.003f-.035f*loose);
       float reach=.049f;
       for(int y=max(0,iy-int(.145f*h));y<=min(h-1,iy+int(.145f*h));y++)
       for(int x=max(0,ix-int(.145f*h));x<=min(w-1,ix+int(.145f*h));x++){
          int i=y*w+x;
          if(solidZ[i]>=9)continue;
          V d={(x-s.x)/h,(s.y-y)/h,solidZ[i]-bead.z};
          float strength=born*ga(d.len()/reach)*sm(23.1f,22.1f,t);
          p[i]+=(p[i]+V{.021f,.022f,.019f})*honey*(2.45f*strength);
       }
    }
    float core=born*(1-trail);
    if(core>0){
       float radius=.24f+.34f*born+.42f*loose;
       point(bead.x,bead.y,white*(81*core*radius*radius),3.97f*radius);
       point(bead.x,bead.y,honey*(183*core*radius*radius),12*radius);
       point(bead.x,bead.y,honey*((86+135*loose)*core),38*radius);
       point(bead.x,bead.y,honey*((54+203*loose)*core),83*radius);
    }
    if(trail>0)spark(*this,bead,trail);
 }
};
