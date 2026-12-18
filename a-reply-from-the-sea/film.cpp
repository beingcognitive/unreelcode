#include "film.h"
#ifdef BREAKDOWN
#include "passes.h"
#endif
int samples=1;
float shutter=0;
vector<unsigned char> frame(int w,int h,float t){
 Camera a(w,h,sceneTime(t),jellyLag(t));
 a.waterColumn();
 auto add=[](Camera& s){s.paint();
#ifdef BREAKDOWN
    passes(s);
#endif
 };
 if(samples==1)add(a);
 else{
    vector<V> background=a.p;
    for(int k=0;k<samples;k++){
      float at=t+shutter*((k+.5f)/samples-.5f);
      Camera b(w,h,sceneTime(at),jellyLag(at));
      b.p=background;b.lens=a.lens;
      add(b);
      for(int i=0;i<w*h;i++)a.p[i]+=(b.p[i]-background[i])*(1.f/samples);
    }
 }
 return a.print();
}
int main(int argc,char**argv){
 Rng g{931};for(float &x:lut)x=g.s();
 int w=atoi(argv[1]),h=atoi(argv[2]);
 
 if(string(argv[3])=="still"){
   for(int i=4;i<argc;i++){
     auto a=frame(w,h,atof(argv[i]));
     FILE *f=fopen(("cache/f"+string(argv[i])+".ppm").c_str(),"wb");
     fprintf(f,"P6\n%d %d\n255\n",w,h);fwrite(a.data(),1,a.size(),f);fclose(f);
   }
 }else{
   int fps=atoi(argv[3]),start=atoi(argv[4]),n=atoi(argv[5]),jobs=atoi(argv[6]);
   samples=argc>7?atoi(argv[7]):1;
   shutter=.48f/fps;
   vector<future<vector<unsigned char>>> pool(jobs);
   auto st=chrono::steady_clock::now();
   for(int i=0;i<n+jobs;i++){
     if(i>=jobs){
       auto a=pool[i%jobs].get();
       if(fwrite(a.data(),1,a.size(),stdout)!=a.size())return 1;
       if((i-jobs)%fps==0)fprintf(stderr,"%d/%d %.1fs\n",i-jobs,n,chrono::duration<double>(chrono::steady_clock::now()-st).count());
     }
     if(i<n)pool[i%jobs]=async(launch::async,frame,w,h,float(start+i)/fps);
   }
 }
}
