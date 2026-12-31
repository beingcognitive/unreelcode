// Screen-space camera regression. Trace the three middle windows, the edge
// of the foreground pine and the centre of the dial, using the film lens.
#define CHECK_POSES
#define main production_main
#include "midnight.cpp"
#undef main
int main(){
    width=180;height=320;fps=60;
    readMusic();Show s;
    // Projection in the same aspect ratio, expressed in 1080 x 1920 pixels.
    auto screen=[&](V v){
        V q=s.projectWorld(v,Y).p;
        return V{q.x*6,q.y*6,0};
    };
    vector<V> point[5];
    constexpr int start=31*60;
    int end=int(roundf(MIDNIGHT*fps));
    for(int i=start;i<=end;i++){
        s.seek(i/60.f); s.start(s.camera());
        for(int k=0;k<3;++k){
            float a=s.phaseOf(k,s.trainTime());
            point[k].push_back(screen(s.track(a)+V{0,1.545f,.686f}.yaw(a)));
        }
        point[3].push_back(screen({-5.29f,2.521f,16.498f}));
        point[4].push_back(screen({0,6.97f,-3.29f}));
    }
    const char* names[]={"First coach","Middle coach","Last coach","Pine","Clock"};
    for(int k=0;k<5;++k){
        const auto& p=point[k];
        int samples=0,changes=0;
        float top=0,acc=0,jerk=0;
        for(size_t i=3;i<p.size();++i){
            if(p[i].x<0||p[i].x>1080||p[i-1].x<0||p[i-1].x>1080)continue;
            ++samples;
            V v=p[i]-p[i-1],v1=p[i-1]-p[i-2],v2=p[i-2]-p[i-3];
            if(k<3 && v.x>=0)return 10+k;
            if(k==3 && v1.x*v.x<0)++changes;
            top=max(top,v.len());
            acc=max(acc,(v-v1).len());
            jerk=max(jerk,((v-v1)-(v1-v2)).len());
        }
        printf("%s. %d visible pairs, peak px per frame %.2f, second/third differences %.4f / %.4f\n",names[k],samples,top,acc,jerk);
        if(samples<45||jerk>.12f||acc>1.12f)return 20+k;
        if(k==3 && changes!=1)return 31;
        if(k==4 && (fabsf(p.back().x-540)>16||top>5.25f))return 32;
    }
    // At least one central window remains near the middle as the camera rides left.
    for(int i=60;i<=156;i++){
        float gap=1080;
        for(int k=0;k<3;k++)gap=min(gap,fabsf(point[k][i].x-540));
        if(gap>263)return 40;
    }
    // Use fixed marks on the snow to separate camera movement from the
    // hop. Check the real distance and the magnification simultaneously.
    auto level=[&](V anchor,int frame){
        s.seek(frame/60.f);
        s.start(s.camera());
        V p=s.projectWorld(anchor,Y).p;
        return pair<float,float>{(anchor-s.eye).len(),s.focal/p.z};
    };
    V choir={0,.1f,3.8f};
    auto first=level(choir,11*60),second=level(choir,12*60);
    float rise=second.second/first.second-1;
    if(rise<.014f||rise>.021f)return 42;
    for(int i=roundf(ENTRY*60)+1;i<=15.8f*60;i++){
        auto prev=level(choir,i-1),next=level(choir,i);
        if(next.second<=prev.second)return 43;
    }
    printf("Choir magnification at 11-12 s increases %.2f percent. No reverse motion after the glass.\n",100*rise);
    V spot=s.landmark()+Y*.459f;
    auto previous=level(spot,43*60);
    float startDistance=previous.first;
    for(int i=43*60+1;i<int(roundf(CURTAIN*60));i++){
        auto current=level(spot,i);
        if(current.first>=previous.first || current.second<=previous.second)return 44;
        previous=current;
    }
    printf("Continuous approach from 43 s through last frame. Distance %.4f to %.4f.\n",startDistance,previous.first);
    // Check the actual master exposure centroid at the two-second joins.
    width=2160;height=3840;
    for(int i=30*fps-1;i<=36*fps;i++){
        if(s.exposures(i)<2||fabsf(s.shutterSpan(i)-.00315f)>.00001f)return 41;
    }
    printf("All three cars move left. One foreground tree pass. At %.2f s dial x=%.1f, centre x=540.\n",MIDNIGHT,point[4].back().x);
}
