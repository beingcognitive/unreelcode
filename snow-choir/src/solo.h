static constexpr float leadRad=.433f;
V landmark()const{return {0,powderTop(0,7.127f),7.127f};}
// Each phrase has a moving centre of gravity. The torso finds the next
// section, the free hand asks for an entrance, and the right hand keeps time.
float ensembleDrive()const{
    float v=0.f;
    for(const auto& a:music){
        if(a.t>t+.23f)break;
        if(a.band==8)v+=(a.n/25.f-v)*smooth((t-a.t+.23f)/.39f);
    }
    return v;
}
float liftAt(float sec,float cue,float duration,float amount)const{
    float phase=sat((sec-cue+.035f)/duration);
    return 4*amount*phase*(1-phase);
}
float danceLift()const{
    return liftAt(film(),MIDNIGHT,.252f,.115f)+liftAt(film(),44.80f,.221f,.106f);
}
float endJump()const{
    return liftAt(film(),FINALE+2.319f,.482f,.248f);
}
void conduct(V anchor,float r,float yaw,float arrival,float finale,float hop){
   float q=t/BEAT;
   const float fromTurn=film()-FINALE;
   float epilogue=fromTurn-.4f;
   float warm=smooth((epilogue-.28f)/.66f);
   float hello=warm*(1-smooth((epilogue-1.64f)/.405f));
   float wavePhase=(epilogue-.062f)*tau*1.87f;
   float calm=smooth((epilogue-2.144f)/.676f);
   // Keep the crown round. The final hop lands on both soft feet.
   const float touch=fromTurn-2.766f;
   const float compression=smooth(touch/.053f)*(1-smooth((touch-.053f)/.109f));
   const float recovery=bump((touch-.195f)/.079f);
   float drive=(1-finale)*(.19f+.81f*smooth((film()-INTRO+.37f)/.46f));
   const float cue=cueSide();
   float left=max(0.f,-cue),rightCue=max(0.f,cue);
   float welcome=smooth((beat-74.45f)/.78f);
   float sign=sinf(PI*(q-.14f));
   float wave=cosf(PI*(q-.135f));
   float sway=sinf(.5f*PI*(q-.16f));
   float up=.5f-.5f*cosf(tau*(q-.082f));
   float push=bump((q-floorf(q)-.122f)/.113f);
   float accent=syllable(6);
   // The wrist traces smaller arcs over the distant opening and the
   // soft railway interlude, then turns a little wider on the close-up.
   float sec=film();
   float intro=1.f-smooth((sec-INTRO-3.2f)/2.f);
   float legato=smooth((sec-INTRO-24.f)/1.8f)*(1.f-smooth((sec-INTRO-30.4f)/1.7f));
   float detail=smooth((sec-44.0f)/1.3f)*(1.f-smooth((sec-46.53f)/1.3f));
   // A four-beat gesture with an elastic downbeat, a travelling
   // second and third beat, then a breath before the next phrase.
   float bar=.5f*PI*q;
   float heartbeat=q-floorf(q);
   float weight=(1.f-smooth((fromTurn+1.19f)/.72f))*drive;
   float chorus=ensembleDrive();
   float dance=weight*(.52f+.48f*chorus)*(1-.72f*legato);
   float anticipation=smooth((sec-MIDNIGHT+.54f)/.326f)*(1-smooth((sec-MIDNIGHT+.115f)/.128f));
   float welcomeYear=smooth((sec-MIDNIGHT+.108f)/.21f)*(1-smooth((sec-MIDNIGHT-.26f)/.58f));
   float ricochet=bump((sec-MIDNIGHT-.251f)/.084f)+bump((sec-45.016f)/.071f);
   float accentStep=smooth((sec-43.41f)/.886f)*(1-smooth((sec-47.02f)/.777f));
   float waltz=sinf(bar+.274f);
   float lag=sinf(bar-.491f);
   float shoulder=sinf(2*bar+.199f);
   float together=1-.641f*abs(cue);
   float shift=dance*(.132f+.102f*accentStep)*waltz*together+.186f*cue;
   float gather=sq(.5f+.5f*cosf(bar+.11f));
   float height=r*(1+(.044f*up-.067f*push)*drive-.096f*arrival+.107f*accent+.064f*hop);
   height*=1+dance*(.045f*(up-.35f)-.06f*push*(.73f+.57f*gather))
       -.122f*anticipation+.088f*welcomeYear-.136f*ricochet;
   height*=1-.049f*compression+.023f*recovery;
   float width=r*sqrtf(r/height);
   float tilt=(.097f*sway+.036f*wave)*drive+.125f*sway*finale+.114f*accent-.119f*welcome-.112f*cue;
   tilt+=dance*((.114f+.077f*accentStep)*lag*together+.063f*shoulder)-.074f*cue;
   tilt+=(-.083f+.041f*cosf(PI*epilogue*.9f)-tilt)*(.89f*calm);
   tilt+=.184f*hello+.06f*hello*sinf(wavePhase-.46f);
   V centre=anchor-X*(r*(.104f*sway+.023f*accent-.151f*cue)*(1-.84f*calm));
   centre=centre+X*(r*shift)+Z*(.049f*r*dance*cosf(bar));
   Puff b(centre,{width,height,.974f*width},tilt,yaw-.074f*sign*drive-.366f*cue-.137f*waltz*dance*together);
   b.lead=true;
   V sole[2];
   b.plant(q,drive,smooth((beat-67.25f)*.93f),arrival+.33f*compression,tilt,sole);
   float floorAt[2];
   for(int i=0;i<2;i++){
       V p=b.world(sole[i]);
       floorAt[i]=powderTop(p.x,p.z)-p.y;
   }
   // Sink a little into fresh powder on the downbeat and after the twirl.
   float press=.028f+.021f*arrival+.006f*push*drive;
   float support=-Puff::join(-floorAt[0],-floorAt[1],.022f*r)-press*r;
   b.c.y+=support+hop;
   for(auto p:sole){
       V contact=b.world(p);
       footprints.push_back({contact+Y*(r*.055f),r*.514f,.31f});
   }
   for(int side:{-1,1}){
       float s=side;
       float a=(side<0?.447f*up:.296f*up)+.18f*s*wave;
       // Finish the first answer with a low wrist. Lift the star between
       // the next two syllables, keeping the middle singer's face clear.
       float wristLift=.357f+.287f*smooth((beat-75.23f)/.84f);
       float high=(.551f+.19f*s*wave)*welcome*(side<0?wristLift:1.f);
       float arm=-.153f+a*drive+.281f*accent+high-.247f*arrival;
       if(side<0)arm-=.176f*legato+up*(0.176f*intro+0.162f*legato+0.110f*detail);
       // With the back to the audience the local +X hand appears on
       // the left. It leads the left choir, the right hand owns the baton.
       float lead=side>0?left:rightCue;
       float rest=side>0?rightCue:left;
       arm+=lead*(side>0?.682f-.111f*wave:.204f)-rest*(side>0?.185f:.058f);
       float opening=sinf(bar+.34f*s);
       float swell=(.185f*up-.06f+.141f*s*opening)*dance;
       arm+=swell+.082f*dance*(side<0?1:-1)*shoulder;
       arm+=.472f*welcomeYear-.22f*anticipation;
       // Keep both hands free of the haunches, even in the deepest rebound.
       if(side<0)arm+=.005f*left+.042f*weight-.167f*intro-.14f*legato-.082f*accentStep;
       else arm+=.18f*left+dance*(.134f+.136f*accentStep)*(.33f-.67f*cosf(bar-.64f));
       V wrist={s*(1.105f+.091f*up*drive+.236f*lead-.111f*rest),arm,
                -.04f+.489f*finale+.315f*lead-.157f*rest};
       wrist.x+=s*(.161f*welcomeYear+.054f*dance*sin(.5f*bar+.114f*s));
       wrist.z+=.132f*dance*opening;
       if(side<0)wrist.z+=.36f*left;
       // The waving arm pivots around the sphere. A high cue moves
       // the shoulder around the contour instead of stretching the tip.
       if(side>0){
           float signal=left;
           float theta=.636f+.062f*up-.041f*wave+.033f*opening;
           V handDir=(right*(-cosf(theta))+this->up*sinf(theta)-back*.071f).unit();
           V towards=b.local(handDir).unit();
           float reach=1.123f+.021f*up+.024f*signal+.029f*welcomeYear;
           wrist=mix(wrist.unit(),towards,signal).unit()*reach;
           const float swing=.647f+.272f*cosf(wavePhase);
           V salute=V{cosf(swing),sinf(swing),.24f}.unit();
           wrist=mix(wrist.unit(),salute,hello).unit()*reach;
           wrist=mix(wrist.unit(),V{.922f,-.227f,.25f}.unit(),calm*.68f).unit()*reach;
       }else{
           wrist.y-=.094f*left;
           float reach=Puff::join(wrist.len(),1.215f,.169f);
           wrist=wrist.unit()*reach;
           wrist=mix(wrist,V{-.978f,.209f,.364f},calm*.74f);
       }
#ifdef CHECK_POSES
       hands[side>0?0:1]=b.world(wrist);
#endif
       if(side>0){
           // A plump mitten only a third of a radius past the shoulder.
           V shoulder=wrist.unit()*.719f-Y*.055f;
           b.lobe(shoulder,wrist,.238f,.148f,.127f,.088f,{-s*.007f,.014f,0});
       }else b.lobe({s*.659f,-.138f,-.06f},wrist,.212f,.17f,.135f);
       if(side<0){
           V handle=b.world(wrist);
           float angle=.628f-(.436f*up-.182f*sign)*drive-.764f*finale;
           float fold=smooth((beat-69.22f)/2.04f)*(1-smooth((beat-72.18f)/.86f));
           angle+=.73f*fold+up*(0.026f*legato+0.367f*detail);
           angle+=.282f*bump((sec-46.19f)/.225f)+.12f*bump((fromTurn+.17f)/.156f);
           angle+=rightCue*(.703f+.086f*up)+intro*(.428f+.15f*up);
           V d=b.basis({-sinf(angle),cosf(angle),.14f+.127f*rightCue}).unit();
           // The star stays in clear profile on the free side of the
           // silhouette. Use a small rebound on beat one and a wider
           // arc on beat three. The tip never turns into the ground.
           const float upstroke=.5f-.5f*cosf(tau*(q-.029f));
           float rise=.372f+.504f*upstroke+.186f*cosf(bar-.35f)+.121f*sinf(2*bar-.33f);
           rise+=.087f*chorus-.15f*push+.088f*legato;
           rise+=left*(.209f+.068f*wave);
           rise+=(.211f+.466f*upstroke+.132f*wave-rise)*rightCue;
           rise+=.18f*welcomeYear-.18f*anticipation;
           rise-=.164f*accentStep;
           rise=clamp(rise,.177f,1.285f);
           V stroke=V{cosf(rise),sinf(rise),-.178f-.119f*wave+.084f*opening}.unit();
           // Bound the vertical arc against the jaw line of the front
           // row, in projection. Keep the shaft rigid, rotate the wrist
           // towards the wing as the baton approaches the singers.
           V grip=projectWorld(handle,Y).p;
           float line=0;
           for(int member:{1,2})
               line=max(line,projectWorld(spotFor(0,member)+Y*.269f+Z*.53f,Y).p.y);
           float depth=clamp(stroke.dot(back),-.217f,.328f);
           float limit=((grip.y-line)*grip.z/focal-.33f*r)/(1.366f*r)-(.5f*h-line)*depth/focal;
           float fy=clamp(Puff::join(stroke.dot(this->up),max(.12f,limit),.211f),.114f,.927f);
           float fx=sqrtf(max(.001f,1-depth*depth-fy*fy));
           stroke=(right*fx+this->up*fy+back*depth).unit();
           float rotation=(1-smooth((fromTurn+1.394f)/.79f));
           d=mix(d,stroke,rotation).unit();
           // Roll the wrist out as the audience sees the smile. Keep
           // the rod above the powder and below the front row's faces,
           // including the instant when the soloist leaves the snow.
           float open=smooth((fromTurn-.716f)/.536f);
           float carry=.676f+.041f*cosf(bar*.74f);
           carry-=.173f*smooth((epilogue-1.414f)/.37f);
           carry-=.194f*bump((epilogue-2.147f)/.281f);
           carry+=.09f*hello;
           V director=(right*(-cosf(carry))+this->up*sinf(carry)-back*.104f).unit();
           d=mix(d,director,open).unit();
           V tip=handle+d*(r*1.366f);
#ifdef CHECK_POSES
           batonGrip=handle;
           batonStar=tip;
#else
           stick(handle,tip,r*.047f,0x97432c);
           stick(handle+d*(.127f*r),tip,r*.036f,0xffcf84,BRASS);
           star(tip,r*.255f,0xffcc45,-.18f*sign,true);
           lamp(tip,r*.591f,0xffbd54,56.f);
#endif
       }
   }
   soloCenter=b.c;soloSize=b.s;
   shadows.push_back({anchor,r*1.35f,.493f});
   skinMesh(b,0xffbbcf);
   Mood m=arrival>.39f?SQUEEZE:QUIET;
   if(beat>73.02f&&accent<.14f)m=beat>76.4f?LAUGH:QUIET;
   if(beat>79.01f&&beat<80.57f)m=SOFT_SMILE;
   float blink=.96f*bump((beat-74.34f)/.095f);
   if(epilogue>2.42f){
       m=epilogue<2.965f?SOFT_SMILE:LAUGH;
       blink=0;
   }
   float face=.074f+.68f*asinf(back.y);
   inkFace(b,0,face,m,accent,blink,true);
#ifdef CHECK_POSES
   traveller=b;
#endif
}
void conductor(){
   float toUs=smooth((beat-71.369f)/1.6f);

   float out=sat((beat-71.39f)/1.61f);
   float jump=.49f*4*out*(1-out);
   float land=smooth((beat-73)/.121f)*(1-smooth((beat-73.18f)/.286f));
   jump+=endJump()+danceLift();
   conduct(landmark(),leadRad,PI*(1-toUs),.831f*land,toUs,jump);
}
