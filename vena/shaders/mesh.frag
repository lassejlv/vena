#version 450
#define FRAME_SET 3
#include "frame.glsl"

layout(location=0) in vec2 uv;
layout(location=1) in vec2 opacity;
layout(location=2) in vec3 world;
layout(location=3) in vec3 normal;
layout(location=4) in vec4 paint;
layout(location=5) flat in vec4 emission;
layout(location=0) out vec4 result;
layout(set=2,binding=0) uniform sampler2D albedo;
layout(set=2,binding=1) uniform sampler2DShadow shadowMap;

float pow5(float t) { float s=t*t; return s*s*t; }
float sat(float v) { return clamp(v,0.0,1.0); }
float visibility(vec3 p, vec3 n) {
    if (u.sun.w < 0.5) return 1.0;
    vec4 clip = u.lightClip * vec4(p+n*0.002,1);
    vec3 q = clip.xyz/clip.w;
    vec2 st = q.xy * vec2(0.5,-0.5) + 0.5;
    if (any(lessThan(st,vec2(0))) || any(greaterThan(st,vec2(1))) || q.z<0 || q.z>1) return 1;
    float inv = 1.35/float(textureSize(shadowMap,0).x);
    float bias = 0.00008 + (1-sat(dot(n,u.sun.xyz)))*0.00035;
    float value = 0;
    for (int j=-1;j<=1;j++) for(int i=-1;i<=1;i++)
        value += texture(shadowMap,vec3(st+vec2(i,j)*inv,q.z-bias));
    return mix(1.0,value/9.0,1-smoothstep(0.92,1.0,max(abs(q.x),abs(q.y))));
}

vec3 shade(vec3 n,vec3 v,vec3 l,vec3 base,vec3 f0,float rough,float metal) {
    float nl = sat(dot(n,l)), nv = max(0.001,dot(n,v));
    vec3 h = normalize(v+l);
    float nh = sat(dot(n,h));
    float a=rough*rough, a2=a*a;
    float d=nh*nh*(a2-1)+1;
    float D=a2/max(3.14159265*d*d,1e-7);
    float gv=nl*sqrt(nv*nv*(1-a2)+a2);
    float gl=nv*sqrt(nl*nl*(1-a2)+a2);
    float vis=0.5/max(0.0001,gv+gl);
    vec3 F=f0+(1-f0)*pow5(1-sat(dot(h,v)));
    vec3 diffuse=(1-F)*(1-metal)*base/3.14159265;
    return (diffuse+F*D*vis)*nl;
}

vec3 environment(vec3 r,float rough) {
    float a=rough*rough;
    float key=pow(sat(dot(r,normalize(vec3(-0.65,0.64,0.32)))),7/(a+0.07));
    float rim=pow(sat(dot(r,normalize(vec3(0.75,0.38,-0.56)))),9/(a+0.06));
    float strip=exp(-abs(r.y-0.18)*9/(0.18+rough))*smoothstep(0.25,0.86,-r.z);
    return sky(r)+(1-a)*(key*vec3(5,4.7,4.25)+rim*vec3(2.4,3.8,5.2)+strip*2.0);
}

void main() {
    vec4 texel=texture(albedo,uv);
    if (opacity.x > 0 && opacity.y*texel.a<opacity.x) discard;
    vec3 base=paint.rgb*texel.rgb;
    float rough=clamp(paint.w,0.065,1);
    float metal=sat(emission.w);
    vec3 n=normalize(normal);
    vec3 eye=u.eye.xyz-world;
    vec3 v=u.forward.w>0 ? -u.forward.xyz : normalize(eye);
    vec3 f0=mix(vec3(0.04),base,metal);
    vec3 color=shade(n,v,u.sun.xyz,base,f0,rough,metal)*u.sunlight.rgb*visibility(world,n);
    for (int i=0;i<int(u.ground.w);i++) {
        vec3 delta=u.lights[i].positionRange.xyz-world;
        float range=u.lights[i].positionRange.w;
        float d2=max(0.001,dot(delta,delta));
        float fade=sat(1-d2/(range*range));
        vec3 strength=u.lights[i].power.rgb*(fade*fade/(0.12+d2));
        color+=shade(n,v,delta*inversesqrt(d2),base,f0,rough,metal)*strength;
    }
    vec3 hemi=mix(u.ground.rgb,u.horizon.rgb,0.5+0.5*n.y);
    vec3 F=f0+(max(vec3(1-rough),f0)-f0)*pow5(1-sat(dot(n,v)));
    color+=((1-F)*(1-metal)*base*hemi+F*environment(reflect(-v,n),rough)*(1-0.5*rough))*u.sunlight.w;
    float fog=u.horizon.w*length(eye);
    color=mix(color+emission.rgb,u.horizon.rgb,1-exp(-fog*fog));
    result=vec4(clamp(color,vec3(0),vec3(2000)),1);
}
