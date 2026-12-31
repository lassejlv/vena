#version 450
// BRIGHT keeps what is brighter than one. HORIZONTAL and VERTICAL blur it.
#include "bindings.glsl"
layout(location=0) in vec2 uv;
layout(location=0) out vec4 result;
layout(TEXTURE(0)) uniform sampler2D src;
#ifdef BRIGHT
layout(TEXTURE(1)) uniform sampler2D eye;
#endif

void main() {
#ifdef BRIGHT
    vec2 px=1.0/vec2(textureSize(src,0));
    vec3 sum=vec3(0);
    float used=texelFetch(eye,ivec2(0),0).r;
    for(int y=-1;y<=1;y+=2) for(int x=-1;x<=1;x+=2) {
        vec3 c=texture(src,uv+vec2(x,y)*px).rgb;
        float high=max(c.x,max(c.y,c.z))*used;
        sum+=c*clamp((high-1.0)/max(high,0.001),0.0,1.0);
    }
    result=vec4(sum*0.25,1);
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
