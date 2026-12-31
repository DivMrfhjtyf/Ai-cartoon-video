# human3d_full.py - one file. Pydroid 3: Pip -> kivy, then Run.
import math
from kivy.config import Config
Config.set('graphics', 'maxfps', '40')
Config.set('input', 'mouse', 'mouse,disable_multitouch')
from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.graphics import Fbo, Rectangle, Color, BindTexture
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout

VS = '''
#ifdef GL_ES
precision highp float;
#endif
attribute vec2 vPosition; attribute vec2 vTexCoords0;
uniform mat4 modelview_mat; uniform mat4 projection_mat;
varying vec4 frag_color; varying vec2 tex_coord0;
void main(){ frag_color=vec4(1.0); tex_coord0=vTexCoords0;
  gl_Position=projection_mat*modelview_mat*vec4(vPosition,0.0,1.0); }
'''
HEAD = '''
#ifdef GL_ES
 #ifdef GL_FRAGMENT_PRECISION_HIGH
  precision highp float;
 #else
  precision mediump float;
 #endif
#endif
varying vec4 frag_color; varying vec2 tex_coord0; uniform sampler2D texture0;
'''
SCENE = HEAD + '''
uniform float uAspect,uYaw,uPitch,uDist,uTime,uHead;
uniform vec3 uTarget,uArmL,uArmR;
uniform vec2 uLegL,uLegR;
const vec3 PIVOT=vec3(0.0,1.02,0.0);
const vec3 SUN=vec3(0.6247,0.4880,0.6100);
const vec3 SUNC=vec3(3.6,2.15,1.05);
mat3 gM, gI;

float hash(vec3 p){ p=fract(p*0.3183099+0.1); p*=17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float noise(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.0-2.0*f);
 return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
  mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z); }
float smin(float a,float b,float k){ float h=clamp(0.5+0.5*(b-a)/k,0.0,1.0); return mix(b,a,h)-k*h*(1.0-h); }
float smax(float a,float b,float k){ return -smin(-a,-b,k); }
float ell(vec3 p,vec3 r){ float a=length(p/r), b=length(p/(r*r)); return a*(a-1.0)/b; }
float cap(vec3 p,vec3 a,vec3 b,float ra,float rb){ vec3 pa=p-a, ba=b-a;
 float h=clamp(dot(pa,ba)/dot(ba,ba),0.0,1.0); return length(pa-ba*h)-mix(ra,rb,h); }
vec2 pick(vec2 a,float d,float id){ return d<a.x ? vec2(d,id) : a; }
vec2 rot(vec2 v,float a){ float c=cos(a), s=sin(a); return vec2(c*v.x-s*v.y, s*v.x+c*v.y); }
vec3 headLocal(vec3 p){ p.xz=rot(p.xz,uHead); return p; }

vec2 head(vec3 q){
 vec3 h=q-vec3(0.0,1.72,0.0);
 float d=smin(ell(h-vec3(0.0,0.022,-0.008),vec3(0.09,0.108,0.104)), ell(h-vec3(0.0,-0.04,0.018),vec3(0.07,0.074,0.076)),0.035);
 d=smin(d,ell(h-vec3(0.0,-0.089,0.064),vec3(0.028,0.022,0.024)),0.022);
 d=smin(d,ell(h-vec3(0.047,-0.016,0.064),vec3(0.026,0.02,0.022)),0.025);
 d=smin(d,ell(h-vec3(0.032,0.031,0.082),vec3(0.034,0.012,0.016)),0.018);
 d=smax(d,-ell(h-vec3(0.033,0.008,0.103),vec3(0.022,0.014,0.022)),0.012);
 float n=cap(h,vec3(0.0,0.018,0.093),vec3(0.0,-0.028,0.117),0.007,0.0115);
 n=smin(n,length(h-vec3(0.011,-0.033,0.103))-0.0085,0.008);
 d=smin(d,n,0.012);
 d=smax(d,-(length(h-vec3(0.007,-0.042,0.111))-0.0036),0.003);
 float ear=ell(h-vec3(0.092,-0.004,-0.004),vec3(0.011,0.03,0.02));
 ear=smax(ear,-ell(h-vec3(0.103,-0.002,0.001),vec3(0.008,0.018,0.011)),0.004);
 d=smin(d,ear,0.008);
 d=smax(d,-ell(h-vec3(0.0,-0.0575,0.096),vec3(0.026,0.0022,0.016)),0.003);
 vec2 r=vec2(d,1.0);
 float lips=min(ell(h-vec3(0.0,-0.0525,0.0885),vec3(0.025,0.0062,0.0105)), ell(h-vec3(0.0,-0.0635,0.0865),vec3(0.022,0.0078,0.011)));
 if(lips<r.x+0.0015) r=vec2(smin(r.x,lips,0.004),7.0);
 vec3 e=h-vec3(0.032,0.007,0.077);
 r=pick(r,length(e)-0.0145,6.0);
 float lid=max(length(e)-0.0162, -(abs(e.y+0.0005)-0.0062+e.x*e.x*22.0));
 r=pick(r,max(lid,-e.z),1.0);
 float hair=ell(h-vec3(0.0,0.032,-0.012),vec3(0.1,0.112,0.114));
 hair=smax(hair,dot(h-vec3(0.0,0.076,0.085),normalize(vec3(0.0,-0.62,0.78))),0.012);
 hair=smax(hair,-(h.y+0.045+h.z*0.55),0.015);
 hair=smax(hair,-ell(h-vec3(0.1,-0.004,0.01),vec3(0.04,0.042,0.038)),0.008);
 if(hair<0.02) hair+=(noise(h*vec3(420.0,120.0,160.0))-0.5)*0.0036;
 return pick(r,hair,5.0);
}

float hand(vec3 q,float c){
 vec3 w=q-vec3(0.315,0.925,0.01);
 float d=ell(w-vec3(0.004,-0.04,0.0),vec3(0.019,0.046,0.036));
 for(int i=0;i<4;i++){
  float l=(i==1||i==2) ? 0.031 : 0.026;
  vec3 a=vec3(0.006,-0.072,0.025-float(i)*0.0165);
  vec3 k=a+vec3(-sin(c),-cos(c),0.0)*l;
  vec3 e=k+vec3(-sin(c*2.3),-cos(c*2.3),0.0)*l;
  d=smin(d,min(cap(w,a,k,0.0088,0.0079),cap(w,k,e,0.0079,0.0068)),0.006);
 }
 return smin(d,cap(w,vec3(-0.004,-0.028,0.028),vec3(-0.012-0.018*c,-0.082+0.012*c,0.054-0.026*c),0.013,0.0085),0.01);
}

vec2 arm(vec3 p,vec3 a){
 vec3 S=vec3(0.188,1.458,-0.012), E=vec3(0.27,1.165,-0.018);
 p.xy=S.xy+rot(p.xy-S.xy,-a.x);
 float sleeve=cap(p,S,vec3(0.238,1.3,-0.012),0.062,0.05);
 float d=cap(p,vec3(0.225,1.345,-0.012),E,0.043,0.034);
 vec2 v=rot(vec2(p.z-E.z,p.y-E.y),-a.y);
 p.z=E.z+v.x; p.y=E.y+v.y;
 d=smin(d,cap(p,E,vec3(0.315,0.925,0.008),0.038,0.023),0.012);
 float b=length(p-vec3(0.317,0.855,0.015))-0.125;
 float hd=b>0.02 ? b : hand(p,a.z);
 return vec2(sleeve,smin(d,hd,0.012));
}

vec2 leg(vec3 p,vec2 a){
 vec3 P=vec3(0.082,0.96,0.0), K=vec3(0.1,0.54,0.004);
 vec2 v=rot(vec2(p.z-P.z,p.y-P.y),-a.x);
 p.z=P.z+v.x; p.y=P.y+v.y;
 float d=cap(p,P,K,0.085,0.052);
 v=rot(vec2(p.z-K.z,p.y-K.y),a.y);
 p.z=K.z+v.x; p.y=K.y+v.y;
 d=smin(d,cap(p,K,vec3(0.112,0.12,-0.008),0.055,0.044),0.015);
 float s=cap(p,vec3(0.113,0.062,-0.03),vec3(0.122,0.046,0.125),0.055,0.043);
 s=smin(s,cap(p,vec3(0.112,0.13,-0.012),vec3(0.113,0.07,-0.01),0.05,0.052),0.02);
 return vec2(d,max(s,0.008-p.y));
}

vec2 body(vec3 p){
 vec3 q=vec3(abs(p.x),p.y,p.z), o=vec3(-p.x,p.y,p.z);
 vec2 aL=arm(p,uArmL), aR=arm(o,uArmR), lL=leg(p,uLegL), lR=leg(o,uLegR);
 float t=ell(q-vec3(0.0,1.385,-0.004),vec3(0.168,0.17,0.108));
 t=smin(t,ell(q-vec3(0.07,1.42,0.035),vec3(0.085,0.062,0.07)),0.05);
 t=smin(t,ell(q-vec3(0.0,1.17,0.0),vec3(0.122,0.16,0.09)),0.09);
 t=smin(t,cap(q,vec3(0.0,1.515,-0.015),vec3(0.165,1.475,-0.015),0.062,0.052),0.05);
 t=smin(smin(t,aL.x,0.028),aR.x,0.028);
 vec2 r=vec2(t,2.0);
 r=pick(r,cap(q,vec3(0.0,1.5,-0.012),vec3(0.0,1.66,0.0),0.056,0.05),1.0);
 r=pick(r,min(aL.y,aR.y),1.0);
 float pl=ell(q-vec3(0.0,0.99,-0.004),vec3(0.142,0.112,0.098));
 r=pick(r,smin(smin(pl,lL.x,0.035),lR.x,0.035),3.0);
 r=pick(r,max(ell(q-vec3(0.0,1.045,-0.002),vec3(0.137,0.2,0.098)),abs(q.y-1.048)-0.018),4.0);
 r=pick(r,min(lL.y,lR.y),4.0);
 float b=length(p-vec3(0.0,1.725,0.0))-0.165;
 if(b<0.03){ vec3 k=headLocal(p); vec2 h=head(vec3(abs(k.x),k.y,k.z)); if(h.x<r.x) r=h; }
 else r.x=min(r.x,b+0.008);
 return r;
}

vec3 toModel(vec3 p){ return gI*(p-PIVOT)+PIVOT; }
vec2 map(vec3 p){ return body(toModel(p)); }
vec2 bound(vec3 ro,vec3 rd){ vec3 o=ro-PIVOT; float b=dot(o,rd), h=b*b-dot(o,o)+1.6;
 if(h<0.0) return vec2(-1.0); h=sqrt(h); return vec2(max(-b-h,0.0),-b+h); }
vec2 march(vec3 ro,vec3 rd){ vec2 bb=bound(ro,rd); if(bb.y<0.0) return vec2(-1.0);
 float t=bb.x;
 for(int i=0;i<110;i++){ vec2 h=map(ro+rd*t); if(h.x<0.00025*t) return vec2(t,h.y); t+=h.x*0.85; if(t>bb.y) break; }
 return vec2(-1.0); }
float shadow(vec3 ro,vec3 rd){ vec2 bb=bound(ro,rd); if(bb.y<0.0) return 1.0;
 float res=1.0, t=max(bb.x,0.006);
 for(int i=0;i<26;i++){ float h=map(ro+rd*t).x; res=min(res,11.0*h/t); if(res<0.02) break; t+=clamp(h,0.008,0.12); if(t>bb.y) break; }
 return smoothstep(0.0,1.0,res); }
vec3 normalAt(vec3 p){ vec2 e=vec2(1.0,-1.0)*0.0007;
 return normalize(e.xyy*map(p+e.xyy).x+e.yyx*map(p+e.yyx).x+e.yxy*map(p+e.yxy).x+e.xxx*map(p+e.xxx).x); }
float ao(vec3 p,vec3 n){ float o=0.0, s=1.0;
 for(int i=1;i<=4;i++){ float h=0.01*float(i*i)+0.004; o+=(h-map(p+n*h).x)*s; s*=0.7; }
 return clamp(1.0-5.0*o,0.0,1.0); }
vec3 sky(vec3 d){
 vec3 c=mix(vec3(0.95,0.5,0.26),vec3(0.16,0.22,0.42),pow(clamp(d.y,0.0,1.0),0.45));
 c=mix(c,vec3(0.1,0.065,0.055),1.0-smoothstep(-0.18,0.02,d.y));
 float s=max(dot(d,SUN),0.0);
 return c+vec3(1.0,0.55,0.2)*(pow(s,8.0)*0.5+pow(s,90.0)*1.2+pow(s,1500.0)*12.0); }
float bumpH(vec3 m,float id){
 if(id<1.5||id>6.5) return noise(m*900.0)*0.6+noise(m*330.0)*0.4;
 if(id<3.5) return noise(m*650.0)*0.5+noise(m*vec3(45.0,22.0,45.0))*3.0;
 return noise(m*vec3(520.0,90.0,200.0))*1.5; }

vec3 shade(vec3 p,vec3 rd,float id,bool hq){
 vec3 n=normalAt(p), m=toModel(p);
 if(m.y>1.6 && abs(m.x)<0.14) m=headLocal(m);
 vec3 mx=vec3(abs(m.x),m.y,m.z);
 if(hq && id<5.5){
  float e=0.0011, b=bumpH(m,id);
  vec3 g=gM*(vec3(bumpH(m+vec3(e,0,0),id),bumpH(m+vec3(0,e,0),id),bumpH(m+vec3(0,0,e),id))-b);
  n=normalize(n-(id<1.5 ? 0.1 : 0.22)*(g-n*dot(g,n)));
 }
 vec3 alb=vec3(0.5); float rough=0.6, F0=0.04, sss=0.0;
 if(id<1.5||id>6.5){
  alb=vec3(0.56,0.31,0.21)*(0.9+0.18*noise(m*38.0));
  alb*=1.0-0.12*smoothstep(0.72,0.86,noise(m*520.0));
  rough=0.46+0.14*noise(m*140.0); F0=0.028; sss=1.0;
  vec3 h=mx-vec3(0.0,1.72,0.0), c=h-vec3(0.044,-0.026,0.078);
  alb=mix(alb,vec3(0.58,0.22,0.16),0.3*exp(-dot(c,c)*1600.0));
  alb*=0.93+0.14*noise(m*210.0);
  alb=mix(alb,vec3(0.36,0.16,0.09),0.35*smoothstep(0.74,0.86,noise(m*330.0))*step(1.62,m.y));
  alb=mix(alb,vec3(0.5,0.3,0.27),0.18*smoothstep(0.55,0.8,noise(m*75.0)));
  vec3 ee=h-vec3(0.032,0.007,0.077);
  float lash=(1.0-smoothstep(0.0006,0.0028,abs(ee.y-0.0058+ee.x*ee.x*22.0)))*step(0.008,ee.z)*step(abs(ee.x),0.0145);
  alb=mix(alb,vec3(0.025,0.015,0.01),0.9*lash);
  float by=h.y-0.0335-0.006*sin((h.x-0.012)*55.0);
  float brow=(1.0-smoothstep(0.0022,0.0062,abs(by)))*smoothstep(0.008,0.015,h.x)*(1.0-smoothstep(0.048,0.06,h.x))*step(0.06,h.z);
  alb=mix(alb,vec3(0.04,0.022,0.012),brow*(0.55+0.45*noise(m*700.0)));
  float st=(1.0-smoothstep(-0.07,-0.04,h.y))*step(0.02,h.z)*step(1.6,m.y);
  alb*=1.0-0.3*st*noise(m*700.0);
  if(id>6.5){ alb=vec3(0.46,0.155,0.135)*(0.85+0.3*noise(m*vec3(1100.0,250.0,500.0))); rough=0.3; }
 } else if(id<2.5){ alb=vec3(0.055,0.135,0.175)*(0.82+0.36*noise(m*520.0)); rough=0.85; }
 else if(id<3.5){ alb=vec3(0.05,0.062,0.088)*(0.8+0.25*(0.5+0.5*sin((m.x+m.y)*2400.0))+0.3*noise(m*26.0)); rough=0.78; }
 else if(id<4.5){ alb=vec3(0.07,0.034,0.018)*(0.85+0.3*noise(m*60.0)); rough=0.3; F0=0.05; }
 else if(id<5.5){ alb=vec3(0.03,0.017,0.009)*(0.5+1.4*noise(m*vec3(520.0,60.0,160.0))); rough=0.36; }
 else {
  vec3 e=mx-vec3(0.032,1.727,0.077); float r=length(e.xy);
  alb=vec3(0.62,0.57,0.53);
  if(e.z>0.0){ alb=mix(alb,vec3(0.16,0.07,0.022),1.0-smoothstep(0.006,0.0068,r));
   alb=mix(alb,vec3(0.004),1.0-smoothstep(0.0025,0.0031,r)); }
  if(e.z>0.0 && r<0.0062 && r>0.003) alb*=0.6+1.0*noise(vec3(atan(e.y,e.x)*16.0,r*500.0,1.0));
  alb*=1.0-0.5*smoothstep(0.001,0.006,e.y);
  rough=0.08;
 }
 float occ=ao(p,n), sh=hq ? shadow(p+n*0.0025,SUN) : 1.0;
 vec3 V=-rd, H=normalize(SUN+V);
 float NL=dot(n,SUN), NLc=max(NL,0.0), NV=max(dot(n,V),0.001);
 float NH=max(dot(n,H),0.0), a2=rough*rough*rough*rough;
 float dd=NH*NH*(a2-1.0)+1.0, D=a2/(3.14159*dd*dd), k=(rough+1.0)*(rough+1.0)/8.0;
 float G=(NV/(NV*(1.0-k)+k))*(NLc/(NLc*(1.0-k)+k));
 float F=F0+(1.0-F0)*pow(1.0-max(dot(V,H),0.0),5.0);
 vec3 diff=vec3(NLc*sh);
 if(sss>0.5){ vec3 w=vec3(0.42,0.2,0.1);
  diff=clamp((vec3(NL)+w)/(1.0+w),0.0,1.0)*mix(vec3(0.2,0.05,0.025),vec3(1.0),sh); }
 vec3 col=(1.0-F)*alb*diff*SUNC*0.62+D*G*F/(4.0*NV*NLc+0.001)*NLc*sh*SUNC;
 vec3 irr=mix(vec3(0.22,0.13,0.09),vec3(0.28,0.36,0.56),0.5+0.5*n.y)+vec3(0.25,0.14,0.07)*NLc;
 col+=alb*irr*occ*0.85;
 float Fe=F0+(max(1.0-rough,F0)-F0)*pow(1.0-NV,5.0);
 col+=mix(sky(reflect(rd,n)),irr,rough)*Fe*occ*(1.0-rough*0.7);
 col+=vec3(1.0,0.55,0.25)*pow(1.0-NV,3.0)*max(dot(n,vec3(-0.55,0.3,-0.75)),0.0)*occ*0.9;
 if(sss>0.5){ float thin=clamp(1.0+map(p-n*0.018).x/0.018,0.0,1.0);
  col+=vec3(0.55,0.09,0.035)*thin*pow(clamp(dot(rd,SUN)*0.5+0.5,0.0,1.0),2.0)*0.8; }
 if(id>5.5 && id<6.5) col+=vec3(2.0,1.7,1.4)*pow(max(dot(reflect(rd,n),normalize(vec3(-0.35,0.4,0.85))),0.0),300.0);
 return col;
}

void main(){
 float cy=cos(uYaw), sy=sin(uYaw), cx=cos(uPitch), sx=sin(uPitch);
 gM=mat3(1.0,0.0,0.0, 0.0,cx,sx, 0.0,-sx,cx)*mat3(cy,0.0,-sy, 0.0,1.0,0.0, sy,0.0,cy);
 gI=mat3(gM[0].x,gM[1].x,gM[2].x, gM[0].y,gM[1].y,gM[2].y, gM[0].z,gM[1].z,gM[2].z);
 vec2 uv=(tex_coord0-0.5)*vec2(uAspect,1.0);
 vec3 ro=uTarget+vec3(0.0,uDist*0.07,uDist), fw=normalize(uTarget-ro);
 vec3 rt=normalize(cross(fw,vec3(0.0,1.0,0.0))), up=cross(rt,fw);
 vec3 rd=normalize(fw*2.2+rt*uv.x+up*uv.y);
 float tf=rd.y<-0.001 ? -ro.y/rd.y : 1000.0;
 vec2 h=march(ro,rd);
 vec3 col=sky(rd); float dist=14.0;
 if(h.x>0.0 && h.x<tf){ dist=h.x; col=shade(ro+rd*h.x,rd,h.y,true); }
 else if(tf<60.0){
  dist=tf; vec3 p=ro+rd*tf;
  float grout=smoothstep(0.485,0.497,max(abs(fract(p.x*1.25)-0.5),abs(fract(p.z*1.25)-0.5)));
  vec3 alb=vec3(0.07,0.05,0.04)*(0.7+0.6*noise(p*7.0))*(1.0-0.5*grout);
  col=alb*(SUNC*SUN.y*shadow(p+vec3(0.0,0.002,0.0),SUN)+vec3(0.3,0.28,0.35))*(1.0-0.45*exp(-dot(p.xz,p.xz)*9.0));
  vec3 R=vec3(rd.x,-rd.y,rd.z), ref=sky(R);
  vec2 g=march(p+vec3(0.0,0.002,0.0),R);
  if(g.x>0.0) ref=shade(p+R*g.x,R,g.y,false);
  col=mix(col,ref,clamp(0.18+0.8*pow(1.0-max(-rd.y,0.0),4.0),0.0,0.75)*(1.0-grout));
 }
 float reach=min(dist,14.0), j=hash(vec3(gl_FragCoord.xy,1.0)), light=0.0;
 for(int i=0;i<5;i++){
  vec3 s=ro+rd*reach*(float(i)+j)/5.0, o=s-PIVOT; float b=dot(o,SUN);
  float oc=b<0.0 ? smoothstep(0.02,0.16,dot(o,o)-b*b) : 1.0;
  light+=oc*(0.55+0.9*noise(vec3((s.x-s.y)*2.0,s.z*1.5,uTime*0.15)))*exp(-max(s.y,0.0)*0.45);
 }
 vec3 fogC=vec3(0.45,0.27,0.2)+vec3(1.3,0.7,0.28)*pow(max(dot(rd,SUN),0.0),4.0);
 col=mix(col,fogC*light/5.0,clamp(1.0-exp(-reach*0.03),0.0,0.55));
 col*=0.92;
 col=clamp((col*(2.51*col+0.03))/(col*(2.43*col+0.59)+0.14),0.0,1.0);
 gl_FragColor=vec4(pow(col,vec3(1.0/2.2)),1.0);
}
'''
BLUR = HEAD + '''
uniform sampler2D texture1; uniform float uBlur;
void main(){ gl_FragColor=mix(texture2D(texture0,tex_coord0),texture2D(texture1,tex_coord0),uBlur); }
'''
POST = HEAD + '''
uniform float uAspect,uTime;
uniform vec2 uPx;
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
void main(){
 vec2 uv=tex_coord0; vec3 c=texture2D(texture0,uv).rgb, bloom=vec3(0.0);
 for(int i=1;i<=18;i++){ float r=sqrt(float(i)/18.0), a=float(i)*2.39996;
  bloom+=max(texture2D(texture0,uv+vec2(cos(a)/uAspect,sin(a))*r*0.035).rgb-0.72,0.0)*(1.0-r*0.7); }
 c+=bloom/10.0*vec3(1.5,1.15,0.85);
 for(int i=0;i<3;i++){ float s=5.0+float(i)*6.0;
  vec2 g=uv*vec2(uAspect,1.0)*s+vec2(uTime*0.08,-uTime*0.13)+float(i)*3.7;
  float r=h21(floor(g));
  c+=vec3(1.0,0.72,0.42)*(1.0-smoothstep(0.0,0.06,length(fract(g)-0.5)))*step(0.72,r)*(0.25+0.25*sin(uTime*2.0+r*90.0)); }
 vec3 near=texture2D(texture0,uv+vec2(uPx.x,0.0)).rgb+texture2D(texture0,uv-vec2(uPx.x,0.0)).rgb
   +texture2D(texture0,uv+vec2(0.0,uPx.y)).rgb+texture2D(texture0,uv-vec2(0.0,uPx.y)).rgb;
 c+=(texture2D(texture0,uv).rgb-near*0.25)*0.45;
 float l=dot(c,vec3(0.2126,0.7152,0.0722));
 c*=mix(vec3(0.91,1.0,1.09),vec3(1.07,1.0,0.91),smoothstep(0.1,0.75,l));
 c=mix(vec3(l),c,1.1);
 vec2 v=uv-0.5; c*=1.0-dot(v,v)*0.55;
 gl_FragColor=vec4(clamp(c,0.0,1.0),1.0);
}
'''

STEPS = {'aL': (0, 1.4, 2.7), 'aR': (0, 1.4, 2.7), 'eL': (0, 1.2, 2.2), 'eR': (0, 1.2, 2.2),
         'fist': (0, 0.55, 1.1), 'head': (0, 0.8, -0.8), 'gL': (0, 0.7, 1.4), 'gR': (0, 0.7, 1.4)}


def new_fbo(size, fs):
    f = Fbo(size=size, vs=VS, fs=fs)
    f.texture.wrap = 'clamp_to_edge'
    if not f.shader.success:
        raise RuntimeError('Shader failed - see Pydroid log')
    return f


def full_rect(fbo, **kw):
    with fbo:
        Color(1, 1, 1, 1)
        return Rectangle(size=fbo.size, **kw)


class Viewer(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.goal = [0.35, 0.0, 5.0, 0.0]        # yaw, pitch, distance, face focus
        self.cam = list(self.goal)
        self.idx = {k: 0 for k in STEPS}
        self.pose = {k: 0.0 for k in STEPS}
        self.auto = self.wave = self.hd = False
        self.time = self.timer = 0.0
        self.frames, self.scale = 0, 0.5
        self.fingers, self.pinch = {}, 0.0
        self.scene, self.on_fps = None, None
        self.bind(size=self.rebuild, pos=self.rebuild)
        Clock.schedule_interval(self.update, 1 / 40.0)

    def rebuild(self, *_):
        if self.width < 50 or self.height < 50:
            return
        size = (int(self.width * self.scale), int(self.height * self.scale))
        self.scene = new_fbo(size, SCENE)
        full_rect(self.scene)
        self.hist, self.binds, self.rects = [new_fbo(size, BLUR), new_fbo(size, BLUR)], [], []
        for f in self.hist:
            f['texture1'] = 1
            with f:
                self.binds.append(BindTexture(texture=self.scene.texture, index=1))
            self.rects.append(full_rect(f, texture=self.scene.texture))
        self.post = new_fbo((int(min(self.width, size[0] * 1.7)),
                             int(min(self.height, size[1] * 1.7))), POST)
        self.post_rect = full_rect(self.post, texture=self.scene.texture)
        self.canvas.clear()
        with self.canvas:
            Color(1, 1, 1, 1)
            self.screen = Rectangle(pos=self.pos, size=self.size, texture=self.post.texture)
        self.cur, self.first = 0, True

    def update(self, dt):
        if self.scene is None:
            return
        step = min(dt, 0.1)
        self.time = (self.time + step) % 600
        if self.auto:
            self.goal[0] = math.sin(self.time * 0.9) * math.pi / 2
        k = 1 - math.exp(-step * 9)
        old = self.cam[:2]
        self.cam = [c + (g - c) * k for c, g in zip(self.cam, self.goal)]
        for n, values in STEPS.items():
            g = values[self.idx[n]]
            if self.wave and n == 'aR':
                g = 2.25 + 0.35 * math.sin(self.time * 7)
            self.pose[n] += (g - self.pose[n]) * k
        yaw, pitch, dist, f = self.cam
        y, z = 0.695, math.cos(yaw) * 0.02
        ty = math.cos(pitch) * y - math.sin(pitch) * z
        tz = math.sin(pitch) * y + math.cos(pitch) * z
        s, p = self.scene, self.pose
        s['uAspect'] = float(self.width / self.height)
        s['uYaw'], s['uPitch'], s['uDist'] = float(yaw), float(pitch), float(dist)
        s['uTime'] = float(self.time)
        s['uTarget'] = (float(math.sin(yaw) * 0.02 * f),
                        float(1.02 + ty * f - 0.06 * (1 - f)), float(tz * f))
        s['uArmL'] = (float(p['aL']), float(p['eL']), float(p['fist']))
        s['uArmR'] = (float(p['aR']), float(p['eR']), float(p['fist']))
        s['uLegL'] = (float(p['gL']), float(p['gL'] * 1.1))
        s['uLegR'] = (float(p['gR']), float(p['gR'] * 1.1))
        s['uHead'] = float(p['head'])
        s.ask_update()
        s.draw()
        speed = (abs(yaw - old[0]) + abs(pitch - old[1])) / max(step, 0.001)
        h, prev = self.hist[self.cur], self.hist[1 - self.cur]
        self.binds[self.cur].texture = prev.texture
        h['uBlur'] = float(0 if self.first else min(0.55, speed * 0.16))
        h.ask_update()
        h.draw()
        self.post_rect.texture = h.texture
        self.post['uAspect'] = float(self.width / self.height)
        self.post['uTime'] = float(self.time)
        self.post['uPx'] = (1.0 / self.scene.size[0], 1.0 / self.scene.size[1])
        self.post.ask_update()
        self.post.draw()
        self.canvas.ask_update()
        self.cur, self.first = 1 - self.cur, False
        self.timer += dt
        self.frames += 1
        if self.timer >= 2:
            fps = self.frames / self.timer
            self.timer, self.frames = 0.0, 0
            if self.on_fps:
                self.on_fps(fps, self.scale)
            if not self.hd and fps < 32 and self.scale > 0.25:
                self.scale = max(0.25, self.scale * 0.85)
                self.rebuild()

    def on_touch_down(self, t):
        if not self.collide_point(*t.pos):
            return False
        t.grab(self)
        self.fingers[t.uid] = t.pos
        self.auto, self.pinch = False, 0.0
        return True

    def on_touch_move(self, t):
        if t.grab_current is not self or t.uid not in self.fingers:
            return False
        ox, oy = self.fingers[t.uid]
        self.fingers[t.uid] = t.pos
        if len(self.fingers) > 1:
            a, b = list(self.fingers.values())[:2]
            d = math.hypot(a[0] - b[0], a[1] - b[1])
            if self.pinch and d:
                self.goal[2] = min(7, max(0.8, self.goal[2] * self.pinch / d))
            self.pinch = d
        else:
            self.goal[0] += (t.x - ox) / self.width * 5
            self.goal[1] -= (t.y - oy) / self.height * 6
        return True

    def on_touch_up(self, t):
        if t.grab_current is not self:
            return False
        t.ungrab(self)
        self.fingers.pop(t.uid, None)
        self.pinch = 0.0
        return True

    def press(self, a):
        if a in STEPS:
            self.idx[a] = (self.idx[a] + 1) % 3
        elif a in ('left', 'right'):
            self.auto = False
            self.goal[0] += math.pi / 2 * (-1 if a == 'left' else 1)
        elif a == 'flip':
            self.goal[1] += math.pi
        elif a == 'face':
            on = self.goal[3] < 0.5
            self.goal[2:] = [1.15, 1.0] if on else [5.0, 0.0]
        elif a == 'auto':
            self.auto = not self.auto
            self.time = 0.0
        elif a == 'wave':
            self.wave = not self.wave
        elif a == 'hd':
            self.hd = not self.hd
            self.scale = 1.0 if self.hd else 0.5
            self.rebuild()
        elif a == 'reset':
            self.auto = self.wave = False
            for n in self.idx:
                self.idx[n] = 0
            for i in (0, 1):
                self.cam[i] = math.atan2(math.sin(self.cam[i]), math.cos(self.cam[i]))
            self.goal = [0.0, 0.0, 5.0, 0.0]


class HumanApp(App):
    def build(self):
        root, v = FloatLayout(), Viewer()
        root.add_widget(v)
        info = Label(text='Loading...', size_hint=(1, None), height=dp(28), pos_hint={'top': 1})
        root.add_widget(info)
        v.on_fps = lambda fps, sc: setattr(info, 'text', 'FPS %.0f  quality %d%%' % (fps, sc * 100))
        rows = ('< 90:left|90 >:right|FLIP:flip|FACE:face|AUTO:auto|RESET:reset',
                'L ARM:aL|R ARM:aR|L ELBOW:eL|R ELBOW:eR|FIST:fist',
                'HEAD:head|L LEG:gL|R LEG:gR|WAVE:wave|ULTRA:hd')
        for n, row in enumerate(rows):
            bar = BoxLayout(size_hint=(1, None), height=dp(46), spacing=dp(4),
                            padding=(dp(4), 0), pos_hint={'x': 0}, y=dp(4 + n * 50))
            for item in row.split('|'):
                text, act = item.split(':')
                b = Button(text=text, font_size=dp(12), background_normal='',
                           background_color=(0.08, 0.07, 0.09, 0.7))
                b.bind(on_release=lambda _b, a=act: v.press(a))
                bar.add_widget(b)
            root.add_widget(bar)
        return root


if __name__ == '__main__':
    HumanApp().run()