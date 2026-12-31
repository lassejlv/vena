#version 450
#include "bindings.glsl"
#include "output.glsl"
layout(location=0) in vec2 uv;
layout(location=1) in vec2 pixel;
layout(location=2) flat in vec2 halfSize;
layout(location=3) in vec4 color;
layout(location=4) flat in vec2 kind;
layout(TEXTURE(0)) uniform sampler2D atlas;
layout(location=0) out vec4 result;
void main() {
    float alpha=color.a;
    if(kind.y==1) {
        alpha*=texture(atlas,uv).r;
#ifdef METAL
        // Metal blends linear light here and Vulkan blends sRGB. Bend the coverage so that
        // letters weigh the same: light ones as if on black, dark ones as if on white.
        float tone=sqrt(clamp(dot(color.rgb,vec3(0.2126,0.7152,0.0722)),0,1));
        alpha=mix(1-pow(1-clamp(alpha,0,1),2.2),pow(clamp(alpha,0,1),2.2),tone);
#endif
    } else if(kind.x>0) {
        vec2 d=abs(pixel)-halfSize+kind.x;
        float dist=min(max(d.x,d.y),0)+length(max(d,0))-kind.x;
        alpha*=clamp(0.5-dist/max(fwidth(dist),0.001),0,1);
    }
    result=vec4(displayColor(color.rgb),alpha);
}
