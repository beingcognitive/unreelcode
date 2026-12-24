// Included inside Show. Local geometry for the little stowaway and the soft-body rig.

float beanAge=0,impulse=0;
float bump(float x)const{return expf(-sq(x));}
float jiggle(int b,float shift=0.f){
  float a=since(b)+shift;
  return cosf(a*(b==2?45:33))*expf(-a*(b==0?8:10));
}
float radial(float h)const{
  // A damped wave travels from the feet to the crown, then rebounds.
  float lag=beanAge-.09f*(h+1);
  float ripple=.078f*expf(-abs(lag)*10)*cosf(lag*33);
  return powf(max(0.f,1-powf(abs(h),2.55f)),.392f)*(1-.086f*h+impulse*ripple);
}
void dumpling(V c,V s,float roll,float yaw,int color){
  auto r=[&](float u){return radial(sinf(u));};
  grid(88,56,[&](float u,int j){
     float a=PI*(j/56.f-.5f),h=sinf(a),k=r(a);
     float dr=(r(min(PI*.5f,a+.001f))-r(max(-PI*.5f,a-.001f)))*500;
     float dy=max(.001f,cosf(a));
     V pt={cosf(u)*s.x*k,h*s.y,sinf(u)*s.z*k};
     V n={cosf(u)*dy/s.x,-dr/s.y,sinf(u)*dy/s.z};
     return proj(c+pt.rot(roll).yaw(yaw),n.unit().rot(roll).yaw(yaw));
  },color,SKIN);
}
