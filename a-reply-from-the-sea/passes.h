// Show the visible triangles, then view-space normals, then the beauty pass.
// The scan moves diagonally with the first two notes of the turtle's call.
void passes(Camera& s){
 if(s.hits.empty()||s.t>41.64f)return;
 float scan1=1.22f*sm(36.1f,38.96f,s.t)-.12f;
 float scan2=1.22f*sm(38.81f,41.64f,s.t)-.12f;
 for(int y=0;y<s.h;y++)for(int x=0;x<s.w;x++){
   int i=y*s.w+x;
   const auto &q=s.hits[i];
   float u=x/float(s.w)-.5f,v=y/float(s.h);
   float k=v+.132f*u;
   V bg=V{.001f,.004f,.009f}*(.73f+.66f*(1-v));
   V mesh=bg,normal=bg*1.43f;
   if(q.id){
     V n=q.n;
     float key=pos(n.dot(s.light));
     mesh=V{.003f,.013f,.023f}*(1+2*key)+V{.22f,.74f,.72f}*(q.line*(.16f+.43f*key+.24f*(-n.z)));
     normal=V{sq(.5f+.5f*n.x),sq(.5f+.5f*n.y),sq(.5f-.5f*n.z)}*.65f;
   }
   V c=mix(mesh,normal,sm(-.001f,.001f,scan1-k));
   c=mix(c,s.p[i],sm(-.002f,.002f,scan2-k));
   float d=min(abs(k-scan1),abs(k-scan2));
   s.p[i]=c+V{1,.6f,.19f}*(.71f*ga(d*2050)+.038f*ga(d*163));
 }
}
