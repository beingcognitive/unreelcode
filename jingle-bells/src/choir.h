// One bar = four quarter notes at 200 bpm. Only the choir uses this rig.
// The entire figure pivots around its own round opening. The hinged cup
// and its paw print stay still, even as a singer reaches across the beat.
struct ChoirPose {
   float stretch=0, ears=0, cheer=0, cue=0;
   float turn=0, lean=0, lift=0, breath=0, vowel=0, accent=0;
};

// First passage: the open lids stay put. A listener follows the lead,
// while the singing mouth articulates each actual note in the score.
ChoirPose soloVoice(int a,float free){
   ChoirPose v;
   for(auto note:*score){
      if(note.band!=7+a)continue;
      float age=t-note.t;
      if(age<-.08f||age>.41f)continue;
      bool down=abs(note.t/BAR-roundf(note.t/BAR))<.01f;
      float tail=down?.293f:.147f;
      float weight=down?1.f:.78f;
      float voice=smooth((age+.052f)/.082f)*(1-smooth((age-.044f)/(tail-.044f)));
      v.vowel=max(v.vowel,weight*voice);
      v.cue=max(v.cue,smooth((age+.08f)/.063f)*(1-smooth((age-.30f)/.096f)));
   }
   // A new phrase begins with a breath. Keep a soft vowel between notes.
   v.vowel=.065f+.935f*v.vowel;
   // Leads by bar: bunny, cat, bear, then all three together.
   float look=0;
   const float place[]={0,-1,1};
   int bar=int(floorf(t/BAR)); int lead=bar<12?0:bar<14?1:bar<16?2:-1;
   auto toward=[&](int l){return l<0?0.f:place[l]-place[a];};
   int before=bar==12?0:bar==14?1:bar==16?2:lead;
   look=toward(before)+(toward(lead)-toward(before))*smooth((t-bar*BAR+.02f)/.3f);
   v.turn=free*(.219f*look*(1-v.cue)+.039f*v.cue*sinf(t*4));
   v.lean=free*(-.070f*look*(1-v.cue)+.104f*v.cue*sinf(PI*(t/BAR+.24f)));
   float arch=bump(remainderf(t/BAR-.124f,.5f)/.12f);
   v.lift=free*(.10f*v.cue+.076f*arch*v.cue+.037f*v.vowel-.092f*(1-v.cue));
   v.stretch=free*(.061f*v.vowel-.039f*(1-v.cue));
   return v;
}

ChoirPose phrasing(int row,int column,int line,float free,float rotation){
   ChoirPose pose;
   // One shared cue with less than a frame of anticipation or lag per child.
   int id=7*row+column;
   float delay=.004f*row+.023f*(rnd(id+60)-.5f);
   float dt=(t-38.4f-delay)/BAR;
   float beatTime=dt-roundf(dt);
   float accent=smooth((beatTime+.116f)/.148f)*(1-smooth((beatTime-.126f)/.152f));
   float finalNote=smooth((t-56.305f)/.116f);
   if(t>56.2f)accent=finalNote*(1-smooth((t-56.80f)/.118f));
   // The top line has two eighths on beat two. Let them read as two
   // smaller vowels. The lower harmony sustains without chattering.
   float syllable=0;
   for(auto hit:*score)if(hit.t>=38.3f && hit.t<57.5f && hit.band==line){
      float age=t-hit.t-delay*.49f;
      if(age<-.075f||age>.27f)continue;
      float attack=smooth((age+.067f)/.102f);
      float tail=row==0?.150f:.199f;
      syllable=max(syllable,attack*(1-smooth((age-.044f)/tail)));
   }
   float carried=row>=3?.269f:row==0?.026f:.115f;
   float light=carried+syllable*(row==0?.249f:.162f);
   pose.vowel=light+(1-light)*max(.62f*syllable,accent);
   pose.accent=accent;
   pose.breath=.18f+.65f*accent+.17f*syllable;

   // Start the transfer on three and settle into the next downbeat.
   // Tilt trails the turn, then relaxes as the sustained vowel softens.
   auto direction=[&](float x){
      int bar=int(floorf(x+.302f));
      float u=smooth((x-bar+.302f)/.414f);
      return (bar%2==0?1.f:-1.f)*(2*u-1);
   };
   float normal=rotation*(1-smooth((dt-14.699f)/.387f));
   // Lead with the centre of mass. Dip on three, stretch on one.
   // A small rebound on two carries the line to the next transfer.
   auto pulseAt=[&](float centre,float width){
      return bump(remainderf(dt-centre,1.f)/width);
   };
   float crest=pulseAt(.139f,.163f);
   float bounce=pulseAt(.475f,.119f);
   float gather=pulseAt(.791f,.123f);
   float hold=1-smooth((dt-15.17f)/.19f);
   float swing=normal*direction(min(dt-.032f,14.69f));
   pose.lean=swing*(.257f+.165f*crest-.039f*bounce);
   pose.turn=normal*direction(min(dt+.012f,14.69f))*(.441f+.026f*rnd(20+id)+.099f*crest);
   // The camera already sees the outer seats at an angle.
   // Ease off outward yaw there so the far eye stays in view.
   float side=(column-1-.5f*row)*.333333f;
   pose.turn-=.068f*side*sq(pose.turn/.57f)*smooth(5*side*pose.turn);
   pose.lift=free*(.070f+hold*(.266f*crest+.073f*bounce-.151f*gather)+.051f*finalNote);
   pose.stretch=free*hold*(.017f*crest-.064f*gather);
   pose.ears=.285f*normal*(direction(min(dt-.123f,14.69f))-direction(min(dt,14.69f)));
   // One lift for both paws. Follow the head by one frame, keeping
   // a smaller pulse on two. Hold both hands high for the last chord.
   float up=pulseAt(.142f,.198f);
   float level=.082f+.918f*up+.23f*bounce;
   pose.cheer=free*hold*max(level,finalNote);
   return pose;
}

// A curved dark inset with a separate pink tongue. Both layers share the
// same oval boundary in head space, so the tongue stays inside at any yaw.
void choirMouth(V mid,V d,float roll,bool bear,float vowel){
   float w=bear?.088f+.093f*vowel:.071f+.089f*vowel;
   float h=bear?.052f+.073f*vowel:.068f+.117f*vowel;
   auto point=[&](float x,float y,float z){
      float dome=1-x*x-y*y;
      // A wide "ah" on one, then a rounder and much smaller "oo".
      float width=w*(1+.096f*vowel*y);
      V q=V{x*width,(y+.114f*x*x*vowel)*h,.011f+.029f*dome+z}*d;
      V n=V{x*.55f,y*.54f,1}.unit();
      return proj(mid+q.rot(roll),n.rot(roll));
   };
   grid(32,6,[&](float a,int j){
      float r=j/6.f;
      return point(cosf(a)*r,sinf(a)*r,0);
   },ink,INK);
   grid(28,4,[&](float a,int j){
      float r=j/4.f;
      return point(.609f*cosf(a)*r,-.519f+.393f*sinf(a)*r,.005f);
   },0xff91a1,BLUSH);
}
