// A small perspective triangle renderer. Coordinates are Y-up, +Z faces the audience.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
#include <string>
#include <fstream>
#include <thread>
#include <atomic>
#include <cstdlib>
using namespace std;
const float PI=M_PI, tau=2*PI;
float sat(float x){return max(0.f,min(x,1.f));}
float sq(float x){return x*x;}
float smooth(float x){x=sat(x);return x*x*(3-2*x);}
float rnd(int k){unsigned x=k*291813283u+719; x^=x>>16; x*=0x7feb352d; x^=x>>15;return (x&65535)/65535.f;}
struct V{
 float x=0,y=0,z=0;
 V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
 V operator*(float s)const{return{x*s,y*s,z*s};}
 V operator*(V b)const{return{x*b.x,y*b.y,z*b.z};}
 float dot(V a)const{return x*a.x+y*a.y+z*a.z;}
 V cross(V a)const{return{y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}
 float len()const{return sqrtf(dot(*this));}
 V unit()const{return *this*(1/max(1.e-7f,len()));}
 V rot(float a)const{return{x*cosf(a)-y*sinf(a),y*cosf(a)+x*sinf(a),z};}
 V yaw(float a)const{return{x*cosf(a)+z*sinf(a),y,z*cosf(a)-x*sinf(a)};}
};
V X{1,0,0},Y{0,1,0},Z{0,0,1},W{1,1,1};
V mix(V a,V b,float t){return a+(b-a)*t;}
V rgb(int h){return{float(h>>16&255),float(h>>8&255),float(h&255)};}
enum Mat{FLOOR,SATIN,PLASTIC,GLOW,GLASS,SILVER,INK,VELVET,BUBBLE,SOFT,SKIN,SKY,BLUSH,GLINT};
struct Vertex{V p,n;};
struct Pixel{float z=1000; V n,c; int m=0;};
struct Cam{V aim;float height,yaw,pitch,dist;};
int width=540,height=960;
struct Studio {
 int w=width,h=height;
 V eye,right,up,back;
 float focal=0,focus=0; int solo=-1; float lightBeat=0,festive=0;
 struct Shadow{V p; float r,opacity;};vector<Shadow> shadows;
 // Soft additive light around practicals.
 struct Lamp{V p;float r;V c;};vector<Lamp> lamps;
 void lamp(V p,float r,int col,float gain){if(gain>.2f)lamps.push_back({p,r,rgb(col)*(gain/255)});}
 vector<Pixel> buf,gl;
 vector<V> frame;
 vector<unsigned char> out;
 Studio():buf(w*h),gl(w*h),frame(w*h),out(w*h*3){}
 void start(Cam c){
   fill(buf.begin(),buf.end(),Pixel());fill(gl.begin(),gl.end(),Pixel());
   focus=c.dist; shadows.clear();lamps.clear();right=X.yaw(c.yaw);back=V{0,sinf(c.pitch),cosf(c.pitch)}.yaw(c.yaw);up=back.cross(right);
   eye=c.aim+back*c.dist;focal=h*c.dist/c.height;
 }
 V pivot{};
 float turnSin=0,turnCos=1;
 void turnAt(V anchor,float angle){
   pivot=anchor;turnSin=sinf(angle);turnCos=cosf(angle);
 }
 V swivel(V a)const{
   return {a.x*turnCos+a.z*turnSin,a.y,a.z*turnCos-a.x*turnSin};
 }
 Vertex proj(V p,V n){
   if(turnSin!=0){
      p=pivot+swivel(p-pivot);
      n=swivel(n);
   }
   return projectWorld(p,n);
 }
 Vertex projectWorld(V p,V n){
   p=p-eye;float z=-p.dot(back),s=focal/z;
   return {{w*.5f+p.dot(right)*s,h*.5f-p.dot(up)*s,z},{n.dot(right),n.dot(up),n.dot(back)}};
 }
 void tri(Vertex a,Vertex b,Vertex c,V col,int m){
   V d=b.p-a.p,e=c.p-a.p;
   float det=d.x*e.y-d.y*e.x;
   if(fabsf(det)<.0001f||min({a.p.z,b.p.z,c.p.z})<.12f)return;
   int x0=max(0,(int)ceilf(min({a.p.x,b.p.x,c.p.x}))),x1=min(w-1,(int)floorf(max({a.p.x,b.p.x,c.p.x})));
   int y0=max(0,(int)ceilf(min({a.p.y,b.p.y,c.p.y}))),y1=min(h-1,(int)floorf(max({a.p.y,b.p.y,c.p.y})));
   if(x1<x0||y1<y0)return;
   float ux=e.y/det,uy=-e.x/det,vx=-d.y/det,vy=d.x/det;
   Pixel *px=(m==GLASS||m==BUBBLE?gl:buf).data();
   for(int y=y0;y<=y1;y++){
     float u=ux*(x0-a.p.x)+uy*(y-a.p.y),v=vx*(x0-a.p.x)+vy*(y-a.p.y);
     for(int x=x0;x<=x1;x++,u+=ux,v+=vx){
       if(u<-.0001f||v<-.0001f||u+v>1.0001f)continue;
       auto &p=px[y*w+x];float z=a.p.z+d.z*u+e.z*v;
       if(z>=p.z)continue;
       p={z,a.n*(1-u-v)+b.n*u+c.n*v,col,m};
     }
   }
 }
 template<typename F> void grid(int a,int b,F point,int color,int mat){
   if(a>160)abort();Vertex r[2][161];V col=rgb(color);
   for(int j=0;j<=b;j++)for(int i=0;i<=a;i++){
     auto &t=r[j%2],&u=r[1-j%2];t[i]=point(i*tau/a,j);
     if(i&&j){tri(u[i-1],t[i-1],t[i],col,mat);tri(t[i],u[i],u[i-1],col,mat);}
   }
 }
 void egg(V p,V s,int color,int mat=SATIN,float roll=0,float yaw=0,float power=1){
   float size=max({s.x,s.y,s.z})*focal/max(.1f,(eye-p).dot(back));
   int a=size>160?80:size>60?48:size>20?28:size>8?18:10,b=a/2;
   V ex=X.rot(roll).yaw(yaw),ey=Y.rot(roll).yaw(yaw),ez=Z.yaw(yaw);
   grid(a,b,[&](float u,int j){
      float v=PI*(j/(float)b-.5f),l=cosf(v);
      V q{cosf(u)*l,sinf(v),sinf(u)*l},n=q;
      if(power!=1){
         auto sp=[](float x,float f){return copysignf(powf(abs(x),f),x);};
         n={q.x*sp(l,1-power),sp(q.y,2-power),q.z*sp(l,1-power)};
         q={cosf(u)*sp(l,power),sp(q.y,power),sinf(u)*sp(l,power)};
      }
      return proj(p+ex*(s.x*q.x)+ey*(s.y*q.y)+ez*(s.z*q.z),(ex*(n.x/s.x)+ey*(n.y/s.y)+ez*(n.z/s.z)).unit());
   },color,mat);
 }
 void ball(V p,float r,int c,int m=SATIN){egg(p,W*r,c,m);}
 void tube(V p,V q,float rad,int c,int m=SATIN,bool caps=false,float end=-1){
   V dir=(q-p).unit();V a=dir.cross(abs(dir.y)>.92?Z:Y).unit(),b=dir.cross(a);
   if(end<0)end=rad;
   grid(rad>.6?80:rad>.14?36:16,1,[&](float u,int j){
    V n=a*cosf(u)+b*sinf(u);
    return proj((j?q:p)+n*(j?end:rad),(n+dir*((rad-end)/(q-p).len())).unit());
   },c,m);
   if(caps){ball(p,rad,c,m);ball(q,end,c,m);}
 }
 void ring(V p,V dir,float r,float rad,int c,int mat=PLASTIC,float arc=tau,float offset=0){
   dir=dir.unit();V a=dir.cross(abs(dir.y)>.92?Z:Y).unit(),b=dir.cross(a);
   int steps=r>1?112:r>.18?56:28;
   grid(steps,12,[&](float u,int j){
    float t=u/tau*arc+offset;V d=a*cosf(t)+b*sinf(t);
    V n=d*cosf(j*tau/12)+dir*sinf(j*tau/12);return proj(p+d*r+n*rad,n);
   },c,mat);
 }
 void disc(V p,V dir,float r,int c,int m=SATIN){
   dir=dir.unit();V a=dir.cross(abs(dir.y)>.92?Z:Y).unit(),b=dir.cross(a);
   grid(r>1?96:40,1,[&](float u,int j){return proj(p+(a*cosf(u)+b*sinf(u))*(r*j),dir);},c,m);
 }
 void drum(V p,float r,float ht,int c,int m=PLASTIC){
    tube(p,p+Y*ht,r,c,m);disc(p+Y*ht,Y,r,c,m);
 }
 V light(Pixel &p,V ray,float ao,float y){
   V n=p.n.unit();float edge=1-sat(n.dot(ray)),f=sq(edge);
   float k=n.dot({-.64,.615,.455}),l=sat(.48f+.55f*k),rim=sat(n.x*.76f+n.y*.56f-n.z*.34f);
   V color=p.c;
   if(p.m==GLOW)return color*.96f;
   if(p.m==GLINT)return color*1.22f;
   if(p.m==SKY){
      V sky=mix({24,37,66},color,smooth(.04f+1.1f*y/h));
      return sky+V{9,6,18}*(lightBeat*.15f+.3f);
   }
   float sh=.49f+.507f*l+.042f*n.y;
   V base=color*sh+V{21,8,21}*sq(1-l)+V{11,8,17}*sat(-n.y);
   float spec=sat(n.dot({-.37,.46,.808}));
   float bright=sq(sq(spec));bright=sq(bright);
   base=base+V{54,79,80}*sq(rim)+V{37,26,22}*f+V{20,17,13}*bright;
   if(p.m==INK)base=color*(.75f+.26f*l)+V{19,12,22}*f;
   if(p.m==PLASTIC||p.m==SILVER||p.m==SATIN||p.m==FLOOR){
      // Painted wood and brushed brass. Soft steps, no reflected studio windows.
      float value=color.dot({.3,.56,.14});
      V tint=mix(color,W*value,.16f);
      float wash=.46f+.22f*l+.17f*smooth((l-.25f)/.43f)+.095f*smooth((l-.67f)/.26f);
      base=tint*wash+mix({18,19,32},{17,12,5},l)+V{19,25,29}*sq(rim);
      if(p.m==SILVER)base=base+V{16,11,5}*sq(spec)+V{8,6,4}*f;
      if(p.m==FLOOR)base=base*V{.91,.935,.986};
   }
   if(p.m==VELVET)base=color*(.84f+.16f*l)+V{8,4,7}*f;
   if(p.m==SOFT||p.m==SKIN){
     // Wrapped key, peach bounce, cool grazing light and a milky transmission edge.
     float wrap=smooth((k+.84f)*.607f), g=sat(n.y*.81f-n.x*.54f);
     float bounce=sq(sat(-n.y*.96f+n.x*.21f));
     V fill=mix(V{.69,.53,.665},V{.99,.98,.954},wrap);
     base=color*fill+V{18,2,7}*(1-wrap)+V{48,22,12}*bounce;
     base=base+V{85,110,121}*(sq(rim)*(.65f+.13f*lightBeat))+V{25,18,13}*sq(g);
     base=base+V{46,34,25}*f+V{9,9,8}*bright;
     ao*=.71f;
   }
   if(p.m==BLUSH)base=color*(.86f+.17f*l)+V{28,13,18}*edge;
   if(p.m==INK){
     float pool=sq(sat(-n.y+.12f));
     base=base+V{69,25,22}*pool+V{33,25,39}*bright;
   }
   return base*V{1-ao*.76f,1-ao*.89f,1-ao*.8f};
 }
 void finish(){
   int bw=(w+7)/8,bh=(h+7)/8;
   vector<V> bloom(bw*bh),tmp(bw*bh);
   for(int y=0;y<h;y++)for(int x=0;x<w;x++){
     int i=y*w+x;Pixel &p=buf[i];auto &g=gl[i];
     V ray=V{(w*.5f-x)/focal,(y-h*.5f)/focal,1}.unit(),c;
     if(p.z>=999)c=mix({25,24,68},{44,126,145},float(y)/h);
     else {
       float ao=0;
       if(p.m!=GLOW&&p.m!=SKY){
        float scale=p.z/focal;
        static const V taps[]={{1,0},{-.6,.8},{0,-1.7},{1.4,1.6},{-2.8,-.5},{2.7,-2.1},{-1.1,4.1},{-2.8,-4.4},{6,.8},{-6,3},{2,-9},{4,9},{-12,-4},{13,-7},{-5,16},{-11,-17}};
        float a=rnd(x+y*w)*tau,cs=cosf(a)*(.017f/scale),sn=sinf(a)*(.017f/scale);
        for(V t:taps){
         int dx=roundf(t.x*cs-t.y*sn),dy=roundf(t.x*sn+t.y*cs);
         if(unsigned(x+dx)>=w||unsigned(y+dy)>=h)continue;
         float dz=p.z-buf[i+dy*w+dx].z;
         if(abs(dz)>.6f)continue;
         V dv={dx*scale,-dy*scale,dz};float d=dv.len();
         ao+=sat((dv.dot(p.n)-.002f)/(d+.0001f)-.065f)*sat(1-d*1.7f);
        }
       }
       c=light(p,ray,min(.65f,ao*.088f),y);
       if(p.m==SKIN||p.m==SOFT){
          // Powder grain with fine, sparsely distributed rice starch flecks.
          float seed=rnd(i*17+3),grain=seed+rnd(i*7+529)-1;
          float flour=sq(sat((seed-.968f)*31))*sat(p.n.y+.45f);
          c=c+V{1,.94,.91}*(grain*11.f+flour*35);
       }
       if(p.m==PLASTIC||p.m==SILVER||p.m==SATIN){
          float tooth=(rnd(i*7+391)-.5f)*7.f+(rnd(x/3+y/3*w)-.5f)*3.f;
          c=c+V{1,.93,.86}*tooth;
       }
       if(p.m==FLOOR){
          V pt=eye+(right*((x-w*.5f)/focal)+up*((h*.5f-y)/focal)-back)*p.z;
          float dim=0;
          for(auto &v:shadows){
            if(fabsf(pt.y-v.p.y)>.35f)continue;
            // Depth is interpolated in screen space and sags across a wide disc.
            // Meet the floor plane along the ray instead.
            V dir=pt-eye;
            V u=eye+dir*((v.p.y-eye.y)/dir.y)-v.p;
            dim+=v.opacity*sq(sat(1-(sq(u.x)+sq(u.z))/(v.r*v.r)));
          }
          dim=min(.69f,dim);
          c=c*V{.935f-.62f*dim,.935f-.86f*dim,.945f-.56f*dim};
       }
     }
     frame[i]=c;
   }
   for(int y=0;y<h;y++)for(int x=0;x<w;x++){
     int i=y*w+x;auto &g=gl[i];V c=frame[i];
     if(g.z<buf[i].z){
       V n=g.n.unit(),ray=V{(w*.5f-x)/focal,(y-h*.5f)/focal,1}.unit();
       float f=1-sat(n.dot(ray));V ref=n*(2*n.dot(ray))-ray;
       float win=smooth((.18f-abs(ref.x+.66f))/.052f)*smooth((.55f-abs(ref.y-.46f))/.16f)*sat(ref.z*4);
       float strip=smooth((.12f-abs(ref.x-.85f))/.06f)*smooth((.68f-abs(ref.y-.21f))/.13f)*sat(6*ref.z);
       float dot=sat(n.dot({-.37,.52,.769}));float gleam=sq(sq(sq(sq(sq(dot)))));
       int u=clamp(int(x-n.x*w*.018f),0,w-1),v=clamp(int(y+n.y*w*.013f),0,h-1);
       V tint=g.c;
       if(g.m==BUBBLE){
         float phase=6.8f*n.y+2.3f*n.x+f*9;
         tint={161+92*sinf(phase),174+80*sinf(phase+2),206+45*cosf(phase)};
       }
       c=mix(frame[v*w+u],tint,(g.m==BUBBLE?.105f+.49f*smooth(f):.18f)+.37f*sq(f))+W*(win*54+strip*46+gleam*118+sq(f)*54);
     }
     auto curve=[](float x){return x>214?214+41*(1-expf(-(x-214)/49)):x;};
     c={curve(c.x),curve(c.y),curve(c.z)};
     V b=c*sat((c.x+c.y+c.z-587)/105);
     bloom[(y/8)*bw+x/8]=bloom[(y/8)*bw+x/8]+b*(1.f/64);
     int j=i*3;
     out[j]=sat(c.x/255)*255;out[j+1]=sat(c.y/255)*255;out[j+2]=sat(c.z/255)*255;
   }
   // Thin lens. The blur disc grows as |z-focus|/z, so it is zero on the subject,
   // gentle just behind it and never more than a softening far away. Edges spread
   // with their own disc: a soft thing has a soft outline, a sharp one stays sharp.
   constexpr float APERTURE=.018f;
   {
     constexpr int TAPS=40;
     static const auto disk=[]{
       vector<V> positions;
       for(int k=0;k<TAPS;k++){
         float r=sqrtf((k+.5f)/TAPS),a=k*2.39996323f;
         positions.push_back({r*cosf(a),r*sinf(a),r});
       }
       return positions;
     }();
     static thread_local vector<float> depth,coc;depth.resize(w*h);coc.resize(w*h);
     const float most=.0060f*w;
     for(int i=0;i<w*h;i++){
       float z=min(gl[i].z,buf[i].z);depth[i]=z;
       coc[i]=min(most,APERTURE*w/focus*max(0.f,abs(z-focus)-.8f)/z);
     }
     // Largest disc around each 16 pixel tile decides how far to look.
     int tw=w/16+1,th=h/16+1;vector<float> tile(tw*th),reach(tw*th);
     for(int y=0;y<h;y++)for(int x=0;x<w;x++){float &m=tile[(y/16)*tw+x/16];m=max(m,coc[y*w+x]);}
     int ring=(int)ceilf(most/16);
     for(int y=0;y<th;y++)for(int x=0;x<tw;x++)
       for(int v=max(0,y-ring);v<=min(th-1,y+ring);v++)for(int u=max(0,x-ring);u<=min(tw-1,x+ring);u++)
         reach[y*tw+x]=max(reach[y*tw+x],tile[v*tw+u]);
     for(int y=0;y<h;y++)for(int x=0;x<w;x++){
       int i=y*w+x;V center={float(out[i*3]),float(out[i*3+1]),float(out[i*3+2])};
       float R=reach[(y/16)*tw+x/16];
       if(R<.7f){frame[i]=center;continue;}
       float own=max(.7f,coc[i]);
       V total=center*(1/(own*own));float wt=1/(own*own);
       float spin=tau*rnd(i*13+7),cs=cosf(spin)*R,sn=sinf(spin)*R;
       float share=R*R/TAPS;
       for(auto d:disk){
         int u=clamp((int)lroundf(x+d.x*cs-d.y*sn),0,w-1),v=clamp((int)lroundf(y+d.x*sn+d.y*cs),0,h-1);
         int j=v*w+u;
         // Something behind this pixel cannot spill over it further than its own disc.
         float c=depth[j]>depth[i]+.25f?min(coc[j],coc[i]):coc[j];
         c=max(.7f,c);
         float cover=sat(c-d.z*R+.5f);
         if(cover<=0)continue;
         float weight=cover*share/(c*c);
         total=total+V{float(out[j*3]),float(out[j*3+1]),float(out[j*3+2])}*weight;wt+=weight;
       }
       frame[i]=total*(1/wt);
     }
     for(int i=0;i<w*h;i++){
       out[i*3]=clamp(frame[i].x,0.f,255.f);out[i*3+1]=clamp(frame[i].y,0.f,255.f);out[i*3+2]=clamp(frame[i].z,0.f,255.f);
     }
   }
   for(int pass=0;pass<4;pass++){
    for(int y=0;y<bh;y++)for(int x=0;x<bw;x++){
     V c{};for(int k=-2;k<=2;k++)c=c+bloom[pass%2?clamp(y+k,0,bh-1)*bw+x:y*bw+clamp(x+k,0,bw-1)]*(3-abs(k));
     tmp[y*bw+x]=c*(1.f/9);
    }
    bloom.swap(tmp);
   }
   float gainBack=1/(.067f+.033f*festive);
   for(auto &l:lamps){
     V q=l.p-eye;float z=-q.dot(back);if(z<.5f)continue;
     float s=focal/z,cx=w*.5f+q.dot(right)*s,cy=h*.5f-q.dot(up)*s,R=l.r*s;
     int seen=0;
     for(int k=0;k<9;k++){
       int px=lroundf(cx+(k%3-1)*R*.09f),py=lroundf(cy+(k/3-1)*R*.09f);
       if(px>=0&&py>=0&&px<w&&py<h)seen+=buf[py*w+px].z>z-.3f;
       else seen++;
     }
     if(!seen)continue;
     float amp=gainBack*seen/9.f;
     int x0=max(0,int((cx-R)/8)),x1=min(bw-1,int((cx+R)/8)+1),y0=max(0,int((cy-R)/8)),y1=min(bh-1,int((cy+R)/8)+1);
     for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
       float d=(sq(x*8+4-cx)+sq(y*8+4-cy))/(R*R);
       if(d<1)bloom[y*bw+x]=bloom[y*bw+x]+l.c*(amp*sq(1-d)*sq(1-d));
     }
   }
   for(int y=0;y<h;y++)for(int x=0;x<w;x++){
    float u=x*.125f,v=y*.125f;int a=u,b=v,d=min(a+1,bw-1),e=min(b+1,bh-1);
    V c=mix(mix(bloom[b*bw+a],bloom[b*bw+d],u-a),mix(bloom[e*bw+a],bloom[e*bw+d],u-a),v-b),k;
    float vig=.998f-.155f*(sq(float(x)/w-.5f)+sq(float(y)/h-.5f))*2;
    int i=y*w+x;float noise=2.6f*(rnd(i)-.5f);
    float g[3],lum=0;
    for(int j=0;j<3;j++){g[j]=out[3*i+j]*vig+(&c.x)[j]*(.067f+.033f*festive);lum+=g[j]*(j==0?.3f:j==1?.59f:.11f);}
    for(int j=0;j<3;j++){
      // A little more chroma and a gentle S. Highlights roll off, blacks stay blue.
      float q=lum+(g[j]-lum)*1.11f,n=sat(q/255);
      q=255*(n+.16f*n*(1-n)*(2*n-.92f));
      out[3*i+j]=clamp(q+noise,0.f,255.f);
    }
   }
 }
};
