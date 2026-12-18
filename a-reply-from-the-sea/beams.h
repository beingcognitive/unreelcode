#pragma once
// A cross-section through the moving interface. Refract once using
// the local tilt, then gather the energy by apparent direction. A pixel
// farther along the same shaft always samples the same angular profile.
struct SunShafts {
 static constexpr int density=1024,N=4*density;
 vector<float> light;
 static float direction(float x,float drop){return x/(.96f*drop+.02f);}
 void build(float t){
    vector<float> flux(N,0.f);
    light.resize(N);
    for(int i=0;i<4*N;i++){
       float a=(.25f*i+.125f)/density-2;
       float slope=.042f*sinf(17*a+.85f*t)+.031f*sinf(32*a-1.12f*t+1.6f)
                  +.021f*sinf(59*a+1.67f*t+3.1f)+.012f*sinf(103*a-2.16f*t)
                  +.008f*sinf(159*a+2.83f*t+.91f);
       float tilt=atanf(slope);
       float refracted=tilt-asinf(sinf(tilt)/1.333f);
       float bin=(a+2+tanf(refracted))*density;
       int k=int(floorf(bin));
       if(k>=0 && k+1<N){
          flux[k]+=.25f*(1-(bin-k));
          flux[k+1]+=.25f*(bin-k);
       }
    }
    // Finite angular width softens the tightest caustic peaks. The wider
    // bands drift across the surface independently of depth in the water.
    for(int i=0;i<N;i++){
       float a=i/float(density)-2,energy=0,weight=0;
       for(int j=-13;j<=13;j++){
          float w=ga(j/5.7f);
          energy+=flux[min(N-1,max(0,i+j))]*w;
          weight+=w;
       }
       float bands=fb(a*11+.1f*t,1.2f+.041f*t,6);
       float fine=fb(a*42-.23f*t,9+.11f*t,5);
       light[i]=expf(1.48f*bands+.63f*fine)*(.46f+.54f*energy/weight);
    }
 }
 float sample(float a)const{
    float k=max(0.f,min(float(N-2),(a+2)*density));
    return mix(light[int(k)],light[int(k)+1],k-int(k));
 }
};
