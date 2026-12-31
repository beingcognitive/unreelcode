// The camera is the listener. Get the positions from the actual shot and
// performers instead of reimplementing the splines in the audio renderer.
#define CHECK_POSES
#define main production_main
#include "midnight.cpp"
#undef main
int main(){
    width=108;height=192;fps=60;
    readMusic();
    if(music.empty())return 2;
    Show s;
    // Project each actual shell back to the listener. The delay and
    // radius are shared with the camera so a moving lens hears the
    // same attack that it sees.
    ofstream log("build/salvo.tsv");
    for(int i=0;i<s.nBursts;++i){
        const auto& p=s.salvo[i];
        log<<i<<'\t'<<p.delay<<'\t'<<p.spread<<'\n';
    }
    log.close();
    for(int frame=0;frame<=int(roundf(CURTAIN*fps));frame++){
        s.seek(frame/float(fps));
        const Cam c=s.camera();
        s.start(c);
        s.choristers();s.conductor();
        auto point=[&](V source){
            V p=source-s.eye;
            // Metres are unspecified for this toy. Keep model coordinates.
            // X is right, Y up, Z forward. The eye basis includes lens pitch.
            printf(" %.8g %.8g %.8g",p.dot(s.right),p.dot(s.up),-p.dot(s.back));
        };
        printf("%d %.9g",frame,s.focal/height);
        for(int i=0;i<25;i++)point(s.faces[i]);
        point(s.traveller.world(V{0,.03f,1}));  // 25, soloist
        float angle=s.phaseOf(-1,s.trainTime());
        V steam=s.flue(angle), wheels=s.track(angle)+Y*.406f;
        point(steam);                           // 26, opening of flue
        point(wheels);                          // 27, front axle
        point(s.track(s.phaseOf(1,s.trainTime()))+Y*.392f); // 28, carriages
        V bounce=inRoom(steam);
        bounce.y=2*tableY-bounce.y;
        point(miniature(bounce));               // 29, image in the tabletop
        V dial={0,6.97f,-3.29f};
        point(dial);                            // 30, clock
        for(float side:{-1.f,1.f})point(dial+V{1.31f*side,1.49f,-.13f});
        for(int j=0;j<s.nBursts;j++)point(s.burstPoint(j));
        putchar('\n');
    }
}
