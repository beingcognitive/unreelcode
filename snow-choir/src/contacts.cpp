// Compile and sample the same rig, score and camera as the renderer.
#define CHECK_POSES
#define main production_main
#include "midnight.cpp"
#undef main
int main(){
    width=180;height=320;
    readMusic();
    Show s;
    const float entry=ENTRY;
    int count=int(roundf(60*endOfShow));
    auto distanceAt=[&](float time){
        s.seek(time);s.start(s.camera());
        return (inRoom(s.eye)-centre).len()-radius;
    };
    if(fabsf(distanceAt(entry))>.0005f)return 2;
    size_t singles=0;
    int notes[25]={};
    for(const auto& ev:music)if(ev.band>=10&&ev.band<35){
        int who=ev.band-10;
        int row=who<3?0:who<7?1:who<12?2:who<18?3:4;
        notes[who]++;
        s.t=ev.t+.065f;
        if(s.partVoice(row,who)<.13f)return 3;
        singles++;
    }
    if(*min_element(notes,notes+25)<8)return 4;
    printf("Lens at crystal surface %.4f s. 25 singers in 3, 4, 5, 6, 7. %zu sung syllables and mouth shapes checked.\n",entry,singles);
    int all=0,worst=-1, near=0,listen=0,seatCount=0;
    int grounded=0, swaps=0, lastSide=0;
    float maxLift=0.f;
    int flightFrames=0;
    float minRoundness=2.f,maxAir=0.f;
    float tip=1.f,margin=1.f,pairGap=1e6f,eyeGap=1e6f;
    auto project=[&](V v){return s.projectWorld(v,Y).p;};
    auto gap=[&](V q,float radius){
        float r=s.focal*radius/q.z;
        return min({(q.x-r)/width,(width-q.x-r)/width,(q.y-r)/height,(height-q.y-r)/height});
    };
    const int first=0;
    for(int i=first;i<count;i++){
        float sec=i/60.f;
        float range=distanceAt(sec);
        if(i<roundf(ENTRY*60)&&range<-.0001f)return 5;
        if(i>roundf(ENTRY*60)&&range>.0001f){fprintf(stderr,"Left globe at %.3fs by %.4f\n",sec,range);return 6;}
        fill(s.onScreen,s.onScreen+25,false);
        s.choristers();s.conductor();
        const auto &body=s.traveller;
        if(sec>=FINALE){
            minRoundness=min(minRoundness,body.s.y/body.s.x);
            if(body.bend!=0)return 47;
            if(s.endJump()>.0001f)flightFrames++;
            maxAir=max(maxAir,s.endJump());
        }
        const auto& seat=body.peach;
        // Only the two conducting arms may use the appendage list. The
        // lower silhouette must stay continuous, even at full extension.
        if(!seat.active||body.count!=2)return 9;
        const auto& a=seat.base[0];
        const auto& d=seat.base[1];
        V down={-body.s.x*body.ex.y,-body.s.y*body.ey.y,0};
        float clearance[2];
        for(int k=0;k<2;k++){
            const auto& half=seat.base[k];
            V sole=half.support(down);
            V p=body.world(sole);
            clearance[k]=p.y-s.powderTop(p.x,p.z);
            if(sole.y<body.lo.y+.02f||half.c.z-half.r.z<body.lo.z+.02f)return 10;
            if(half.r.x<.40f||half.r.y<.42f||half.r.z<.71f)return 11;
            if(abs(half.r.x*half.r.y*half.r.z-.47f*.523f*.806f)>.0001f)return 12;
            for(int j=0;j<=20;j++){
                float u=j/20.f;
                if(body.field(half.c*u,body.broad())>-.05f)return 13;
                if(body.field(mix(half.c,sole,u),body.broad())>.0001f)return 14;
                if(body.field(mix(a.c,d.c,u),body.broad())>-.042f)return 15;
            }
        }
        float turn=sat((s.beat-71.39f)/1.61f);
        float height=.49f*4*turn*(1-turn)+s.endJump()+s.danceLift();
        float low=min(clearance[0],clearance[1])-height;
        float bias=clearance[0]-clearance[1];
        float span=d.c.x-a.c.x+a.r.x+d.r.x;
        if(span<1.5f||span>1.88f||a.r.x+d.r.x-(d.c.x-a.c.x)<.073f)return 16;
        if(low<-.051f*Show::leadRad||low>-.023f*Show::leadRad)return 17;
        if(height<.00001f)grounded++;
        if(s.beat<71.39f){
            // Count completed changes of support. Ignore tiny variations
            // around the instant both sides share the load.
            int side=bias>.034f?1:bias<-.034f?-1:0;
            if(side){
                if(lastSide&&lastSide!=side)swaps++;
                lastSide=side;
            }
            maxLift=max(maxLift,fabsf(bias));
        }
        if(i==int(60*FINALE)){
            printf("Turn frame %d. Continuous base spans %.3f radii. Clearance %.3f, %.3f.\n",
                   i-first,span,clearance[0],clearance[1]);
        }
        V c=project(body.c),b=project(s.batonStar);
        margin=min(margin,gap(c,s.traveller.s.x*1.39f));
        if(gap(b,.117f)<tip){tip=gap(b,.117f);worst=i;}
        if(abs((s.batonStar-s.batonGrip).len()-1.366f*s.leadRad)>.00001f)return 7;
        // Project both the rod and the circumscribed star disc. A sign
        // change would let part of the baton cover an open pupil.
        V grip=project(s.batonGrip),axis=b-grip;
        axis.z=0;
        const float starR=s.leadRad*.255f*s.focal/b.z;
        const float shaftR=s.leadRad*.047f*s.focal/min(grip.z,b.z);
        for(const auto& eye:s.dots){
            if(eye.p.z+.02f<min(grip.z,b.z))continue;
            V delta=eye.p-grip;
            V d=delta-axis*sat(delta.dot(axis)/max(.001f,axis.dot(axis)));
            float offStar=hypotf(eye.p.x-b.x,eye.p.y-b.y)-starR;
            float offShaft=hypotf(d.x,d.y)-shaftR;
            float diff=min(offStar,offShaft)/eye.r-1.f;
            if(diff<0.f){
                fprintf(stderr,"Baton covers pupil. Frame %d, singer %d, side %d.\n",i,eye.who,eye.side);
                return 19;
            }
            eyeGap=min(eyeGap,diff);
        }
        int n=0;
        for(int j=0;j<25;j++)if(s.onScreen[j]){
            V face=project(s.faces[j]);
            const auto& m=s.ensemblePose[j];
            if(gap(face,m.s.x*.61f)>.001f)n++;
            for(int k=0;k<j;k++)if(s.onScreen[k]){
                const auto& u=s.ensemblePose[k];
                pairGap=min(pairGap,(m.c-u.c).len()/(m.s.x+u.s.x));
            }
            if(sec>ENTRY&&abs(b.x-face.x)<.38f*m.s.x*s.focal/face.z&&abs(b.y-face.y)<.32f*m.s.x*s.focal/face.z){
                near++;
                if(getenv("TRACE"))fprintf(stderr,"star %d singer %d\n",i,j);
            }
        }
        if(n==25)all++;
        if(sec>=11.8f&&sec<26.2f){listen++;seatCount+=n==25;}
        if(sec>=FINALE-1.4f && s.batonStar.y<s.powderTop(s.batonStar.x,s.batonStar.z)+.12f)return 27;
    }
    printf("Continuous body in %d poses. %d on snow, %d transfers, max difference %.3f radii.\n",
           count-first,grounded,swaps,maxLift/Show::leadRad);
    if(grounded<count-first-100||swaps<12||maxLift<.13f*Show::leadRad)return 18;
    printf("%d frames, %d contain all 25 face centres and contours within the view.\n",count-first,all);
    printf("Margin for conductor %.2f%%, star %.2f%% at f%d. Smallest centre separation %.3f diameters. Star near a face in %d samples.\n",100*margin,100*tip,worst,pairGap,near);
    printf("All faces in the listening shot %d of %d.\n",seatCount,listen);
    if(eyeGap>1e5f||seatCount!=listen)return 20;
    printf("Pupils clear of star and shaft. Minimum space %.3f eye radii.\n",eyeGap);
    printf("Hop airborne for %d frames, height %.3f. Minimum solo aspect %.3f.\n",flightFrames,maxAir,minRoundness);
    if(flightFrames<28||flightFrames>30||maxAir<.247f||minRoundness<.87f)return 48;
    if(margin<.02f||tip<0.f||pairGap<.70f||(all<count/3)||near>0)return 8;
    return 0;
}
