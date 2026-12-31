// Every solo and tutti is checked against the gestures and the actual
// voice cues. Also test the support of both feet, even for off-camera actors.
#define CHECK_POSES
#define main production_main
#include "midnight.cpp"
#undef main
int main(){
    width=216;height=384;fps=60;
    readMusic();
    Show s;
    const float fpsF=60;
    int nActor[25]{},sing[25]{},sides[2]{};
    float biasLow=90.f,biasHigh=-90.f,sideBias=1e6f,pointRight=1e6f,pointLeft=1e6f;
    int poseCount=0;
    int moving[2]={};
    float lifted[2][25]={};
    float onset[2]={}; int cues=0;
    for(const auto& e:music)if(e.band==9){
        if(cues>1||e.n!=(cues?1:-1))return 34;
        onset[cues++]=e.t+ORIGIN;
    }
    if(cues!=2||fabsf(onset[0]-16.f)>.0001f||fabsf(onset[1]-17.6f)>.0001f)return 35;
    float wave[2][25][42]={};
    float maxHand=0;
    float shortest=1e6f,lowest=1e6f,minLift=1e6f;
    FILE *curve=fopen("build/contact.tsv","w");
    fprintf(curve,"frame\tsingers\tside\tleft_x\tleft_y\tright_x\tright_y\tstar_x\tstar_y\n");
    auto screen=[&](V v){return s.projectWorld(v,Y).p;};
    for(int j=0;j<roundf(endOfShow*fpsF);j++){
        float film=j/fpsF;
        s.seek(film);s.start(s.camera());s.choristers();s.conductor();
        int count=0;float tapeCue=0.f;
        int noteCount=0;
        float firstTime=1e7f;
        for(const auto& h:music){
            if(h.t>s.t+.0001f)break;
            if(h.band>=10 && h.band<35 && s.t<h.t+h.duration)noteCount++;
            if(h.band==7)tapeCue=h.n;
        }
        for(int i=0;i<25;i++){
            auto &actor=s.ensemblePose[i];
            for(int side=0;side<2;side++){
                int k=j-int(roundf(onset[side]*fpsF))+4;
                if(k>=0&&k<42){
                    wave[side][i][k]=s.airUnder[i];
                    lifted[side][i]=max(lifted[side][i],s.airUnder[i]);
                }
            }
            if(!actor.peach.active||actor.lead||actor.count!=2)return 21;
            float a[2];
            V down={-actor.s.x*actor.ex.y,-actor.s.y*actor.ey.y,0};
            for(int k=0;k<2;k++){
                auto &d=actor.peach.base[k];
                if(abs(d.r.x*d.r.y*d.r.z-.47f*.523f*.806f)>.00001f)return 22;
                V q=d.support(down);
                V foot=actor.world(q);
                if(q.y<actor.lo.y+.065f||d.c.z-d.r.z<actor.lo.z+.06f)return 23;
                a[k]=foot.y-max(s.ground(foot.x,foot.z),s.powderTop(foot.x,foot.z));
                for(int h=0;h<=8;h++){
                    V v=mix(q,d.c,h/8.f);
                    if(actor.field(v,actor.broad())>.001f)return 24;
                    if(actor.field(d.c*(h/8.f),actor.broad())>-.04f)return 25;
                }
            }
            float pressure=(min(a[0],a[1])-s.airUnder[i])/actor.s.x;
            biasLow=min(biasLow,pressure);biasHigh=max(biasHigh,pressure);
            if(pressure<-.039f||pressure>-.025f){
                fprintf(stderr,"Support missed at frame %d singer %d pressure %f\n",j,i,pressure);return 26;
            }
            if(s.partVoice(0,i)>.096f){count++;sing[i]++;}
            nActor[i]++;
            poseCount++;
        }
        auto origin=screen(s.traveller.c);
        V left=screen(s.hands[0])-origin,right=screen(s.hands[1])-origin,star=screen(s.batonStar)-origin;
        float unit=s.focal*s.leadRad/origin.z;
        left=left*(1/unit);right=right*(1/unit);star=star*(1/unit);
        if(film>=INTRO&&film<FINALE-1.4f){
            float reach=(s.hands[0]-s.traveller.c).len()/max({s.traveller.s.x,s.traveller.s.y,s.traveller.s.z});
            maxHand=max(maxHand,reach);
            if(reach>1.20f)return 33;
            float lift=right.y-star.y;
            float length=hypotf(star.x-right.x,lift);
            float height=(s.batonStar.y-s.powderTop(s.batonStar.x,s.batonStar.z))/s.leadRad;
            minLift=min(minLift,lift);shortest=min(shortest,length);
            lowest=min(lowest,height);
            if(lift<.10f||length<1.11f||height<.50f){
                fprintf(stderr,"Unreadable baton at frame %d lift %.3f length %.3f height %.3f\n",j,lift,length,height);
                return 32;
            }
        }
        fprintf(curve,"%d\t%d\t%.3f\t%.5f\t%.5f\t%.5f\t%.5f\t%.5f\t%.5f\n",
            j,count,s.cueSide(),left.x,left.y,right.x,right.y,star.x,star.y);
        // The pickup leads a new section by a fraction of a beat.
        if(tapeCue!=0 && fabsf(s.cueSide()-tapeCue)<.02f && noteCount>0){
            auto approach=s.traveller.ez.x*tapeCue;
            sideBias=min(sideBias,approach);
            if(approach<.125f)return 27;
            if(tapeCue<0){
                sides[0]++;
                pointLeft=min(pointLeft,-left.x);
                if(left.x>-.74f||left.y>right.y+.004f)return 28;
            }else{
                sides[1]++;
                pointRight=min(pointRight,star.x);
                if(star.x<1.47f || star.x<right.x+.42f)return 29;
            }
        }
    }
    fclose(curve);
    float delta=0;
    for(int row=0,base=0;row<5;row++){
        int n=3+row;
        for(int i=0;i<n;i++){
            for(int side=0;side<2;side++){
                bool active=lifted[side][base+i]>.08f;
                if(active)moving[side]++;
                if(active!=((2*i-(n-1))*(side?1:-1)>0))return 36;
                if(!active&&lifted[side][base+i]>0.f)return 37;
            }
            for(int k=0;k<42;k++)
                delta=max(delta,abs(wave[0][base+i][k]-wave[1][base+n-1-i][k]));
        }
        base+=n;
    }
    printf("Mirrored entrance: %d left, %d right. Peak trajectory difference %.7f.\n",moving[0],moving[1],delta);
    if(delta>.00001f||moving[0]!=11||moving[1]!=11)return 38;
    printf("Maximum reach of free wrist %.3f of body radius.\n",maxHand);
    printf("Before the turn, minimum projected rod %.3f, tip above grip %.3f, snow clearance %.3f radii.\n",shortest,minLift,lowest);
    printf("%d foot and torso checks. Support %.4f to %.4f radii. Left / right cues %d %d frames.\n",poseCount,biasLow,biasHigh,sides[0],sides[1]);
    printf("Projected reach in radii. Left palm %.3f, right star %.3f. Lean %.4f.\n",pointLeft,pointRight,sideBias);
    if(sides[0]<210||sides[1]<210||*min_element(sing,sing+25)<300)return 30;
    if(*min_element(nActor,nActor+25)!=roundf(endOfShow*fpsF))return 31;
    return 0;
}
