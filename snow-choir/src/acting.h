// The little conductor sings three solo responses during the coda.
float syllable(int channel)const{
  float v=0;
  for(auto &a:music)if(a.band==channel){
    float dt=t-a.t;
    if(dt<-.05f||dt>a.duration)continue;
    v=max(v,smooth((dt+.043f)/.095f)*(.75f+.25f*bump((dt-.06f)/.11f))*smooth((a.duration-dt)/.124f));
  }
  return v;
}
