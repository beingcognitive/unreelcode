// A separate layer of far flakes supplies the scale cues over the rooftops.
// Airborne particles move independently in 3D and pass out of focus near the lens.
void starsAndFlurries(){
    for(int i=0;i<316&&firstLight<1.f;i++){
        float x=2*rnd(i*801+652)-1;
        float y=1.93f*rnd(i*903+334)-.69f;
        V axis=V{x,y,-.884f}.unit();
        V p=miniature(centre+axis*(radius*.978f));
        V q=projectWorld(p,Y).p;
        float d=focal/max(.3f,q.z)/villageScale;
        if(q.z<.2f||q.x<0||q.x>=w||q.y<0||q.y>=h)continue;
        float tw=(.75f+.25f*sinf(t*(1.67f+2.71f*rnd(i+7))+i))*(1-firstLight);
        float r=.043f+sq(rnd(i*9+87))*.119f;
        V color=i%5?V{181,229,255}:V{255,211,138};
        speck(frame,q.x,q.y,d*r,color,.66f*tw,.616f,q.z,true);
    }
    for(int i=0;i<2830;i++){
        float phase=rnd(i*135+146);
        float v=1.38f+1.89f*rnd(i*1193+7);
        float k=phase+t*v/44.f;
        float y=40.f-44.f*(k-floorf(k));
        float x=52.81f*(rnd(i*231+721)-.5f)+.883f*sinf(t*.91f+i)+.615f*cosf(y*.516f+i);
        float z=52.58f*(rnd(i*967+55)-.5f)+.452f*sinf(i+t*.677f);
        V p={x,y,z};
        float bound=smooth((radius-(inRoom(p)-centre).len())/1.36f);
        if(bound<=0)continue;
        V q=projectWorld(p,Y).p;
        if(q.z<.667f||q.x<-w*.14f||q.x>w*1.14f||q.y<-h*.08f||q.y>h*1.08f)continue;
        float m=focal/q.z;
        float size=rnd(429*i+991);
        float r=m*(.043f+sq(size)*.113f);
        float spread=min(.096f*w,w*.157f*abs(q.z-focus)/(focus*q.z));
        float R=sqrtf(r*r+spread*spread);
        float fall=smooth((q.z-.667f)/2.43f);
        float alpha=bound*fall*(.572f+.413f*size)*min(1.f,r/R);
        float mini=smooth((focus-5.f)/17.f);
        if(p.z>0.f)alpha*=.192f+.49f*mini;
        if(abs(q.x-w*.49f)<w*.289f&&q.y>h*.28f&&q.y<h*.74f)alpha*=.632f;
        if(z>0&&y<8)alpha*=.595f;
        if(alpha<.016f)continue;
        alpha*=flakeVisibility(q,R);
        V col={232,248,255};
        speck(frame,q.x,q.y,R,col,alpha,.417f+.583f*sat(spread/(r+.01f)),q.z);
    }
}
// Resolve a soft, backlit steam cloud on a camera-facing disc at its own
// depth. The warm cap and cool shaded underside evaporate as it rises.
void vapour(V m,float size,float phase,float age,float strength){
    V q=projectWorld(m,Y).p;
    if(q.z<.65f||strength<.006f)return;
    float r=focal*size/q.z;
    float halo=r*1.46f;
    if(r<.5f||q.x<-halo||q.x>w+halo||q.y<-halo||q.y>h+halo)return;
    int left=max(0,int(q.x-halo)),rightEdge=min(w-1,int(q.x+halo+1));
    int top=max(0,int(q.y-halo)),bottom=min(h-1,int(q.y+halo+1));
    float a=cosf(phase),b=sinf(phase);
    for(int y=top;y<=bottom;y++)for(int x=left;x<=rightEdge;x++){
        int i=y*w+x;
        float u=(x-q.x)/r,v=(y-q.y)/r;
        float r2=u*u+v*v;
        if(r2>1.74f)continue;
        float p=a*u-b*v,s=b*u+a*v;
        float scallop=.142f*(sq(p*p-s*s)-4*p*p*s*s)+.097f*p*(p*p-3*s*s);
        float d=sqrtf(r2)-scallop/(.52f+r2*r2);
        float shape=smooth((1.206f-d)/(.57f+.59f*age));
        if(shape<.001f||q.z-.67f*size*shape>buf[i].z+.01f)continue;
        float key=smooth(.652f-.593f*v-.264f*u-.17f*r2);
        V col=mix({186,201,230},{255,250,241},key);
        float soft=1.f-.12f*sq(sat(v+.16f));
        frame[i]=mix(frame[i],col,shape*soft*strength);
    }
}
// Steam releases and the four soft exhaust sounds share absolute times.
// The plume stays in world space as the chimney and camera travel on.
V flue(float phase)const{
    return track(phase)+V{-.747f,2.338f,.02f}.yaw(phase);
}
void chimneys(){
    float sec=trainTime();
    int last=int(floorf(sec/PUFF+.0001f));
    for(int j=last-6;j<=last;j++){
        float when=j*PUFF;
        if(abs(phaseOf(-1,when))>1.32f)continue;
        int index=(j%4+4)%4;
        float push=index<2?.881f:1.034f;
        for(int l=3;l>=0;l--){
            float dt=sec-when-.058f*l;
            if(dt<0.f)continue;
            float u=sat(dt/2.34f);
            float rise=1.f-expf(-dt*2.74f);
            float emitted=phaseOf(-1,sec-dt);
            V stack=flue(emitted);
            V m=stack+V{-.427f*rise+.574f*dt+.084f*sinf(j*3.41f+2.88f*dt)*rise,
                        push*(.719f*rise+1.558f*dt),
                        .114f*sinf(8.3f*u+.49f*j)*rise};
            float r=(.134f+.391f*rise+.244f*dt)*push*(1.f-.168f*l);
            float alpha=(l==0?.885f:.522f-.079f*l)*sq(1.f-u)*smooth(dt/.056f);
            vapour(m,r,j*2.012f+u*2.71f+.29f*l,u,alpha);
        }
    }
}
