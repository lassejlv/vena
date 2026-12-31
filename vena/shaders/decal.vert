#version 450
// Marks on walls and floors, already cut to the surface. See effects_marks.blood.
#include "bindings.glsl"
#define FRAME_SLOT VERTEX_UNIFORM(0)
#include "frame.glsl"
struct Corner {
    vec4 place;     // xyz, roughness
    vec4 facing;    // normal, light of its own
    vec4 uv;
    vec4 color;     // rgb, opacity
};
layout(std430,VERTEX_BUFFER(0)) readonly buffer Corners { Corner corners[]; };
layout(std140,VERTEX_UNIFORM(1)) uniform Draw { vec4 params; } draw;    // x first corner

layout(location=0) out vec2 uv;
layout(location=1) out vec2 opacity;
layout(location=2) out vec3 world;
layout(location=3) out vec3 normal;
layout(location=4) out vec4 paint;
layout(location=5) flat out vec4 emission;

void main() {
    Corner c = corners[uint(draw.params.x)+gl_VertexIndex];
    world = c.place.xyz;
    // Toward the viewer along the line of sight, so that it keeps its place in
    // the picture and wins against the surface it lies on.
    vec3 near = u.view.forward.w>0.0 ? world-u.view.forward.xyz*0.004 : world+(u.view.eye.xyz-world)*0.0015;
    gl_Position = u.view.clip*vec4(near+c.facing.xyz*0.001,1);
    uv = c.uv.xy;
    opacity = vec2(0,c.color.a);
    normal = c.facing.xyz;
    paint = vec4(c.color.rgb,c.place.w);
    emission = vec4(c.color.rgb*c.facing.w,0);
}
