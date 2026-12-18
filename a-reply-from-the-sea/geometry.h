#pragma once
#include "optics.h"
// Coordinates are in units of image height. Positive Z goes away from the lens.
struct Vertex { V p,uv,n;
 int row=0,col=0;
#ifdef BREAKDOWN
 bool majorU=false,majorV=false;
#endif
};
struct Hit{float z=10;V n,uv;int id=0;
#ifdef BREAKDOWN
 float line=0;
#endif
};
struct Stage:Lens {
 vector<Hit> hits;
 // Each camera keeps its own grid, aligned with its visible hit records.
 vector<float> wire;
 // clearG() reuses the working buffer for each mesh group. Keep the nearest
 // depths of the solid body, oral arms and bell separate for water effects.
 vector<float> solidZ,innerZ;
 float bodyOpacity=0;
 bool bellVisible=false;
 void saveBody(float opacity){
    bodyOpacity=opacity;
    solidZ.resize(w*h);
    for(int i=0;i<w*h;i++)solidZ[i]=hits[i].z;
 }
 float through(int idx,float z,float soft)const{
    float v=1;
    if(!solidZ.empty())v-=bodyOpacity*sm(-soft,soft,z-solidZ[idx]);
    if(bellVisible){
       if(hits[idx].id)v*=1-.87f*sm(-soft,soft,z-hits[idx].z);
       v*=1-.85f*sm(-soft,soft,z-innerZ[idx]);
    }
    return v;
 }
 static const int S=640;
 vector<float> shadows;
 V light,ex,ey;
 Stage(int w,int h,float t):Lens(w,h,t){
   light=V{.34f*sinf(t*.51f)-.29f,.84f,-.46f}.unit();
   ex=cross(light,{0,0,1}).unit();
   ey=cross(ex,light);
 }
 void clearG(){
    if(hits.empty())hits.resize(w*h);else fill(hits.begin(),hits.end(),Hit{});
    shadows.assign(S*S,10.f);
 }
 V screen(V a){return {a.x*h+.5f*w,h*(.5f-a.y),a.z};}
 V sun(V a){return {S*(.5f+.92f*ex.dot(a)),S*(.5f+.92f*ey.dot(a)),-a.dot(light)};}
 float shadow(V p,V n){
    V a=sun(p+n*.002f);int x=int(a.x),y=int(a.y);
    if(x<2||y<2||x>=S-2||y>=S-2)return 1;
    float z=0;
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)z+=sm(.003f,.0001f,a.z-shadows[(y+j)*S+i+x]);
    return z/9;
 }
 template<bool depthOnly>void tri(Vertex a,Vertex b,Vertex c,int mat){
    V A=depthOnly?sun(a.p):screen(a.p),B=depthOnly?sun(b.p):screen(b.p),C=depthOnly?sun(c.p):screen(c.p);
    int W=depthOnly?S:w,H=depthOnly?S:h;
    int x0=max(0,int(ceilf(min({A.x,B.x,C.x})))),x1=min(W-1,int(max({A.x,B.x,C.x})));
    int y0=max(0,int(ceilf(min({A.y,B.y,C.y})))),y1=min(H-1,int(max({A.y,B.y,C.y})));
    if(x0>x1||y0>y1)return;
    V D=B-A,E=C-A;
    float det=D.x*E.y-D.y*E.x;
    if(abs(det)<1e-8f)return;
    float r=1/det;
    // Distance in pixels between neighboring lines of the projected mesh.
    // Triangles (a,b,c) and (d,b,c) have opposite parameter ordering.
    float rowPitch=0,colPitch=0;
    bool forward=a.row<c.row || a.row<b.row;
    if(!depthOnly && !wire.empty()){
       float alongB=abs(det)/sqrtf(E.x*E.x+E.y*E.y);
       float alongC=abs(det)/sqrtf(D.x*D.x+D.y*D.y);
       rowPitch=forward?alongB:alongC;
       colPitch=forward?alongC:alongB;
    }
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
       float u=((x-A.x)*E.y-(y-A.y)*E.x)*r;
       float v=((y-A.y)*D.x-(x-A.x)*D.y)*r;
       if(u<-.00001f||v<-.00001f||u+v>1.00001f)continue;
       float z=A.z+u*D.z+v*E.z;
       int k=y*W+x;
       if(depthOnly){shadows[k]=min(shadows[k],z);continue;}
       if(z>=hits[k].z)continue;
       V n=(a.n*(1-u-v)+b.n*u+c.n*v).unit();
       if(n.z>0)n=n*(-1);
       hits[k]={z,n,a.uv*(1-u-v)+b.uv*u+c.uv*v,mat};
       if(!wire.empty()){
          float row=a.row+(forward?u:-v),col=a.col+(forward?v:-u);
          auto edge=[&](float val,float pitch,float period){
             float d=abs(val-period*roundf(val/period))*pitch;
             float width=max(.72f,scale*.59f);
             return ga(1.16f*d/width)*sm(.85f,4.2f,pitch*period/width);
          };
          // On the distant turtle, sample fewer lines across the short
          // flipper chords and keep both halves of the shell in register.
          float dr=mat==1?6:mat==2?9:2,dc=mat==1?9:4;
          if(mat>=10){
             dr=mat==10?12:mat==11?6:mat==12?8:mat==13?6:16;
             dc=mat<=11?8:mat==12?7:mat==13?6:mat==15?11:16;
          }
          float rows=edge(row,rowPitch,dr);
          float cols=edge(col,colPitch,dc);
          wire[k]=max(rows,cols)+1.2f*rows*cols;
       }
#ifdef BREAKDOWN
       // Convert barycentric coordinates to distances in pixels.
       float du=abs(det)*u/sqrtf(E.x*E.x+E.y*E.y);
       float dv=abs(det)*v/sqrtf(D.x*D.x+D.y*D.y);
       float dw=abs(det)*(1-u-v)/sqrtf(sq(D.x-E.x)+sq(D.y-E.y));
       hits[k].line=max({(a.majorU?1.f:.12f)*sm(1.1f,.01f,du),
                          (a.majorV?1.f:.12f)*sm(1.1f,.01f,dv),
                          .063f*sm(.62f,.01f,dw)});
#endif
    }
 }
 template<typename F>void mesh(int rows,int cols,int id,F at,bool closed=false,bool cast=true){
    vector<Vertex> v((rows+1)*(cols+1));
    auto get=[&](int i,int j)->Vertex&{return v[i*(cols+1)+j];};
    for(int i=0;i<=rows;i++)for(int j=0;j<=cols;j++){
       float u=float(i)/rows,z=float(j)/cols;
       auto &a=get(i,j);a.row=i;a.col=j;a.uv={u,z,0};a.p=at(u,z,a.uv);
#ifdef BREAKDOWN
       a.majorU=i%4==0;a.majorV=j%4==0;
#endif
    }
    for(int i=0;i<=rows;i++)for(int j=0;j<=cols;j++){
       V dx=get(min(i+1,rows),j).p-get(max(i-1,0),j).p;
       V dy=get(i,j<cols?j+1:closed?1:cols).p-get(i,j>0?j-1:closed?cols-1:0).p;
       get(i,j).n=cross(dx,dy).unit();
    }
    for(int i=0;i<rows;i++)for(int j=0;j<cols;j++){
       auto &a=get(i,j),&b=get(i+1,j),&c=get(i,j+1),&d=get(i+1,j+1);
       tri<false>(a,b,c,id);tri<false>(d,b,c,id);
       if(cast){tri<true>(a,b,c,id);tri<true>(d,b,c,id);}
    }
 }
 template<typename F>void oval(int id,V center,V radii,F transform,int count=32){
    mesh(count,count*2,id,[&](float u,float v,V& uv){
      float a=(u-.5f)*pi*.99992f;
      V n={cosf(a)*cosf(tau*v),sinf(a),cosf(a)*sinf(tau*v)};
      uv=n;return transform(center+radii*n);
    },true);
 }
 float ao(int i,int j,V a){
    float occlusion=0;
    for(int k=0;k<12;k++){
       float r=(.003f+.016f*(k/12.f));
       int x=i+int(h*r*cosf(k*2.4f)),y=j+int(h*r*sinf(k*2.4f));
       if(x<0||x>=w||y<0||y>=h)continue;
       float dz=a.z-hits[y*w+x].z;
       occlusion+=sm(.001f,r*1.8f,dz)*sm(.078f,.025f,dz);
    }
    return 1-occlusion*.063f;
 }
 float wet(V a){return min(5.f,lens.get(a.x*1.87f+a.z*.58f+.06f*t,a.y*1.45f-a.z*1.36f-.031f*t));}
 V reflectance(V a,V n,float rough){
    V eye=V{-.57f*a.x,-.57f*a.y,-1}.unit();
    V r=n*(2*n.dot(eye))-eye;
    float sky=sm(.28f,.91f,r.y);
    float ripple=fb(9*r.x+r.y+t*.37f,17*r.z+t*.22f,3);
    float fresnel=.028f+.7f*spec(1-n.dot(eye),4);
    float specular=spec(n.dot((light+eye).unit()),rough);
    return (V{.092f,.49f,.61f}*(sky*(.63f+.69f*ripple)) + V{.81f,.96f,1}*(specular*2.82f))*fresnel;
 }
 template<typename F>void shade(F fn,float alpha=1,float dof=0){
   for(int j=0;j<h;j++)for(int i=0;i<w;i++){
      int idx=i+j*w;
      auto &q=hits[idx];if(!q.id)continue;
      V a={(i-.5f*w)/h,.5f-j/float(h),q.z};
      V c=fn(q,a,i,j);
      p[idx]=mix(p[idx],c,alpha);
   }
   if(dof<=.01f)return;
   Img lo=half();lo.blur();Img lower=lo.half();lower.blur();
   for(int j=0;j<h;j++)for(int i=0;i<w;i++){
      int idx=i+j*w;
      if(!hits[idx].id)continue;
      float f=sat((abs(hits[idx].z-focus)-.016f)*dof);
      p[idx]=mix(p[idx],mix(lo.sample(i*.5f,j*.5f),lower.sample(i*.25f,j*.25f),sm(.46f,1,f)),f);
   }
 }
};
