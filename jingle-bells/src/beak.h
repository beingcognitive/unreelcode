// One soft bill, hinged at the corners. The upper half is a rounded cap whose
// front edge dips to a point. The lower half hangs from the same two corners.
// curl lifts the corners into a smile; below zero they drop and the bill gasps.
void beak(V p,float w,float open,float roll,float yaw,int top,int low,float curl=.15f){
   auto place=[&](V v){return p+(v*w).rot(roll).yaw(yaw);};
   auto solid=[&](auto f,int color,int mat){
      float px=w*focal/max(.1f,(eye-p).dot(back));
      int a=px>90?96:px>30?56:px>10?32:16,b=a/2;
      grid(a,b,[&](float u,int j){
         float v=PI*(j/(float)b-.5f);
         V q{cosf(u)*cosf(v),sinf(v),sinf(u)*cosf(v)};
         V e=(abs(q.y)<.9f?V{q.z,0,-q.x}:V{0,q.z,-q.y}).unit(),g=q.cross(e);
         auto s=[&](V d){return f((q+d).unit())-f((q+d*-1.f).unit());};
         V n=s(e*.02f).cross(s(g*.02f)).unit();
         if(n.dot(q)<0)n=n*-1.f;
         return proj(place(f(q)),n.rot(roll).yaw(yaw));
      },color,mat);
   };
   auto hinge=[&](float x){return curl*x*x;};
   auto bow=[](float x){return powf(max(0.f,1-x*x),.72f);};
   solid([&](V q){
      float f=max(0.f,q.z);
      return V{q.x*(1-.20f*f*f),(q.y>0?.60f:.15f)*q.y+hinge(q.x)-.17f*f*f*f+.16f*open*bow(q.x),.84f*q.z};
   },top,SOFT);
   // A true lower bill: a wedge, thickest under the tip, that thins to nothing
   // exactly at the corners of the upper one. An even band would read as a lip.
   const float drop=.62f*open;
   auto upperEdge=[&](float x){return hinge(x)-.04f*bow(x)-drop*bow(x);};
   auto lowerEdge=[&](float x){return hinge(x)-(.36f+.98f*drop)*powf(max(0.f,1-powf(abs(x),1.6f)),.95f);};
   solid([&](V q){
      float f=max(0.f,q.z),c=sqrtf(max(1e-5f,1-q.x*q.x)),k=.5f+.5f*max(-1.f,min(1.f,q.y/c));
      return V{.97f*q.x*(1-.10f*f*f),mix(V{lowerEdge(q.x),0,0},V{upperEdge(q.x),0,0},k).x,.70f*q.z};
   },low,SOFT);
   // The dark of the mouth reaches under both edges, right into the corners.
   if(open>.06f)solid([&](V q){
      float c=sqrtf(max(1e-5f,1-q.x*q.x)),k=.5f+.5f*max(-1.f,min(1.f,q.y/c));
      float under=.55f*upperEdge(q.x)+.45f*lowerEdge(q.x);
      return V{.965f*q.x,under+(hinge(q.x)+.06f*c-under)*k,.52f*q.z};
   },ink,INK);
}
