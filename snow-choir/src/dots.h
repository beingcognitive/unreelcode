// Anchor each open pupil on the 3D dough, then paint a disk in the image
// plane. Skin squash, depth and yaw can move it, but cannot shear its outline.
// This pass runs before lens blur, snow, glass and final colour grading.
struct Dot {
    V p; float r,depth;
    int who,side;
};
vector<Dot> dots;
void pupil(Vertex v,float scale,float radius,int who,int side){
    V p=v.p;
    if(p.z<.13f)return;
    V view=V{(.5f*w-p.x)/focal,(p.y-.5f*h)/focal,1}.unit();
    float facing=v.n.dot(view);
    if(facing<.31f)return;
    // The far eye appears as a small round point as the conductor turns.
    // Only the radius changes, and only next to the silhouette.
    float r=radius*smooth((facing-.31f)/.231f);
    if(r<.06f||p.x<-r||p.x>w+r||p.y<-r||p.y>h+r)return;
    dots.push_back({p,r,scale,who,side});
}
void roundEyes(){
    const V ink={70.f,37.f,51.f};
    for(const auto& dot:dots){
        const V p=dot.p;
        float r=dot.r;
        float radius=r+.63f;
        const int l=max(0,int(floorf(p.x-radius))),m=min(w-1,int(ceilf(p.x+radius)));
        const int t=max(0,int(floorf(p.y-radius))),b=min(h-1,int(ceilf(p.y+radius)));
        for(int y=t;y<=b;y++)for(int x=l;x<=m;x++){
            int i=y*w+x;
            // Other characters, scarves, mittens and the baton can pass in front.
            const Pixel& surface=buf[i];
            if(surface.m!=SKIN||abs(surface.z-p.z)>.32f*dot.depth)continue;
            float d=sqrtf(sq(x-p.x)+sq(y-p.y));
            float cover=smooth(.5f+(r-d)*.83333f);
            if(r<.85f)cover*=min(1.f,r*1.62f);
            frame[i]=mix(frame[i],ink,cover);
        }
    }
}

// A soft, continuous falloff prevents a moving foreground snowflake from
// reading as a white catchlight. Entire flakes fade, never a hole in a dot.
float flakeVisibility(V p,float radius)const{
    float amount=1;
    for(const Dot& dot:dots){
        if(dot.p.z<p.z||dot.r<.69f)continue;
        float soft=dot.r*1.625f+radius*.853f+1;
        float dx=abs(p.x-dot.p.x);
        if(dx>soft*2.25f)continue;
        float dy=abs(p.y-dot.p.y);
        if(dy>soft*2.25f)continue;
        float d=sqrtf(dx*dx+dy*dy)/soft;
        amount=min(amount,.07f+.93f*smooth((d-.79f)/1.46f));
    }
    return amount;
}
