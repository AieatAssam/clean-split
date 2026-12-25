// The piece from fourteen, worked out by looking into it: the ray is bent at the face, followed through real cleavage planes, bubbles and up to three faces, and what it meets behind is the crate, the deck or nothing.
// Lengths in centimetres from the middle of its foot. S_ is the Sun over the yard; the ice never turns against it. The planes come from art/blender/film.py (ICE_P).
struct ICE {
F q;
float4 PL(int i){ if(i==0) return float4(-0.9017,-0.1049,0.4194,20.033); if(i==1) return float4(-0.2211,0.0301,0.9748,24.500); if(i==2) return float4(-0.1638,0.9728,0.1638,20.466); if(i==3) return float4(-0.2243,-0.9483,0.2243,22.192); if(i==4) return float4(0.8835,-0.2876,0.3698,20.938); if(i==5) return float4(0.6362,0.6773,0.3694,23.433); if(i==6) return float4(0.0000,0.0000,-1.0000,0.000); if(i==7) return float4(-0.7398,0.6725,0.0224,19.869); return float4(-0.5151,-0.7096,-0.4807,13.831); }
int KIND(int i){ return i==0?0:i==1?2:i==2?3:i==6?4:1; }
float3 S_(){ return normalize(float3(.52,.24,.82)); }
float3 hv(float3 i){ return float3(q.h(i),q.h(i+37),q.h(i+71)); }
float4 cell(float3 x){ float3 i=floor(x),f=frac(x); float a=9,b=9; float3 w=0; for(int X=-1;X<2;X++)for(int Y=-1;Y<2;Y++)for(int Z=-1;Z<2;Z++){ float3 g=float3(X,Y,Z); float3 o=hv(i+g); float d=length(g+o-f); if(d<a){b=a;a=d;w=hv(i+g+113);} else if(d<b) b=d; } return float4(w-.5,b-a); }
void tops(float3 P,out int k,out float e){ float a=-99,b=-99; k=0; for(int i=0;i<9;i++){ float4 p=PL(i); float s=dot(P,p.xyz)-p.w; if(s>a){b=a;a=s;k=i;} else if(s>b) b=s; } e=a-b; }
// the skin: xyz the normal, w how much of it is frosted white
float4 skin(float3 P,float near_){
  int k; float e; tops(P,k,e); float3 n=PL(k).xyz; int kd=KIND(k); float f=0; float3 g=0;
  float wide=.12+1.5*pow(saturate(q.n(P*.23+7)*.65+q.n(P*.9)*.35),2.2)*1.6; float rim=1-smoothstep(wide*.72,wide,e+.18*(q.n(P*3.1)-.5));
  if(kd==0){ float3 c=P-float3(-11.5,-9.5,8.5); float r=length(c); float w=r+1.3*q.n(P*.11+3); float3 d=(c-n*dot(c,n))/max(r,.5); float amp=.10*smoothstep(1.,7.,r)*(.35+.65*smoothstep(.35,.65,q.n(P*.13+9))); float ph=w*1.05+3.*log(w+1.); g+=d*(pow(.5+.5*sin(ph),5.)-.25)*amp; float an=q.n(float3(c.y/max(r,.5)*16,c.z/max(r,.5)*16,r*.10)); g+=cross(n,d)*(an-.5)*.09*smoothstep(4.,18.,r); }
  if(kd==1){ g+=(float3(q.n(P*.16+11),q.n(P*.16+23),q.n(P*.16+41))-.5)*.42; f=near_*.11*smoothstep(.62,.80,q.n(P*.4+60)*.4+q.n(P*float3(6,6,1.1))*.6); }
  if(kd==2){ float s=P.x*.31+P.y*.95+.05*sin(P.x*.5); float st=q.n(float3(floor(s*3.1),0,3)); float fs=q.n(float3(s*11,P.x*.10,1)); g+=float3(.31,.95,0)*((st-.5)*.10+(fs-.5)*.30); float kf=smoothstep(.70,.92,q.n(float3(s*1.7,P.x*.02,9))); g+=float3(.31,.95,0)*kf*.35; f=.60+.24*fs+.12*st-.30*kf-.34*smoothstep(.52,.74,q.n(P*.19+77)*.75+q.n(P*1.4)*.25); }
  if(kd==3){ float4 c=0,c2=0; if(near_>0){ c=cell(P*.55+.35*q.n(P*.9)); c2=cell(P*1.9); } g+=c.xyz*.42+c2.xyz*.18; float cl=smoothstep(.42,.62,q.n(P*.14+15)*.7+q.n(P*.5)*.3); f=lerp(.92,.62,cl)+.14*(q.n(P*4.)-.5); }
  if(rim>0){ float4 c=0,c2=0; if(near_>0){ c=cell(P*1.15+3); c2=cell(P*3.3); } g=lerp(g,c.xyz*.85+c2.xyz*.55,rim); f=lerp(f,.50+.42*saturate(c2.x+.5)+.1*q.n(P*9.),rim*.92); }
  f=saturate(f); g+=(float3(q.n(P*5.),q.n(P*5.+17),q.n(P*5.+31))-.5)*(.05+.35*f)*step(.05,f); g-=n*dot(g,n); return float4(normalize(n+g),f);
}
float lit(float3 p){ float4 t=PL(1); return exp(-.058*max(0.,t.w-dot(p,t.xyz)))*.92+.02; }  // how much of the Sun gets down to here
// white ice is lit from behind as well as from in front: day on the skin, and what comes through the block
float3 snow(float3 P,float3 n,float f){ float w=saturate((dot(n,S_())+.55)/1.55); return float3(.80,.90,1.)*(.05+.30*lit(P)*(.35+.65*w))*f; }
// what lies behind, by the way a ray leaves
float3 room(float3 p,float3 o){
  if(o.z>-.015) return float3(.0035,.004,.0048);
  float3 h=p-o*(p.z/o.z); float2 c=float2(h.x*.9877+h.y*.1564,-h.x*.1564+h.y*.9877); float far_=length(h-p);
  if(abs(c.x)<36&&abs(c.y)<63){ float sh=smoothstep(.75,1.15,length((h.xy-float2(-6,-3))/float2(19,23))); float3 a=abs(abs(c.x)-27)<3.7?float3(.16,.155,.15)*(.7+.6*q.n(h*.6)):float3(.088,.080,.077)*(.75+.5*q.n(h*.35)); return a*(.05+.42*sh); }
  h=p-o*((p.z+66)/o.z); float se=min(abs(frac(h.x/210+.3)-.5),abs(frac(h.y/210+.1)-.5)); return float3(.200,.195,.186)*(.75+.4*q.n(h*.03))*(se>.488?.15:.72);
}
// one crack inside: c its middle, n which way it lies, R how far it ran
float4 crack(float3 p,float3 d,float3 c,float3 n,float R,float dens,float sd){
  float3 a=normalize(cross(n,float3(.31,.2,.93))),b=cross(n,a),v=p-c; float2 u=float2(dot(v,a),dot(v,b)); float r=length(u); float2 w=u/max(r,.01);
  float edge=R*(.62+.55*q.n(float3(w*1.7,sd))+.16*q.n(float3(w*7,sd))); if(r>edge) return float4(0,0,0,0);
  float tl=1-smoothstep(edge-.10,edge,r), lip=smoothstep(edge-.9,edge-.05,r); float hk=q.n(float3(w*21,sd+r*.05)); float hf=q.n(float3(w*55,sd+r*.12)); float feather=smoothstep(.50,.86,hk*.6+hf*.4)*smoothstep(.10,.9,r/edge);
  float ring=pow(.5+.5*sin(r*2.6+2.5*q.n(float3(u*.35,sd))),14.)*.5; float pat=smoothstep(.44,.60,q.n(float3(u*.30,sd+5))*.65+q.n(float3(u*1.1,sd+8))*.35);
  float3 nn=normalize(n+(a*(hk-.5)+b*(q.n(float3(u*.8,sd+3))-.5))*.22); float g=1-abs(dot(d,nn)); float sil=pow(g,5.);
  float gl=pow(saturate(dot(reflect(d,nn),S_())),26.), fw=.22+.78*pow(saturate(dot(d,S_())*.5+.5),2.);
  float A=saturate(tl*dens*(.020+.52*pat*(.25+.75*feather)+.15*feather+.18*ring+.42*lip*(.2+.8*hf)+.60*sil)); return float4(A,fw*(.70+.55*hf)+gl*3.*smoothstep(.35,.75,hf),0,0);
}
float3 CC(int i){ return i==0?float3(-5.5,-6,13):i==1?float3(2,5,12):i==2?float3(1,-4,6.5):i==3?float3(-7,7,17):i==4?float3(8,2,15):i==5?float3(-3,-9,6):float3(-9,6,6); }
float3 CN(int i){ return i==0?normalize(float3(.55,.80,.22)):i==1?normalize(float3(.42,-.62,.66)):i==2?normalize(float3(.93,.30,-.20)):i==3?normalize(float3(.30,.93,-.22)):i==4?normalize(float3(-.70,.22,.68)):i==5?normalize(float3(.25,.35,.90)):normalize(float3(.66,-.70,.26)); }
float2 CR(int i){ return i==0?float2(8.5,.85):i==1?float2(12,.75):i==2?float2(11.5,.95):i==3?float2(5.5,1.):i==4?float2(8,.9):i==5?float2(7.5,.8):float2(5.6,1.); }
float3 inside(float3 P,float3 N,float3 V,float px){
  float3 d=refract(V,N,.7634),p=P-N*.02,col=0,T=1; const float3 ab=float3(.0215,.0145,.0110); float3 S=S_();
  for(int b=0;b<3;b++){
    float t=99; int k=0; for(int i=0;i<9;i++){ float4 q4=PL(i); float den=dot(d,q4.xyz); if(den>1e-4){ float s=(q4.w-dot(p,q4.xyz))/den; if(s<t&&s>-.5){t=max(s,.0);k=i;} } }
    float tr=1;
    for(int j=0;j<7;j++){ float3 n=CN(j),c=CC(j); float den=dot(d,n); if(abs(den)<1e-3) continue; float s=dot(c-p,n)/den; if(s<=.05||s>=t) continue; float3 h=p+d*s; float2 R=CR(j); if(length(h-c)>R.x*1.35) continue; float4 a=crack(h,d,c,n,R.x,R.y,j*13.7+2); col+=T*tr*exp(-ab*s)*a.x*a.y*lit(h)*float3(.96,1.,1.03); tr*=1-a.x*.88; }
    if(b<2) for(int m=0;m<6;m++){ // strings of bubbles, let go one after another as it froze
      float3 c=float3(-7+m*2.9,-9+18*frac(m*.618+.2),1.5+3*frac(m*.37)), a=normalize(float3(.16*sin(m*2.1),.20*cos(m*1.7),1)); float3 w=p-c; float ad=dot(a,d),aw=dot(a,w),dw=dot(d,w),den=1-ad*ad; float s=(ad*aw-dw)/max(den,.02); if(s<.1||s>t) continue; float z=aw+ad*s; float len=9+9*frac(m*.73); if(z<0||z>len) continue; float gap=.42+.5*frac(m*.31);
      if(length(w+d*s-a*z)>.6) continue; float id=floor(z/gap); for(int o=-1;o<2;o++){ float3 jj=hv(float3(id+o,m,5)); float3 bc=c+a*((id+o+.3+.4*jj.x)*gap)+float3(jj.y-.5,jj.z-.5,0)*.34; float ra=(.045+.15*jj.x*jj.x*jj.y)*(1-.35*z/len); float3 v=bc-p; float sb=dot(v,d); float dd=length(v-d*sb); float cv=saturate((ra-dd)/max(px,.02)+.5); if(cv<=0||sb<.05||sb>t) continue; float ri=saturate(dd/ra); float br=.10+1.1*pow(ri,4.)+1.6*smoothstep(.45,.1,length((v-d*sb)/ra-float3(0,.25,-.45))); col+=T*tr*exp(-ab*sb)*cv*br*lit(bc)*.75; tr*=1-cv*.55; } }
    float3 e=p+d*t; T*=exp(-ab*t)*tr; int kd=KIND(k); float3 n=PL(k).xyz; float4 sk=(b<2)?skin(e,0):float4(n,kd==2?.8:.2);
    if(kd==4){ float con=q.n(e*.5)*.6+q.n(e*2.)*.4; col+=T*float3(.0085,.0078,.0080)*(.3+1.4*con); return col; }
    float day=saturate(dot(n,S)); float3 glow=float3(.93,.97,1.)*(day*.62+.012)*(.55+.45*saturate(dot(sk.xyz,S)));
    float fr=sk.w; col+=T*fr*glow; T*=1-fr;
    float ci=dot(d,sk.xyz); if(ci<.02){ sk.xyz=n; ci=max(dot(d,n),.02); } float s2=1.716*(1-ci*ci); float Fz=1; if(s2<1){ float ct=sqrt(1-s2); Fz=.018+.982*pow(1-ct,5.); float3 od=normalize(d*1.31+sk.xyz*(ct-1.31*ci)); float sg=pow(saturate(dot(od,S)),220.)*9.; col+=T*(1-Fz)*(room(e,od)+sg); }
    T*=Fz; if(max(T.x,max(T.y,T.z))<.01) break; d=normalize(reflect(d,sk.xyz)); if(dot(d,n)>-.02) d=normalize(d-n*(dot(d,n)+.04)); p=e+d*.02;
  }
  return col+T*float3(.006,.009,.011);
}
}; ICE I_;
