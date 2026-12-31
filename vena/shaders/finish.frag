#version 450
#include "bindings.glsl"
#define FRAME_SLOT FRAGMENT_UNIFORM(0)
#include "frame.glsl"
#include "post.glsl"
#include "output.glsl"
layout(location=0) in vec2 uv;
layout(location=0) out vec4 result;
layout(TEXTURE(0)) uniform sampler2D scene;
layout(TEXTURE(1)) uniform sampler2D glow;

void main() {
    vec3 c=texture(scene,uv).rgb;
    float bloom=u.picture.tone.y;
    if(bloom>0.0) c+=texture(glow,uv).rgb*bloom;
    result=vec4(displayColor(toneMapped(exposed(c))),1);
}
