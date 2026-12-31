#version 450
// See-through meshes, and marks with DECAL. The result is multiplied by its
// opacity already.
#include "bindings.glsl"
#define FRAME_SLOT FRAGMENT_UNIFORM(0)
#include "frame.glsl"
#include "math.glsl"
#include "surface.glsl"
#include "material.glsl"
#include "brdf.glsl"
#include "shadow.glsl"
#include "lights.glsl"
#include "sky.glsl"
#include "surround.glsl"
#include "environment.glsl"
#include "blend.glsl"
layout(std140,FRAGMENT_UNIFORM(1)) uniform Glass { vec4 params; } glass;    // x 0 when it only adds light
layout(location=0) out vec4 result;

void main() {
    Surface s = readMaterial();
    float a = sat(s.opacity);
#ifdef DECAL
    vec3 color = (directLight(s)+environmentLight(s)+s.emission)*a;
    float cover = a;
#else
    if (dot(s.normal,s.view) < 0.0) {
        s.normal = -s.normal;
        s.face = -s.face;
    }
    // Reflections keep their strength on clear glass, and go with the last
    // eighth of the opacity, so that a mesh can fade out completely.
    float there = sat(a*8.0);
    float mirror = (0.04+0.96*pow5(1.0-sat(dot(s.normal,s.view))))*(1.0-s.roughness);
    s.base *= a;
    vec3 color = (directLight(s)+environmentLight(s))*there+s.emission*a;
    float cover = mix(a,1.0,mirror*there);
#endif
    result = foggedOver(color,cover,cover*glass.params.x,s.distance,s.position);
}
