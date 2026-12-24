const int dot=0x3b2529;   // the one dark of every face
// Three soloists. Each decoration is a hinged, two-part bauble with a gold rim.
void heart(V p,float r,float tilt=0){
   if(r<.002f)return;
   grid(64,20,[&](float a,int i){
      float b=PI*(i/20.f-.5f);
      float x=sinf(a)*sq(sinf(a)), y=(13*cosf(a)-5*cosf(2*a)-2*cosf(3*a)-cosf(4*a)+2)/16;
      V point=V{x*cosf(b),y*cosf(b),.48f*sinf(b)}.rot(tilt);
      V normal=V{x*cosf(b),y*cosf(b),1.45f*sinf(b)}.rot(tilt).unit();
      return proj(p+point*r,normal);
   },0xff3459,PLASTIC);
   ball(p+V{-.49f,.49f,.369f}.rot(tilt)*r,.112f*r,0xffcec5,GLINT);
}
void arcEye(V p,float r,float tilt,bool joy=true){
   for(int i=-8;i<8;i++){
     auto pt=[&](int j){
        float x=j/8.f;
        return p+V{x*.079f,(joy?1.f:-1.f)*(.026f-.055f*x*x+.006f*x*x*x*x),0}.rot(tilt)*r;
     };
     stick(pt(i),pt(i+1),.021f*r,dot,VELVET);
   }
}
// A shut lid: one even stroke, as thick as the smiling eyes.
void shutEye(V p,float r,float tilt){
   auto pt=[&](int j){float x=j/6.f;return p+V{x*.082f,-.012f+.017f*x*x,0}.rot(tilt)*r;};
   for(int i=-6;i<6;i++)stick(pt(i),pt(i+1),.021f*r,dot,VELVET);
}
// A broad half-moon with a nearly straight upper edge. The tongue
// has its own round cap and leaves an ink outline along the lower arc.
void laugh(V mid,float r,float tilt,float opening){
   float width=.156f*r, high=.041f*r;
   float depth=width*(.92f+.08f*opening);
   auto patch=[&](bool tongue){
      grid(52,5,[&](float u,int j){
         float x=cosf(.5f*u)*(tongue?.608f:1.f);
         float y0=high-depth*sqrtf(max(0.f,1-x*x));
         float y1=high+.0035f*r*x*x;
         if(tongue){
            float cap=sqrtf(max(0.f,1-sq(x/.608f)));
            y0+=.039f*depth;
            y1=y0+.382f*depth*cap;
         }
         float y=y0+(y1-y0)*(j*.2f);
         V n=V{x*.38f,(y-high)/r,1}.rot(tilt).unit();
         return proj(mid+V{x*width,y,(.029f-.016f*x*x+(tongue?.007f:0))*r}.rot(tilt),n);
      },tongue?0xff91a3:ink,tongue?BLUSH:INK);
   };
   patch(false);patch(true);
}
#include "dough.h"
#include "choir.h"
void peeker(int a,V p,float r,float tilt,float h,float lift,float part,int gag,int paint,V rim,float rimRadius,float release,float pressure,float sag,float lid,const ChoirPose &choir){
   bool ensemble=gag==5;
   bool bearSolo=a==2&&(gag==2||gag==4);
   float song=ensemble?choir.breath:pulse(7+a,-1,bearSolo?.204f:.162f);
   bool drowsy=false;
   bool first=t<30.f, reply=false;
   bool laughing=ensemble&&t>57.02f;
   bool listening=(first||reply)&&!laughing&&choir.cue<.01f;
   bool settled=false;
   if(first||reply)song=choir.vowel;
   bool delighted=laughing;
   enum Mood { Sing, Nap, Laugh, Smile };
   Mood mood=drowsy?Nap:settled?Smile:delighted?Laugh:Sing;
   bool joy=mood==Laugh||mood==Smile;
   V d=V{1/sqrtf(h),h,1}*r;
   auto loc=[&](float x,float y,float z){return p+(V{x,y,z}*d).rot(tilt);};
   int skin[]={0xffebdf,0xffbd72,0x8de6c5};
   int color=ensemble?paint:skin[a];
   float start=smooth((part-release-.048f)/.132f)*lift;
   float earsOut=gag==4?0:0;
   float brace=pressure*lift;
   V origin=p,axes=d;
   auto onSkin=[&](float x,float y,float z){
      V at=loc(x,y,z);
      at.z+=advance(at,origin,axes,tilt,brace,sag,rim,rimRadius);
      return at;
   };
   dough(p,d,tilt,brace,sag,rim,rimRadius,lift,lid,color,ensemble);
   bool longPop=(gag==0||gag==2);
   if(lift<=(longPop?.571f:.641f))return;
   float emerge=smooth((lift-.551f)/.255f);
   p.y-=(1-emerge)*.118f*rimRadius;
   p.z+=(1-emerge)*.028f*rimRadius;
   d.x*=.79f+.21f*emerge;
   d.z*=1+.052f*(1-emerge);
   for(int k:{-1,1}){
     float lag=sinf(t*9+k*.53f)*.066f+.54f*(1-start);
     float far=ensemble?smooth(k*choir.turn/.55f)*start:0;
     V ear=loc(k*(a==0?.398f:.634f-.132f*brace+.286f*earsOut),a==0?.53f+(ensemble?.47f:.686f)*start:.669f-.12f*brace-.156f*earsOut,-.091f-.048f*earsOut);
     // Keep the ear on the far side above its raised mitten.
     if(ensemble)ear=ear+V{a==0?0.f:-k*.135f,a==2?.218f:.081f,.082f}.rot(tilt)*(r*far);
     if(a==0){
        float lean=tilt-choir.ears-k*(.203f+lag+.267f*song+(drowsy?.456f:0));
        egg(ear,d*V{.246,ensemble?.502f:.627f,.226},color,SKIN,lean);
        egg(ear+Z*(r*.144f),d*V{.147,ensemble?.368f:.477f,.102},0xff809f,BLUSH,lean);
     }else if(a==1){
        V top=loc((.795f-.10f*brace)*k,1.036f+.039f*song-.152f*brace,0);
        if(ensemble)top=top+V{.119f*choir.ears-.132f*k*far,.213f*far,.103f*far}*r;
        tube(ear-Y*.147f*r,top,.326f*r,color,SKIN,true,.079f*r);
        tube(ear+Z*.164f*r,top+V{-.004f*k,-.055f,.096f}*r,.19f*r,0xff8188,BLUSH,true,.015f*r);
     }else{
        // A small secondary ear flick just after impact.
        V lobe=mix(W*((.327f-.083f*brace)*r),d*V{.283f,.240f,.276f},earsOut);
        V pad=mix(W*((.217f-.056f*brace)*r),d*V{.161f,.150f,.166f},earsOut);
        egg(ear,lobe,color,SOFT,tilt);
        egg(ear+V{k*.018f*earsOut,.017f*earsOut,.121f+.022f*earsOut}.rot(tilt)*r,pad,0xffc29e,SOFT,tilt);
     }
   }
   auto roundEye=[&](V e){
       egg(e,d*V{.084,.098f+.024f*brace,.070},dot,VELVET,tilt);
       ball(e+V{-.020,.030,.064}.rot(tilt)*r,.019f*r,white,GLINT);
   };
   // The muzzle and eyes emerge on successive drawings at the rim.
   if(longPop && lift<.742f)
      for(int k:{-1,1})roundEye(loc(.369f*k,.113f,.776f));
   if(lift<.742f)return;
   if(a==1){
     for(int i=-1;i<=1;i++)egg(onSkin(i*.175f,.68f,.543f),d*V{.051,.138,.066},0xe5864d,SATIN,tilt+i*.134f);
   }
   for(int k:{-1,1}){
     V e=onSkin(.369f*k,.113f,.776f);
     if(mood!=Sing){
        arcEye(e+Z*(.06f*r),r,tilt,!drowsy);
     }else{
       roundEye(e);
     }
     egg(onSkin(k*(.593f-.021f*sag),-.083f-.038f*sag+(joy?.028f:0),.675f+.018f*sag),d*V{.150,.108,.039},0xff8396,BLUSH,tilt,.49f*k);
     float raise=0;
     if(gag==2)raise=.42f+.42f*smooth((part-.69f)/.4f)+.13f*sinf(part*6.f);
     if(first && gag!=2)raise=.16f*choir.cue+.11f*song;
     if(reply)raise=.164f*choir.cue;
     V hand;
     if(ensemble){
        // Cancel most of the body's roll at the shoulders so the low-side
        // paw can reach just as high. The hands arc out past the cheeks.
        float up=choir.cheer;
        float level=-.231f+.733f*up;
        float reach=(a==2?.893f:.882f)+.048f*sinf(PI*up)+.017f*up;
        float front=(a==2?.494f:.563f)-.031f*up;
        // The outer hand clears the far eye on the way down, even
        // when seen obliquely from the seats at the end of each row.
        float arc=smooth(k*choir.turn/.55f)*start*(1-smooth((up-.585f)/.415f));
        arc*=.45f+.55f*smooth((t-38.9f)/.75f);
        // At the two outside seats, carry the far wrist a little more
        // toward the audience on the rising stroke.
        float corner=smooth((abs(rim.x)-1.52f)/.76f)*smooth(k*choir.turn/.39f);
        front+=.105f*corner;
        reach+=.061f*arc;
        front+=.155f*arc;
        hand=p+(V{k*reach,level,front}*d).rot(tilt*.094f);
     }else{
        float reach=.07f*song+.49f*raise;
        float hug=gag==4?.12f:0;
        hand=loc(k*(drowsy?.43f:.793f+.117f*raise-.533f*hug),-.345f+reach-.15f*hug-(a==1?.093f:0),.67f+.2f*hug);
        if(a==2){
           float spread=.840f+.086f*raise;
           hand=loc(k*spread,-.497f+raise*.232f+.026f*song,.485f+.04f*raise);
        }
     }
     V grip=rim+V{(.819f+.076f*sag)*k,(a==2?.032f:.079f)-.032f*sag,.771f+.155f*sag}*rimRadius;
     hand=mix(hand,grip,1-(1-brace)*smooth((lift-.78f)/.21f));
     hand=mix(rim+V{k*.812f,.065f,.721f}*rimRadius,hand,emerge);
     if(a==1){
        for(int j:{0,1}){
           V root=onSkin(k*(.714f-.045f*sag),-.028f-j*.077f-.058f*sag,.663f);
           V tip=loc(k*.988f,.006f-j*.098f-.184f*sag,.565f);
           if(!ensemble){
              float pad=(hand-p).rot(-tilt).y+r*.229f;
              float near=smooth((.76f-sag)/.54f);
              auto above=[&](V v){
                 float limit=pad+(1-j)*r*.078f;
                 float delta=limit-(v-p).rot(-tilt).y;
                 float lift=.5f*(delta+sqrtf(sq(delta)+sq(.032f*r)));
                 return v+Y.rot(tilt)*(lift*(.13f+.87f*near));
              };
              root=above(root);tip=above(tip);
           }
           stick(root,tip,.016f*r,0x853c37);
        }
     }
     V shoulder=loc(k*(drowsy?.52f:.71f),a==2?-.208f:-.218f+.204f*raise,a==2?.285f:.405f);
     if(ensemble)shoulder=p+(V{k*.736f,-.164f+.245f*choir.cheer,.339f}*d).rot(tilt*.28f);
     tube(shoulder,hand,.12f*r,color,SKIN,true,.165f*r);
     egg(hand,V{.216,.215,.186}*r,color,SKIN,tilt+.32f*k);
     if(a==2){
        float padAngle=ensemble?tilt*.15f-k*.16f:tilt-k*.27f;
        auto pad=[&](float x,float y,float z){return hand+V{x,y,z}.rot(padAngle)*r;};
        egg(pad(0,-.039f,.181f),V{.089,.071,.022}*r,0xffada2,BLUSH,padAngle);
        for(int j=-1;j<=1;j++)ball(pad(.083f*j,.086f-.025f*j*j,.165f),.033f*r,0xffada2,BLUSH);
     }
   }
   float z=a==2?.906f:.846f;
   float shift=onSkin(0,-.100f,z).z-loc(0,-.100f,z).z;
   auto snout=[&](float y,float depth){return loc(0,y,depth)+Z*shift;};
   if(a==2){
      egg(snout(-.087f,.783f),d*V{.313,.25,.112},0xffe8ca,SOFT,tilt);
      egg(snout(.025f,.894f),d*V{.091,.059,.044},0x5e3738,INK,tilt);
   }
   if(mood==Smile){
      arcEye(snout(-.134f,z),r*1.51f,tilt,false);
   }else if(mood==Laugh){
      float open=(.87f+.17f*song)*min(1.f,h*1.15f);
      laugh(snout(-.102f,z),r,tilt,open);
   }else if(listening){
      arcEye(snout(a==2?-.134f:-.111f,z),r*1.20f,tilt,false);
   }else if(ensemble||first||reply){
      float y=a==2?-.135f-.041f*choir.vowel:-.135f-.069f*choir.vowel;
      choirMouth(snout(y,z),d,tilt,a==2,choir.vowel);
   }else{
      float gape=a==2?.073f+.036f*song:.074f+.072f*song;
      egg(snout(-.134f,z),d*V{a==2?.134f:.098f,gape,.045f},ink,INK,tilt);
      egg(snout(-.134f-gape*.42f,z+.043f),d*V{.063f,gape*.451f,.018f},pink,BLUSH,tilt);
   }
   if(drowsy){
      float puff=.08f+.11f*(.5f+.5f*cosf(t*9));
      ball(loc(.15f,-.19f,.926f),puff*r,0x98e5ff,BUBBLE);
   }
}
// Make a shallow stamped paw follow the actual curvature of the cup.
void paw(V p,float r){
   auto dot=[&](float x,float y,float rx,float ry,float angle){
      float z=sqrtf(1-x*x-y*y);
      V center=p+V{x,y,z}*(r*1.007f);
      egg(center,V{rx,ry,.029f}*r,0xffda91,SATIN,angle,x);
   };
   dot(0,-.437f,.123f,.087f,0);
   for(int k=-1;k<=1;k++)dot(k*.132f,-.265f-.041f*abs(k),.049f,.056f,-k*.41f);
}
void shell(V p,float r,int color,float lid){
   for(int side:{-1,1}){
     float theta=side>0?1.84f*lid:0;
     auto rot=[&](V n){return V{n.x,n.y*cosf(theta)+n.z*sinf(theta),-n.y*sinf(theta)+n.z*cosf(theta)};};
     V q=p-Z*r+rot(Z*r);
     V axes=W*r;
     grid(64,22,[&](float a,int i){
        float b=PI*.5f*i/22;
        V n={cosf(a)*cosf(b),side*sinf(b),sinf(a)*cosf(b)};
        return proj(q+rot(n*axes),rot(V{n.x/axes.x,n.y/axes.y,n.z/axes.z}.unit()));
     },color,PLASTIC);
     // Continuous rolled binding around the opening.
     grid(72,12,[&](float u,int j){
        float a=j*tau/12;
        V rad={cosf(u),0,sinf(u)},n=rad*cosf(a)+Y*sinf(a);
        return proj(q+rot(rad*axes+n*.018f),rot(n));
     },brass,PLASTIC);
     if(side>0&&lid>.001f){
        grid(64,1,[&](float u,int i){
           return proj(q+rot(V{cosf(u),0,sinf(u)}*axes*(.982f*i)),rot(Y)*(-side));
        },0xaf7d43,VELVET);
     }
     if(side>0){
        V cap=q+rot(Y*(axes.y-.026f));
        tube(cap,cap+rot(Y*.095f),.091f,brass,PLASTIC);
        ring(cap+rot(Y*.111f),rot(Z),.071f,.016f,brass);
        // A small sprig on the lid follows it through the whole arc.
        if(color==0x078676){
           auto point=[&](float u,float v,float dz){
              return q+rot(axes*V{sinf(u)*cosf(v),sinf(v),cosf(u)*cosf(v)}+Z*dz);
           };
           for(int k:{-1,1}){
              V a=point(-.59f+.17f*k,.275f,.009f);
              egg(a,{.093,.038,.039},k==1?0x83ad64:0x547d4f,SOFT,.48f*k,-.53f);
           }
           for(int j:{0,1,2})ball(point(-.58f+(j-1)*.102f,.174f+(j==1?.098f:0),.038f),.040f,j==0?0xf45148:0xcf2e3f,PLASTIC);
        }
     }
   }
   paw(p,r);
}
void powder(V contact,float age,float size){
   float u=age/.45f;
   if(u>0&&u<1)for(int i=0;i<19;i++){
      float side=i%2?1:-1;
      V mote=V{side*(.095f+(.37f+.41f*rnd(i+19))*u),(.87f+1.28f*rnd(i+4))*u-1.9f*u*u,.124f+.21f*rnd(i)};
      ball(contact+mote*size,(.022f+.033f*rnd(i+9))*sq(1-u)*size,snow,SOFT);
   }
}
void singer(V p,int layer,int k){
  int soloist=layer==2&&k==2?0:layer==1&&k==1?1:layer==1&&k==4?2:-1;
  int row=4-layer;
  int a=soloist>=0?soloist:(k+row*2)%3;
  int tint[]={0xb43947,0xc5924c,0x347e7a,0x903d5e,0xad7640,0x426691};
  int skins[]={0xffdec3,0xf2c3d8,0xb8dfef,0xfad48b,0xc6baed,0x9de1c4};
  int own[]={0xffd7cd,0xd51c37,0x078676};
  int paint=skins[(row*3+k*5)%6],color=tint[(layer*3+k)%6];
  if(soloist>=0){
     paint=a==0?0xffebdf:a==1?0xffbd72:0x8de6c5;
     color=own[a];
  }
  float formation=choirFormation();
  p.x+=.026f*sinf(air*LOOP*25+layer*11+k)*(1-formation);
  float r=soloist>=0?.465f-.106f*formation:.349f;
  p.z+=.325f;
  // Slightly wider spacing of hanging props in the macro lens.
  if(focus<9&&layer==1&&soloist<0){
      float shift=k==0?-1.f:k==5?1.f:-tanhf(eye.x*1.8f);
      p.x+=.059f*shift*smooth((9-focus)/2.f);
  }
  float part=0,rem=0,hint=0;
  int gag=0;
  for(auto cue:turns)if(cue.who==soloist){
    if(t>=cue.start&&t<cue.stop){part=t-cue.start;rem=cue.stop-t;gag=cue.gag;}
    if(t<cue.start&&cue.start-t<.214f)hint=sinf((cue.start-t)*PI/.214f);
  }
  // Bonnet's accumulating voices. Prepare just before the downbeat.
  // Give the top row two extra frames to clear the binding on the
  // orchestral attack. Later entrances still land on their vocal cues.
  float enter=rowDownbeat(row)-(row==0?.70f:.30f),leave=58.30f+.09f*row;
  if(t>=enter&&t<leave){part=t-enter;rem=leave-t;hint=0;gag=5;}
  else if(t>enter-.27f&&t<enter)hint=sinf((enter-t)*PI/.27f);
  bool chorus=gag==5,finish=gag==4;
  bool relay=gag==0;
  bool first=soloist>=0&&t<30.f;
  bool reply=gag==1;
  float delay=gag==7?.271f:relay?.447f:chorus?.136f:gag==1?.092f:finish?.163f:.241f;
  float wind=relay?.22f:chorus?.124f:.134f;
  // Carry the last sung vowel across the cut. Both soloists go
  // off camera before returning to their ornaments in this phrase.
  if(relay && first)rem+=.24f;
  float down=smooth(rem/(relay?.177f:.14f));
  float lift=(relay?smooth(part/wind):smooth((part-wind*.24f)/(wind*.76f)))*down;
  float free=smooth((part-delay)/(relay?.142f:.11f))*smooth(rem/.221f);
  float pressure=relay?1-smooth((part-delay)/.134f):0;
  float gather=relay?smooth((part-.22f)/.22f)*pressure:0;
  float lid;
  if(relay){
     // Crack the seal, hold against the crown, yield as the cheeks clear the rim.
     float gap=.142f*smooth(part/.093f)+.406f*smooth((part-.069f)/.136f);
     lid=gap-.056f*gather+.452f*smooth((part-delay+.039f)/.125f);
     lid+=.091f*bump((part-delay-.103f)/.037f);
  }else lid=smooth(part/(chorus?.116f:.141f));
  lid*=smooth(rem/.112f);
  float lag=part-delay-.093f;
  float spring=lag>0?sinf(24*lag)*expf(-8*lag):0;
  p.y+=hint*.024f;
  float impact=0;
  float rebound=0;
  V rim=p-Y*(lift*.071f);
  stick(rim-Z*r,rim-Z*r+V{.064f,.785f,-.31f},.013f,brass);
  if(hint>.09f&&!chorus&&t<30)for(int j:{-1,1})bulb(p+V{j*.277f,.294f,.252f},hint*.048f);
  int line[]={7,8,9,13,14};
  int voice=chorus?line[row]:7+a;
  // Start turning just as the eyes clear the binding. A slightly longer
  // turn than the vertical release keeps the larger arc from snapping.
  float rotation=smooth((part-.081f)/.195f)*smooth(rem/.221f);
  ChoirPose choir=chorus?phrasing(row,k,voice,free,rotation):ChoirPose{};
  if(first||reply)choir=soloVoice(a,free);
  float age=since(voice);
  float hit=expf(-age*9)*cosf(age*32);
  float sleep=0;
  float roll=.083f*sinf(part*6+1.7f*a)+.105f*spring+sleep*.27f;
  if(chorus){
     roll=-choir.lean+.068f*spring;
     hit=.46f*choir.accent-.615f*choir.lift;
  }
  if(finish||gag==2)roll=.073f*sinf(4*part)+.074f*spring;
  if(first||reply){
      hit*=.16f;
      roll=.068f*spring+choir.lean;
  }
  if(relay)roll*=1-.89f*pressure;
  float h=.965f+.177f*spring-.051f*hit-.166f*sleep-.32f*(1-free)-.095f*impact+.035f*rebound;
  if(chorus)h+=choir.stretch;
  if(relay)h=.982f-.04f*hit*(1-pressure)+.246f*spring-(a==2?.268f:.334f)*(1-free)-.081f*gather;
  float sz=r*(.944f+.368f*free+.075f*spring)*(chorus?.965f:1)*(.595f+.405f*smooth((lift-.43f)/.57f));
  float hop=choir.lift;
  if(chorus)hop+=.22f*bump((t-57.09f-.012f*abs(p.x)-.010f*max(0.f,p.y-4))/.085f);
  float y=-.291f+.615f*lift+.516f*free+.236f*spring-.052f*hit-.153f*sleep+hop-.107f*impact+.044f*rebound;
  if(relay){
     sz=r*(1.064f+.242f*free+.069f*spring+.023f*gather)*(.63f+.37f*smooth((lift-.23f)/.77f));
     y=-.338f+.714f*lift+.508f*free+.538f*spring-.039f*hit*(1-pressure)-.019f*gather;
  }
  if(first||reply){
      y+=choir.lift;
      h+=choir.stretch;
  }
  // Even the quick entrances pass through a loaded rim. Smaller cups
  // release earlier so the choir has room between neighbours.
  float load=relay?0:smooth((lift-.61f)/.36f)*(1-smooth((part-delay-.012f)/.103f));
  float weight=load*(chorus?.61f:.932f);
  if(!relay){
     sz+=r*.133f*weight*(1-free);
     y+=.054f*weight;
     pressure=weight;
  }
  float retreat=(1-down)*down;
  y-=.641f*retreat;
  V q=rim+V{.017f*sinf(part*5)*free,r*y,.059f*lift};
  shell(rim,r,color,lid);
  if(lid<=.00001f)return;
  // The cheeks settle after the crown and trail the spring by about one frame.
  float sag=relay?smooth((part-.136f)/.198f)*(1-smooth((part-delay-.025f)/.15f))*smooth((rem-.08f)/.15f):0;
  sag+=weight;
  // The dough slips out of the binding with a one-frame delay. On
  // settling, the cheeks yield once, without ringing on every note.
  if(relay){
     float pop=part-delay;
     float recoil=bump((pop-.157f)/.067f);
     float settle=bump((pop-.294f)/.077f);
     sz*=1-.018f*recoil+.026f*settle;
     q.y+=r*(.066f*recoil-.059f*settle);
     h+=.042f*recoil-.052f*settle;
  }
  if(chorus){
     q.x=rim.x+r*.767f*choir.lean;
     turnAt(rim,choir.turn);
  }
  if(first||reply)turnAt(rim,choir.turn);
  peeker(a,q,sz,roll,h,lift,part,gag,paint,rim,r,delay,pressure,sag,lid,choir);
  if(chorus||first||reply)turnAt({},0);
  
  float u=finish?sat((part-.954f)/.56f):sat((part-delay-.031f)/.371f);
  if(!chorus&&gag!=7&&u>0&&u<1)for(int i:{-1,1}){
     float x=i*(finish?.626f+.116f*u:.654f+.153f*u),y=finish?.259f+.451f*u:.362f+.468f*u;
     star(rim+V{x,y,.452f},.082f*sinf(u*PI),0xffdc82,-i*u,true);
     if(relay)ball(rim+V{x+.055f*i,y-.125f,.437f},.021f*sinf(u*PI),cream,GLOW);
  }
}
