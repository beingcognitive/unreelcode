// One continuous rice-dough surface. The little soloist has a spherical
// core. The broader Choir profile has a round crown and a flatter bottom.
// Everything below is in the deforming, body-centred coordinate system.
struct Puff {
    V c,s,ex,ey,ez;
    float air=0,kick=0,hit=0;
    // Lean about a soft hinge below the cheeks. In world space the
    // footprint does not slide. The crown moves forward over the soles.
    float bend=0;
    V arch(V q)const{
        if(bend>0)q.z+=bend*sq(max(0.f,q.y+.79f));
        return q;
    }
    bool lead=false;
    bool broad()const{return !lead && (ensemble=="choir"||ensemble=="mixed");}
    Puff()=default;
    Puff(V c,V sz,float tilt,float yaw):c(c),s(sz),ex(X.rot(tilt).yaw(yaw)),ey(Y.rot(tilt).yaw(yaw)),ez(Z.yaw(yaw)){}
    V basis(V v)const{return ex*v.x+ey*v.y+ez*v.z;}
    V local(V v)const{V u{v.dot(ex)/s.x,v.dot(ey)/s.y,v.dot(ez)/s.z};return u-Z*(arch(u).z-u.z);}
    V normal(V v,float h=0)const{return basis({v.x/s.x,(v.y-v.z*2*bend*max(0.f,h+.79f))/s.y,v.z/s.z}).unit();}
    V world(V v)const{return c+basis(s*arch(v));}

    // A curved, slightly tapered ellipsoid, with a smooth root.
    struct Lobe {
        V center,dir,bow;
        float axial,width,taper,k;
        float field(V p)const{
            V d=p-center;
            float y=d.dot(dir),u=y/axial;
            V r=d-dir*y-bow*max(0.f,1-u*u);
            float w=width*(1-taper*clamp(u,-1.f,1.f));
            float v2=r.dot(r)/(w*w);
            float h=sqrtf(sq(u)+v2+1.e-9f);
            // Scale by the length of the local gradient. A long arm
            // needs the same blend in every direction around the wrist.
            return (h-1)*h/sqrtf(max(1.e-9f,sq(u/axial)+v2/(w*w)));
        }
    };
    Lobe points[4];
    int count=0;
    V lo={-1.31f,-1.12f,-1.13f},hi={1.31f,1.12f,1.13f};
    void lobe(V root,V end,float width,float cap,float blend,float taper=.157f,V bow={}){
        V v=end-root;
        float len=v.len();
        V d=v*(1/len),p=end+d*cap;
        bow=bow-d*bow.dot(d);
        points[count++]={(root+p)*.5f,d,bow,(len+cap)*.5f,width,taper,blend};
        float m=width*(1+taper)+bow.len()+blend*.28f+.021f;
        lo={min({lo.x,p.x-m,root.x-m}),min({lo.y,p.y-m,root.y-m}),min({lo.z,p.z-m,root.z-m})};
        hi={max({hi.x,p.x+m,root.x+m}),max({hi.y,p.y+m,root.y+m}),max({hi.z,p.z+m,root.z+m})};
    }
    void mitten(V shoulder,V palm,float side){
        V a=local(shoulder-c),b=local(palm-c),d=(b-a).unit();
        float grow=sat(((b-a).len()-.61f)*.78f);
        lobe(a-d*.153f,b,.228f-.009f*grow,.205f,.102f,.142f,{side*.034f,-.021f,.027f});
    }
    static float join(float a,float b,float k){
        float t=max(0.f,1-abs(a-b)/k);
        return min(a,b)-(k/6)*t*t*t;
    }
    #include "peach.h"
    float core(V d,bool wide)const{
        float f;
        if(wide){
            float r=sq(d.x/(1.112f-.154f*d.y))+sq(d.z/(1.012f-.088f*d.y));
            f=(d.y>=0?sqrtf(r+sq(d.y)):sqrtf(sqrtf(r*r+sq(sq(d.y)))))-1;
        }else f=d.len()-1;
        // The crown stays broad. The lower third joins the same round
        // haunches as the conductor, with no separate toes on the front.
        if(wide && d.y<-.14f && peach.active){
            float w=smooth((-d.y-.14f)/.65f);
            f+=(d.len()-1.f-f)*w;
        }
        return f;
    }
    float field(V d,bool wide)const{
        float f=roundBack(d,core(d,wide));
        for(int j=0;j<count;j++)f=join(f,points[j].field(d),points[j].k);
        return f;
    }
    V shell(V d)const{
        if(!broad())return d;
        float r=sq(d.x)+sq(d.z);
        V q=d*(1/(d.y>=0?sqrtf(r+sq(d.y)):sqrtf(sqrtf(r*r+sq(sq(d.y))))));
        return {q.x*(1.112f-.154f*q.y),q.y,q.z*(1.012f-.088f*q.y)};
    }
    V at(V d)const{
        V v=shell(d);
        if(broad() && peach.active && v.y<-.14f){
            // Project ink to the new cheek curvature, including the deepest smile.
            float a=.72f,b=1.39f;
            for(int i=0;i<10;i++){
                float m=.5f*(a+b);
                if(field(d*m,true)<0)a=m;else b=m;
            }
            return basis(s*arch(d*((a+b)*.5f)));
        }
        // The face rides the dough as it expands toward a raised hand.
        float h=field(v,broad());
        v=v*(1+clamp(-h,0.f,.042f));
        return basis(s*arch(v));
    }
};
#include "surface.h"
