#version 450
#include "bindings.glsl"
#define FRAME_SLOT FRAGMENT_UNIFORM(0)
#include "frame.glsl"
#include "distance.glsl"
#include "post.glsl"
#include "output.glsl"
layout(location=0) in vec2 uv;
layout(location=0) out vec4 result;
layout(TEXTURE(0)) uniform sampler2D scene;
layout(TEXTURE(1)) uniform sampler2D glow;
layout(TEXTURE(2)) uniform sampler2D motion;
layout(TEXTURE(3)) uniform sampler2D depth;
layout(TEXTURE(4)) uniform sampler2D eye;  // how much the eye brightens, or white

// Numbers that arrive in the image file as they are.
vec3 plainly(vec3 v) {
    v=clamp(v,0.0,1.0);
    return mix(v/12.92,pow((v+0.055)/1.055,vec3(2.4)),greaterThan(v,vec3(0.04045)));
}
vec3 inspected() {
    ivec2 at=ivec2(gl_FragCoord.xy);
    float d=texelFetch(depth,at,0).r;
    if(u.picture.tone.z>1.5) return plainly(vec3(exp(-viewDistance(d)*0.05)));
    vec3 m=d<1.0 ? texelFetch(motion,at,0).xyz : vec3(0);
    return plainly(vec3(m.xy*u.view.screen.xy/64.0+0.5,m.z/64.0));
}

void main() {
    if(u.picture.tone.z>0.5) { result=vec4(displayColor(inspected()),1); return; }
    vec3 c=texture(scene,uv).rgb;
    float bloom=u.picture.tone.y;
    if(bloom>0.0) c+=texture(glow,uv).rgb*bloom;
    result=vec4(displayColor(toneMapped(graded(exposed(c)*texelFetch(eye,ivec2(0),0).r))),1);
}
