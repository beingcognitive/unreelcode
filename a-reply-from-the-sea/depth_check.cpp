// Regression check for through(): put a virtual particle on either side of
// rendered surfaces at specific instants, independently of the emitted motes.
#include <cassert>
#include "film.h"
int main(){
    Rng g{931};for(float &x:lut)x=g.s();
    // Track the center at frame cadence in the incoming camera, including
    // the first frames after the wrap. Units are fractions of image height.
    for(float at:sendBack)assert(sceneTime(at)==at);
    assert(sceneTime(64.f)==60.f);
    auto incoming=[](int frame){return sceneTime(64.f+frame/30.f)-60;};
    auto poseClock=[&](int frame){return incoming(frame)-jellyLag(64.f+frame/30.f);};
    // Check the actual edge of the bell in both versions, including
    // subpixel reveal at the bottom of a portrait frame.
    for(int k=1719;k<=1726;k++){
        float old=k/30.f,later=(k+30)/30.f;
        // V15 held one second of lag throughout this interval.
        Camera a(540,960,sceneTime(old)-60,sceneTime(old)-sceneTime(old-1));
        Camera b(540,960,sceneTime(later)-60,jellyLag(later));
        a.medusa(a.t-a.lag);b.medusa(b.t-b.lag);
        int oldArea=0,newArea=0;
        for(int i=0;i<a.w*a.h;i++){
            oldArea+=a.hits[i].id==1;
            newArea+=b.hits[i].id==1;
        }
        assert(oldArea==newArea);
        assert((newArea>0)==(k>=1722));
    }
    printf("First bell at frame 1752 (58.40 s), exactly 30 frames after V15.\n");
    // Sample the leading silhouette independently of the shader's fit.
    // Both contacts must precede restoration of the trailing filaments.
    for(float sec:{59.8f,60.35f,61.4f,61.95f,63.69f}){
        float t=sceneTime(sec)-60;
        Camera c(360,640,t,jellyLag(sec));
        c.medusa(t-c.lag);
        int k=0;
        while(k<c.w*c.h && c.hits[k].id!=1)++k;
        assert(k<c.w*c.h);
        V top{(k%c.w-.5f*c.w)/c.h,.5f-(k/c.w)/float(c.h),c.hits[k].z};
        Unveil m(t,c.cx,c.cy,c.jr);
        m.crest(top);
        assert((m.wake>0)==(sec>60));
        assert((m.charge>0)==(sec>61.6f));
        if(sec<61.5f)assert(m.finish(top)==0);
        if(sec>63.6f)assert(!m.on && m.finish(top-V{0,.65f,0})==1);
        printf("crest at %.2f s  silver %.3f  amber %.3f\n",sec,m.wake,m.charge);
    }
    // The light floats clear of the tip, then meets it before the blink.
    for(float t:{36.5f,37.75f,39.7f,40.6f,41.5f,41.72f}){
        Pose pose(t);
        V tip=pose.skull({0,.514f,.002f});
        V gap=pose.emberPosition()-tip;
        if(t<41)assert(gap.y>.012f);
        else assert(gap.len()<.00001f);
    }
    float peakSpeed=0;
    for(int k=-224;k<5;k++){
        float delta=(incoming(k+1)-incoming(k))*30;
        assert(delta>.285f && delta<1.001f);
        if(k>=-1)assert(delta>.998f);
        float dy=Camera::bellPosition(poseClock(k+1)).y-Camera::bellPosition(poseClock(k)).y;
        assert(dy>=0);
        peakSpeed=max(peakSpeed,dy*30);
    }
    printf("maximum return speed %.3f heights per second\n",peakSpeed);
    assert(peakSpeed<.22f);
    // A single refracted direction should have one intensity profile,
    // independent of the distance from the interface.
    SunShafts shafts;
    shafts.build(15.4f);
    for(int i=-60;i<=60;i++){
        float direction=i*.007f;
        for(float drop:{.21f,.46f,.83f,1.33f}){
            float x=direction*(.96f*drop+.02f);
            float d=SunShafts::direction(x,drop);
            assert(abs(d-direction)<1e-6f);
            assert(abs(shafts.sample(d)-shafts.sample(direction))<.0005f);
        }
    }
    SunShafts next;
    next.build(15.9f);
    float motion=0;
    for(int i=0;i<SunShafts::N;i++){
        assert(isfinite(shafts.light[i]) && shafts.light[i]>0);
        motion+=abs(next.light[i]-shafts.light[i]);
    }
    assert(motion/SunShafts::N>.01f);
    printf("121 straight shafts at four distances, moving focus verified.\n");
    // Undo projection. Every orbit must remain in one thin volume
    // perpendicular to the same axis and circulate in one direction.
    static_assert(CirclingShoal::count==1660);
    for(int k=720;k<=1032;k++){
        float t=k/30.f;
        CirclingShoal s(t);
        if(t>=26 && t<=30){
            V target=fall(t);
            assert(abs(target.x-s.center.x)+abs(target.y-s.center.y)<1e-6f);
        }
        for(int i=0;i<CirclingShoal::count;i++){
            auto fish=s.fish(i,t);
            assert(fish.span>0 && isfinite(fish.span) && isfinite(fish.axis));
            assert(fish.alpha>=0 && fish.alpha<=1);
            V offset=fish.q-s.center;
            float kInv=1/s.perspective(fish.q.z);
            V local=V{offset.x*kInv,offset.y*kInv,offset.z}.xy(-s.bank).yz(-s.incline);
            assert(abs(local.z)<.059f);
            assert(offset.x*sinf(fish.axis)-offset.y*cosf(fish.axis)>0);
        }
    }
    printf("Single orbit axis and direction checked for 1660 fish on 313 frames.\n");
    // Check the projected direction and scale on either side of the school.
    for(float at:{24.6f,25.5f,26.4f,28.f,31.f}){
        CirclingShoal s(at);
        V near=s.project(.2f,-pi/2,0),far=s.project(.2f,pi/2,0);
        assert(near.z<s.center.z && s.center.z<far.z && near.y<far.y);
        assert(s.project(.2f,-pi/2+.03f,0).x>near.x);
        assert(s.project(.2f, pi/2+.03f,0).x<far.x);
        assert((s.center-near).len()>(far-s.center).len());
    }
    // During the move into the eye, the bell rises past the snout.
    // Check the actual projected meshes, including the interval between stills.
    float lastY=0;
    for(int k=600;k<=642;k++){
        Camera s(270,480,k/30.f);
        s.waterColumn();s.paint();
        if(k>600)assert(s.cy>lastY);
        lastY=s.cy;
        int visible=0;
        for(int i=0;i<s.w*s.h;i++){
            if(!s.hits[i].id && s.innerZ[i]>=9)continue;
            ++visible;
            assert(s.solidZ[i]>=9);
        }
        if(k<=627)assert(visible>0);
        if(k>=640)assert(visible==0);
    }
    printf("Encounter checked on 43 successive frames.\n");
    // Each wave keeps its launch orientation, even when the bell turns.
    for(float at:calls){
        float ratio=cosf(Camera::callIncline(at));
        printf("call %.2fs   bank %.2f deg   axis ratio %.3f\n",
               at, Camera::bellBank(at)*180/pi,ratio);
        assert(ratio>=.45f && ratio<.65f);
    }
    assert(abs(cosf(Camera::callIncline(11.f))-.486f)<.003f);
    for(float t:{-2.45f,-1.65f,-.76f,-.033333f,0.f,.38f,1.74f,2.12f,8.28f,8.7f,9.92f,10.53f,11.42f,362.f/30,13.1f,14.17f,15.88f,16.4f,17.42f,19.1f,19.3f,21.96f,22.46f,23.02f,41.5f,46.6f,49.2f,54.1f,54.90f,55.f,sendBack[1],56.4f,56.62f,57.97f,58.47f}){
        Camera s(540,960,t);s.waterColumn();s.paint();
        // The returning bell and the departing turtle use separate grids.
        if(t<-.34f){
            assert(s.wire.size()==s.hits.size());
            int lines=0;
            for(int i=0;i<s.w*s.h;i++)
                if(s.hits[i].id==1 && s.wire[i]>.5f)++lines;
            assert(lines>100);
        }else if(t>Unveil::departureStart){
            assert(s.wire.size()==s.hits.size());
            int shell=0,flippers=0;
            for(int i=0;i<s.w*s.h;i++)if(s.wire[i]>.35f){
                if(s.hits[i].id==10)++shell;
                if(s.hits[i].id==12)++flippers;
            }
            assert(shell>20 && flippers>10);
            Unveil::Departure reply(t);
            Pose pose(t);
            float coverage=0;
            int total=0;
            for(int k=0;k<s.w*s.h;k++)if(s.hits[k].id){
                float x=(k%s.w-s.w*.5f)/s.h;
                float y=.5f-(k/s.w)/float(s.h);
                ++total;
                coverage+=reply.coverage((V{x,y,0}-pose.center)*(1.f/pose.zoom));
            }
            assert(total>0);
            float revealed=coverage/total;
            printf("turtle %.2f  mesh %.3f\n",t,revealed);
            if(t<54.95f)assert(revealed<.012f);
            if(t==55.f)assert(revealed>0 && revealed<.05f);
            if(t==sendBack[1]){
                assert(revealed>.35f && revealed<.58f);
                assert(reply.coverage({0,.14f,0})==0 && reply.coverage({0,-.14f,0})==1);
                assert(reply.distance({.19f,0,0})<reply.distance({-.19f,0,0}));
            }
            if(t>=56.4f)assert(revealed>.98f);
        }else assert(s.wire.empty());
        // Replay both signals over the finished linear frame. Neither the
        // bright crest nor its halo may add energy on any animal surface.
        auto reference=s.p;
        s.signals();
        if(t>=21.96f && t<=22.46f){
            V eye=s.screen(s.pupil),lid=s.screen(s.lowerLid);
            assert(lid.y-eye.y>9);
            Camera alone(s.w,s.h,t);alone.waterColumn();alone.leviathan();
            assert(alone.hits[int(eye.y)*s.w+int(eye.x)].id==5);
        }
        int solids=0,arms=0,bells=0,lit=0;
        for(int i=0;i<s.w*s.h;++i){
            float body=s.solidZ.empty()?10.f:s.solidZ[i];
            float nearest=body;
            if(s.bellVisible){
                if(s.hits[i].id){
                    ++bells;
                    nearest=min(nearest,s.hits[i].z);
                    assert(s.through(i,s.hits[i].z+.03f,.001f)<.14f);
                }
                if(s.innerZ[i]<9){
                    ++arms;
                    nearest=min(nearest,s.innerZ[i]);
                    assert(s.through(i,s.innerZ[i]+.03f,.001f)<.16f);
                }
            }
            if(body<9){
                ++solids;
                assert(s.through(i,body+.04f,.001f)<=1-s.bodyOpacity+.0001f);
            }
            float delta=(s.p[i]-reference[i]).len();
            if(nearest<9){
                assert(s.through(i,nearest-.04f,.001f)>.999f);
                assert(s.behindAnimals(i)==0);
                assert(delta==0);
            }
            if(delta>.0001f)++lit;
        }
        if(t<20)assert(arms>0&&bells>0&&lit>0);
        if(t>14)assert(solids>0);
        if(t>=19)assert(s.bodyOpacity>.999f);
        if(t>=54.9f)assert(lit>0);
        if(t>=46&&t<58.3f)assert(!s.wakeField().empty());
        if(t<44)assert(s.wakeField().empty());
        printf("%5.2fs   body %d   bell %d   oral arms + core %d\n",t,solids,bells,arms);
    }
}
