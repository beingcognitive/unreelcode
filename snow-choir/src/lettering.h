// Separate hand-lettering for the little enamel plaque. The clock
// dial retains its own four slender numbers. End points are in ems.
void dateNumber(V p,int n,float scale,int colour,float turn,int variant){
   bool round=variant==1, classic=variant==2, narrow=variant==3;
   const float wide=round?.091f:classic?.091f:.077f;
   const float thin=round?.088f:classic?.054f:.074f;
   V last{};bool pen=false;
   auto put=[&](V q){
      // x,y are centreline positions, z is the radius of the stroke.
      V next=p+V{q.x,q.y*cosf(turn),q.y*sinf(turn)*.081f}*scale;
      if(pen){
          V before=p+V{last.x,last.y*cosf(turn),last.y*sinf(turn)*.081f}*scale;
          if((next-before).len()>.0001f)tube(before,next,last.z*scale,colour,GLOW,false,q.z*scale);
      }
      ball(next,q.z*scale,colour,GLOW);
      pen=true;last=q;
   };
   auto begin=[&](V q){pen=false;put(q);};
   auto curve=[&](V a,V b,V c,int count=10){
      V origin=last;
      for(int k=1;k<=count;k++){
          float t=k/float(count),u=1.f-t;
          put(origin*(u*u*u)+a*(3*t*u*u)+b*(3*t*t*u)+c*(t*t*t));
      }
   };
   auto oval=[&](float x,float y,float w,float h,float exponent){
      pen=false;
      for(int i=0;i<=42;i++){
         float a=i*tau/42.f,dx=cosf(a),dy=sinf(a);
         auto shape=[&](float t){return copysignf(powf(abs(t),exponent),t);};
         put({x+w*shape(dx),y+h*shape(dy),thin+(wide-thin)*sq(dx)});
      }
   };
   if(n==0){
      oval(0,0,narrow?.249f:classic?.268f:.283f,classic?.469f:.433f,narrow?.678f:round?.93f:1.018f);
   }else if(n==2){
      if(classic){
          begin({-.242f,.225f,.076f});
          begin({-.264f,.243f,.053f});
          curve({-.264f,.522f,.054f},{.244f,.573f,.084f},{.244f,.241f,.092f},16);
          curve({.244f,.02f,.092f},{-.213f,-.188f,.053f},{-.28f,-.432f,.061f});
          curve({-.161f,-.334f,.054f},{.201f,-.559f,.107f},{.274f,-.315f,.052f});
       }else if(round){
          begin({-.271f,.226f,.09f});
          curve({-.201f,.499f,.09f},{.277f,.522f,.09f},{.277f,.19f,.091f},16);
          curve({.277f,-.036f,.091f},{-.208f,-.163f,.092f},{-.284f,-.407f,.089f},14);
          curve({-.083f,-.386f,.085f},{.102f,-.442f,.092f},{.291f,-.397f,.093f});
       }else{
          begin({-.269f,.208f,thin});
          curve({-.269f,.541f,thin},{.263f,.521f,thin},{.263f,.21f,wide},16);
          curve({.263f,.04f,wide},{.041f,-.064f,wide},{-.257f,-.398f,thin});
          put({-.257f,-.421f,thin});put({.27f,-.421f,thin});
       }
   }else if(n==6){
       begin({classic?.209f:.159f,.451f,classic?.052f:thin});
       curve({-.093f,.413f,thin},{narrow?-.257f:-.276f,.184f,wide},
             {narrow?-.257f:-.276f,-.149f,wide},16);
       oval(.002f,-.169f,narrow?.259f:.278f,classic?.289f:.267f,1.f);
   }else if(n==7){
       if(classic){
          begin({-.302f,.271f,.052f});
          curve({-.189f,.557f,.08f},{.056f,.327f,.108f},{.298f,.45f,.056f});
          curve({.18f,.256f,.052f},{-.137f,-.097f,.069f},{-.137f,-.424f,.091f},14);
       }else if(round){
          begin({-.301f,.418f,thin});
          curve({-.092f,.47f,thin},{.12f,.378f,wide},{.297f,.42f,wide});
          curve({.122f,.214f,wide},{-.072f,-.087f,wide},{-.112f,-.429f,wide},16);
       }else{
          begin({-.284f,.419f,thin});put({.27f,.419f,thin});
          put({-.159f,-.435f,wide});
          begin({-.127f,-.009f,.049f});put({.185f,-.009f,.049f});
       }
   }
}
