const int snow=0xe7f6ff;
bool visible(V p,float r){
  V v=p-eye;float z=-v.dot(back);
  return z>0&&abs(v.dot(up))<h*.5f*z/focal+1.4f*r&&abs(v.dot(right))<w*.5f*z/focal+1.4f*r;
}
void bulb(V p,float r,int col=0xffdc81){
   if(!visible(p,r))return;
   lamp(p,r*5.2f,col,13);
   ball(p,r*.88f,col,GLOW);
   ball(p+back*r*.65f,r*.46f,0xffecbc,GLOW);
}
