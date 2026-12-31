// Surface nets on two rolling slices. All the folded areas between body,
// flippers and toes belong to the same mesh. No capped joints or extra seams.
#ifdef CHECK_POSES
Puff ensemblePose[25],traveller;
V batonStar,batonGrip,hands[2];
float airUnder[25];
bool onScreen[25]{};
V faces[25];
#endif
void skinMesh(const Puff& body,int color){
#ifdef CHECK_POSES
    return;
#endif
    float px=body.s.x*focal/max(.05f,(eye-body.c).dot(back));
    const bool broad=body.broad();
    // Extra samples along the soft dimple keep its silhouette steady.
    const int standard=px>495?53:px>280?43:px>139?35:px>64?25:px>31?19:px>12?14:10;
    const int res=body.lead ? (px>152?48:px>72?35:px>32?25:16) : standard;
    const float step=1.f/res;
    auto lattice=[&](float u){return int(floorf(u*res))-2;};
    int x0=lattice(body.lo.x),y0=lattice(body.lo.y),z0=lattice(body.lo.z);
    int nx=3-x0-lattice(-body.hi.x),ny=3-y0-lattice(-body.hi.y),nz=3-z0-lattice(-body.hi.z);
    int span=nx*ny;
    static thread_local vector<float> values;
    static thread_local vector<Vertex> verts;
    values.resize(2*span);
    verts.resize(2*span);
    auto field=[&](V p){return body.field(p,broad);};
    V col=rgb(color);
    for(int z=0;z<nz;z++){
        int page=(z&1)*span,other=span-page;
        for(int y=0;y<ny;y++)for(int x=0;x<nx;x++)
            values[page+y*nx+x]=field(V{float(x+x0),float(y+y0),float(z+z0)}*step);
        if(!z)continue;
        for(int y=0;y<ny-1;y++)for(int x=0;x<nx-1;x++){
            int i=nx*y+x;
            float *a=values.data()+other+i,*b=values.data()+page+i;
            float h[8]={a[0],a[1],a[nx],a[nx+1],b[0],b[1],b[nx],b[nx+1]};
            unsigned signs=0;
            for(unsigned k=0;k<8;k++)signs|=unsigned(h[k]<0)<<k;
            if(signs==0||signs==255)continue;
            V p{};
            int count=0;
            for(int edge:{1,2,4})for(int k=0;k<8;k++){
                if((k&edge)||!(((signs>>k)^(signs>>(k+edge)))&1))continue;
                float u=h[k]/(h[k]-h[k+edge]);
                p.x+=(k&1)+(edge==1?u:0);
                p.y+=((k>>1)&1)+(edge==2?u:0);
                p.z+=((k>>2)&1)+(edge==4?u:0);
                count++;
            }
            V q=(V{float(x+x0),float(y+y0),float(z+z0-1)}+p*(1.f/count))*step;
            auto normalAt=[&](V p){
               const float e=.0024f;
               return V{field(p+X*e)-field(p-X*e),field(p+Y*e)-field(p-Y*e),
                        field(p+Z*e)-field(p-Z*e)}*(.5f/e);
            };
            V g=normalAt(q);
            q=q-g*(field(q)/max(.01f,g.dot(g)));
            int key=page+i;
            // The bright glint belongs on the crown, not on the crease
            // of every waving hand. Carry a scattering weight in the length
            // of the interpolated normal, and use its direction for lighting.
            float rise=max(0.f,body.core(q,broad));
            float palm=smooth(rise/(body.lead?.045f:.024f));
            float width=body.lead?1.f:.523f;
            float fold=smooth(rise/(.039f*width))*(1-smooth((rise-.051f*width)/(.151f*width)));
            V n=mix(g.unit(),q.unit(),.244f*fold).unit();
            verts[key]=proj(body.world(q),body.normal(n,q.y)*(1-.53f*palm));
            auto quad=[&](int k,int l){
               Vertex a=verts[key],b=verts[key+k],c=verts[key+k+l],d=verts[key+l];
               tri(a,b,c,col,SKIN);tri(c,d,a,col,SKIN);
            };
            if((((signs>>1)^signs)&1)&&y&&z>1)quad(-nx,other-page);
            if((((signs>>2)^signs)&1)&&x&&z>1)quad(-1,other-page);
            if((((signs>>4)^signs)&1)&&x&&y)quad(-1,-nx);
        }
    }
}
