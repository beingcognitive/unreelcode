// Snow falling throughout the physical volume of the globe. These
// crystals live between the shell and the village. Pitch and tumble vary
// per grain. A projected flake becomes a blur disc as it leaves focus.
void grainOfSnow(V q,float radius,float coc,float angle,float roll,float opacity,V color){
    if(q.z<=.714f||opacity<.008f)return;
    float r=sqrtf(radius*radius+coc*coc);
    if(q.x<-r||q.x>=w+r||q.y<-r||q.y>=h+r)return;
    float soft=sat(coc/max(.031f,r));
    float beta=1-.47f*sq(roll)*(1-soft);
    if(r<1.45f){
        speck(frame,q.x,q.y,r,color,opacity*beta,.89f,q.z);
        return;
    }
    int tt=max(0,int(q.y-r-1)),bb=min(h-1,int(q.y+r+1));
    int ll=max(0,int(q.x-r-1)),rr=min(w-1,int(q.x+r+1));
    float ax=cosf(angle),ay=sinf(angle);
    float mixShape=(1-soft)*smooth((r-1.f)/2.7f);
    float inv=1.f/r;
    float span=.205f+.66f*soft+.33f*inv;
    for(int y=tt;y<=bb;y++)for(int x=ll;x<=rr;x++){
       int i=y*w+x;
       if(q.z>buf[i].z+.03f)continue;
       float dx=(x-q.x)*inv,dy=(y-q.y)*inv;
       float u=dx*ax-dy*ay,v=(dx*ay+dy*ax)/beta;
       float r2=u*u+v*v;
       if(r2>=1.05f)continue;
       float hex=max(abs(u),.5f*abs(u)+.866025f*abs(v));
       float d2=r2+(hex*hex*1.117f-r2)*mixShape;
       float glint=(1.f-.094f*dy-.054f*dx);
       float b=opacity*smooth((1.01f-d2)/span)*(1-.182f*soft*d2);
       V tint=color*glint+V{8,9,10}*((1-soft)*sq(sat(1-(v+.211f)*(v+.211f)*6)));
       frame[i]=mix(frame[i],tint,b);
    }
}
void betweenGlassAndSquare(){
    float sec=film();
    if(sec>ENTRY+1.89f)return;
    float away=1-smooth((sec-ENTRY-.35f)/1.54f);
    float depth=1-smooth((sec-ENTRY+.81f)/1.98f);
    for(int j=0;j<2580;j++){
        float seed=rnd(j*4237+803),wind=rnd(j*19+543);
        float speed=(.714f+1.16f*rnd(771+j*191));
        float a=rnd(44197+j*271)+speed*sec/47.7f;
        float y=43.71f-47.7f*(a-floorf(a));
        float z=53.228f*(rnd(j*901+367)-.5f)+.277f*sinf(sec*.889f+j);
        float x=52.648f*(rnd(j*151+844)-.5f)+.638f*sinf(sec*(.51f+wind*.652f)+j*1.27f)+.403f*cosf(y*.475f+wind);
        V roomPoint={x,y,z};
        float in=smooth((radius-(roomPoint-centre).len()-.202f)/1.37f);
        if(in<=0.f||y<-.3f)continue;
        V q=projectWorld(miniature(roomPoint),Y).p;
        if(q.z<.75f||q.x<-w*.14f||q.x>w*1.14f||q.y<-h*.092f||q.y>h*1.092f)continue;
        float level=smooth((z+9.13f)/26.f);
        float size=.053f+(.116f+.098f*level)*sq(seed)+.065f*sq(sq(seed));
        float k=focal/(q.z*villageScale);
        float rad=k*size;
        // In a close pass a pinprick stretches into a broad optical disc.
        float blur=w*(.19f+.237f*level)*abs(1/q.z-1/focus);
        float cap=.091f*w;
        float R=sqrtf(sq(rad)+sq(blur));
        float appear=smooth((q.z-1.66f)/4.591f)*(1-smooth((R/cap-.46f)/.54f));
        float fade=.44f+.436f*seed+.072f*sinf(j+sec*(2.07f+wind*1.35f));
        float b=away*appear*in*fade*(.79f+.21f*level)*min(1.f,sqrtf(rad/R));
        b*=1-.69f*smooth((rad/w-.007f)/.045f);
        b*=.48f+.52f*depth;
        if(q.y>h*.53f&&y<12.f)b*=.74f;
        if(b<.017f)continue;
        b*=flakeVisibility(q,R);
        float roll=sinf(fmaf(sec,wind*1.7f+1.27f,j*1.886f));
        V ice=mix({194,222,255},{254,251,249},.21f+.768f*sq(roll));
        grainOfSnow(q,rad,blur,j*1.82f+sec*(wind-.54f)*3.7f,roll,b,ice);
    }
}
