// Five alternating rows grow naturally up a snowy hill.
static constexpr int NCHOIR=25;
float ground(float x,float z)const{
    // The slope and the apron share a tangent at the foreground. Let
    // the risers feather into the snow instead of cutting across it.
    float base=powderTop(x,z);
    float rows=(5.026f+.067f*x*x-z)/.923f;
    float k=floorf(rows),u=rows-k;
    // Broad soft shelves sculpted in snow, almost level under each pair of feet.
    float rise=max(0.f,min(4.51f,k+.20f*u+.80f*smooth((u-.24f)/.52f)));
    float width=1-smooth((abs(x)-4.39f)/2.29f);
    float bank=(.516f*rise+.048f)*width*smooth((z+4.1f)/2.83f)*smooth((6.86f-z)/1.70f);
    return base+bank-.006f;
}
void slope(){
    moonlit=true;
    const int n=126,m=156;
    Vertex slice[2][n+1];
    for(int i=0;i<=m;i++){
        float z=-4.2f+11.32f*i/m;
        int line=i%2,last=1-line;
        for(int j=0;j<=n;j++){
            float x=-6.83f+13.66f*j/n;
            V normal={ground(x-.04f,z)-ground(x+.04f,z),.08f,ground(x,z-.04f)-ground(x,z+.04f)};
            V p={x,ground(x,z),z};
            slice[line][j]=proj(p,normal.unit());
            if(i&&j){
               auto a=slice[last][j-1],b=slice[line][j-1],c=slice[line][j],d=slice[last][j];
               tri(a,b,c,rgb(0xc9def9),POWDER);tri(a,c,d,rgb(0xc9def9),POWDER);
            }
        }
    }
    moonlit=false;
}
V spotFor(int row,int k)const{
   float x=(k-(2+row)*.5f)*(1.238f-.009f*row)+.049f*sinf(row*2.122f-k*3.441f);
   float z=5.026f-row*.923f+.067f*x*x+.047f*sinf(row*.713f+k*1.742f);
   return {x,ground(x,z),z};
}
float partVoice(int row,int index,float offset=0){
    float v=0;
    // Each envelope belongs to one individual note in the sound track.
    for(const Hit& a:music){
        if(a.t>t+.05f)break;
        if(a.band!=10+index)continue;
        float dt=t+offset-a.t;
        if(dt<-.05f||dt>a.duration+.026f)continue;
        float breath=smooth((dt+.044f)/.089f)*smooth((a.duration+.021f-dt)/.104f);
        float vowel=.65f+.255f*bump((dt-.072f)/.126f)+.061f*sinf(index*2.723f);
        v=max(v,breath*vowel);
    }
    return v;
}
void choristers(){
   const int palette[]={0xfff3df,0xbfdde3,0xffd8af,0xdacff1,0xc4e2d3,0xffd0c2,0xf5e6c8};
   const int paint[25]={1,0,2, 5,4,3,0, 0,3,2,1,5, 4,2,1,0,6,3, 2,1,0,5,4,3,0};
   for(int row=0,id=0;row<5;row++)for(int k=0;k<3+row;k++,id++){
       V p=spotFor(row,k);
       int tone=paint[id];
       bool inView=visible(p+Y*.55f,1.09f);
#ifndef CHECK_POSES
       if(!inView)continue;
#endif
       // The back rows settle as the last chord fades.
       float hold=smooth((film()-FINALE-3.24f)/.78f);
       float f=t/BEAT,stagger=.13f*row+.093f*p.x;
       float note=partVoice(row,id);
       float energy=.19f+.81f*smooth((film()-INTRO+.17f)/.4f);
       energy*=1-.91f*hold;
       float swing=sinf(.5f*PI*(f-stagger)+.04f)*energy;
       float pickup=cueSide();
       float own=pickup*p.x;
       float active=smooth((own+.06f)/.61f);
       float listening=smooth((-own+.06f)/.64f);
       float participation=1.f-.62f*listening;
       float beatIn=f-floorf(f);
       float spring=bump((beatIn-.24f)/.204f)+bump((beatIn+.76f)/.204f);
       float pop=0;
       // Four ensemble lifts, plus a separate left/right answer on the
       // two solo entrances. Handle both sides with one trajectory.
       for(float cue:{ENTRY,ENTRY+24.f*BEAT,MIDNIGHT-16.f*BEAT,MIDNIGHT}){
           float u=sat(((film()-cue)/BEAT-.063f*row+.15f)/1.17f);
           pop+=4*u*(1-u);
       }
       pop*=participation*energy;
       for(const auto& a:music){
           if(a.t>t+.15f*BEAT)break;
           if(a.band!=9||a.n*(2*k-(2+row))<=0)continue;
           // Seating index, not the hand-placed X coordinate. Leave the
           // three centre singers grounded. Each row follows by 25.2 ms.
           float u=sat((t-a.t+(.15f-.063f*row)*BEAT)/a.duration);
           pop+=4*u*(1-u)*energy;
       }
       spring*=participation*energy;
       float base=(id==1?.595f:.554f+.002f*row)*(.949f+.093f*rnd(id+379));
       float sz=base*(.979f-.038f*spring+.079f*note+.064f*pop+.018f*active);
       float r=base*sqrtf(base/sz);
       float sway=.046f*swing+.045f*pickup*listening;
       // A tiny, silent response to the leader's travelling step. The
       // front centre tries to hold a smile, its neighbour catches it.
       float u=poseTime()+ORIGIN-(id==1?45.075f:45.655f);
       float grin=(id==1||id==0)?smooth(u/.124f)*(1-smooth((u-.454f)/.23f)):0.f;
       float laugh=grin*sq(sinf(PI*(u+.064f)/.249f));
       float jump=.088f*pop+.033f*laugh;
       float roll=-.063f*swing+.038f*sinf(f*PI*.57f+id*2.01f)+.107f*(rnd(77+id)-.5f)-.101f*pickup*listening;
       float yaw=-.066f*p.x+.028f*swing+.082f*pickup*listening+.093f*(rnd(520+id)-.5f);
       roll+=.123f*grin*(id?1.f:-1.f);
       yaw+=.11f*grin*(id?-1.f:1.f);
       V c=p+V{sway,sz*.958f+jump,0};
       Puff body(c,{r,sz,.922f*r},roll,yaw);
       // Body-centred volumes flatten as they take the weight. The step
       // travels down the rows with a short delay from the conductor.
       V soles[2];
       body.plant(f-stagger-.069f*row-.018f*k,
                  energy*participation*(.44f+.21f*note+.14f*pop),note,0.f,roll,soles);
       auto floorY=[&](V q){return max(ground(q.x,q.z),powderTop(q.x,q.z));};
       auto floorAt=[&](V q){V v=body.world(q);return floorY(v)-v.y;};
       float held=-Puff::join(-floorAt(soles[0]),-floorAt(soles[1]),.022f*r);
       body.c.y+=held+jump-r*(.03f+.008f*spring);
       for(auto v:soles){
           V at=body.world(v);
           footprints.push_back({at+Y*(r*.045f)+Z*(r*.119f),r*.706f,.538f});
       }
       for(int side:{-1,1}){
          float lift=.089f*spring+.223f*note+.38f*pop+.127f*side*sinf(.5f*PI*f+id*.327f)*(1-hold);
          V root={side*.577f,-.23f+.08f*lift,.553f};
          V tip={side*(.821f+.091f*lift),-.511f+.61f*lift,.731f+.058f*note};
          body.mitten(body.world(root),body.world(tip),side);
       }
       shadows.push_back({p+V{.049f,0,.053f},r*1.66f,.68f-.31f*pop});
#ifdef CHECK_POSES
       ensemblePose[id]=body;
       onScreen[id]=inView;
       airUnder[id]=jump;
       float gaze=-.033f*p.x;
       float pitch=.051f+max(0.f,asinf(back.y)-.155f)*.61f;
       faces[id]=body.world(V{0,sinf(pitch),cosf(pitch)}.yaw(gaze));
#else
       skinMesh(body,palette[tone]);
       winterWear(body,id,roll,yaw);
#endif
       // Choose the eye state once for all temporal samples of this frame.
       // A blink must never expose a dot and an eyelid at the same time.
       float first=poseTime();
       float blink=bump(sinf(first*1.34f+id*1.73f)/.069f);
       float faceNote=partVoice(row,id,first-t);
       Mood m=QUIET;
       if(faceNote>.28f&&((int(first/BEAT*.25f)+id*3)%7+7)%7<3)m=id%3?LAUGH:GRIN;
       if(pop>.44f&&faceNote>.27f)m=LAUGH;
       if(grin>.21f)m=id==1?GRIN:LAUGH;
       inkFace(body,-.033f*p.x,.051f+max(0.f,asinf(back.y)-.155f)*.61f,m,note,blink,false,id);
   }
}
