#version 450
#include "bindings.glsl"
#define FRAME_SLOT FRAGMENT_UNIFORM(0)
#include "frame.glsl"
#include "sky.glsl"
layout(location=0) in vec2 uv;
layout(location=0) out vec4 result;
layout(TEXTURE(0)) uniform sampler2D panorama;

vec3 background(vec3 d) {
    if (u.picture.sky.x < 0.5) return sky(d);
    vec2 size=vec2(textureSize(panorama,0));
    float level=log2(max(1.0,2.0*length(u.view.up.xyz)/u.view.screen.y*size.x*0.15915494));
    return textureLod(panorama,panoramaPlace(d,u.picture.sky.yz,size.y),level).rgb;
}

void main() {
    vec2 xy=uv*vec2(2,-2)+vec2(-1,1);
    vec3 ray=normalize(u.view.forward.xyz+u.view.right.xyz*xy.x+u.view.up.xyz*xy.y);
    vec3 c=background(ray);
    float radius=u.sun.direction.w;
    if(radius>0.0) {
        float d=length(ray-u.sun.direction.xyz)/radius;
        c+=u.sun.light.rgb*(1.9*(1.0-smoothstep(0.987,1.013,d))+0.45*exp(-d*0.85)+0.085*exp(-d*0.15));
    }
    result=vec4(c,1);
}
