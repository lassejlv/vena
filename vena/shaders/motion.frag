#version 450
// xy how far the picture moved here since the last frame, in shares of its size.
// z how much of that the surface did by itself, in pixels. Zero for everything
// that stands still, however the camera moves.
#include "bindings.glsl"
#define FRAME_SLOT FRAGMENT_UNIFORM(0)
#include "frame.glsl"
layout(location=0) in vec2 uv;
layout(location=1) in vec2 opacity;
layout(location=2) in vec4 now;
layout(location=3) in vec4 before;
layout(location=4) in vec4 still;
layout(location=0) out vec4 result;
#ifdef MASKED
layout(TEXTURE(0)) uniform sampler2D colorMap;
#endif

void main() {
#ifdef MASKED
    if (opacity.x > 0.0 && texture(colorMap,uv).a*opacity.y < opacity.x) discard;
#endif
    const vec2 toImage = vec2(0.5,-0.5);
    // Behind the last camera there is no earlier place.
    if (before.w <= 0.0 || still.w <= 0.0) { result = vec4(0,0,0,1); return; }
    vec2 was = before.xy/before.w;
    vec2 own = (was-still.xy/still.w)*0.5*u.view.screen.xy;
    result = vec4((now.xy/now.w-was)*toImage,length(own),1);
}
