#version 450
#include "bindings.glsl"
#ifdef MASKED
layout(location=0) in vec2 uv;
layout(location=1) in vec2 opacity;
layout(TEXTURE(0)) uniform sampler2D colorMap;
#endif
void main() {
#ifdef MASKED
    if (opacity.x > 0.0 && texture(colorMap,uv).a*opacity.y < opacity.x) discard;
#endif
}
