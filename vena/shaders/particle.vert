#version 450
// Particles and pieces of trails. Each is a quad whose corners the CPU has worked
// out. See effects_order.blood.
#include "bindings.glsl"
#define FRAME_SLOT VERTEX_UNIFORM(0)
#include "frame.glsl"
struct Quad {
    vec4 a;         // corner, sprite
    vec4 b;         // corner, glow
    vec4 c;         // corner, distance over which it fades at a surface
    vec4 d;         // corner, a number of its own
    vec4 from;      // color and opacity at a and c
    vec4 to;        // the same at b and d
    vec4 uv;        // corner and size in the texture
    vec4 lamps;     // rgb light of the lamps, width
};
layout(std430,VERTEX_BUFFER(0)) readonly buffer Quads { Quad quads[]; };
layout(std140,VERTEX_UNIFORM(1)) uniform Draw { vec4 params; } draw;    // x first quad

layout(location=0) out vec2 uv;
layout(location=1) out vec2 across;          // -1 to 1 across the quad
layout(location=2) out vec3 world;
layout(location=3) out vec4 color;
layout(location=4) flat out vec4 look;      // sprite, glow, soft, own number
layout(location=5) flat out vec4 lamps;

void main() {
    const vec2 corners[6] = vec2[](vec2(0,0),vec2(0,1),vec2(1,0),vec2(1,0),vec2(0,1),vec2(1,1));
    vec2 t = corners[gl_VertexIndex];
    Quad q = quads[uint(draw.params.x)+gl_InstanceIndex];
    world = mix(mix(q.a.xyz,q.b.xyz,t.x),mix(q.c.xyz,q.d.xyz,t.x),t.y);
    gl_Position = u.view.clip*vec4(world,1);
    uv = q.uv.xy+t*q.uv.zw;
    across = t*2.0-1.0;
    color = mix(q.from,q.to,t.x);
    look = vec4(q.a.w,q.b.w,q.c.w,q.d.w);
    lamps = q.lamps;
}
