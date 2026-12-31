static float falloff(float u){return expf(-u*u);}
// Air between the ridge, the high street and the orchestra. All strokes
// are fixed to the valley or to distant rays, never pinned to the frame.
float wash(float u,float v)const{
   auto dye=[](int x,int y){return rnd(353887u*unsigned(x)+821687u*unsigned(y));};
   int x=floorf(u),y=floorf(v);float f=smooth(u-x),g=smooth(v-y);
   float a=dye(x,y),b=dye(x+1,y),c=dye(x,y+1),d=dye(x+1,y+1);
   return (a+(b-a)*f)*(1-g)+(c+(d-c)*f)*g;
}
V winterSky(V axis)const{
   float x=axis.x,y=axis.y;
   float f=wash(10*x,36*y),l=wash(34*x+2.7f,100*y);
   float br=(.65f*f+.35f*l-.5f);
   float height=y-.036f*x-.012f*br;
   V shoulder=look==10?V{166,174,178}:look==6?V{108,175,198}:look==7?V{32,112,144}:V{45,61,104};
   V glow=mix(rgb(valley.horizon),shoulder,smooth((height+.036f)/.178f));
   V sky=mix(glow,rgb(valley.zenith),smooth((height-.048f)/.19f));
   float streak=height+.056f*x+.021f*f+.005f*l;
   float veil=(.36f+.64f*smooth(1.7f*l))*(1-smooth((y-.133f)/.09f));
   float swift=(.44f+.56f*f)*(.75f*falloff((streak-.119f)/.019f)
                  +.29f*falloff((streak-.15f)/.006f)+falloff((streak-.042f)/.019f));
   float horizon=sq(sat(1-sq((x+.089f)/.52f)-sq((y+.01f)/.16f)));
   sky=sky+((look==6||look==10)?V{72,27,16}:look==7?V{48,32,16}:V{47,20,8})*(horizon+.52f*swift*veil);
   if(look==9){
       float ribbon=smooth((.030f-height-.134f*sq(x))/.113f);
       sky=mix(sky,V{252,172,114},ribbon*(.63f+.118f*br));
   }
   return sky+V{8,10,12}*br;
}
V landscape(V c,V q,V n,int mat,bool summit)const{
   bool ice=mat==SOFT||mat==POWDER;
   V facing=right*n.x+up*n.y+back*n.z;
   float shade=sat(.59f+.42f*facing.y-.25f*facing.x+.13f*facing.z);
   float lift=(look==6||look==10)?1.f:look==7?.78f:.635f;
   float dry=wash(q.x*.82f+q.z*.14f,q.y*1.57f-q.z*.58f);
   float brush=wash(q.x*3.65f+q.z*.68f,q.y*6.82f-q.z*2.64f);
   float m=.76f*dry+.24f*brush-.5f;
   float haze=smooth((-q.z-1.f)/13.f);
   float cloud=smooth((11.1f-q.y+.81f*m)/9.4f);
   if(summit){
       // A diffuse blue plane, lighter at its base. The snow line is
       // softened by air rather than by blurring the entire image.
       V col=mix(rgb(valley.peak),rgb(valley.cap),ice?.54f:.038f);
       float edge=smooth((-.65f*facing.x+.462f*facing.z-.11f+.21f*m)/.91f);
       col=col*(.76f+edge*.196f+m*.044f);
       col=mix(col,rgb(valley.veil),.37f+.36f*cloud+.061f*m);
       col=col+V{47,22,9}*(cloud*((look==6||look==10)?1.f:.306f))+V{11,8,9}*m;
       if(look==9)col=col+V{29,13,3}*cloud+V{45,29,18}*(.85f*firstLight);
       return col;
   }
   float x=abs(q.x);
   auto pool=[](float a,float b){return sq(sat(1-a*a-b*b));};
   float night=1-.73f*firstLight;
   float halo=pool((x-5.25f)/2.2f,(q.z-8.62f)/3.02f)
             +.68f*pool((x-5.42f)/2.3f,(q.z+.15f)/2.56f)
             +.45f*pool((x-8.93f)/2.92f,(q.z-14.57f)/2.56f);
   if(ice){
       // Pale blue bounce, cooler occluded facets, warm, broken light on ridges.
       float l=c.dot({.263f,.631f,.106f});
       c=mix(c,V{.914f,1.007f,1.076f}*l,.42f);
       float patch=shade*(.18f+.82f*smooth((shade+.46f*m-.75f)*4.f));
       float skyLight=patch*(.53f+.47f*smooth((12.9f-q.z)*.64f));
       c=c+V{24,16,8}*(skyLight*lift*night);
       if(mat==POWDER){
          float edge=smooth((x-2.468f)/4.12f);
          float light=smooth((q.z-9.877f)*.306f);
          c=c*(1-.175f*edge-.112f*light);
          c=c+V{7,14,25}*light;
          float core=pool((x-.6f)/4.74f,(q.z-6.41f)/3.86f);
          c=c+V{16,7,0}*(core*night);
       }else{
          c=c*mix({.49f,.62f,.71f},{.968f,.996f,1.f},shade);
          // Warm bounce on the underside of overhanging snow.
          c=c+V{39,17,3}*((1-shade)*(.52f+dry)*night);
       }
       c=c+V{86,40,5}*(halo*night*(.73f+.33f*dry));
   }else{
       // Umber timber and rough plaster. Cold light is weak on the
       // eaves, but travels up the walls from the windows.
       float sill=.39f+.61f*falloff((q.y-1.06f)*.735f);
       c=c*(.79f+.193f*shade)+V{22,8,1}*((.68f+.53f*dry)*sill*night);
       c=c+V{8,13,16}*(sat(facing.y)*.56f);
   }
   c=c+V{12,13,13}*(m*(1-.68f*haze));
   c=mix(c,rgb(valley.veil),(.087f+.251f*haze)*haze);
   if(look==10&&!ice)c=c*V{1.038,.961,.928};
   if(look==10&&ice){
       float gray=c.dot({.26f,.64f,.1f});
       c=mix(c,V{1.014f,1.0f,.994f}*gray,.624f);
       c=c+V{10,4,0}*shade;
   }
   if(look==9)c=c+V{24,16,7}*((.2f+.8f*shade)*firstLight);
   return c;
}
