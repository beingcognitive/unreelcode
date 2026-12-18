#pragma once
// A single orbit frame. +Z recedes. The near side travels right, the
// far side returns to the left below the departing whale.
struct CirclingShoal {
 static constexpr int count=1660;
 V center;
 float incline,bank,spread;
 CirclingShoal(float t){
    // The light enters the middle of the school, then drops below it.
    V route=fall(t);
    float enter=sm(25.66f,23.8f,t),leave=sm(30.2f,34.4f,t);
    center={route.x-.071f*leave,route.y-.122f*enter+.306f*leave,.041f};
    bank=-.186f+.099f*sm(25,31,t);
    incline=acosf(.37f+.211f*sm(24.8f,29.7f,t));
    spread=.81f+.29f*sm(24.1f,28.7f,t)+.61f*sm(29.5f,34.4f,t);
 }
 float perspective(float z)const{return 1/(1+.95f*(z-center.z));}
 // Every radius has the same origin and normal. Lift is the small
 // excursion of an individual through the thickness of the school.
 V project(float radius,float phase,float lift)const{
    V d=V{radius*cosf(phase),radius*sinf(phase),lift}.yz(incline).xy(bank);
    float k=perspective(center.z+d.z);
    return center+V{d.x*k,d.y*k,d.z};
 }
 struct Minnow{ V q; float span,axis,side,flick,glint,alpha; };
 Minnow fish(int i,float t)const{
    Rng g{unsigned(i*97+2112)};
    float track=powf(g.f(),.76f),seed=tau*g.f();
    float speed=1.04f-.635f*track+.041f*g.s();
    float a=seed+(t-25)*speed+.094f*sinf(5*seed+8*track);
    float rad=(.115f+.269f*track+.021f*sinf(3*a-.57f*t+track*4)+.014f*g.s())*spread;
    float lift=(.009f+.037f*track)*g.s()+.012f*sinf(3*a-t+6*track);
    V q=project(rad,a,lift);
    float near=sm(.32f,-.32f,q.z);
    float span=(.0027f+.0046f*sq(g.f()))*spread*perspective(q.z)*(.89f+.23f*near);
    V d=project(rad,a+.018f,lift)-project(rad,a-.018f,lift);
    float side=sqrtf(d.x*d.x+d.y*d.y)/max(.00001f,d.len());
    float axis=atan2f(d.y,d.x)+.084f*sinf(4.1f*t+seed*11);
    float glint=sq(pos(cosf(2.76f*t+7*a+i)))*side;
    float alpha=(.44f+.42f*near)*(.58f+.42f*g.f());
    alpha*=.82f+.18f*cosf(3*a-1.4f*t+track*4);
    return {q,span,axis,side,sinf(12*t+i),glint,alpha};
 }
};
