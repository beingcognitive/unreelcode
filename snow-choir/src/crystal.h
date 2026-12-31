// Behind the crystal, the far window and warm lamps stay in world space.
// The camera slides between the lamps on the near shelf and the window.
void room(vector<V>& bg) {
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        V dir=right*((x-.5f*w)/focal)+up*((.5f*h-y)/focal)-back;
        float u=dir.x,v=dir.y;
        float pane=smooth((u+.005f)*12)*smooth((.77f-u)*13)*smooth((v+.231f)*14);
        float cross=(1-.86f*bump((u-.293f)*16.f))*(1-.79f*bump((v-.129f)*22.f));
        V wall=mix(V{42,24,43},V{19,19,38},smooth((v+.25f)*2.3f));
        wall=wall+V{87,36,11}*(bump((u+.32f)*2.68f)*bump((v+.13f)*3.2f));
        V night=mix(V{65,105,152},V{17,33,72},smooth((v+.139f)*2.07f));
        V dusk=mix(wall,night,pane*(.39f+.61f*cross));
        dusk=dusk+V{47,22,5}*bump((u+.427f)*9.59f)*bump((v+.065f)*5.97f);
        bg[y*w+x]=dusk;
    }
    auto light=[&](V p,float r,V col,float gain){
        V q=projectWorld(p,Y).p;
        if(q.z<3)return;
        float R=min(.136f*w,r*focal/q.z);
        if(q.x<-R*3||q.x>w+R*3||q.y<-R*3||q.y>h+R*3)return;
        speck(bg,q.x,q.y,R*3.66f,col,gain*.24f,2,0,true);
        speck(bg,q.x,q.y,R,col,gain,.59f,0,true);
        speck(bg,q.x,q.y,R*.785f,col,gain*.23f,1.f,0,true);
    };
    for(int i=0;i<52;i++){
        V p={244.f*rnd(17+i*147)-123.f,7+122*rnd(861+i*94),-87-73*rnd(i*307+93)};
        V col=i%4==0?V{125,194,232}:V{250,152,67};
        float gain=.084f+.298f*sq(rnd(28+i*39));
        light(p,1.78f+5.44f*rnd(i*3+51),col,gain);
    }
    // Two strands are at different distances. Their arcs are deliberately
    // irregular so a rack of lights never competes with the perfect sphere.
    for(int i=-12;i<=12;i++){
        int j=i+15;
        float u=i*9.1f;
        float height=57.f+.0038f*sq(u+18.f)+3.6f*sinf(u*.107f)+.95f*rnd(218+j*38);
        float glint=(.29f+.5f*sq(rnd(35+j*97)))*(.95f+.055f*cosf(j+film()*.64f));
        V col=j%7==0?V{147,210,245}:j%4==0?V{255,138,58}:V{255,202,115};
        light({u,height,-62.f+7.f*sinf(j)},2.42f+2.65f*rnd(j*79+3263),col,glint);
    }
    for(int side:{-1,1})for(int j=0;j<10;j++){
        int i=side*17+j+34;
        V p={side*(37+26*rnd(536+i))+7.f,1.9f+j*5.8f+3.f*rnd(421+i),-18-13*rnd(i+771)};
        light(p,2.1f+3.37f*rnd(i*3+227),i%4==0?V{200,217,253}:V{254,168,77},.33f+.34f*rnd(17+i*87));
    }
}
// The shelf's footprint and its reflected image move with the actual
// walnut. A defocused dark contact is anchored to the bottom plane.
V shelf(V dir,V env)const{
    if(dir.y>=-.0001f)return env;
    float k=(tableY-eye.y)/dir.y;
    V q=eye+dir*k-centre;
    float z=q.z;
    float mixIn=smooth((z+70.f)/33.f);
    if(mixIn<.0001f)return env;
    float dist=hypotf(q.x,q.z)-cutRadius-1.f;
    float warm=bump((q.x+37.f)*.024f)*bump((z-9.f)*.019f);
    float blue=bump((q.x-35.f)*.055f)*bump((z-2.f)*.016f);
    V color=mix({96,55,54},{35,22,39},smooth((z-6.f)*.017f));
    color=color+V{58,36,16}*warm+V{18,40,58}*blue;
    float u=q.x+.6f*q.z;
    float grain=.52f*sinf(z*1.47f+.096f*u+1.42f*sinf(u*.12f+.62f*z))+.34f*cosf(4.02f*z+.184f*u);
    color=color*(1+grain*.037f*bump(z*.026f));
    float front=expf(-.078f*max(0.f,z-19.f));
    color=color+V{31,64,96}*(front*bump(q.x*.043f));
    color=color+V{98,54,18}*(.52f*bump((q.x+29.f)*.093f)+.67f*bump((q.x-34)*.143f))*front;
    // Diffuse reflection of the base on lightly polished wood.
    if(z>0.f&&k>0.f){
        float rim=sqrtf(max(0.f,sq(cutRadius+1.f)-sq(q.x)));
        float y=(z-rim)*(-dir.y)/max(.1f,-dir.z);
        float a=smooth((cutRadius+3.1f-abs(q.x))/4.2f);
        color=mix(color,V{85,37,41}+V{61,32,9}*bump((y-5.f)*.73f),.52f*a*bump((y-2.5f)/5.2f));
    }
    float shadow=(1-.73f*expf(-max(0.f,dist)*.56f))*(1-.31f*bump(dist*.111f));
    return mix(env,color*shadow,mixIn);
}
// A raised cosine filter at 1/4 resolution scatters the scene behind the
// milky crystal. The specular reflections and lacquer remain in focus.
struct Frost {
    int nx,ny;
    vector<V> raw,soft;
    void bake(const Show& s) {
        nx=(s.w+3)/4;ny=(s.h+3)/4;
        raw.assign(nx*ny,{});soft.resize(nx*ny);
        for(int j=0;j<ny;j++)for(int i=0;i<nx;i++){
            V p={};
            for(int b=0;b<4;b++)for(int a=0;a<4;a++)
                p=p+s.pixel(min(j*4+b,s.h-1)*s.w+min(i*4+a,s.w-1));
            raw[j*nx+i]=p*.0625f;
        }
        int taps=max(2,int(roundf(nx*.012f)));
        vector<float> kernel(2*taps+1);
        float sum=0;
        for(int k=-taps;k<=taps;k++)sum+=(kernel[k+taps]=1+cosf(PI*k/(taps+.7f)));
        for(int pass=0;pass<2;pass++){
           for(int j=0;j<ny;j++)for(int i=0;i<nx;i++){
              V a={};
              for(int k=-taps;k<=taps;k++){
                 int index=pass?clamp(j+k,0,ny-1)*nx+i:j*nx+clamp(i+k,0,nx-1);
                 a=a+raw[index]*kernel[k+taps];
              }
              soft[j*nx+i]=a*(1.f/sum);
           }
           raw.swap(soft);
        }
    }
    V at(float px,float py)const{
        float x=clamp((px-1.5f)*.25f,0.f,nx-1.001f),y=clamp((py-1.5f)*.25f,0.f,ny-1.001f);
        int i=int(x)+int(y)*nx; float u=x-int(x),v=y-int(y);
        return mix(mix(raw[i],raw[i+1],u),mix(raw[i+nx],raw[i+nx+1],u),v);
    }
};
struct ShellRay{
    float along,disc,depth;
    V n;
    bool hits;
};
// Intersect the NEAR hemisphere. At the joining circle the wood takes
// over at exactly the height where the optical surface stops.
ShellRay shellRay(V dir)const{
    V rel=eye-centre;
    float along=-rel.dot(dir);
    float disc=along*along+radius*radius-rel.dot(rel);
    float depth=along-sqrtf(max(0.f,disc));
    V n=(rel+dir*depth)*(1.f/radius);
    return {along,disc,depth,n,along>0.f&&disc>=0.f&&n.y*radius>=-rimDepth};
}
V lensRay(float x,float y)const{
    return (right*((x-w*.5f)/focal)+up*((h*.5f-y)/focal)-back).unit();
}
// A tall softbox and its mullions are reflected on the curved front.
// The far golden lamp lies on the opposite side of the room.
V highlights(V n,V dir,float rim)const{
    V R=dir-n*(2*dir.dot(n));
    const V aim=V{.799f,.511f,.253f}.unit();
    const V ex=Y.cross(aim).unit(),ey=aim.cross(ex);
    float z=R.dot(aim),x=R.dot(ex),y=R.dot(ey);
    float broad=bump(x*2.53f)*bump(y*1.56f)*smooth((z-.27f)*3);
    float shape=smooth((.234f-abs(x))/.092f)*smooth((.516f-abs(y))/.128f)*smooth((z-.36f)*4);
    float pane=shape*(1-.91f*bump((x+.051f)*52))*(1-.92f*bump((y-.11f)*36));
    float gold=bump((R.x+.945f)*7.77f)*bump((R.z+.28f)*9.f)*smooth((.21f-R.y)*8.76f);
    float west=.62f*bump((R.z+.277f)*15.f)*smooth((-R.x-.46f)*2.7f)*bump((R.y+.12f)*3.51f);
    float high=bump((R.y-.791f)*12)*bump((R.x+.236f)*10)*sat(2.f*R.z);
    float line=bump((R.z+.724f)*27)*smooth((-R.x+.06f)*2.4f)*smooth((R.y+.29f)*3);
    float side=bump((R.z+.759f)*36)*smooth((R.x-.18f)*6)*smooth((R.y+.33f)*3);
    float soft=bump((R.z+.53f)*5.7f)*smooth((R.y+.36f)*1.83f);
    float backRim=bump((rim-.171f)*21.f)+.77f*bump((rim-.066f)*33.f)+.26f*bump(rim*9);
    float curve=bump((R.z-.022f)*6.3f)*smooth((R.y-.39f)*2.7f)*smooth((R.x-.09f)*2.3f);
    V cool=V{135,199,252}*(.142f*broad+.392f*pane+.228f*soft+.415f*line+.516f*side+.24f*curve);
    V warm=V{255,193,111}*(.266f*gold+.249f*high+.58f*west);
    // The second, wider reflection is confined to the return wall.
    // As the eye moves, the two bands slide past each other on the sphere.
    float arc=bump((rim-.417f)*7.03f)*smooth((n.y-.056f)*2.81f)*bump((n.x+.467f)*1.817f);
    float arc2=bump((rim-.30f)*20.4f)*smooth((-n.x-.36f)*3.f)*bump((n.y-.13f)*2.33f);
    float bow=bump((rim-.535f)*11.3f)*smooth((n.x-.291f)*2.9f)*bump((n.y+.17f)*2.65f);
    V body=V{89,144,188}*(.387f*arc+.402f*arc2+.27f*bow);
    V crest=V{156,204,240}*(backRim*(.329f+.385f*sat(n.y-n.x)));
    return cool+warm+body+crest;
}
void glass(){
   float sec=film(),delta=sec-ENTRY;
   Frost frost;frost.bake(*this);
   vector<V> bg;
   if(delta<0.f){
       bool fills=true;
       for(float x:{0.f,w*.5f,float(w)})for(float y:{0.f,h*.5f,float(h)})
           if(!shellRay(lensRay(x,y)).hits)fills=false;
       if(!fills){bg.resize(w*h);room(bg);}
   }
   const float approach=smooth((delta+3.99f)/3.94f);
   const float intake=bump((delta+.107f)/.118f),release=bump((delta-.027f)/.093f);
   const float shellScale=sat(focal*radius/(max(1.f,(eye-centre).len())*w));
   const float through=smooth((delta+.288f)/.272f);
   const float focusOn=smooth((sec+.18f)/2.62f);
   const float opal=1-smooth((sec-1.65f)/4.26f);
   for(int y=0;y<h;y++)for(int x=0;x<w;x++){
      int i=y*w+x;
      V dir=lensRay(x,y);
      ShellRay hit=shellRay(dir);
      if(!hit.hits&&!bg.empty()){
          SeatHit plinth;
          if(pedestal(eye,dir,plinth))frame[i]=walnut(plinth,dir);
          else {
             frame[i]=shelf(dir,bg[i]);
             if(hit.disc<0&&hit.n.y>-.726f)
                frame[i]=frame[i]+V{23,46,71}*expf(hit.disc*.024f);
          }
          continue;
      }
      V n=hit.n;
      float ci=sat(-dir.dot(n)),edge=1-ci;
      float u=n.dot(right),v=n.dot(up);
      float mx=(x-w*.5f)/w,my=(y-h*.5f)/w,rr=hypotf(mx,my);
      float opening=smooth((delta+.014f-.036f*rr)/.063f);
      float wave=bump((rr-(.124f+delta*8.41f))/.142f)*release;
      // A thin transmitting wall, with a much stronger refractive path at
      // grazing incidence. Ease the film gate across the surface with it.
      float pitch=w*shellScale*(.022f+.135f*sq(edge)+.043f*sq(sq(edge)))*(1-through);
      float breath=(.015f*intake-.028f*release+.009f*wave);
      float sx=x-u*pitch+mx*breath*w,sy=y+v*pitch+my*breath*w;
      V c=sample(sx,sy);
      if(edge>.286f && delta<0){
          float split=1.8f*edge*w*.00137f;
          c.x=sample(sx-u*split,sy+v*split).x;
          c.z=sample(sx+u*split,sy-v*split).z;
      }
      V scattered=frost.at(sx,sy);
      float milk=.317f+.113f*edge+.158f*(1-focusOn)+.037f*opal+.349f*approach+.16f*intake;
      V scene=mix(c,scattered,sat(milk));
      float l=scene.dot({.243f,.676f,.081f});
      scene=mix(scene,W*l,.115f+.098f*approach);
      float veil=.071f+.054f*(1-focusOn)+.026f*opal+.12f*approach+.082f*intake+.107f*sq(edge);
      scene=mix(scene,V{185,212,236},veil);
      float f=.031f+.083f*sq(edge)+.714f*sq(sq(edge))*edge;
      float lower=smooth((-n.y-.16f)*2.3f);
      V reflected=mix({94,156,200},{121,53,45},lower);
      float nearRim=1.f-.487f*sq(edge)-.093f*lower;
      float cap=smooth((n.y+.24f)*1.6f);
      V trim=mix(V{26,15,19},V{24,52,82},cap);
      float haze=(.085f+.473f*edge+.145f*sq(edge))*(1-through);
      V body=mix(scene*nearRim,reflected,f)+V{4,9,14}*(edge+.3f)+trim*haze;
      body=body+V{20,18,14}*((1-through)*bump((ci-.62f)*5.41f)*bump((v+.499f)*6));
      float seating=1.f-.31f*bump((n.y+rimDepth/radius)*46);
      body=body*seating+highlights(n,dir,ci)*(1-through);
      // Last glancing light, then the layer of condensation lifts radially
      // within four frames of the pressure change heard in the stereo mix.
      float wash=bump((mx+.26f*my+.196f*my*my-(delta+.341f)*1.63f)*3.82f);
      body=body+V{28,36,39}*(wash*approach);
      frame[i]=mix(body,c,opening)+V{15,22,26}*wave+V{6,7,8}*release;
   }
}
