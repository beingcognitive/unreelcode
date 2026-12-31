// JOY expressions. The smile follows the skin. Open eyes are circular
// stamps anchored to that same skin, including during squash and stretch.
enum Mood{QUIET,GRIN,LAUGH,SQUEEZE,OH,SOFT_SMILE};
void inkFace(const Puff& body,float gaze,float pitch,
             Mood mood,float voice=0.f,float blink=0.f,bool soloist=false,int actor=25){
    // The shutter can cover both sides of a blink. Keep the chosen
    // expression through the exposure, while the pose keeps moving.
    if(extraExposure){
        mood=Mood(rememberedMood[actor]);blink=rememberedBlink[actor];
    }else{
        rememberedMood[actor]=mood;rememberedBlink[actor]=blink;
    }
    // Two bareheaded choristers in diagonally opposite sections.
    const bool spectacles=!soloist&&(actor==5||actor==13);
    const int plumInk=0x4c2c37;
    const int blush=soloist?0xf67a96:0xff9899;
    const V front=V{0,sinf(pitch),cosf(pitch)}.yaw(gaze);
    const V horizontal=X.yaw(gaze);
    const V vertical=front.cross(horizontal);
    constexpr float layer=1.006f;
    auto paint=[&](float x,float y){
        V d=(front+horizontal*x+vertical*y).unit();
        V n=body.basis(V{d.x/body.s.x,d.y/body.s.y,d.z/body.s.z}.unit());
        return proj(body.c+body.at(d)*layer,n);
    };
    auto spot=[&](float x,float y,float w,float h,int col){
#ifdef CHECK_POSES
        return;
#endif
        grid(24,3,[&](float angle,int i){
            return paint(x+w*cosf(angle)*(i/3.f),y+h*sinf(angle)*(i/3.f));
        },col,col==blush?BLUSH:VELVET);
    };
    auto stroke=[&](auto curve,float r,int n){
#ifdef CHECK_POSES
        return;
#endif
        Vertex p{},q{};
        for(int i=0;i<=n;i++){
           float t=i/(float)n;
           V a=curve(t),d=(curve(t+.001f)-curve(t-.001f)).unit();
           V side={-d.y*r,d.x*r,0};
           auto l=paint(a.x+side.x,a.y+side.y),h=paint(a.x-side.x,a.y-side.y);
           if(i){tri(p,q,l,rgb(plumInk),VELVET);tri(l,q,h,rgb(plumInk),VELVET);}
           if(!i||i==n)spot(a.x,a.y,r,r,plumInk);
           p=l;q=h;
        }
    };
    auto line=[&](float x,float y,float u,float v,float r){
        auto pt=[&](float s){return mix(V{x,y,0},V{u,v,0},s);};
        stroke(pt,r,10);
    };
    // Both eyes use one scale, independent of the nonuniform body stretch.
    const float scale=cbrtf(body.s.x*body.s.y*body.s.z);
    const float eyeZ=.5f*(paint(.394f,.122f).p.z+paint(-.394f,.122f).p.z);
    const float eyeRadius=scale*focal/max(.12f,eyeZ)*(soloist?.107f:spectacles?.089f:.097f);
    float reach=soloist?.392f:.397f;
    float fat=soloist?1.f:.846f;
    enum Eye{DOT,ARC,FOLD,PEAK,LID};
    const Eye expression=mood==SQUEEZE?FOLD:mood==GRIN?PEAK:
                         mood==LAUGH||mood==SOFT_SMILE?ARC:blink>.51f?LID:DOT;
    for(int s:{-1,1}){
       float x=s*reach,y=.122f;
       spot((spectacles?.759f:.675f)*s,spectacles?-.167f:-.088f,(soloist?.184f:.179f),soloist?.14f:.122f,blush);
       if(expression==FOLD){
          for(int k:{-1,1})line(x-s*.083f,y-.012f,x+s*.092f,y+k*.104f,.046f*fat);
       }else if(expression==PEAK){
          for(int k:{-1,1})line(x,y+.094f,x+.147f*k,y-.054f,.068f*fat);
       }else if(expression==ARC){
          auto arc=[&](float f){return V{x+.138f*cosf(PI*f),y-.034f+.127f*sinf(PI*f),0};};
          stroke(arc,.062f*fat,16);
       }else if(expression==LID){
          // A closed lid is a brief smiling stroke. No transitional ellipses.
          stroke([&](float k){
              float u=k*2.f-1;
              return V{x+.114f*u,y-.017f+.046f*(1-u*u),0};
          },.041f*fat,12);
       }else{
          pupil(paint(x,y),scale,eyeRadius,actor,s);
       }
    }
#ifndef CHECK_POSES
    if(spectacles){
        // Fine, satin-brass frames, with an open centre over each dot.
        // The curved bridge rests on the dough, both short temples turn back.
        const int alloy=0x885638;
        float scaleWire=.0196f*scale;
        auto point=[&](float x,float y,float dz=0.f){
            float z=1.034f-.226f*x*x-.12f*y*y+dz;
            return body.world(horizontal*x+vertical*y+front*z);
        };
        auto wire=[&](V a,V b){tube(a,b,scaleWire,alloy,VELVET,false);};
        for(float side:{-1.f,1.f}){
            V prev;
            for(int j=0;j<=58;j++){
                float angle=tau*j/58.f;
                V m=point(side*(.367f+.239f*cosf(angle)),.141f+.224f*sinf(angle));
                if(j)wire(prev,m);
                prev=m;
            }
            V a=point(side*.605f,.157f);
            V b=point(side*.720f,.177f,-.056f);
            V c=point(side*.77f,.149f,-.379f);
            wire(a,b);wire(b,c);
            ball(a,scaleWire*1.29f,0xb17e54,VELVET);
        }
        V prev;
        for(int k=0;k<=20;k++){
            float f=2.f*k/20-1.f;
            V n=point(.130f*f,.15f+.034f*(1-f*f),.003f);
            if(k)wire(prev,n);
            prev=n;
        }
    }
#endif
    if(mood==SQUEEZE){
        line(-.114,-.228,.114,-.228,.039);
    }else if(mood==OH||voice>.096f){
        // Draw only the contour. The dough itself remains visible through it.
        float a=max(voice,mood==OH?.517f:0.f);
        float span=.176f+.078f*a+(mood==GRIN?.04f:0.f);
        float start=-.194f+.077f*a-(spectacles?.056f:0.f);
        float depth=.112f+.164f*a;
        auto mouth=[&](float x){
            float u=x*2.f-1.f;
            return V{span*u,start-depth*(1-u*u),0};
        };
        stroke(mouth,.046f,22);
        line(-span,start,span,start,.043f);
    }else if(mood==LAUGH){
        float top=spectacles?-.155f:-.093f;
        auto smile=[&](float t){return V{-.337f+.674f*t,top-.339f*sinf(PI*t),0};};
        stroke(smile,.056f,26);
        line(-.334,top,.334,top,.054);
    }else{
        float a=(mood==GRIN?.26f:.172f),h=mood==GRIN?.132f:.078f;
        auto grin=[&](float t){return V{a*(2*t-1),-.169f-h*(1-sq(2*t-1)),0};};
        stroke(grin,(soloist?.076f:.062f),16);
    }
}
