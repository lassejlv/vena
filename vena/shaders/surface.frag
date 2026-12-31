#version 450
#include "bindings.glsl"
#define FRAME_SLOT FRAGMENT_UNIFORM(0)
#include "frame.glsl"
#include "math.glsl"
#include "surface.glsl"
#include "material.glsl"
#include "decals.glsl"
#include "brdf.glsl"
#include "shadow.glsl"
#include "lights.glsl"
#include "sky.glsl"
#include "surround.glsl"
#include "environment.glsl"
layout(location=0) out vec4 result;

void main() {
    Surface s = readMaterial();
    applyDecals(s);
    vec3 color = directLight(s)+environmentLight(s)+s.emission;
    color = fogged(color,s.distance,s.position);
    result = vec4(clamp(color,vec3(0),vec3(2000)),1);
}
