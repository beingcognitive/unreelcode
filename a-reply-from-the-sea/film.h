#include "currents.h"
#include "base/bloom.h"
// Integrate a smoothstep speed ramp on each side of the last answer.
// Presentation time spans 64 s. The ocean, both cameras, and all the
// creatures share one continuous 60 s simulation, including the shutter.
inline float sceneTime(float t){
 constexpr float start=sendBack[2],end=64,extra=4,in=1.04f,out=.92f;
 if(t<=start)return t;
 if(t>=end)return t-extra;
 constexpr float loss=extra/(end-start-.5f*(in+out));
 auto integral=[](float x,float width){
    float u=x/width;
    return width*u*u*u*(1-.5f*u);
 };
 if(t<start+in)return t-loss*integral(t-start,in);
 if(t>end-out)return t-extra+loss*integral(end-t,out);
 return t-loss*(t-start-.5f*in);
}
// Delay only the incoming animal and its reveal. Subtract two seconds
// before time remapping, then release the lag with zero end slopes.
inline float jellyLag(float frame){
 if(frame<=55.44f || frame>=63.08f)return 0;
 return sceneTime(frame)-sceneTime(frame-2.f*sm(63.08f,59.60f,frame));
}
struct Camera:WaterFX {
 float lag;
 Camera(int w,int h,float t,float lag=0):WaterFX(w,h,t),lag(lag){
   // The last answer reaches the bell, which flares once before its own call.
   beat+=.38f*sm(-.64f,.08f,t)*sm(.78f,.08f,t)+1.12f*pulse(t-1.03f);
   float poseTime=t<0?t-lag:t;
   V center=bellPosition(poseTime);
   cx=center.x;cy=center.y+.004f*beat;
   // The bell comes into focus from further away, then drifts back.
   float pullback=.041f+.178f*expf(-.38f*t)+.029f*sm(6,2,t)+.012f*sm(17,22,t);
   float arrival=.132f+.088f*sm(-4.4f,0.f,poseTime);
   jr=t>=1.25f?pullback:mix(arrival,pullback,sm(.04f,1.25f,t));
 }
 static V bellPosition(float t){
   float x=.017f+.037f*sinf(.65f*t)-.088f*sm(4.5f,11,t)+.042f*sm(12,17,t)-.069f*sm(16.7f,19.65f,t)-.281f*sm(19,22.5f,t);
   float y=.092f+.038f*sinf(.82f*t)+.1f*sm(1.4f,8,t)+.032f*sm(11,19,t)+.021f*sm(15,19,t)+.016f*sinf(2.49f*t);
   // Spread the ascent across the loop boundary. Match both position
   // and velocity to the opening drift before the bell swims away.
   float glide=mix(-.648f,.138f,sm(-4.6f,1.08f,t));
   if(t<1.35f)y=mix(glide,y,sm(.18f,1.35f,t));
   return {x,y,-.19f};
 }
 void waterColumn(){Lens::waterColumn();lens.build(t);ravine();}
 void signals(){
   ring(bellPosition(1.03f),1.03f,false);
   for(float s:calls)ring(bellPosition(s),s,false);
   for(float s:reply){
      float k=sm(13,20,s);
      ring({.091f-.128f*k,-.332f+.498f*k,-.01f},s,true);
   }
   if(t>54 || t<2)for(float at:sendBack)
      ring(replyOrigin(at),at,false,true);
 }
 // Carry the foreground bell with the shot as it pushes toward the eye.
 // Preserve a small outward drift relative to the tip of the snout.
 void passWhale(){
   if(t<=19.54f || t>=22.5f)return;
   float weight=sm(19.54f,20.72f,t);
   cx=mix(cx,rostrum.x-.081f-.024f*eyePush,weight);
   cy=mix(cy,rostrum.y+.016f+.105f*eyePush,weight);
   jr*=1+.86f*eyePush;
 }
 void paint(){
   if(t<10)fish();shoal();
   leviathan();
   if(t<22.5f){
     passWhale();
     medusa(t<0?t-lag:t);
     // As the bell leaves the frame, let the bubbles follow eye focus.
     if(t>21)focus=mix(focus,pupil.z,sm(21,21.72f,t));
   }
   if(t>=21){
     circlingFish();
     if(t>=30)hatchling();else release();
   }
   signals();
   scatter();air();
   // Follow the last crest down into the opening shot. Both views compute
   // the very same wave in absolute time, including through the loop seam.
   float arrival=t-lag;
   if(arrival>55.44f){
     Camera incoming(w,h,t-60,lag);
     incoming.waterColumn();
     incoming.paint();
     float clarity=sm(55.6f,57.85f,arrival);
     for(int j=0;j<h;j++){
       float v=j/float(h);
       float wipe=sm(55.44f+3.21f*(1-v),59.90f-2.06f*v,arrival);
       for(int i=0;i<w;++i){
          int k=j*w+i;
          // Let the distant bell gather contrast as it rises through the water.
          float coverage=clarity*(1-incoming.behindAnimals(k));
          float opacity=wipe+(1-wipe)*coverage;
          if(!solidZ.empty() && solidZ[k]<9)opacity=0;
          o(i,j)=mix(o(i,j),incoming.o(i,j),opacity);
       }
     }
   }
 }
};
