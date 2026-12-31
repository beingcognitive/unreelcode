// The same two halves of the lower body carry every pose, including the
// landing. Both stay inside the same continuous surface as the crown.
struct Cushion {
    struct Half {
        V c,r,inv;
        float field(V p)const{return (((p-c)*inv).len()-1.f)*.48f;}
        // Support point of the deformed ellipsoid in a local direction.
        V support(V g)const{return c+(r*g).unit()*r;}
    } base[2];
    bool active=false;
    void pose(float q,float drive,float phrase,float landing,float roll){
        active=true;
        float u=.5f-.5f*cosf(tau*(q-.082f));
        float shift=sinf(PI*(q-.208f));
        float settle=cosf(tau*(q-.202f));
        float power=drive*(.89f+.19f*phrase);
        float swing=shift*power;
        float beatLift=u*power;
        float raised=.5f+.5f*shift;
        for(int i=0;i<2;i++){
            float s=i==0?-1.f:1.f;
            float up=beatLift*(i?raised:1.f-raised);
            float plant=beatLift*(i?1.f-raised:raised);
            // The loaded side flattens and spreads, preserving its volume.
            float squish=1.f-.087f*(.56f*plant+.64f*settle*drive+landing*.82f);
            float x=s*(.369f+.026f*up+.028f*landing)+.058f*swing;
            float z=-.191f-.038f*up+.017f*plant;
            float y=-.545f+.195f*up-.49f*x*roll+.012f*plant;
            float spread=1.f/sqrtf(squish);
            V size={.47f*spread,.523f*squish,.806f*spread};
            base[i]={{x,y,z},size,{1.f/size.x,1.f/size.y,1.f/size.z}};
        }
    }
} peach;
float roundBack(V p,float f)const{
    if(!peach.active||p.y>.45f)return f;
    // Gently taper away the bottom of the sphere, leaving a single low
    // scallop on each side. The wider blend belongs on the outer outline.
    float m=smooth((-p.y-.22f)/.76f);
    float lower=join(peach.base[0].field(p),peach.base[1].field(p),.108f);
    return join(f+.127f*m,lower,.318f);
}
// One common attachment and support rig for the 25 singers and their conductor.
void plant(float q,float power,float phrase,float landing,float tilt,V (&sole)[2]){
    lo.y=-1.405f;
    lo.z=-1.355f;
    peach.pose(q,power,phrase,landing,s.x*sinf(tilt)/(s.y*cosf(tilt)));
    V down={-s.x*ex.y,-s.y*ey.y,0};
    for(int j=0;j<2;j++)sole[j]=peach.base[j].support(down);
}
