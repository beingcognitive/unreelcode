// Small, soft wool caps. Keep the eyes and cheek silhouettes clear.
void winterWear(const Puff& b,int id,float roll,float yaw){
    if(wardrobe=="plain")return;
    const int colors[]={0x58738d,0xc2737d,0xc39064,0xa7778a,0x719891,0x996f76,0xbc7368};
    int which[]={1,0,2, 2,1,0,2, 0,2,1,0,1, 1,0,2,1,0,2, 2,1,0,2,1,0,1};
    int choice=which[id];
    float r=b.s.x,sign=(id*5+1)%7<3?1.f:-1.f;
    int col=colors[(id*3+id/6+2)%7];
    // Move four pom-poms just into the gaps between the next row's eyes.
    // These fixed seat-specific offsets cannot jitter as the lens moves.
    float rest=id==0?.448f:id==4?-.07f:id==9?-.21f:id==15?-.07f:.317f*sign;
    float lean=rest+.071f*sinf(t*3+id);
    V n=b.basis(Y.rot(lean));
    float tilt=roll+lean;
    if(wardrobe=="soft"){
       // A tiny natural pinch of dough and a single millet flower.
       if(choice==0)return;
       float y=.739f;
       V p=b.world({-.527f*sign,y,.501f});
       if(choice==1){
           for(int j=0;j<5;j++){
              V a=b.basis(Y.rot(tau*j/5));
              ball(p+a*(r*.11f),r*.083f,0xfff0d4,SOFT);
           }
           ball(p+b.ez*(r*.065f),.084f*r,0xf9b360,SOFT);
       }else{
           egg(p,{.157f*r,.106f*r,.118f*r},col,SOFT,tilt,yaw);
           egg(p+b.ey*(.073f*r)+b.ex*(.138f*r),{.147f*r,.112f*r,.116f*r},col,SOFT,tilt,yaw);
       }
       return;
    }
    if(choice==0&&wardrobe!="hats")return;
    float hinge=3.68f*b.bend;
    n=n*cosf(hinge)+b.ez*sinf(hinge);
    V p=b.c+n*(b.s.y*.867f)+b.ez*(b.s.z*sq(.79f+.87f*cosf(hinge))*b.bend);
    if(choice==1||choice==0){
       egg(p,{r*.572f,r*.352f,r*.56f},col,SOFT,tilt,yaw,1,hinge);
       ring(p-n*(r*.018f),n,r*.496f,.091f*r,0xffedd7,SOFT);
       ball(p+n*(r*.393f),r*.159f,0xffefd7,SOFT);
    }else{
       egg(p+n*(.025f*r),{r*.635f,r*.253f,r*.607f},col,SOFT,tilt,yaw,1,hinge);
       ring(p-n*(r*.047f),n,r*.511f,.061f*r,col,SOFT);
       ball(p+n*(r*.293f),r*.086f,col,SOFT);
    }
}
