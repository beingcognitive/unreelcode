// One take. A single lens flies through the whole song without a cut, and the
// last frame hands over to the first.
static constexpr float LENS=.80f;   // view height over distance, never changes
struct Key{float t;V aim;float height,yaw,pitch;};
Cam camera(){
   const V bell=places[1]+V{.70f,1.74f,.765f},bellNear=places[1]+V{1.20f,1.74f,.765f};
   const V berry=places[1]+V{0,1.42f,.765f},pipe=places[0]+V{0,1.38f,.765f},kit=places[2]+V{.05f,1.42f,.765f};
   const V bunny=treeRoot+V{0,7.28f,2.95f},trio=bunny+V{0,-.54f,.07f},bear=treeRoot+V{1.72f,5.92f,3.1f};
   const V group={.22f,2.75f,.6f},all={.20f,5.55f,0},top=treeRoot+V{0,10.1f,2.f};
   static const vector<Key> keys={
     {0,bell,8.80f,.02f,.13f},{.62f,bell,8.80f,.02f,.13f},{1.45f,mix(bell,bellNear,.2f),8.2f,.0f,.13f},{2.05f,mix(bell,bellNear,.12f),8.2f,-.02f,.14f},
     {3.0f,berry,6.5f,-.16f,.26f},{4.45f,berry,6.6f,.06f,.32f},
     {5.35f,pipe,6.1f,-.34f,.36f},{6.85f,pipe,5.7f,-.16f,.40f},
     {7.85f,kit,5.5f,.04f,.54f},{9.25f,kit,5.1f,.24f,.53f},
     {10.85f,bell,8.6f,.04f,.15f},{11.72f,mix(bell,bellNear,.2f),8.3f,.0f,.13f},
     {12.75f,bunny,4.2f,-.14f,.10f},{14.1f,bunny,4.0f,.02f,.09f},
     {14.9f,trio,7.4f,.05f,.09f},{16.4f,trio,7.6f,-.04f,.09f},
     {17.3f,bear,4.1f,.14f,.10f},{18.7f,bear,3.9f,.04f,.10f},
     {19.5f,trio,7.8f,-.03f,.08f},{20.1f,trio,7.9f,-.02f,.08f},
     {20.95f,mix(bell,bellNear,.2f),8.2f,.03f,.13f},{21.35f,mix(bell,bellNear,.25f),8.1f,.03f,.13f},
     {22.0f,bellNear,6.2f,.02f,.13f},{23.15f,bellNear,5.9f,-.03f,.13f},
     {24.05f,berry,6.6f,.12f,.28f},{25.95f,berry,6.2f,-.10f,.32f},
     {26.95f,kit+V{-.05f,.34f,0},4.9f,.22f,.62f},{28.4f,kit+V{-.05f,.34f,0},4.8f,.02f,.62f},
     {29.4f,pipe,6.0f,-.12f,.38f},{30.8f,pipe,5.7f,-.34f,.36f},
     {31.75f,group,12.2f,-.10f,.20f},{32.0f,group,12.0f,-.08f,.20f},
     // In on the chick for the blow, up with its leap, and on up the tree.
     {32.88f,mix(bell,bellNear,.9f)+V{0,.30f,0},6.9f,.02f,.14f},{33.38f,mix(bell,bellNear,.9f)+V{0,.50f,0},6.8f,.03f,.13f},
     {34.5f,top,6.4f,.10f,.03f},{35.6f,top+V{0,-.35f,.2f},6.9f,.04f,.03f},
     {38.f,top+V{0,-1.45f,.7f},9.9f,-.08f,.04f},{40.4f,top+V{0,-2.6f,1.2f},12.6f,.08f,.05f},{41.1f,top+V{0,-2.8f,1.3f},12.8f,.08f,.05f},
     {42.25f,mix(bell,bellNear,.6f)+V{0,.15f,0},7.4f,.02f,.13f},{43.08f,mix(bell,bellNear,.6f)+V{0,.25f,0},7.5f,.02f,.13f},
     {44.2f,all,16.9f,-.18f,.10f},{45.9f,all,15.9f,-.05f,.11f},
     {47.2f,bellNear,6.8f,.06f,.15f},{47.9f,bellNear,6.7f,.02f,.15f},
     {49.4f,all,16.9f,.16f,.10f},{52.25f,all,15.7f,-.04f,.10f},
     {53.3f,mix(bell,bellNear,.85f),6.5f,.0f,.13f},{54.f,mix(bell,bellNear,.8f),6.6f,.0f,.13f},{54.95f,bell,8.80f,.02f,.13f},{55.2f,bell,8.80f,.02f,.13f}};
   // Monotone cubic through every channel: no overshoot, no corner in the path.
   auto chan=[&](auto f){
      size_t i=0;while(i+2<keys.size()&&film>=keys[i+1].t)i++;
      auto slope=[&](size_t k){return (f(keys[k+1])-f(keys[k]))/(keys[k+1].t-keys[k].t);};
      auto tangent=[&](size_t k){
         if(k==0||k+1==keys.size())return 0.f;
         float a=slope(k-1),b=slope(k);if(a*b<=0)return 0.f;
         float h0=keys[k].t-keys[k-1].t,h1=keys[k+1].t-keys[k].t,w1=2*h1+h0,w2=h1+2*h0;
         return (w1+w2)/(w1/a+w2/b);
      };
      float d=keys[i+1].t-keys[i].t,u=sat((film-keys[i].t)/d),a=f(keys[i]),b=f(keys[i+1]);
      float u2=u*u,u3=u2*u;
      return a*(2*u3-3*u2+1)+tangent(i)*d*(u3-2*u2+u)+b*(3*u2-2*u3)+tangent(i+1)*d*(u3-u2);
   };
   Cam c;
   c.aim={chan([](const Key&k){return k.aim.x;}),chan([](const Key&k){return k.aim.y;}),chan([](const Key&k){return k.aim.z;})};
   c.height=expf(chan([](const Key&k){return logf(k.height);}));
   c.yaw=chan([](const Key&k){return k.yaw;});c.pitch=chan([](const Key&k){return k.pitch;});
   // A breath of operator. Whole cycles, so the loop still closes.
   c.yaw+=.006f*sinf(LOOP*11*air);c.pitch+=.004f*sinf(LOOP*17*air);
   for(auto &e:*score)if((e.band==17||e.band==18)&&e.n==0){
      float d=ago(e.t);if(d<0||d>.7f)continue;
      float a=c.height/8.f*(e.band==18?1.5f:1.f)*expf(-8*d);
      c.aim=c.aim+V{.050f*a*sinf(d*58),.036f*a*(cosf(d*50)-expf(-40*d)),0};
   }
   c.dist=c.height/LENS;
   return c;
}
// Sub-exposures for a 90 degree shutter. What counts is how far the things in
// view travel across the picture, and those near the lens travel furthest.
int exposures(int frame){
   for(int b=0;b<3;b++)pos[b]=places[b];
   treeRoot.z=-6.89f;
   vector<V> marks;
   for(V p:places)for(float x:{-1.2f,0.f,1.2f})for(float y:{.3f,1.7f,3.1f})marks.push_back(p+V{x,y,.9f});
   for(float x:{1.4f,2.1f,2.8f})for(float y:{1.f,2.4f,3.3f})marks.push_back(places[1]+V{x,y,.8f});
   for(int l=0;l<5;l++)for(int k=-1;k<2;k++)marks.push_back(treeRoot+V{k*(3.6f-.6f*l),4.2f+1.42f*l,3.9f-.7f*l});
   auto shot=[&](float at){
      clock(at);Cam c=camera();V b=V{0,sinf(c.pitch),cosf(c.pitch)}.yaw(c.yaw),r=X.yaw(c.yaw),u=b.cross(r),e=c.aim+b*c.dist;
      vector<V> q;for(V m:marks){V d=m-e;float z=-d.dot(b);q.push_back({1920*d.dot(r)/(z*LENS),1920*d.dot(u)/(z*LENS),z});}
      return q;
   };
   auto a=shot(frame/30.f),b=shot(frame/30.f+.00833f);
   float px=0;
   for(size_t i=0;i<a.size();i++){
      if(min(a[i].z,b[i].z)<.8f||abs(a[i].x)>620||abs(a[i].y)>1040)continue;
      px=max(px,(b[i]-a[i]).len());
   }
   return px<11?1:clamp((int)ceilf(px/2.8f),4,16);   // a few pixels need no smear
}

void marksAt(int frame){
   for(int b=0;b<3;b++)pos[b]=places[b];
   treeRoot.z=-6.89f;
   clock(frame/30.f);Cam c=camera();V b=V{0,sinf(c.pitch),cosf(c.pitch)}.yaw(c.yaw),r=X.yaw(c.yaw),u=b.cross(r),e=c.aim+b*c.dist;
   printf("%d",frame);
   for(V m:{places[1]+V{2.1f,1.75f,.8f},treeRoot+V{0,12.2f,0}}){
      V d=m-e;float z=-d.dot(b);
      printf(" %.4f %.4f %.4f",.5f+d.dot(r)/(z*LENS)*16/9,.5f-d.dot(u)/(z*LENS),1/(z*LENS));   // x, y, size of one unit, in picture widths/heights
   }
   puts("");
}
