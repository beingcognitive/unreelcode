// The village is built in the same units as the characters. Main Street runs
// from the train, between the small lanterns, to the clock in the town square.
static constexpr int butter=0xffdc8a, brick=0xbd3547, night=0x1d324d, icing=0xfff6e3;
V turned(V p)const{return pivot+swivel(p-pivot);}
void lightAt(V p,float r,int color,float gain){
    if(look>=6&&moonlit){
        float dim=1-.57f*smooth((-p.z-1.4f)/8.f);
        lamp(turned(p),r*1.10f,0xffa759,gain*.785f*dim);
        lamp(turned(p),r*1.956f,0xff8a46,gain*.132f*dim);
    }else lamp(turned(p),r,color,gain);
}
void rectangle(V a,V b,V c,V d,V n,int col,int mat){
    auto q=proj(a,n),r=proj(b,n),s=proj(c,n),t=proj(d,n);
    tri(q,r,s,rgb(col),mat);tri(q,s,t,rgb(col),mat);
}
// A small fillet across each edge catches the blue sky light.
void parcel(V p,V h,int col,float fillet=.02f,int mat=PLASTIC,float roll=0){
    float k=min(fillet,.845f*min({h.x,h.y,h.z}));
    V axis[]={X.rot(roll),Y.rot(roll),Z};
    float sizes[]={h.x,h.y,h.z};
    const float z=(eye-turned(p)).dot(back);
    if(z<-h.len())return;
    if(k*focal/max(.02f,z)<1.4f)k=0;
    for(int d=0;d<3;d++){
       float A=sizes[d],B=sizes[(d+1)%3],C=sizes[(d+2)%3];
       V x=axis[d],y=axis[(d+1)%3],z=axis[(d+2)%3];
       for(int side:{-1,1}){
          V n=x*side,o=p+n*A;
          if(k==0){
             if(swivel(n).dot(eye-turned(o))<0)continue;
             rectangle(o-y*B-z*C,o+y*B-z*C,o+y*B+z*C,o-y*B+z*C,n,col,mat);
          }else{
             Vertex v[4][4];
             for(int i=0;i<4;i++)for(int j=0;j<4;j++){
                V q=p+n*(A-k)+y*((i<2?-1.f:1.f)*(B-k))+z*((j<2?-1.f:1.f)*(C-k));
                V m=(n+y*(i==0?-1:i==3?1:0)+z*(j==0?-1:j==3?1:0)).unit();
                v[i][j]=proj(q+m*k,m);
                if(i&&j){
                   tri(v[i-1][j-1],v[i-1][j],v[i][j-1],rgb(col),mat);
                   tri(v[i-1][j],v[i][j],v[i][j-1],rgb(col),mat);
                }
             }
          }
       }
    }
}
void lightWindow(V m,float x,float y,float k,int col,int trim){
    parcel(m,{x*1.15f,y*1.12f,k*.075f},trim,k*.057f);
    parcel(m+Z*(k*.072f),{x,y,k*.043f},col,.036f*k,GLOW);
    parcel(m+Z*(k*.128f),{k*.027f,y,k*.017f},trim,0);
    parcel(m+Z*(k*.127f),{x,k*.029f,k*.016f},trim,0);
    parcel(m-Y*(y*1.18f)+Z*(k*.058f),{x*1.32f,k*.061f,.14f*k},snow,.049f*k,SOFT);
    lightAt(m+Z*(k*.161f),k*1.42f,col,87+(.6f+.4f*sinf(m.x+m.z))*kick*41);
}
void chalet(V foot,float scale,float turn,int id,int floors=1){
    V middle=foot+Y*2.5f*scale;
    if(!visible(middle,scale*4.39f))return;
    int walls[]={0xf59c76,0x6787c0,0xe66a7b,0x5dbbb7,0xf8c57c,0x9e88cc,0xcc5356,0x5ca7d0};
    int roofs[]={0xb42b46,0x24567b,0x166b78,0xb13148,0x954658,0x264b79,0x315179,0xc64a4c};
    int body=walls[id%8],roof=roofs[id%8],dark=0x512c42;
    if(look){
        body=valley.wall[(id+id/4)%4];roof=valley.ridge[id%2];dark=valley.casing;
    }
    float k=scale;
    float H=2.05f+(floors-1)*1.41f,peak=1.79f+.45f*rnd(id*63),span=1.48f;
    float elev=atan2f(peak,span);
    turnAt(foot,turn);
    auto at=[&](float x,float y,float z){return foot+V{x,y,z}*k;};
    auto box=[&](float x,float y,float z,float w,float h,float d,int col,float edge=.034f,int mat=PLASTIC,float tilt=0){
        parcel(at(x,y,z),V{w,h,d}*k,col,edge*k,mat,tilt);
    };
    box(0,H*.5f-.09f,0,span,H*.5f+.085f,1.28f,body,.087f);
    box(0,.065f,0,span+.057f,.21f,1.33f,roof,.055f);
    if(floors>1)box(0,1.897f,0,span+.059f,.078f,1.32f,look?valley.trim:icing,.031f);
    int wnd=rnd(id*101)>.51?0xffb23d:0xffd967;
    if(look)wnd=valley.candle[rnd(id*101)>.51f?0:1];
    for(int sign:{-1,1}){
        V n=Z*sign;
        tri(proj(at(-span,H,sign*1.27f),n),proj(at(span,H,sign*1.27f),n),proj(at(0,H+peak,sign*1.27f),n),rgb(body),PLASTIC);
        float extent=hypotf(span,peak)*.5f+.365f;
        float tilt=-sign*elev;
        box(sign*span*.5f,H+peak*.5f,0,extent,.181f,1.56f,roof,.102f,PLASTIC,tilt);
        box(sign*(span*.5f+.172f),H+peak*.5f+.154f,0,extent+.041f,.16f,1.651f,0xe4f2ff,.157f,SOFT,tilt);
        V ridge=at(sign*(span*.5f+.172f),H+peak*.5f+.154f,1.62);
        for(int j=0;j<8;j++){
           float r=(j/7.f-.5f)*extent*1.92f;
           V v=ridge+X.rot(tilt)*(r*k);
           egg(v,V{.295f,.093f+.108f*rnd(55*j+id*89+216*sign),.157f}*k,snow,SOFT,tilt);
           if(j%2==0){
              V lampPos=v-Y.rot(tilt)*(.206f*k)+Z*.074f*k;
              ball(lampPos,.052f*k,look?valley.pin:butter,GLOW);lightAt(lampPos,.385f*k,0xffb34e,42);
           }
        }
        // Cedar shutters and corner posts.
        box(sign*1.371f,H*.5f,1.26f,.07f,H*.5f,.062f,look?valley.trim:icing);
        for(int j=0;j<floors;j++){
           float y=1.069f+1.45f*j;
           lightWindow(at(sign*.922f,y,1.319f),.289f*k,.419f*k,k,wnd,dark);
           if(j)lightWindow(at(0,y,1.319f),.221f*k,.398f*k,k,look?valley.candle[1]:0xffd27c,dark);
           for(int i:{-1,1}){
              box(sign*1.493f,y,i*.56f,.077f,.467f,.38f,dark);
              box(sign*1.558f,y,i*.56f,.03f,.381f,.322f,wnd,.02f,GLOW);
              box(sign*1.594f,y,i*.56f,.025f,.397f,.032f,dark);
              box(sign*1.593f,y,i*.56f,.025f,.029f,.325f,dark);
              lightAt(at(sign*1.61f,y,i*.56f),1.294f*k,wnd,84);
           }
        }
    }
    stick(at(0,H+peak+.222f,-1.56),at(0,H+peak+.222f,1.61),.198f*k,snow,SOFT);
    V attic=at(0,H+peak*.299f,1.319f);
    disc(attic,Z,.364f*k,dark);
    disc(attic+Z*.033f*k,Z,.284f*k,wnd,GLOW);
    for(V v:{X,Y})stick(attic+Z*.066f*k-v*.28f*k,attic+Z*.066f*k+v*.28f*k,.029f*k,dark);
    lightAt(attic+Z*.076f*k,1.61f*k,wnd,109);
    box(0,.659,1.331,.359,.693,.077,roof,.065);
    egg(at(0,1.316,1.331),V{.36,.35,.084}*k,roof,PLASTIC);
    disc(at(0,1.224,1.427),Z,.139f*k,look?valley.pin:butter,GLOW);
    ball(at(.204,.673,1.425),.053f*k,0xffc13b,BRASS);
    box(0,.109,1.599,.569,.104,.345,look?valley.trim:icing,.093f,SOFT);
    float u=-.913f*((id%3)?1:-1);
    box(u,H+peak-.654f,-.428,.256,.962,.257,look?valley.chimney:brick,.052f);
    box(u,H+peak+.167f,-.428,.329,.122,.334,0x812944,.042f);
    egg(at(u,H+peak+.31f,-.428),V{.416,.14,.43}*k,snow,SOFT);
    turnAt({},0);
}
// Low polygon branch skirts for the distant sugar pines.
void sugarPine(V p,float H,int id){
   if(!visible(p+Y*H*.54f,.592f*H))return;
   tube(p,p+Y*(.41f*H),H*.046f,0x613846);
   for(int j=0;j<3;j++){
       float r=H*(.241f-.043f*j);
       V base=p+Y*((.087f+j*.226f)*H);
       float ht=H*(.437f-.014f*j);
       for(int s:{0,1}){
          grid(28,5,[&](float a,int i){
             V d=Z.yaw(a);
             float u=i*.2f,v=.092f*cosf(id*6.51f+7*a*j+5*a);
             float rr=r*(1-u)*(1+.17f*s-.28f*u);
             V q=base+d*rr+Y*(u*ht+r*(v*(1-u)+.213f*s));
             return proj(q,(d+Y*(.534f+.26f*(1-u))).unit());
          },s?(id%2?0xc5defa:0xabccee):0x155374,s?SOFT:SATIN);
       }
       for(int i=0;i<12;i++){
          float a=tau*i/12;
          V q=base+Z.yaw(a)*r*1.117f+Y*(r*(.218f+.079f*cosf(id*6.51f+7*a*j+5*a)));
          egg(q,{r*.304f,r*.103f,r*.224f},0xc9e5fc,SOFT,0,a);
          if(!(id%3)&&i%2==0)bulb(q-Y*r*.138f+Z.yaw(a)*r*.053f,H*.013f);
       }
   }
   if(id%5==0)star(p+Y*(H*.997f),H*.069f,0xffcd64,.16f,true);
}
static constexpr float runSpeed=TRAIN_SPEED,wagonPitch=2.78f,curveR=18.6f;
float phaseOf(int j,float sec)const{return (-runSpeed*sec+(j+1)*wagonPitch)/curveR;}
V track(float angle,float off=0)const{return {sinf(angle)*(curveR+off),-.595f,-5.52f+cosf(angle)*(curveR+off)};}
V rooftop(int j,float sec)const{return track(phaseOf(j,sec))+Y*2.349f;}
V lanternHead(int j)const{return j?V{3.31f,1.268f,8.385f}:V{-2.63f,1.558f,10.38f};}
void locomotive(){
    for(int i=-49;i<49;i++){
        float a=i*.026f;
        V q=track(a);
        if(!visible(q,1.32f))continue;
        for(int side:{-1,1}){
            V p=track(a,side*.479f);
            tube(p-Y*.092,track(a+.026f,side*.479f)-Y*.092,.069,0x63354b);
        }
        turnAt(q,a);
        parcel(q-Y*.283f,{.172f,.139f,.684f},0x895153,.053f);
        parcel(q-Y*.55f,{.295f,.209f,.806f},0x8aa9c2,.08f);
        turnAt({},0);
    }
    // The train clears the square on the first choral downbeat of 2027.
    float at=trainTime();
    for(int j=-1;j<=2;j++){
        float u=phaseOf(j,at);
        if(fabsf(u)>1.35f)continue;
        V p=track(u);
        if(!visible(p+Y,2.86f))continue;
        auto v=[&](float x,float y,float z){return p+V{x,y,z};};
        auto box=[&](float x,float y,float z,float X,float Y,float Z,int col,float r=.04f,int m=PLASTIC){
            parcel(v(x,y,z),{X,Y,Z},col,r,m);
        };
        int c=j<0?0xdd4051:j==0?0x29898f:j==1?0xe66c5d:0x42739d;
        turnAt(p,u);
        box(0,.46f,0,1.28f,.157f,.713f,night,.093f);
        box(0,.612f,0,1.26f,.117f,.721f,brick);
        box(0,.692f,0,1.232f,.036f,.751f,metal);
        stick(v(-1.462f,.462f,0),v(1.462f,.462f,0),.08f,metal,BRASS);
        // Positive rotation rolls left as the train enters the square.
        float rot=(runSpeed*at-(j+1)*wagonPitch)/.349f;
        for(float x:{-.779f,.779f}){
            V m=v(x,.256,.618f);
            tube(m-Z*1.276f,m,.349f,night);
            disc(m,Z,.35f,night);disc(m+Z*.015f,Z,.265f,brick);ring(m+Z*.016f,Z,.276f,.026f,metal,BRASS);
            for(int n=0;n<4;n++){
                V spoke=Y.rot(rot+PI*.25f*n)*.235f;
                tube(m+Z*.039f-spoke,m+Z*.039f+spoke,.021f,0xe5a161,BRASS);
            }
            ball(m+Z*.063f,.113f,metal,BRASS);
            stick(m+Z*.071f,m+Z*.071f+Y.rot(rot)*.247f,.051f,0xffc353);
        }
        V axle=v(0,.256,.724)+Y.rot(rot)*.228f;
        stick(axle-X*.779f,axle+X*.779f,.056f,0xffda88,BRASS);
        if(j<0){
            V cap=v(-1.27f,1.218,0);
            tube(cap,cap+X*1.69,.525f,c);
            disc(cap,X*(-1.f),.519f,night);
            for(int i=0;i<3;i++)ring(cap+X*(.101f+.394f*i),X,.535f,.043f,metal,BRASS);
            box(.699,1.387,0,.521,.762,.714,c,.094);
            lightWindow(v(.699,1.577,.716),.307,.354,.728,butter,night);
            box(.698,2.164,0,.717,.119,.831,0x157679,.094);
            box(.698,2.259,0,.736,.089,.846,snow,.082,SOFT);
            V stack=v(-.747,1.636,0);
            tube(stack,stack+Y*.672,.214,night,PLASTIC,false,.304);
            ring(stack+Y*.672,Y,.294,.084,brick);
            ring(stack+Y*.484,Y,.273,.035,metal,BRASS);
            ball(v(-1.248,1.283,.062),.218,butter,GLOW);
            lightAt(v(-1.479,1.283,.062),2.149,0xffb85b,138);
            headlit=true;
            headlight=track(u-.142f,.64f);
            // Brass emblem sits clear of the boiler hoops.
            disc(v(-.446,1.208,.562),Z,.257,0xad4642);
            ring(v(-.446,1.208,.581),Z,.248,.019,metal,BRASS);
            star(v(-.446,1.208,.592),.222,0xffe789,.067,true);
        }else{
            box(0,1.294,0,1.156,.727,.673,c,.127);
            box(0,1.029,.671,1.094,.05,.027,0xffcd58);
            for(int i=-1;i<=1;i++){
                V m=v(i*.703f,1.545,.686);
                lightWindow(m,.232,.29,.606,i?0xffc55d:0xffeb97,night);
            }
            box(0,2.017,0,1.268,.142,.799,0x863446,.116);
            box(0,2.198,0,1.262,.151,.841,0xf2f7fe,.14,SOFT);
            for(int i=-5;i<=5;i++){
                ball(v(.214f*i,2.062f,.794f),.056,i%2?0xff9e55:0xfff3ac,GLOW);
            }
        }
        turnAt({},0);
    }
}
void beacon(V p,float k=1){
    if(!visible(p-Y,2.84f))return;
    V stem=p-Y*(.927f*k);
    tube({p.x,-1.36f,p.z},stem,.092f*k,night);
    V root={p.x,-1.22f,p.z};
    egg(root+Y*.111f,{.255,.141,.255},0x22364f,PLASTIC);
    tube(root,root+Y*.533,.179f,night,SATIN,false,.093f);
    ring(root+Y*.167,Y,.163f,.031f,metal,BRASS);
    egg(root+V{.19,.057,.161},{.381,.218,.276},snow,SOFT,.13);
    for(float h:{.69f,1.012f,1.263f})ring(p-Y*k*h,Y,.096f*k,.043f*k,metal,BRASS);
    tube(p-Y*(.871f*k),p-Y*(.266f*k),.227f*k,0xffce62,GLOW,false,.312f*k);
    for(int i=0;i<4;i++){
       V d=Z.yaw((i+.5f)*PI*.5f);
       stick(p+(d*.223f-Y*.848f)*k,p+(d*.299f-Y*.27f)*k,.026f*k,night);
    }
    egg(p-Y*(.847f*k),V{.286,.114,.286}*k,metal,BRASS);
    egg(p-Y*(.245f*k),V{.415,.143,.415}*k,brick,PLASTIC);
    egg(p-Y*(.126f*k),V{.391,.128,.391}*k,snow,SOFT);
    lamp(p+V{0,-.523f,.297f}*k,k*1.74f,0xffac46,62);
}
void moon(){
    V a=miniature({-9.19f,24.89f,-12.61f});
    if(!visible(a,5/villageScale))return;
    float r=3.034f/villageScale;
    auto point=[&](float f,bool inside){
       float q=inside?1.974f+f*2.335185f:1.011f+f*4.261185f;
       V b={r*((inside?.8962f:0.f)+cosf(q)*(inside?.9197f:1.f)),r*sinf(q)*(inside?.9197f:1.f),0};
       return a+b.rot(.512f);
    };
    for(int j=0;j<66;j++){
       float u=j/66.f,v=(j+1)/66.f;
       rectangle(point(u,0),point(v,0),point(v,1),point(u,1),Z,0xffdf94,GLOW);
    }
    lamp(a-X*(1.43f/villageScale),7.35f/villageScale,0xffbd65,54);
}
void villager(V p,int j,float k){
    if(!visible(p+Y*k*.82f,k*1.59f))return;
    float nudge=.113f*bump((yearBeat-.48f-.19f*j)/.357f);
    V body=p+Y*k*(.565f+nudge), m=body+Y*k*.776f;
    ball(body,k*.608f,0xf6fbff,SOFT);
    ball(m,k*.437f,0xf6fbff,SOFT);
    ring(m-Y*k*.349f,Y,k*.415f,k*.076f,j?0xcc393e:0x346286,SOFT);
    for(int s:{-1,1}){
        V a=m+V{.158f*s,.065f,.406f}*k;
        ball(a,.041f*k,ink,VELVET);
        V arm=body+V{.425f*s,.21f,0}*k;
        stick(arm,arm+V{.41f*s,.201f,0}*k,k*.032f,0x654022);
        ball(body+V{0,.147f*s,.59f}*k,.057f*k,ink,VELVET);
    }
    tube(m+Z*(k*.381f),m+Z*(k*.699f)+X*(j?-.142f:.142f),k*.071f,0xea7d21,SOFT,false,.012f);
}
// The conductor stands in front of the stepped choir risers. At the
// apron the broad snow cap, rather than the hill below, is the visible floor.
static constexpr float snowPower=.28f;
float powderTop(float x,float z)const{
    float r2=(sq(x)+sq(z-.32f))/sq(bedWidth);
    return bedBase+bedDepth*powf(max(0.f,1.f-powf(r2,1.f/snowPower)),.5f*snowPower);
}
void village(){
    moonlit=true;
    // Sample the superellipsoid by radius across the playing surface.
    // Sampling by latitude leaves a 15-unit fan at the pole, whose long
    // triangles can clip through the front rank on a low, close pass.
    static constexpr int count=100;
    grid(160,count,[&](float angle,int i){
        float u=float(i)/count;
        float rho=1-sq(1-u);
        float t=powf(rho,2/snowPower);
        float dy=bedDepth*powf(max(0.f,1-t),.5f*snowPower);
        float slope=(i==0?0.f:dy*t/(bedWidth*rho*max(1.e-6f,1-t)));
        V radial=Z.yaw(angle);
        V pos=V{0,bedBase+dy,.32f}+radial*(rho*bedWidth);
        return proj(pos,i==count?radial:(Y+radial*slope).unit());
    },0xc9def9,POWDER);
    // The valley continues beyond the miniature. Low, irregular
    // ridges roll over one another and carry widely spaced stands of fir.
    const auto driftHeight=[&](float x,float z){
        float r=hypotf(x,z-.32f);
        float u=smooth((r-15.8f)/10.1f)*(1-smooth((r-30.4f)/7.83f));
        float front=smooth((z+5.417f)/19.68f);
        float hills=3.46f+1.317f*cosf(x*.253f+z*.074f)+.745f*sinf(z*.472f-.216f*x)
                      +.662f*cosf(.275f*x+.33f*z);
        return powderTop(x,z)-.344f+u*hills*(1-.743f*front);
    };
    {
        grid(128,34,[&](float angle,int i){
            float range=15.88f+22.31f*(i/34.f);
            V p=Z.yaw(angle)*range+Z*.32f;
            float x=p.x,z=p.z;
            p.y=driftHeight(x,z);
            V n={driftHeight(x-.092f,z)-driftHeight(x+.092f,z),.184f,
                 driftHeight(x,z-.092f)-driftHeight(x,z+.092f)};
            return proj(p,n.unit());
        },0xbdd7f7,POWDER);
        for(int i=0;i<32;i++){
            float az=(i+.72f*rnd(i+2598))*tau/32;
            float range=24.37f+6.87f*rnd(372+i*23);
            V p=Z.yaw(az)*range+Z*.32f;
            p.y=max(driftHeight(p.x,p.z),powderTop(p.x,p.z));
            if(i%4==0||abs(p.x)<9.59f||!visible(p+Y*2,6.f))continue;
            float ht=1.95f+2.52f*rnd(i*97+2);
            V root=p-Y*.267f;
            pine(root,ht,181+i*2);
            if(i%3==0)pine(root+V{1.79f,-.117f,.26f},ht*.66f,295+i*2);
        }
    }
    // Snow banks rise in tiers behind the village. The summit is below
    // the moon, with several planes of firs descending towards the square.
    {
       ridgeLayer=true;
       for(int j=0;j<9;j++){
          float a=(j-4)*.326f+.093f*(rnd(j+63)-.5f);
          V p=V{0,-1.7,.32}-Z.yaw(a)*16.69f;
          if(!visible(p+Y*5,11.6f))continue;
          float H=7.67f+5.54f*rnd(j+88)+(j==2?5.6f:j==6?3.86f:j==4?-4.9f:0.f);
          grid(42,20,[&](float q,int i){
             float u=i*.05f;
             V d=Z.yaw(q);
             float r=6.06f*powf(1-u,.683f)*(1+.148f*sinf(5*q+j));
             return proj(p+d*r+Y*(u*H)+X*(1.9f*sinf(.3f+j)*sq(u)),(d+Y*.471f).unit());
          },look?valley.peak:0x5b84bb,SATIN);
          grid(42,16,[&](float q,int i){
             float u=.693f+.061f*sinf(5*q+j)+.022f*cosf(12*q+j);
             u+=(1-u)*i/16.f;
             V d=Z.yaw(q);
             float r=6.24f*powf(max(0.f,1-u),.683f)*(1+.148f*sinf(5*q+j));
             return proj(p+d*r+Y*(u*H+.087f)+X*(1.9f*sinf(.3f+j)*sq(u)),(d+Y*.514f).unit());
          },look?valley.cap:0xabd1f7,SOFT);
       }
       ridgeLayer=false;
       moon();
    }
    for(int j=-8;j<=8;j++){
       V p=V{0,-1.77,.32}-Z.yaw(j*.194f)*14.241f;
       float H=4.66f+.89f*cosf(j*3.95f);
       if(!visible(p+Y*H*.53f,5.51f))continue;
       egg(p,{4.89f,H,4.62f},0xa5c9f1,SOFT);
       sugarPine(p+Y*(H-.37f),2.828f+3.21f*rnd(j*7+412),j+8);
    }
    for(int j=-4;j<=4;j++){
       V p=V{0,.3,.32}-Z.yaw(.395f*j)*12.721f;
       if(!visible(p+Y*2,5.67f))continue;
       egg(p-Y*2.14,{4.12,3.579,4.14},0xbad9fb,SOFT);
       if(j)chalet(p+Y*.936f,1.04f+.173f*rnd(73+j),-.31f*j,21+j,(j%2==0)?2:1);
    }
    // Hand placed chalets keep Main Street and the toy train clear.
    for(int side:{-1,1}){
       float s=float(side);
       chalet({s*12.87f,-.968f,7.39f},1.37f,-s*.66f,side<0?6:3,2);
       chalet({s*7.55f,-1.19f,6.584f},1.213f,-s*.498f,side<0?4:2,1);
       chalet({s*7.22f,-1.207f,-2.81f},1.355f,-s*.401f,side<0?0:1,2);
       chalet({s*7.717f,-1.42f,15.831f},1.061f,-s*.873f,side<0?3:6,1);
       chalet({s*11.32f,-1.42f,13.454f},.996f,-s*.749f,side<0?0:4,1);
       for(int i=0;i<9;i++){
          static const V group[]={
            {4.254f,-1.411f,-4.18f},{6.103f,-1.215f,1.868f},{8.443f,-1.28f,1.151f},
            {10.401f,-1.27f,4.623f},{5.413f,-1.28f,8.969f},{5.29f,-1.289f,16.498f},
            {15.9f,-1.46f,9.68f},{8.996f,-1.39f,15.272f},{15.1f,-1.25f,-4.165f}};
          V p=group[i]*V{s,1,1};
          if(!visible(p+Y*2.76f,5.34f))continue;
          float h=i==0?7.45f:i==1?5.45f:i==4?3.91f:i==5?3.81f:3.914f+2.98f*rnd(43*i+9*side);
          if(i<=1)pine(p,h,41*i+side*3);
          else sugarPine(p,h,i+side*13);
          egg(p,{1.52f,.452f,1.52f},0xe1f0ff,SOFT);
       }
       for(int i=3;i<15;i++){
          V p={s*(2.617f+.229f*i),-1.215f,4.189f+.426f*i};
          if(!visible(p,1.24))continue;
          egg(p,{.77f,.28f+.286f*rnd(side+i),.681f},snow,SOFT);
       }
       for(int i=4;i<9;i++){
          V p={s*(2.68f+i*.239f),-1.22f,5.68f+.609f*i};
          if(!visible(p,1.71f))continue;
          stick(p,p+Y*.839f,.068f,brick);
          ball(p+Y*.892f,.118f,snow,SOFT);
          if(i<8)for(float h:{.37f,.673f})stick(p+Y*h,p+V{s*.239f,h,.609f},.069f,0xb3544f);
       }
       for(int i=1;i<4;i++)beacon({s*(3.28f+i*1.392f),1.f+.29f*(i%2),3.99f+1.412f*i},.92f);
    }
    beacon(lanternHead(0));beacon(lanternHead(1));
    moonlit=false;
    villager({-2.516f,-1.198f,7.28f},1,.682f);
    villager({2.969f,-1.186f,9.284f},0,.738f);
    locomotive();
}
