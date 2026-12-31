# city3d.py - 3D city with drone shots. Pydroid 3: Pip -> kivy, then Run.
import math
from kivy.config import Config
Config.set('graphics', 'maxfps', '40')
from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.graphics import Fbo, Rectangle, Color, BindTexture
from kivy.uix.widget import Widget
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
uniform float uAspect,uTime; uniform vec3 uCam,uTar;
const vec3 SUN=vec3(0.66,0.38,0.648);
const vec3 SUNC=vec3(3.4,2.0,0.95);
float gSeed;
float hash(vec2 p){ p=fract(p*vec2(0.3183,0.3679))*17.0; return fract(p.x*p.y*(p.x+p.y)); }
float noise(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.0-2.0*f); vec2 o=i.xy+i.z*vec2(17.0,31.0);
 float a=mix(mix(hash(o),hash(o+vec2(1,0)),f.x),mix(hash(o+vec2(0,1)),hash(o+vec2(1,1)),f.x),f.y);
 o+=vec2(17.0,31.0);
 float b=mix(mix(hash(o),hash(o+vec2(1,0)),f.x),mix(hash(o+vec2(0,1)),hash(o+vec2(1,1)),f.x),f.y);
 return mix(a,b,f.z); }
float box(vec3 p,vec3 b,float r){ vec3 q=abs(p)-b+r; return length(max(q,0.0))+min(max(q.x,max(q.y,q.z)),0.0)-r; }
vec2 pick(vec2 a,float d,float id){ return d<a.x ? vec2(d,id) : a; }

// one lane pair: x = across road, z = along road
vec2 cars(float x,float y,float z,float road){
 float side=x<0.0 ? -1.0 : 1.0;
 float s=z*side-uTime*4.0+road*5.3;
 float n=floor(s/16.0);
 vec3 q=vec3(abs(x)-1.0, y, mod(s,16.0)-8.0);
 float body=box(q-vec3(0.0,0.43,0.0),vec3(0.52,0.2,1.05),0.14);
 float top=box(q-vec3(0.0,0.74,-0.1),vec3(0.45,0.18,0.55),0.16);
 vec3 w=vec3(abs(q.x)-0.47,q.y-0.22,abs(q.z)-0.68);
 float tyre=max(length(w.yz)-0.22,abs(w.x)-0.09);
 vec2 r=vec2(body,5.0); r=pick(r,top,6.0); r=pick(r,tyre,7.0);
 gSeed=hash(vec2(n,road+side*3.0));
 return r;
}

vec2 map(vec3 p){
 vec2 id=floor((p.xz+6.0)/12.0);
 vec2 l=mod(p.xz+6.0,12.0)-6.0;
 vec2 a=abs(l);
 vec2 r=vec2(p.y,1.0);
 float h=2.5+9.0*hash(id+7.0)*hash(id+3.0)+2.0*hash(id);
 float b=box(vec3(l.x,p.y-h*0.5,l.y),vec3(2.7,h*0.5,2.7),0.05);
 b=min(b,box(vec3(l.x,p.y-h-0.35,l.y),vec3(1.2,0.4,1.2),0.05));
 r=pick(r,b,2.0);
 r.x=min(r.x,9.0-max(a.x,a.y));          // safe step between blocks
 vec3 t=vec3(a.x-3.5,p.y,min(abs(a.y-3.5),a.y)-0.0);
 float trunk=max(length(t.xz)-0.09,p.y-1.2);
 r=pick(r,trunk,3.0);
 float leaf=length(t-vec3(0.0,1.65,0.0))-0.65;
 if(leaf<0.3) leaf+=(noise(p*5.0)-0.5)*0.35;
 r=pick(r,leaf*0.8,4.0);
 if(p.y<1.4){
  vec2 rc=mod(p.xz,12.0)-6.0, rd=floor(p.xz/12.0);
  vec2 c=cars(rc.x,p.y,p.z,rd.x); float s=gSeed;
  vec2 d=cars(rc.y,p.y,p.x+8.0,rd.y+20.0);
  if(d.x<c.x){ c=d; s=gSeed; }
  if(c.x<r.x){ r=c; gSeed=s; }
 } else r.x=min(r.x,p.y-1.1);
 return r;
}

vec2 march(vec3 ro,vec3 rd,int steps){
 float t=0.02;
 for(int i=0;i<110;i++){
  if(i>=steps) break;
  vec2 h=map(ro+rd*t);
  if(h.x<0.0012*t) return vec2(t,h.y);
  t+=h.x*0.85;
  if(t>90.0) break;
 }
 return vec2(-1.0);
}
float shadow(vec3 p){ float res=1.0,t=0.05;
 for(int i=0;i<32;i++){ float h=map(p+SUN*t).x; res=min(res,9.0*h/t); t+=clamp(h,0.05,1.2); if(res<0.02||t>30.0) break; }
 return smoothstep(0.0,1.0,res); }
vec3 normalAt(vec3 p){ vec2 e=vec2(1.0,-1.0)*0.003;
 return normalize(e.xyy*map(p+e.xyy).x+e.yyx*map(p+e.yyx).x+e.yxy*map(p+e.yxy).x+e.xxx*map(p+e.xxx).x); }
float ao(vec3 p,vec3 n){ float o=0.0,s=1.0;
 for(int i=1;i<=4;i++){ float h=0.12*float(i); o+=(h-map(p+n*h).x)*s; s*=0.65; }
 return clamp(1.0-1.1*o,0.0,1.0); }
vec3 sky(vec3 d){
 vec3 c=mix(vec3(0.95,0.52,0.27),vec3(0.15,0.24,0.47),pow(clamp(d.y,0.0,1.0),0.45));
 float s=max(dot(d,SUN),0.0);
 c+=vec3(1.0,0.55,0.2)*(pow(s,8.0)*0.45+pow(s,90.0)*1.1+pow(s,1400.0)*12.0);
 float cl=noise(vec3(d.x*3.0,d.y*12.0,d.z*3.0))*0.65+noise(d*11.0)*0.35;
 return c+vec3(0.5,0.24,0.14)*smoothstep(0.55,0.8,cl)*clamp(d.y*6.0,0.0,1.0); }

vec3 shade(vec3 p,vec3 rd,float id,float seed,out float refl){
 vec3 n=normalAt(p), alb=vec3(0.4), glow=vec3(0.0);
 float rough=0.8, F0=0.04; refl=0.0;
 vec2 l=mod(p.xz+6.0,12.0)-6.0, a=abs(l);
 if(id<1.5){
  if(max(a.x,a.y)>4.0){
   float along=a.x>a.y ? p.z : p.x, across=6.0-max(a.x,a.y);
   alb=vec3(0.035,0.036,0.04)*(0.7+0.6*noise(p*22.0));
   float line=step(across,0.06)*step(0.45,fract(along*0.6));
   alb=mix(alb,vec3(0.75,0.55,0.12),line);
   if(min(a.x,a.y)>3.0 && min(a.x,a.y)<4.0) alb=mix(alb,vec3(0.6),step(0.5,fract(max(l.x+l.y,l.x-l.y)*2.0))*step(across,1.8));
   float wet=smoothstep(0.45,0.7,noise(p*0.7));
   rough=mix(0.7,0.08,wet); refl=0.12+0.45*wet;
  } else {
   vec2 g=abs(fract(p.xz*1.6)-0.5);
   alb=vec3(0.25,0.21,0.18)*(0.8+0.3*noise(p*9.0))*(1.0-0.45*step(0.47,max(g.x,g.y)));
  }
 } else if(id<2.5){
  vec2 cell=floor((p.xz+6.0)/12.0);
  float k=hash(cell+11.0);
  alb=mix(vec3(0.36,0.14,0.08),vec3(0.42,0.36,0.27),step(0.35,k));
  alb=mix(alb,vec3(0.11,0.17,0.21),step(0.7,k));
  alb*=0.8+0.3*noise(p*14.0);
  float u=abs(n.x)>abs(n.z) ? p.z : p.x;
  vec2 w=vec2(u*1.5,p.y*1.4), f=abs(fract(w)-0.5);
  if(abs(n.y)<0.5 && f.x<0.33 && f.y<0.32){
   alb=vec3(0.025,0.035,0.05); rough=0.05; F0=0.12; refl=0.55;
   if(hash(floor(w)+cell*9.0)>0.82) glow=vec3(1.3,0.75,0.3);
  }
 } else if(id<3.5){ alb=vec3(0.09,0.045,0.02)*(0.5+noise(p*vec3(30.0,5.0,30.0))); }
 else if(id<4.5){ alb=mix(vec3(0.04,0.12,0.02),vec3(0.2,0.22,0.03),noise(p*8.0)); rough=0.65; }
 else if(id<5.5){
  alb=seed<0.33 ? vec3(0.45,0.025,0.02) : (seed<0.66 ? vec3(0.02,0.1,0.35) : vec3(0.75,0.72,0.68));
  rough=0.18; F0=0.08; refl=0.25;
 } else if(id<6.5){ alb=vec3(0.02,0.03,0.04); rough=0.04; F0=0.1; refl=0.5; }
 else { alb=vec3(0.012)*(0.6+noise(p*40.0)); rough=0.9; }

 if(id<4.5){                              // procedural normal map
  float e=0.02, f=id<1.5 ? 25.0 : 14.0, b=noise(p*f);
  vec3 g=vec3(noise((p+vec3(e,0,0))*f),noise((p+vec3(0,e,0))*f),noise((p+vec3(0,0,e))*f))-b;
  n=normalize(n-0.18*(g-n*dot(g,n)));
 }
 float sh=shadow(p+n*0.02), occ=ao(p,n);
 vec3 V=-rd, H=normalize(SUN+V);
 float NL=max(dot(n,SUN),0.0), NV=max(dot(n,V),0.001), NH=max(dot(n,H),0.0);
 float a2=rough*rough*rough*rough, dd=NH*NH*(a2-1.0)+1.0, D=a2/(3.14159*dd*dd);
 float k=(rough+1.0)*(rough+1.0)/8.0, G=(NV/(NV*(1.0-k)+k))*(NL/(NL*(1.0-k)+k));
 float F=F0+(1.0-F0)*pow(1.0-max(dot(V,H),0.0),5.0);
 vec3 col=((1.0-F)*alb*0.6+min(D*G*F/(4.0*NV*NL+0.001),6.0))*NL*sh*SUNC;
 col+=alb*mix(vec3(0.2,0.13,0.09),vec3(0.26,0.36,0.6),0.5+0.5*n.y)*occ;
 if(id>3.5 && id<4.5)                     // subsurface light through leaves
  col+=alb*SUNC*pow(max(dot(rd,SUN),0.0),3.0)*1.4*(0.35+0.65*sh);
 refl*=0.5+pow(1.0-NV,3.0);
 return col+glow;
}

void main(){
 vec2 uv=(tex_coord0-0.5)*vec2(uAspect,1.0);
 vec3 fw=normalize(uTar-uCam), rt=normalize(cross(fw,vec3(0.0,1.0,0.0))), up=cross(rt,fw);
 vec3 rd=normalize(fw*1.5+rt*uv.x+up*uv.y);
 vec2 h=march(uCam,rd,110);
 vec3 col=sky(rd); float dist=90.0;
 if(h.x>0.0){
  dist=h.x; float seed=gSeed, rf, unused;
  vec3 p=uCam+rd*h.x;
  col=shade(p,rd,h.y,seed,rf);
  if(rf>0.02){                            // reflections
   vec3 n=h.y<1.5 ? vec3(0.0,1.0,0.0) : normalAt(p);
   vec3 R=reflect(rd,n), o=p+n*0.03, ref=sky(R);
   vec2 g=march(o,R,45);
   if(g.x>0.0){ float s2=gSeed; ref=shade(o+R*g.x,R,g.y,s2,unused); }
   col=mix(col,ref,clamp(rf,0.0,0.8));
  }
 }
 float reach=min(dist,40.0), j=hash(gl_FragCoord.xy), light=0.0;   // volumetric fog
 for(int i=0;i<5;i++){
  vec3 s=uCam+rd*reach*(float(i)+j)/5.0;
  light+=step(0.0,map(s+SUN*3.0).x-0.3)*exp(-max(s.y,0.0)*0.08);
 }
 vec3 fogC=vec3(0.5,0.3,0.22)+vec3(1.3,0.7,0.28)*pow(max(dot(rd,SUN),0.0),5.0);
 col=mix(col,fogC*(0.45+0.11*light),clamp(1.0-exp(-dist*0.011),0.0,0.85)*(dist<89.0 ? 1.0 : 0.15));
 col=clamp((col*(2.51*col+0.03))/(col*(2.43*col+0.59)+0.14),0.0,1.0);       // ACES
 gl_FragColor=vec4(pow(col,vec3(1.0/2.2)),1.0);
}
'''
POST = HEAD + '''
uniform sampler2D texture1; uniform float uAspect,uTime,uBlur;
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
void main(){
 vec2 uv=tex_coord0; vec3 c=texture2D(texture0,uv).rgb, bloom=vec3(0.0);
 c=mix(c,texture2D(texture1,uv).rgb,uBlur);                       // motion blur
 for(int i=1;i<=18;i++){ float r=sqrt(float(i)/18.0), a=float(i)*2.39996;
  bloom+=max(texture2D(texture0,uv+vec2(cos(a)/uAspect,sin(a))*r*0.035).rgb-0.72,0.0)*(1.0-r*0.7); }
 c+=bloom/10.0*vec3(1.5,1.15,0.85);
 for(int i=0;i<3;i++){                                            // dust particles
  vec2 g=uv*vec2(uAspect,1.0)*(6.0+float(i)*6.0)+vec2(uTime*0.1,-uTime*0.14)+float(i)*3.7;
  float r=h21(floor(g));
  c+=vec3(1.0,0.72,0.42)*(1.0-smoothstep(0.0,0.05,length(fract(g)-0.5)))*step(0.75,r)*0.35; }
 float l=dot(c,vec3(0.2126,0.7152,0.0722));                       // grading
 c*=mix(vec3(0.9,1.0,1.1),vec3(1.08,1.0,0.9),smoothstep(0.1,0.75,l));
 c=mix(vec3(l),c,1.12);
 vec2 v=uv-0.5; c*=1.0-dot(v,v)*0.55;
 gl_FragColor=vec4(clamp(c,0.0,1.0),1.0);
}
'''

NAMES = ('ORBIT', 'STREET', 'RISE', 'TOP', 'CHASE')


def shot(n, t):
    """Drone paths: returns camera position and look-at point."""
    if n == 0:
        a = t * 0.18
        return (24 * math.sin(a), 17, 24 * math.cos(a)), (0, 3, 0)
    if n == 1:
        z = t * 5
        return (6, 2.6, z), (6 + math.sin(t * 0.5), 2.2, z + 8)
    if n == 2:
        return (6, 1.8 + t * 2.4, -14 + t), (6, 2 + t * 0.7, 10)
    if n == 3:
        return (t * 3, 34, 6), (t * 3 + 4, 0, 10)
    x = t * 6
    return (x, 4.5, 8), (x + 9, 0.8, 5)


class City(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.n, self.t, self.time = 0, 0.0, 0.0
        self.look, self.tilt, self.scale = 0.0, 0.0, 0.35
        self.auto, self.pause, self.hd = True, False, False
        self.fb = None
        self.timer, self.frames = 0.0, 0
        self.bind(size=self.rebuild, pos=self.rebuild)
        Clock.schedule_interval(self.update, 1 / 40.0)

    def make(self, size, fs):
        f = Fbo(size=size, vs=VS, fs=fs)
        f.texture.wrap = 'clamp_to_edge'
        if not f.shader.success:
            raise RuntimeError('Shader failed - see Pydroid log')
        return f

    def rebuild(self, *_):
        if self.width < 50 or self.height < 50:
            return
        size = (int(self.width * self.scale), int(self.height * self.scale))
        self.fb = self.make(size, SCENE)
        with self.fb:
            Color(1, 1, 1, 1)
            Rectangle(size=size)
        big = (int(size[0] * 1.6), int(size[1] * 1.6))
        self.out = [self.make(big, POST), self.make(big, POST)]
        self.binds = []
        for f in self.out:
            f['texture1'] = 1
            with f:
                Color(1, 1, 1, 1)
                self.binds.append(BindTexture(texture=self.fb.texture, index=1))
                Rectangle(size=big, texture=self.fb.texture)
        self.canvas.clear()
        with self.canvas:
            Color(1, 1, 1, 1)
            self.screen = Rectangle(pos=self.pos, size=self.size, texture=self.fb.texture)
        self.cur, self.cut = 0, True

    def next_shot(self):
        self.n = (self.n + 1) % len(NAMES)
        self.t, self.look, self.tilt, self.cut = 0.0, 0.0, 0.0, True

    def update(self, dt):
        if self.fb is None:
            return
        step = 0 if self.pause else min(dt, 0.1)
        self.time = (self.time + step) % 600
        self.t += step
        if self.t > 8:
            if self.auto:
                self.next_shot()
            elif self.n in (2,):
                self.t, self.cut = 0.0, True
        cam, tar = shot(self.n, self.t)
        dx, dy, dz = (b - a for a, b in zip(cam, tar))
        c, s = math.cos(self.look), math.sin(self.look)
        tar = (cam[0] + c * dx + s * dz, cam[1] + dy + self.tilt, cam[2] - s * dx + c * dz)
        f = self.fb
        f['uAspect'] = float(self.width / self.height)
        f['uTime'] = float(self.time)
        f['uCam'] = tuple(float(v) for v in cam)
        f['uTar'] = tuple(float(v) for v in tar)
        f.ask_update()
        f.draw()
        o = self.out[self.cur]
        self.binds[self.cur].texture = self.out[1 - self.cur].texture
        o['uAspect'] = float(self.width / self.height)
        o['uTime'] = float(self.time)
        o['uBlur'] = 0.0 if (self.cut or self.pause) else 0.3
        o.ask_update()
        o.draw()
        self.screen.texture = o.texture
        self.canvas.ask_update()
        self.cur, self.cut = 1 - self.cur, False
        self.timer += dt
        self.frames += 1
        if self.timer > 2:
            fps = self.frames / self.timer
            self.timer, self.frames = 0.0, 0
            if not self.hd and fps < 28 and self.scale > 0.22:
                self.scale = max(0.22, self.scale * 0.85)
                self.rebuild()

    def on_touch_move(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        self.look += touch.dx / self.width * 3
        self.tilt += touch.dy / self.height * 20
        return True


class CityApp(App):
    def build(self):
        root, v = FloatLayout(), City()
        root.add_widget(v)
        bar = BoxLayout(size_hint=(1, None), height=dp(52), spacing=dp(4),
                        padding=dp(4), pos_hint={'x': 0, 'y': 0})

        def hd():
            v.hd = not v.hd
            v.scale = 0.75 if v.hd else 0.35
            v.rebuild()

        def auto():
            v.auto = not v.auto

        def pause():
            v.pause = not v.pause

        for text, fn in (('NEXT SHOT', v.next_shot), ('AUTO', auto),
                         ('PAUSE', pause), ('HD', hd)):
            b = Button(text=text, font_size=dp(13), background_normal='',
                       background_color=(0.08, 0.07, 0.09, 0.7))
            b.bind(on_release=lambda _b, f=fn: f())
            bar.add_widget(b)
        root.add_widget(bar)
        return root


if __name__ == '__main__':
    CityApp().run()