// One periodic skin. Each section uses the same eight spans of a uniform
// cubic B-spline. The rim, undercut and dome share position, tangent and
// curvature. The outside of a cheek is never a separate cap.
struct Contour {
   V c[11];
   V at(float v) const {
      float q=8*v;
      int i=min(7,int(q));
      float a=q-i,b=1-a;
      return (c[i]*(b*b*b)+c[i+1]*(4-6*a*a+3*a*a*a)
              +c[i+2]*(4-6*b*b+3*b*b*b)+c[i+3]*(a*a*a))*(1.f/6);
   }
};

Contour meridian(float u,V rim,float R,V center,V d,float tilt,float squeeze,float sag,bool forward=true){
   float x=cosf(u),z=sinf(u),s=x*x;
   V normal={x,0,z}, up=Y.rot(tilt);
   float H=d.y*.866f;
   V top=center+up*H;
   V lip=rim+(normal*.968f-Y*.026f)*R;
   V wide=V{x*d.x,0,z*d.z*.834f}.rot(tilt);
   V side=center+wide;
   V run=side-lip;
   V lift=Y*max(.025f*R,run.y), out=run-Y*run.y;

   // At rest the binding supports the body. Keep a round lower corner
   // even on the sleeping side of a tilted character.
   Contour v;
   v.c[1]=lip;
   v.c[2]=lip+out*.32f+lift*.024f;
   v.c[3]=lip+out*.665f+lift*.128f;
   v.c[4]=lip+out*.90f+lift*.353f;
   v.c[5]=lip+out*1.048f+lift*.68f;
   v.c[6]=center+wide*1.036f;
   v.c[7]=center+wide*.916f+up*(H*.645f);
   v.c[8]=top+wide*.479f;
   v.c[9]=top;

   if(forward && sag>0){
      // A single wide arc under the chin. The two high points fall
      // behind the paws. Gravity pulls the sides into round hanging lobes.
      // A soft squeeze spreads the mass sideways before gravity pulls it
      // down. Release begins at the crown and reaches the fold last.
      float headroom=(top.y-rim.y)/R;
      float push=smooth((1.095f-headroom)/.19f)*squeeze;
      float low=-.085f+.605f*s-.708f*s*s-push*(.024f+.033f*s);
      float width=1.105f+.088f*s;
      float load=sag*(1+.63f*sag*(1-sag));
      auto ring=[&](float r,float y){return rim+(normal*r+Y*y)*R;};
      float broad=1.185f+.232f*s+push*(.048f+.074f*s);
      float shoulder=.36f-.194f*s;
      V waist=ring(broad,shoulder);

      auto place=[&](int i,V a){v.c[i]=mix(v.c[i],a,load);};
      place(2,ring(1.007f,.124f));
      place(3,ring(1.044f,low+.057f));
      place(4,ring(width,low-.0285f));
      place(5,ring(broad-.047f,low+.057f));
      place(6,ring(broad*1.035f,shoulder));
      place(7,mix(waist,top,.593f)+normal*(broad*.464f*R));
      place(8,top+normal*(broad*.466f*R));
   }
   // Ghost controls pin both endpoints with the desired tangent.
   v.c[0]=lip*2-v.c[2];
   v.c[10]=top*2-v.c[8];
   return v;
}

// Carry the facial landmarks on the deformed skin. Intersect the visible
// branch of the cubic in head space, preserving each feature's inset in z.
float advance(V target,V p,V d,float tilt,float squeeze,float sag,V rim,float R){
   if(sag<.00001f)return 0;
   auto depth=[&](bool pushed){
      float lo=.52f, hi=PI-.52f;
      V sample;
      for(int i=0;i<15;i++){
         float u=(lo+hi)*.5f;
         auto curve=meridian(u,rim,R,p,d,tilt,squeeze,sag,pushed);
         float bot=.375f,top=1;
         for(int k=0;k<15;k++){
            float v=(bot+top)*.5f;
            sample=curve.at(v);
            if(sample.y<target.y)bot=v;else top=v;
         }
         if(sample.x<target.x)hi=u;else lo=u;
      }
      return sample.z;
   };
   return depth(true)-depth(false);
}

void dough(V p,V d,float tilt,float squeeze,float sag,V rim,float R,float lift,float lid,int color,bool ensemble){
   int n=ensemble?48:160,m=ensemble?32:96;
   vector<V> vertices(n*(m+1));
   float raised=smooth((lift-.29f)/.71f);
   float open=.548f*tanhf(1.84f*lid/.548f);
   auto point=[&](int i,int j)->V&{return vertices[j*n+(i+n)%n];};
   for(int i=0;i<n;i++){
      float u=tau*i/n;
      V radial={cosf(u),0,sinf(u)};
      auto curve=meridian(u,rim,R,p,d,tilt,squeeze,sag);
      for(int j=0;j<=m;j++){
         float v=float(j)/m;
         V a=curve.at(v);
         if(raised<1){
            // Press right up to the hinge plane, with less clearance at the back.
            float phi=PI*.5f*v;
            V packed=radial*(.974f*cosf(phi));
            float slope=open*(1-.61f*smooth(lid/.53f));
            packed.y=(open+slope*packed.z)*(1-sq(sq(cosf(phi))))-.010f*sq(cosf(phi));
            a=mix(rim+packed*R,a,raised);
         }
         point(i,j)=a;
      }
   }
   grid(n,m,[&](float u,int j){
      int i=lroundf(n*u/tau);
      V du=point(i+1,j)-point(i-1,j);
      V dv=point(i,min(m,j+1))-point(i,max(0,j-1));
      V norm=j==m?mix(V{0,1,-open*(1-.61f*smooth(lid/.53f))},Y.rot(tilt),raised).unit():dv.cross(du).unit();
      return proj(point(i,j),norm);
   },color,SKIN);
}
