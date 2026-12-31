// The lathe, the opening and the lens use one centre and one ray. Positive
// depth runs DOWN from the circle cut out of the glass. No height masks.
struct SeatHit {
    V point,normal;
    float distance=1e6f,depth=0,rad=0;
};
bool pedestal(V origin,V dir,SeatHit& h)const{
    if(dir.y>=-.0001f||origin.y<seat)return false;
    V a=origin-centre;
    float A=sq(dir.x)+sq(dir.z),B=dir.x*a.x+dir.z*a.z;
    float D=sq(B)-A*(sq(a.x)+sq(a.z)-sq(cutRadius+1.75f));
    if(D<0||A<.00001f)return false;
    float high=(seat-origin.y)/dir.y,low=(tableY-origin.y)/dir.y;
    float k=sqrtf(D);
    if((-B-k)>A*low||(-B+k)<A*high)return false;
    // Cross section in world units, relative to the seated radius. The
    // middle of the walnut skirt is left plain, with a single brass inlay.
    static constexpr float profile[][2]={
        {0.f,.69f},{.038f,.832f},{.118f,.947f},{.254f,1.005f},{.366f,1.011f},
        {.497f,.973f},{.636f,.849f},{.76f,.58f},{.948f,.415f},{1.108f,.397f},
        {4.73f,.618f},{4.997f,.694f},{5.195f,.929f},{5.367f,1.174f},
        {5.535f,1.233f},{5.787f,1.232f},{5.984f,1.18f},{6.109f,1.001f},{footHeight,.761f}
    };
    constexpr int n=sizeof(profile)/sizeof(*profile);
    V p=a+dir*high;p.y=0;
    V down=V{dir.x,0,dir.z}*(-1.f/dir.y);
    float pp=p.dot(p);
    if(pp<=sq(cutRadius+profile[0][1])){
        h={origin+dir*high,Y,high,0.f,sqrtf(pp)};
        return true;
    }
    const float uv=down.dot(down),pu=p.dot(down);
    // Solve the ray / cone equation on each short interval. Stable even at
    // a silhouette, where both end samples can miss the rounded edge.
    auto slope=[&](int i){
        return (profile[i+1][1]-profile[i][1])/(profile[i+1][0]-profile[i][0]);
    };
    for(int i=0;i<n-1;i++){
        float u=profile[i][0],v=profile[i+1][0],m=slope(i);
        float r=cutRadius+profile[i][1]-m*u;
        float b=pu-r*m,aa=uv-m*m,c=pp-r*r;
        float d=b*b-c*aa;
        if(d<0.f)continue;
        float root=sqrtf(d);
        float enter=b<0.f?c/(root-b):(-b-root)/aa;
        if(!(enter>=u-.00009f&&enter<=v+.00009f))continue;
        V q=p+down*enter;
        float val=smooth((enter-u)/(v-u));
        float before=i==0?5.f:.5f*(slope(i-1)+m);
        float after=i==n-2?-3.f:.5f*(slope(i+1)+m);
        if(i==9)before=after=m;
        float normalY=before+(after-before)*val;
        h.distance=high-enter/dir.y;
        h.depth=enter; h.point=origin+dir*h.distance;
        h.normal=(q.unit()+Y*normalY).unit();
        h.rad=q.len();
        return true;
    }
    return false;
}
V walnut(const SeatHit& h,V ray)const{
    V n=h.normal;
    float y=h.depth;
    V radial=h.point-centre;radial.y=0;radial=radial.unit();
    float z=radial.z,x=radial.x;
    float key=sat(n.dot(V{-.637f,.676f,.371f})),sky=sat(n.dot(V{.714f,.256f,.65f}));
    float fres=sq(1-sat(-n.dot(ray)));
    float streak=.64f*sinf(10*x+2*y+3*z)+.41f*sinf(23*x-2.1f*y);
    float grain=.58f*sinf(19.4f*y+2*streak)+.36f*sinf(37.7f*y+4*streak+14*x)+.21f*sinf(60*y+3*streak);
    float figure=.69f+.097f*cosf(x*3-z*5.7f+y*.25f)+.089f*streak+.025f*grain;
    float dark=.74f+.26f*smooth((y-.73f)/.76f);
    V c=V{132,62,53}*(figure*(.68f+.66f*key+.22f*sky)*dark);
    c=c+V{18,11,22}+V{22,35,52}*(.39f*sky+.63f*fres)+V{56,27,10}*(key*key);
    float light=bump((x+.73f)*5.8f)+.76f*bump((x-.84f)*6.2f);
    float reflection=bump((x+.428f)*7.8f)+.56f*bump((x-.642f)*11.8f);
    c=c+V{56,35,15}*(reflection*(.224f+.49f*key)*(.31f+.69f*sat(n.y)))+
        V{26,54,74}*(light*(.63f+.37f*n.y)*sat(1.9f-y*.33f));
    float inlay=smooth((.09f-abs(y-1.305f))/.027f);
    V metal=V{149,94,53}+V{89,73,51}*(.43f+key)+V{88,92,68}*(light+reflection);
    c=mix(c,metal,inlay);
    if(y<.6f){
        float edge=h.rad-cutRadius;
        c=mix(c,V{54,38,63},.81f*sat(1-edge*2.64f));
        c=c+(V{124,169,200}*(.58f+.24f*x)+V{115,71,35}*reflection)*(.6f+.4f*sky)*sat(n.y);
    }
    c=c+V{92,63,33}*(sat(n.y)*(y>4?.83f:.43f)) + V{103,74,39}*(bump((y-5.33f)*6.f)*light);
    c=c*(.69f+.31f*smooth((footHeight-y)/.54f))*(1-.27f*sat(-n.y));
    return c;
}
