#pragma once
#include "cetacean.h"
// Two nearest seeds of a distorted cell. The separation controls the keratin seam.
struct Cell{ float gap,dist,seed; V delta; };
Cell cells(float x,float y,float jitter=.35f){
   int i=floorf(x),j=floorf(y);
   float d=8,e=8;V vec;float seed=0;
   for(int l=j-1;l<=j+1;l++)for(int k=i-1;k<=i+1;k++){
      float a=x-k-.5f-jitter*at(k,l),b=y-l-.5f-jitter*at(k+31,l-92);
      float r=a*a+b*b;
      if(r<d){e=d;d=r;seed=at(k-8,l+56);vec={a,b,0};}
      else e=min(e,r);
   }
   return {sqrtf(e)-sqrtf(d),sqrtf(d),seed,vec};
}
Cell shields(float x,float y){
   float r=sqrtf(x*x+y*y),u=abs(x),a=atan2f(x,y);
   float f=fb(6*x,9*y,3);
   float m=10,b=10,id=0;V q;
   for(int i=0;i<9;i++){
     float sy=i<5?-.76f+.38f*i:-.621f+.397f*(i-5);
     float sx=i<5?0:.62f-.113f*sq(sy);
     float dx=u-sx+.009f*f,dy=y-sy+.031f*f-.031f*u;
     float d=.69f*dx*dx+dy*dy;
     if(d<m){b=m;m=d;id=at(i,x>0?22:23);q={dx,dy,0};}else b=min(b,d);
   }
   float rad=r+.012f*f+.013f*cosf(13*a);
   float rim=abs(rad-.851f);
   float gap=rad>.851f?.073f*abs(sinf(13*a+.8f*(r-.89f)+.097f*f)):sqrtf(b)-sqrtf(m);
   if(rad>.851f){q={sinf(13*a)*.08f,r-.91f,0};id=at(int((a+pi)*13/pi),10);}
   return {min(rim,gap),sqrtf(m),id,q};
}
struct Pose{
 float t,roll,pitch,spin,zoom,wake,far,phase,close;
 V center;
 Pose(float t):t(t){
   close=sm(35.7f,40.9f,t);
   float turn=sm(41.75f,46.35f,t);
   wake=sm(41.6f,44.64f,t);
   far=sm(48.82f,56.66f,t);
   phase=(t-44.25f)*3.03f+.23f*sinf((t-44)*1.27f);
   roll=.6f+.69f*close-1.33f*turn+.11f*sinf(.94f*t)+.51f*ga((t-51.14f)*.84f);
   pitch=-.16f-.118f*close+.26f*turn+.63f*far;
   spin=-.22f+.9f*close-.72f*turn+.104f*sinf(.97f*t)-.29f*ga((t-51)*.9f);
   zoom=.205f+.142f*sm(31,36,t)+.551f*close-.569f*turn+.036f*sm(46.2f,49,t)-.246f*far;
   zoom*=1+.145f*sm(44.13f,47.8f,t)*sm(53.14f,49.58f,t);
   // The shoulder leads a slow bank. The head follows the second glint.
   float lean=ga((t-35.6f)/1.08f)*sm(31,33,t);
   float follow=ga((t-38.14f)/.93f)*sm(41.32f,39.5f,t);
   spin+=.125f*lean-.078f*follow;
   roll+=.084f*lean-.11f*follow;
   // Bank with the flipper, then drift outside the turn to reveal the surface.
   float bank=sm(44.2f,47.41f,t)*sm(52.19f,48.26f,t);
   float sweep=sm(47.86f,50.66f,t)*sm(53.34f,51.31f,t);
   zoom*=1+.127f*bank;
   roll+=.52f*bank+.29f*sweep;
   spin+=.217f*bank-.13f*sweep;
   pitch+=.18f*bank;
   center={.052f+.16f*close-.215f*turn+.016f*sinf(t*1.1f),-.523f+.422f*sm(30.7f,36,t)-.159f*close+.206f*turn+.242f*far+.009f*sinf(phase-.38f),0};
   center.x+=-.012f*bank-.027f*sweep+.02f*ga((t-48.77f)/.46f);
   center.y+=.036f*bank+.419f*sm(57.49f,59.93f,t);
   center.y+=.029f*lean-.015f*follow;
   center.x-=.022f*lean;
   if(t>54)for(float at:sendBack)
      center.y+=.024f*sm(at-.16f,at+.46f,t)*sm(at+1.29f,at+.46f,t);
 }
 V place(V p)const{
    p=p.xz(roll).yz(pitch).xy(spin);
    return center+p*(zoom/(1+.491f*zoom*p.z));
 }
 V turnHead(V p)const{
    V root={0,.222f,0};
    float track=sm(33.f,36.4f,t)*sm(40.92f,38.04f,t);
    return root+(p-root).xy(.083f*sinf(t*1.36f)-.115f*track*cosf(1.64f*(t-36.46f))).yz(-.098f+.089f*sinf(1.76f*t)+.089f*ga((t-41.79f)/.38f));
 }
 V skull(V p)const{return place(turnHead(p));}
 V emberPosition()const{
    V tip=skull({0,.514f,.002f});
    float closing=sm(37.02f,41.44f,t);
    V bead=fall(t);
    // A cross-current carries the bead past the approaching snout,
    // then it settles into the still water just above the beak.
    float tide=sm(31.65f,35.7f,t);
    bead.x+=.047f*tide*cosf(1.52f*(t-36.36f));
    bead.y+=.018f*tide*sinf(2.17f*(t-36.23f));
    V p=mix(bead,tip,closing);
    float clearance=sm(36.8f,38.58f,t)*sm(41.47f,40.02f,t);
    p.y+=.048f*clearance;
    p.x-=.028f*clearance;
    p.z-=.023f*clearance;
    return p;
 }
 V wing(float u,float a,int side)const{
    float v=cosf(a),k=sinf(a);
    float span=.087f*powf(pos(sinf(pi*(.17f+.8298f*powf(u,.82f)))),.68f);
    span*=1+.022f*sinf(33*u)*u;
    float x=.461f*u+.023f*sinf(pi*u)+v*span*u*.89f;
    float y=.082f*sinf(pi*u)-.286f*u*u+span*v;
    float z=.041f*k*(1-u*.88f)-.027f*sinf(pi*u)+.011f*v*v;
    V q={x*side,y,z};
    float push=0;
    for(float at:sendBack)push+=ga((t-at+.12f)/.26f);
    float beat=(.813f+.26f*push)*cosf(phase-.65f*u+.115f*side*sm(44,47,t))*wake+.179f*sinf(2*t)+.14f*side*cosf(1.32f*t);
    float sweep=-.32f*push-.864f*(1-wake)-.269f*sinf(phase-.44f*u)*wake;
    // A small exploratory stroke as the hatchling looks up.
    // The flexible tip follows the shoulder on the return, then folds in.
    float seek=sm(32.88f,34.85f,t)*sm(38.34f,36.07f,t);
    if(seek>0){
       float reach=(t-34.83f)*1.96f-.59f*u+.13f*side;
       beat+=seek*(.43f*sinf(reach)-.18f);
       sweep+=seek*(.36f+.33f*cosf(reach));
    }
    // One restrained scull, with a delayed wrist and a long glide.
    float paddle=sm(36.28f,37.82f,t)*sm(40.44f,38.13f,t);
    float theta=2.15f*(t-37.8f)-.78f*u+.12f*side;
    beat+=.31f*paddle*sinf(theta);
    sweep+=paddle*(.24f+.21f*cosf(theta));
    q=q.yz(.25f*u*cosf(phase+.84f)).xy(side*sweep).xz(side*beat);
    // Keep the entire root ring inside the shoulder when the flipper sweeps.
    float join=sm(0,.155f,u);
    return place(V{side*(.076f+.059f*join),.136f,.014f*join}+q*(.63f+.37f*join));
 }
};
inline V replyOrigin(float at){return Pose(at).center;}
struct Animal:Beast{
 using Beast::Beast;
 void carapace(const Pose& pose){
    // Both plates terminate at the same scalloped ring, including the
    // shoulder. Sampling both with the same vertex count keeps the rim closed.
    auto plate=[&](float u,float v,V& uv,bool upper){
       float r=sinf(.5f*pi*u);
       float x=r*cosf(v*tau),y=r*sinf(v*tau);
       float b=1+(.012f+.013f*sm(.4f,-.8f,y))*sm(.81f,1,r)*cosf(13*v*tau);
       float z=-.026f+.129f*cosf(.5f*pi*u);
       if(upper){
          Cell c=shields(x,y);
          float relief=-.008f*ga(21*x)-.0084f*sm(0,.113f,c.gap)+.0055f*ga(74*c.gap);
          relief+=.0021f*fb(17*x,22*y,3);
          z=mix(-.148f*sqrtf(pos(1-.977f*r*r))+relief,
                -.026f-.067f*cosf(.5f*pi*u),sm(.959f,1,r));
       }
       if(u==1)z=-.026f;
       uv={x,y,r};
       return pose.place({.232f*x*(1+.184f*y)*b,.316f*y*b-.048f,z});
    };
    mesh(125,232,10,[&](float u,float v,V& uv){return plate(u,v,uv,true);},true);
    mesh(54,232,11,[&](float u,float v,V& uv){return plate(u,v,uv,false);},true);
    for(int side:{-1,1}){
       mesh(112,57,12,[&](float u,float v,V& uv){
          float a=v*tau;uv={u,cosf(a),sinf(a)};
          return pose.wing(u,a,side);
       },true);
       mesh(48,38,13,[&](float u,float v,V& uv){
          float a=tau*v,k=cosf(a),b=powf(pos(sinf(pi*(.067f+.9329f*u))),.56f);
          float x=.083f+.075f*u+.073f*b*k+.012f*sinf(2.86f*t-3*u);
          float y=-.208f-.211f*u-.031f*k+.009f*sq(u)*sinf(18*k);
          uv={u,k,sinf(a)};
          return pose.place({side*x,y,.039f+.041f*b*sinf(a)+.036f*u*sinf(t*2.88f+side)});
       },true);
    }
    oval(13,{0,-.328f,.019f},{.019f,.077f,.017f},[&](V p){return pose.place(p);});
 }
 void skull(const Pose& pose){
    // Embed both ends of the neck inside solid anatomy. The throat widens
    // into the shoulder in X, while its underside rolls into the plastron in Z.
    mesh(148,128,14,[&](float s,float v,V& uv){
       float y=-.054f+.421f*s,a=tau*v;
       float u=(y-.128f)/.239f;
       float chest=sm(.272f,.115f,y),base=sm(.163f,-.049f,y);
       float jaw=sm(.295f,.367f,y);
       float fold=.0021f*sinf(72*u+1.53f*sinf(4*a))*
                  sm(.043f,.186f,y)*(1-jaw);
       float rx=.086f+.056f*chest-.066f*base-.022f*jaw+fold;
       float rz=.087f+.016f*chest-.055f*base-.031f*jaw+fold;
       float z=.009f-.022f*base-.016f*jaw;
       V p={rx*cosf(a),y,z+rz*sinf(a)};
       uv={u,cosf(a),sinf(a)};
       return pose.place(mix(p,pose.turnHead(p),sm(.21f,.95f,u)));
    },true);
    // Snout, cheeks, orbital rims, jaw and nostrils share a continuous surface.
    mesh(132,154,15,[&](float i,float j,V& uv){
       float a=tau*j,v=sinf((i-.5f)*pi*.9998f),r=sqrtf(pos(1-v*v));
       float x=r*cosf(a),z=r*sinf(a);
       float eyeD=sqrtf(sq(1.4f*(v-.302f))+sq(z+.364f));
       float jaw=z-.177f+.083f*v-.147f*sq(v);
       float crease=ga(jaw*44)*sm(-.11f,.42f,v);
       float size=1-.061f*ga(eyeD*4)+.069f*ga((eyeD-.346f)*18)-.046f*crease;
       float X=.103f*x*(1-.207f*v)*size;
       float Y=.374f+.132f*v+.009f*sm(.46f,.98f,v)*ga(6*(z-.071f));
       float Z=.094f*z-.009f+.017f*sm(.56f,.99f,v)+.005f*ga(9*x);
       uv={x,v,z};
       return pose.skull({X,Y,Z});
    },true);
    float blink=ga((t-37.06f)*9)+ga((t-41.72f)*8.2f)+ga((t-45.22f)*9);
    for(int side:{-1,1}){
       V center={.077f*side,.414f,-.041f};
       oval(16,center,{.0285f,.029f,.028f},[&](V p){return pose.skull(p);},50);
       // Raised lids follow the eyeball as it closes.
       for(int lid:{-1,1}){
          mesh(50,18,17,[&](float u,float v,V& uv){
            float a=(u-.5f)*pi,dx=sinf(a),dy=cosf(a);
            // Sweep the lid around the globe so its outer edge stays at
            // the socket as the inner edge travels across the pupil.
            float theta=mix(1.03f-1.042f*blink,1.81f,v);
            float z=lid*sinf(theta)*dy;
            V d=V{side*cosf(theta)*dy,dx,z}.xz(-.32f*side).xy(.29f*side);
            uv={u,v,z};
            return pose.skull(center+d*.0306f);
          },false);
       }
    }
 }
 V tortoise(Cell c,float x,float y,float dust){
    float a=atan2f(c.delta.y+.023f,c.delta.x+.008f);
    float r=c.delta.len();
    float f=fb(28*x+2*dust,25*y,4);
    float rings=ga(5*sinf(156*r+1.61f*dust+1.2f*f));
    float sunburst=fb(27*a,3*r+1.3f*dust,5);
    float streak=sm(.16f,.69f,sunburst+.31f*f+.33f*dust);
    float scuff=sm(.28f,.75f,f+.3f*dust);
    float honeycomb=sm(.021f,.001f,c.gap);
    V umber{.052f,.025f,.008f},mustard{.61f,.312f,.071f};
    V color=mix(umber,mustard,sat(.18f+.23f*c.seed+.24f*f+.16f*rings+.38f*dust+.63f*streak));
    color+=V{.28f,.24f,.064f}*(.087f+.62f*scuff+.16f*ga(12*x));
    color=mix(color,V{.81f,.56f,.233f},honeycomb*.64f);
    color=color*(.42f+.58f*sm(0,.006f,c.gap));
    return color;
 }
 V scales(float x,float y,float fine,float pale){
    Cell c=cells(x,y,.33f);
    float border=sm(.04f,.154f,c.gap+.026f*fine);
    float color=sm(.0f,.46f,c.dist);
    V ivory{.77f,.665f,.405f};
    V skin=mix(V{.053f,.049f,.024f},V{.31f,.183f,.064f},sat(.51f+.28f*fine+.26f*c.seed-.37f*color));
    V albedo=mix(ivory,skin,border*(1-.43f*pale));
    return albedo*((.96f+.36f*fine)*(.74f+.26f*sm(.115f,.15f,abs(c.gap-.11f))));
 }
 V paintSkin(const Pose& pose,V ember,Hit q,V p,int i,int j){
    float x=q.uv.x,y=q.uv.y,z=q.uv.z;
    V n=q.n,albedo;
    float u=x,v=y;
    if(q.id==15){u=1.8f*y;v=1.4f*z+.37f*x;}
    float coarse=fb(u*8,v*8,4),m=fb(43*u,49*v,4);
    float grain=fb(166*u,137*v,3);
    float transmitted=0,line=0,individual=.2f;
    float star=ga((t-41.56f)/.42f);
    V fromBead=ember-p;
    float dist=fromBead.len();
    V ray=fromBead.unit();
    float chime=ga((t-36.57f)/.26f)+ga((t-37.82f)/.24f);
    float nearLight=sm(32,35,t)*sm(43.92f,42,t);
    float radiance=nearLight*(.016f+.016f*sm(40.66f,39.11f,t)+.029f*chime)/(.017f+sq(1.58f*dist));
    if(q.id==10){
       Cell c=shields(x,y);
       albedo=tortoise(c,x,y,coarse);
       individual=.37f;
       line=ga(72*c.gap);
       for(float b:{41.8f,46.5f,47.75f,49.5f})transmitted+=ga((t-b-.86f*(1-y))/.31f);
       albedo=albedo*(.74f+.37f*z+.22f*grain);
       if(z>.98f)albedo+=V{.37f,.23f,.047f};
    }else if(q.id==11){
       albedo=V{.57f,.49f,.31f}*(.74f+.25f*m+.12f*grain);
    }else if(q.id==12||q.id==13){
       float b=q.id==12?12:6;
       albedo=scales(x*b+.081f*m,y*1.85f+.41f*x+.08f*coarse,m+.46f*grain,.2f);
       albedo=mix(albedo,V{.71f,.51f,.23f},sm(.913f,1,abs(y))*.71f);
       albedo=albedo*(.71f+.28f*x+.13f*coarse);
    }else if(q.id==14){
       float wrinkle=ga(4.86f*sinf(37*x+1.12f*m+2*y));
       albedo=scales(x*7,y*3.2f+z*2.27f,m,.82f)*(.71f-.32f*wrinkle+.23f*coarse);
    }else if(q.id==16){
       V dir={abs(x),y,z};
       float a=atan2f(z+.32f,y-.31f);
       float b=dir.dot(V{.878f,.31f,-.363f});
       float iris=sm(.605f,.688f,b)*sm(.88f,.825f,b);
       V color=V{.001f,.0014f,.002f}+V{.146f,.067f,.014f}*(iris*(.73f+fb(21*a,b*9,4)));
       V reflection=n*(2*(-n.z))+V{0,0,1};
       float caustic=ga((reflection.y-.38f+.24f*reflection.x+.04f*coarse)*8);
       float key=ga((n.x+.22f)*26)*ga((n.y-.36f)*29);
       V h=(ray+V{0,0,-1}).unit();
       float reflectionOfSeed=ga(9.7f*(n-h).len())*sm(34,39.6f,t)*sm(43.9f,42,t);
       return color+ice*(.082f*caustic+.041f*sm(.11f,.8f,reflection.y))+white*key*2.26f
            +V{1,.54f,.14f}*(reflectionOfSeed*(1.6f+3.2f*radiance));
    }else if(q.id==17){
       float edge=sm(.005f,.095f,y);
       albedo=mix(V{.051f,.029f,.016f},V{.46f,.342f,.181f},edge)*(.77f+.22f*m+.19f*grain);
    }else{
       V cheek=scales(3.03f*y+.07f*m,2.72f*z+.061f*coarse,m+.4f*grain,.13f);
       V forehead=scales(2.51f*x,2.72f*y+.12f*m,m+.43f*grain,.05f);
       albedo=mix(cheek,forehead,sm(-.34f,-.64f,z));
       float jaw=z-.177f+.083f*y-.147f*sq(y);
       float beak=sm(.53f,.85f,y)+sm(.17f,.51f,z)*.84f;
       albedo=mix(albedo,V{.81f,.69f,.45f}*(.78f+.18f*m+.22f*grain),sat(beak));
       float nose=ga((abs(x)-.205f)*27)*ga((z+.14f)*22)*sm(.79f,.91f,y);
       albedo=albedo*(1-.98f*max(nose,ga(jaw*43)*sm(-.16f,.28f,y)));
    }
    n=(n+V{.112f*grain,.069f*m,.058f*coarse}).unit();
    float sh=shadow(p,n);
    float key=pos(n.dot(light));
    float caustic=wet(p);
    float rim=spec(1-abs(n.z),3.9f);
    float awake=pose.wake;
    float glow=sm(31,35,t)*sm(44.9f,42.2f,t)*(.026f+.072f*star)/(.023f+sq(4.6f*dist));
    float direct=(.38f+.86f*awake)*key*sh*(.43f+.52f*caustic);
    V diffuse=V{.064f,.137f,.153f}*(.61f+.53f*awake+.26f*n.y);
    diffuse+=V{.59f,1,.92f}*direct+V{.053f,.68f,.82f}*(.27f*rim);
    diffuse+=honey*(glow*(.36f+.73f*pos(n.dot((ember-p).unit()))));
    float incident=pos(n.dot(ray));
    diffuse+=V{1,.49f,.159f}*(radiance*(.19f+1.64f*incident));
    V c=albedo*diffuse;
    float reflected=spec(n.dot((ray+V{0,0,-1}).unit()),38);
    float grazing=sm(-.33f,.8f,n.dot(ray));
    c+=V{1,.57f,.18f}*(radiance*(.26f*reflected+.19f*grazing*line+
                          .12f*grazing*sm(41.2f,39.66f,t)));
    c+=reflectance(p,n,69)*(.24f+individual)*(.43f+.57f*sh);
    c+=ice*(.051f*rim*(.45f+key));
    // A narrow pool of skylight picks out the animal against the reef.
    float window=sm(31.78f,33.54f,t)*sm(38.36f,35.15f,t);
    if(window>0){
       float edge=spec(1-abs(n.z),2.1f)*sm(-.24f,.58f,n.y-.32f*n.x);
       float lift=sm(.42f,2.86f,caustic)*sh*sm(-.36f,.78f,n.y);
       c+=(V{.32f,.74f,.89f}*(.24f*edge)+albedo*V{.82f,.97f,.86f}*(.13f+.39f*lift))*window;
    }
    float climb=sm(44.06f,47.29f,t)*sm(55.37f,51.9f,t);
    if(climb>0){
       float edge=spec(1-abs(n.z),2.28f)*sm(-.14f,.74f,n.y-.17f*n.x);
       float flash=sm(.93f,2.93f,caustic)*sh*sm(.04f,.8f,n.y+.13f);
       float scute=q.id==10?1.f:.47f;
       V filtered=albedo*V{1.42f,1.13f,.74f}*flash*scute;
       c=c*mix(white,V{.66f,.74f,.91f},climb);
       c+=(filtered+V{1,.84f,.52f}*(.72f*edge+.057f*flash))*climb;
       c+=albedo*honey*(.48f*scute*climb*sm(.51f,.9f,n.y)*sh);
       float thread=sm(1.18f,3.31f,caustic+.33f*m+.16f*grain);
       c+=V{1,.79f,.37f}*(thread*scute*sh*climb*(.051f+.41f*key));
    }
    // The shell holds a little reflected sunlight between the last strokes.
    float surfacing=sm(52.25f,55.24f,t);
    if(surfacing>0){
       float facing=sm(-.37f,.8f,n.y-.13f*n.x);
       c+=albedo*V{.81f,.74f,.58f}*(surfacing*sh*facing*(.28f+.16f*caustic));
       c+=V{.50f,.8f,.84f}*(surfacing*rim*facing*.16f);
    }
    c=c*ao(i,j,p);
    c+=honey*(line*(transmitted*.284f+.029f*awake));
    return c;
 }
 void hatchling(){
   Pose pose(t);
   V pos=pose.emberPosition();
   if(t>30.7f){
     Unveil::Departure reply(t);
     if(t>Unveil::departureStart)wire.resize(w*h);
     clearG();carapace(pose);skull(pose);
     saveBody(sm(30.7f,33.91f,t));
     focus=pose.skull({-.08f,.414f,-.043f}).z;
     float haze=sm(50.6f,57.81f,t);
     float strength=sm(30.7f,33.91f,t);
     shade([&](Hit q,V p,int i,int j){
        V lit=paintSkin(pose,pos,q,p,i,j);
        V fog=V{.0004f,.009f,.015f}*(.3f+1.5f*(1-strength)+haze);
        V beauty=lit*(1-.58f*haze)+fog+o(i,j)*(.053f-.048f*haze);
        if(wire.empty())return beauty;
        // Carry the reflected ring on the skin into the lattice.
        float glint=spec(1-abs(q.n.z),2.7f);
        float reflected=0;
        for(const auto* arc:{&reply.first,&reply.second,&reply.last})
           if(arc->age>0 && arc->age<.85f)
              reflected+=ga(72.f*arc->passed(p))*sm(0,.09f,arc->age)*sm(.85f,.44f,arc->age);
        float side=sat(.4f+.51f*q.n.y-.22f*q.n.x);
        V warmth=V{1,.47f,.103f}*(reflected*(.016f+.25f*glint+.072f*side));
        V local=(p-pose.center)*(1.f/pose.zoom);
        return reply.shade(p,local,q,wire[j*w+i],beauty+warmth,warmth);
     },strength,2.85f*ga((t-41.37f)/2.51f));
   }
   float glints=pulse(t-36.5f)+pulse(t-37.75f);
   spark(*this,pos,(1-.61f*sm(34,38,t))*(1+.87f*glints));
 }
};
