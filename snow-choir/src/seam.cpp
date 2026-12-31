// Geometric regression for the opening. Sample the back, front and side
// of every cut circle, including portions hidden behind the front glass.
#define CHECK_POSES
#define main production_main
#include "midnight.cpp"
#undef main
int main(){
    width=180;height=320;fps=60;
    Show s;
    readMusic();
    int visible=0,inside=0,rays=0,body=0,collar=0,full=0;
    float maxerr=0,maxproj=0,limit=1e4f,prev=1e5f;
    const V pivot={centre.x,seat,centre.z};
    auto bounds=[&](float sec){
        s.seek(sec);s.start(s.camera());s.eye=inRoom(s.eye);
        float x[2]={1.e6f,-1.e6f},y[2]={1.e6f,-1.e6f};
        V a=(s.eye-centre).unit(),right=Y.cross(a).unit(),up=a.cross(right);
        float c=radius/(s.eye-centre).len();
        for(int j=0;j<720;j++){
            V n=a*c+(right*cosf(j*tau/720)+up*sinf(j*tau/720))*sqrtf(1-c*c);
            auto p=s.projectWorld(centre+n*radius,Y).p;
            x[0]=min(x[0],p.x);x[1]=max(x[1],p.x);y[0]=min(y[0],p.y);y[1]=max(y[1],p.y);
        }
        return V{(x[1]-x[0])/width,(x[1]-x[0])/(y[1]-y[0]),(x[1]+x[0])/(2*width)};
    };
    for(float f:{0.f,1.6f,3.2f,4.8f,5.8f}){
        V p=bounds(f);
        printf("t %.2f   width %.4f   ratio %.4f   centre x %.4f\n",f,p.x,p.y,p.z);
        if(f==0&&!(p.x>.155f&&p.x<.213f&&p.z>.60f&&p.z<.76f))return 2;
        if(abs(p.y-1)>.010f)return 3;
    }
    for(int i=0;i<=int(ENTRY*60);i++){
        s.seek(i/60.f);s.start(s.camera());s.eye=inRoom(s.eye);
        float clearance=(s.eye-centre).len()-radius;
        if(clearance>prev+.0003f)return 4;
        prev=clearance;
        if(i==int(ENTRY*60))break;
        if(clearance<=0)return 5;
        for(int j=0;j<720;j++){
            V radial=Z.yaw(j*tau/720.f);
            V point=pivot+radial*cutRadius;
            V n=(point-centre).unit(),q=(point-s.eye).unit();
            float e=abs((point-centre).len()-radius);
            maxerr=max(e,maxerr);
            if(e>.00001f)return 6;
            // The aperture and the lathe meet in 3D and therefore in the
            // actual projected image, off-axis and on, through the orbit.
            for(float step:{-.046f,.046f,.29f,.63f}){
                V target=point+radial*step;
                auto p=s.projectWorld(target,Y).p;
                if(p.z<=0 || p.x<0 || p.x>s.w || p.y<0 || p.y>s.h)continue;
                auto dir=s.lensRay(p.x,p.y);
                Show::SeatHit base;
                if(!s.pedestal(s.eye,dir,base)){fprintf(stderr,"Seam gap t=%.4f j=%d step=%.3f\n",i/60.f,j,step);return 7;}
                auto hit=s.shellRay(dir);
                auto uv=s.projectWorld(base.point,Y).p;
                maxproj=max(maxproj,hypotf(p.x-uv.x,p.y-uv.y)*6.f);
                if(step<0){
                    if(!hit.hits){fprintf(stderr,"Missing crystal %d %d\n",i,j);return 8;}
                    inside++;
                }else if(n.dot(q)<-.13f){
                    if(hit.hits||base.depth>.0001f){fprintf(stderr,"Seat overlaps glass %d %d %.2f\n",i,j,step);return 9;}
                    visible++;
                }
                rays++;
            }
        }
        // The waist is narrower than the foot. Horizontal scanlines are
        // connected. Vertical lines at the rolled lip can see the background.
        if(i%2==0 && i<roundf(ENTRY*60))for(int y=0;y<320;y++){
            int state=0;
            for(int x=0;x<180;x++){
                V d=s.lensRay(x,y);
                auto glass=s.shellRay(d);
                Show::SeatHit h;
                bool base=!glass.hits&&s.pedestal(s.eye,d,h);
                if(glass.hits||base){
                    if(state==2){
                        fprintf(stderr,"Crack in profile at frame %d x=%d y=%d\n",i,x,y);
                        return 10;
                    }
                    state=1;
                    if(base){if(h.depth>.8f)body++;else collar++;}
                }else if(state==1)state=2;
            }
        }
    }
    printf("Cap and base. %d seam rays, %d inside, %d visible outside. Profile %d+%d. Max radial error %.7g, reprojection %.6f output pixels. Entry error %.8f\n",rays,inside,visible,body,collar,maxerr,maxproj,prev);
    return !(abs(prev)<.0001f && maxproj<.006f && visible>10000 && inside>10000 && body>0);
}
