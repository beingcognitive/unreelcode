// The point of interest is independent of lens travel. The lens widens
// for the approach to the shell. The choral downbeat coincides with the actual glass surface.
struct Key{float t;V aim;float height,yaw,pitch,dist;};
Cam keyCamera(float t){
   static const vector<Key> keys=[]{
     // Every key here is in wall-clock seconds. The ray through the
     // optical centre reaches the physical shell at the first clear note.
     V a={.084f,2.018f,1.831f};
     float az=.045f,el=.319f;
     V dir=V{0,sinf(el),cosf(el)}.yaw(az);
     V shift=a-centre;
     float off=dir.dot(shift);
     float d=-off+sqrtf(off*off+radius*radius-shift.dot(shift));
     vector<Key> k={
       // Two calls from the engine. Let the second reveal the village.
       {-.72,{-59.7,60.4,-10.25},558.0,-.542,.096,432.2},
       {0,{-52.98,52.21,-9.37},490.6,-.501,.111,394.8},
       {1.60,{-32.38,41.11,-6.45},365.2,-.397,.136,310.1},
       {3.06,{-15.78,31.82,-3.56},277.8,-.287,.16,251.7},
       {4.30,{-5.54,23.55,-.95},205.1,-.188,.19,196.0},
       {5.12,{-1.62,18.65,.063},158.8,-.101,.207,157.2},
       {6.06,{.09,14.72,.47},112.7,-.009,.226,114.75},
       {7.24,{.316,9.47,1.06},68.87,.056,.265,71.24},
       {8.16,{.272,5.46,1.522},43.46,.072,.288,45.27},
       {8.76,{.237,3.744,1.657},30.34,.062,.303,32.56},
       {9.20,{.184,2.887,1.723},25.15,.052,.311,26.86},
       {ENTRY,a,20.84,az,el,d},
       // Fly between the banks of powder while the towers draw apart.
       {9.905,{.119,1.948,3.737},31.471,.037,.328,32.83},
       {10.22,{.054,1.623,3.586},22.148,.027,.347,22.75},
       // The spectator finds a seat. A single slow breath over four
       // phrases, with just enough room for the two outside singers.
       {10.74,{.027,1.571,3.487},17.69,.018,.372,16.55},
       {11.84,{-.023,1.593,3.68},16.67,.013,.388,15.22},
       {15.80,{-.065,1.454,3.93},16.21,.015,.388,14.97},
       {20.80,{.026,1.4,3.98},16.03,-.008,.388,14.84},
       {24.64,{.087,1.49,3.89},16.33,-.016,.392,15.11},
       {26.18,{.197,1.56,4.12},16.58,-.012,.399,15.33},
       // Slow rail pass. Follow the front carriage, then look up as
       // the wake of steam uncovers the last digit on the clock tower.
       {27.71,{1.014,1.543,6.93},16.854,.034,.432,14.55},
       {29.10,{1.594,1.459,10.47},14.264,.083,.379,12.42},
       {30.51,{.068,1.357,12.345},11.48,.136,.312,10.146},
       // Continue left with the lit windows for four beats, 32–33.6 s.
       // The camera arcs round the inside of the bend and hands the
       // picture back to the dial a little before the first firework.
       {31.91,{-1.742,1.426,12.147},11.843,.126,.32,10.445},
       {33.162,{-3.733,1.342,12.197},12.696,-.063,.309,11.225},
       {33.658,{-4.098,1.416,11.535},13.771,-.101,.322,11.976},
       {34.381,{-2.125,1.758,6.802},16.441,-.071,.372,14.685},
       {34.986,{-.077,2.229,2.984},18.875,.005,.347,17.048},
       {35.2,{.032,2.49,2.454},19.51,.028,.329,17.728},
       {35.93,{.037,3.734,1.865},23.984,-.012,.273,20.723},
       // Keep a roof of dark sky above the dial until the final shells
       // open. Follow their falling gold down to the singers at sunrise.
       {37.285,{.016,5.098,.951},28.42,-.064,.214,24.26},
       {38.81,{-.068,4.963,1.135},27.473,-.101,.211,23.184},
       {39.976,{-.164,4.56,1.314},25.865,-.081,.224,22.51},
       {40.732,{-.147,3.39,1.937},22.68,-.036,.287,19.59},
       {41.774,{.171,.759,3.924},14.071,.068,.405,13.163},
       // A little heel-to-heel conducting, then one last group answer.
       {42.92,{.144,-.105,4.904},10.346,.122,.465,9.754},
       {44.26,{.084,-.386,6.455},6.385,.045,.507,6.146},
       // Close the distance only once. Keep some room for the baton
       // until the turn, then let the last few inches play under the wave.
       {45.79,{.113,-.454,6.716},5.618,-.097,.492,5.778},
       {47.36,{.058,-.411,6.748},5.226,-.135,.469,5.394},
       {FINALE+.425f,{.016,-.413,6.813},5.004,-.124,.454,5.137},
       {FINALE+1.185f,{-.034,-.458,6.853},4.876,-.103,.444,4.985},
       {FINALE+1.908f,{-.114,-.459,6.914},4.713,-.059,.433,4.759},
       {FINALE+2.982f,{-.158,-.422,6.933},4.423,.042,.449,4.478},
       {FINALE+3.82f,{-.149,-.453,6.971},4.252,.076,.435,4.324},
       {FINALE+4.67f,{-.149,-.467,6.995},4.219,.082,.431,4.291}};
     for(auto& p:k){
         if(p.t<=ENTRY){
             p.aim=miniature(p.aim);
             p.height/=villageScale;
             p.dist/=villageScale;
         }
         p.t-=ORIGIN;
     }
     return k;
   }();
   // Monotone cubic through every channel: no overshoot, no corner in the path.
   auto chan=[&](auto f){
      size_t i=0;while(i+2<keys.size()&&t>=keys[i+1].t)i++;
      auto slope=[&](size_t k){return (f(keys[k+1])-f(keys[k]))/(keys[k+1].t-keys[k].t);};
      auto tangent=[&](size_t k){
         if(k==0||k+1==keys.size())return 0.f;
         float a=slope(k-1),b=slope(k);if(a*b<=0)return 0.f;
         float h0=keys[k].t-keys[k-1].t,h1=keys[k+1].t-keys[k].t,w1=2*h1+h0,w2=h1+2*h0;
         return (w1+w2)/(w1/a+w2/b);
      };
      float d=keys[i+1].t-keys[i].t,u=sat((t-keys[i].t)/d),a=f(keys[i]),b=f(keys[i+1]);
      float u2=u*u,u3=u2*u;
      return a*(2*u3-3*u2+1)+tangent(i)*d*(u3-2*u2+u)+b*(3*u2-2*u3)+tangent(i+1)*d*(u3-u2);
   };
   Cam c;
   c.aim={chan([](const Key&k){return k.aim.x;}),chan([](const Key&k){return k.aim.y;}),chan([](const Key&k){return k.aim.z;})};
   c.height=expf(chan([](const Key&k){return logf(k.height);}));
   c.yaw=chan([](const Key&k){return k.yaw;});c.pitch=chan([](const Key&k){return k.pitch;});
   c.dist=expf(chan([](const Key&k){return logf(k.dist);}));
   return c;
}
// A symmetric average of the camera pose only. It removes the step in
// acceleration at the end of the track without retiming a train, a singer
// or the midnight cue. Use the very same curve for the listener's ears.
Cam camera(){
    float sec=film();
    if(sec>ENTRY && sec<15.8f){
        Cam c=keyCamera(t);
        // A little extra distance behind the glass, released gradually
        // under the first answer. Do not displace the shell crossing.
        float q=.047f*smooth((sec-ENTRY)/1.105f)+.014f*smooth((sec-10.57f)/1.31f);
        float extra=q*(1-smooth((sec-11.55f)/4.25f));
        c.height*=1+extra;
        c.dist*=1+extra;
        return c;
    }
    if(sec<=30 || sec>=36)return keyCamera(t);
    float span=.6f*smooth(min(sec-30,36-sec)/.84f);
    // Normalized (1-x*x)^3. Both the weight and its first two
    // derivatives vanish at either end. Taper the radius, not the picture.
    constexpr int N=36;
    double x=0,y=0,z=0,yaw=0,pitch=0,h=0,d=0,total=0;
    for(int i=1-N;i<N;++i){
        float u=i/float(N);
        Cam a=keyCamera(t+span*u);
        double b=1.-u*u,w=b*b*b;
        x+=w*a.aim.x;y+=w*a.aim.y;z+=w*a.aim.z;
        yaw+=w*a.yaw;pitch+=w*a.pitch;total+=w;
        h+=w*log(double(a.height));d+=w*log(double(a.dist));
    }
    return {{float(x/total),float(y/total),float(z/total)},float(exp(h/total)),
             float(yaw/total),float(pitch/total),float(exp(d/total))};
}
float shutterSpan(int frame)const{
    // Keep round facial marks sharp, especially in the fast pull in from the clock.
    float time=frame/float(fps);
    if(fabsf(time-(FINALE+.03f))<.362f)return .00625f;
    return time>FINALE-1.6f?.00220f:.00315f;
}
int exposures(int frame)const{
    if(width<1080)return 1;
    float a=frame/float(fps);
    // Use one continuous shutter across the dolly. The centre of exposure
    // must not jump back to the start of a frame as a wagon clears the lens.
    if(a>=30.f && a<36.f)return (a>33.53f && a<35.04f)?3:2;
    if(abs(a-(FINALE+.03f))<.315f)return 5;
    for(float v:{9.48f,10.04f,10.57f,28.65f,30.25f,35.82f,
                 40.59f,41.17f,41.67f,43.63f,44.97f,46.37f,47.035f,47.50f,48.44f,49.29f,50.23f,50.85f})
        if(abs(a-v)<.28f)return a>46.4f?3:2;
    return 1;
}
