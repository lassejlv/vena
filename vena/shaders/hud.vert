#version 450
#include "bindings.glsl"
struct Quad { vec4 rect, uv, color, shape; };
layout(std430,VERTEX_BUFFER(0)) readonly buffer Glyphs { Quad glyphs[]; };
layout(std140,VERTEX_UNIFORM(0)) uniform Canvas { vec4 size; } canvas;
layout(location=0) out vec2 uv;
layout(location=1) out vec2 pixel;
layout(location=2) flat out vec2 halfSize;
layout(location=3) out vec4 color;
layout(location=4) flat out vec2 kind;
void main() {
    const vec2 corners[6]=vec2[](vec2(0,0),vec2(0,1),vec2(1,0),vec2(1,0),vec2(0,1),vec2(1,1));
    vec2 t=corners[gl_VertexIndex];
    Quad q = glyphs[gl_InstanceIndex];
    vec2 p=q.rect.xy+t*q.rect.zw;
    if(q.shape.z==4) {
        vec2 delta=q.rect.zw-q.rect.xy;
        float len=max(0.001,length(delta));
        p=q.rect.xy+delta*t.x+vec2(-delta.y,delta.x)*((t.y-0.5)*q.shape.y/len);
    } else p.x+=(1-t.y)*q.shape.y;
    gl_Position=vec4(p/canvas.size.xy*vec2(2,-2)+vec2(-1,1),0,1);
    uv=q.uv.xy+t*q.uv.zw;
    pixel=(t-0.5)*q.rect.zw;
    halfSize=q.rect.zw*0.5;
    color=q.color;
    if(q.shape.z>1.5 && q.shape.z<3.5) color.a=mix(color.a,q.shape.w,q.shape.z>2.5?t.x:t.y);
    kind=q.shape.xz;
}
