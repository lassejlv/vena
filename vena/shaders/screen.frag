#version 450
#define FRAME_SET 3
#include "frame.glsl"
layout(location=0) in vec2 uv;
layout(location=0) out vec4 result;
#ifndef SKY
layout(set=2,binding=0) uniform sampler2D src;
#endif
#ifdef FINISH
layout(set=2,binding=1) uniform sampler2D glow;
#endif
void main() {
#ifdef SKY
    vec2 xy=uv*vec2(2,-2)+vec2(-1,1);
    vec3 ray=normalize(u.forward.xyz+u.right.xyz*xy.x+u.up.xyz*xy.y);
    vec3 c=sky(ray);
    if(u.right.w>0) {
        float d=length(ray-u.sun.xyz)/u.right.w;
        c+=u.sunlight.rgb*(1.9*(1-smoothstep(0.987,1.013,d))+0.45*exp(-d*0.85)+0.085*exp(-d*0.15));
    }
    result=vec4(c,1);
#elif defined(BRIGHT)
    vec2 px=1.0/vec2(textureSize(src,0));
    vec3 sum=vec3(0);
    for(int y=-1;y<=1;y+=2) for(int x=-1;x<=1;x+=2) {
        vec3 c=texture(src,uv+vec2(x,y)*px).rgb;
        float high=max(c.x,max(c.y,c.z));
        sum+=c*clamp((high-1)/max(high,0.001),0,1);
    }
    result=vec4(sum*0.25,1);
#elif defined(FINISH)
    vec3 c=texture(src,uv).rgb;
    if (u.zenith.w>0) c+=texture(glow,uv).rgb*u.zenith.w;
    c*=u.eye.w;
    c=clamp((c*(2.51*c+0.03))/(c*(2.43*c+0.59)+0.14),0,1);
    result=vec4(encodeSRGB(c),1);
#else
#ifdef HORIZONTAL
    vec2 delta=vec2(1.0/float(textureSize(src,0).x),0);
#else
    vec2 delta=vec2(0,1.0/float(textureSize(src,0).y));
#endif
    vec3 c=texture(src,uv).rgb*0.227027;
    c+=(texture(src,uv+delta*1.384615).rgb+texture(src,uv-delta*1.384615).rgb)*0.316216;
    c+=(texture(src,uv+delta*3.230769).rgb+texture(src,uv-delta*3.230769).rgb)*0.070270;
    result=vec4(c,1);
#endif
}
