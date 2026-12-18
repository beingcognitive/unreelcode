#pragma once
// The position is sampled at emission, even while the turtle moves away.
inline V replyOrigin(float at);
struct ReturnArc{
    float age,phase,r,incline,bank;
    V origin;
    static float radius(float age){return .017f+.157f*age;}
    static float tilt(float phase){return .67f+.082f*cosf(phase);}
    static float roll(float phase,bool up=false){return .19f*sinf(phase)+(up?-.18f:.18f);}
    ReturnArc(float now,float note):age(now-note),phase((note-8)*.86f),
       r(radius(age)),incline(tilt(phase)),
       bank(roll(phase)),origin(replyOrigin(note)){}
    static float flow(float a,float age,float phase){
       return sinf(8*a-2*age+phase)+.47f*cosf(21*a+3.3f*age);
    }
    static float bend(float a,float age,float phase,float f){
       return .018f*sinf(4*a+phase-age)+.006f*f;
    }
    static float ripple(float a,float age,float f){
       return .025f*sinf(3*a+age)+.016f*f;
    }
    // Recover the emission angle in the inclined plane and sample the
    // same undulating, perspective-projected crest as the ring particles.
    float passed(V p)const{
       if(age<=0)return -.9f;
       V d=(p-origin).xy(-bank);
       float a=atan2f(d.x*cosf(incline),d.y);
       float f=flow(a,age,phase);
       float radius=r*(1+bend(a,age,phase,f));
       V q=V{radius*sinf(a),radius*cosf(a),r*ripple(a,age,f)}.yz(-incline);
       return sqrtf(q.x*q.x+q.y*q.y)/(1+.5f*q.z)-sqrtf(d.x*d.x+d.y*d.y);
    }
};
// A diagonal boundary is attached to the turtle's projected body.
// It crosses the middle of the shell on the second note.
struct Unveil{
 static constexpr float departureStart=sendBack[0];
 struct Departure{
    ReturnArc first,second,last;
    float sweep;
    Departure(float time):first(time,sendBack[0]),second(time,sendBack[1]),last(time,sendBack[2]),
       sweep(mix(-.49f,.61f,sm(54.65f,56.85f,time))){}
    float distance(V local)const{
       return sweep-(local.y+.11f*local.x);
    }
    float coverage(V local)const{return sm(-.04f,.04f,distance(local));}
    V shade(V p,V local,const Hit& q,float line,V beauty,V rimLight)const{
       float key=sat(.4f+.61f*q.n.y-.22f*q.n.x);
       float rim=sq(1-abs(q.n.z));
       if(q.id==10||q.id==11)line*=.27f+.73f*sm(.03f,.43f,q.uv.z);
       V ink=mix(V{.036f,.45f,.72f},V{.43f,1,.89f},key);
       float light=sm(.0f,.16f,last.age)*sm(-.009f,.024f,last.passed(p));
       // Once the turtle swims clear, let the last light linger.
       light=max(light,sm(.49f,.78f,last.age));
       V thread=mix(ink,V{1,.52f,.142f},light*.77f);
       V net=V{.001f,.006f,.015f}+thread*(line*(.44f+.39f*key)+.043f*rim);
       net+=rimLight*(.38f+.38f*line)+beauty*.12f;
       // Keep the dividing line clear of the gold reflection. The third
       // note can still warm the entire grid after the pass is complete.
       float edge=distance(local);
       float strength=sm(.26f,.41f,first.age)*sm(1.04f,.74f,second.age);
       V scan=V{.31f,.94f,1.f}*(strength*(1.52f*ga(51.f*edge)+.117f*ga(16.f*edge)));
       float glow=1.06f*ga(115*last.passed(p))*sm(0,.11f,last.age)*sm(.83f,.56f,last.age);
       return mix(beauty,net,coverage(local))+scan+V{1,.53f,.155f}*(glow*(.13f+line+.18f*rim));
    }
 };
 float t,cx,cy,r;
 bool on;
 ReturnArc second,last;
 float wake,charge,apex;
 Unveil(float time,float x,float y,float radius):
    t(time),cx(x),cy(y),r(radius),on(time<-.34f),
    second(t+60,sendBack[1]),last(t+60,sendBack[2]){
    crest({cx,cy+.75f*r,0});
 }
 void crest(V top){
    apex=top.y;
    wake=second.passed(top)/r;
    charge=last.passed(top)/r;
 }
 float depth(V p)const{
    float x=(p.x-cx)/r,z=(p.z+.19f)/r;
    float d=(apex-p.y)/r;
    // Slightly longer paths to the flanks and the rear of the bell.
    return max(0.f,d+sm(0,.66f,d)*(.14f*x*x+.063f*z));
 }
 float front(V p)const{return wake*1.45f-depth(p);}
 float gold(V p)const{return charge*1.72f+2.34f*sm(-.81f,-.36f,t)-depth(p);}
 float finish(V p)const{return max(sm(-.13f,.22f,gold(p)),sm(-.52f,-.34f,t));}
 V filament(V p,V color,bool near,float seed,float distance) const{
    float k=front(p);
    float g=gold(p)-.27f*sinf(seed)*sm(.0f,.49f,distance);
    float pearl=ga(3.5f*sinf(seed+16*distance));
    float heat=sm(-.17f,.23f,g);
    V thread=mix(V{.059f,.54f,.8f},V{.54f,.92f,.98f},sm(-.24f,.21f,k));
    V fibre=mix(thread*(near?.89f:.41f),color,max(heat,sm(-.52f,-.34f,t)));
    return fibre+(V{1,.43f,.09f}*((2.8f+5.f*pearl)*ga(g*4.8f))+ice*(.59f*ga(7*k)))*sm(-.34f,-.5f,t);
 }
 V surface(V p,const Hit& q,float line,V behind,V beauty)const{
    float key=sat(.4f+.61f*q.n.y-.22f*q.n.x),rim=sq(1-abs(q.n.z));
    bool bell=q.id==1;
    float lane=bell?sm(.03f,.66f,q.uv.x)*(.065f*cosf(8*tau*q.uv.y)+.035f*cosf(16*tau*q.uv.y)):0;
    float u=front(p)+lane,v=gold(p)+lane;
    float k=sm(-.24f,.19f,u);
    V ink=mix(V{.03f,.4f,.67f},V{.38f,1,.95f},key);
    V thread=mix(ink,V{1,.59f,.21f},.52f*k);
    float meshLight=(bell?1.f:.54f)*(.49f+.79f*key+.24f*rim);
    V mesh=behind*(bell?.18f:.24f)+V{.002f,.021f,.036f}*(.51f+key)
           +thread*(line*meshLight+rim*.18f);
    V glass=mix(mesh,beauty,.09f+.18f*k);
    V energy=V{1,.84f,.51f}*(ga(9*u)*(.065f+1.08f*line+.31f*rim))
            +V{1,.49f,.094f}*(ga(7*v)*(.172f+2.44f*line+.45f*rim)+.18f*ga(2.9f*v));
    float restored=max(sm(-.13f,.22f,v),sm(-.52f,-.34f,t));
    return mix(glass,beauty,restored)+energy*((bell?1.f:.29f)*sm(-.34f,-.49f,t));
 }
};
