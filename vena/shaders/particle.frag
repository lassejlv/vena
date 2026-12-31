#version 450
// Particles and trails. The slots are those of the surface shaders, so the sun's
// shadow and the ambient light come from the same functions.
#include "bindings.glsl"
#define FRAME_SLOT FRAGMENT_UNIFORM(0)
#include "frame.glsl"
#include "math.glsl"
#include "surface.glsl"
#include "shadow.glsl"
#include "sky.glsl"
#include "surround.glsl"
#include "environment.glsl"
#include "blend.glsl"
#include "distance.glsl"
#define FIGURES 4
layout(TEXTURE(MAP_COLOR)) uniform sampler2D colorMap;
layout(TEXTURE(MAP_NORMAL)) uniform sampler2D noiseMap;
layout(TEXTURE(MAP_DEPTH)) uniform sampler2D depthMap;
layout(std140,FRAGMENT_UNIFORM(1)) uniform Effect {
    vec4 params;                // x figures
    vec4 figures[2*FIGURES];    // foot and radius, head and what is kept
} fx;
layout(location=0) in vec2 uv;
layout(location=1) in vec2 across;
layout(location=2) in vec3 world;
layout(location=3) in vec4 color;
layout(location=4) flat in vec4 look;
layout(location=5) flat in vec4 lamps;      // rgb light, width of the quad
layout(location=0) out vec4 result;

float spriteShape() {
    float r = length(across);
    if (look.x < 0.5) {
        float f = sat(1.0-r*r);
        return f*f;
    }
    if (look.x < 1.5) {
        float n = texture(noiseMap,across*0.23+look.w*vec2(7.31,3.17)).r;
        return smoothstep(0.0,0.75,1.0-r+(n-0.5)*1.1*sat(1.6-r))*sat((1.0-r)*4.0);
    }
    if (look.x < 2.5) return smoothstep(0.2,0.0,abs(r-0.78));
    if (look.x < 3.5) return 1.0;
    float side = 1.0-across.y*across.y;
    return side*side;
}

// Less of an effect that would cover a figure. `way` points from the eye.
float besideFigures(vec3 eye, vec3 way) {
    float left = 1.0;
    int count = int(fx.params.x);
    for (int i=0;i<count;i++) {
        vec4 foot = fx.figures[2*i], head = fx.figures[2*i+1];
        // Closest points of the line of sight and the capsule's axis.
        vec3 axis = head.xyz-foot.xyz, off = eye-foot.xyz;
        float aa = dot(axis,axis), b = dot(way,axis), e = dot(axis,off), c = dot(way,off);
        float k = aa < 1e-6 ? 0.0 : sat((e-b*c)/max(aa-b*b,1e-6));
        vec3 p = foot.xyz+axis*k;
        float along = dot(p-eye,way);
        float apart = length(eye+way*along-p);
        float over = 1.0-smoothstep(foot.w,foot.w*1.7,apart);
        float before = smoothstep(-0.5*foot.w,0.5*foot.w,along-dot(world-eye,way));
        // A flash would hide the figure. A spark is only a point on it.
        float kept = mix(sqrt(head.w),head.w,sat(lamps.w/foot.w));
        left = min(left,mix(1.0,kept,over*before));
    }
    return left;
}

void main() {
    vec4 texel = texture(colorMap,uv);
    float a = color.a*texel.a*spriteShape();
    bool flatView = u.view.forward.w > 0.0;
    vec3 off = world-u.view.eye.xyz;
    float distance = length(off);
    vec3 way = flatView ? u.view.forward.xyz : off/max(distance,1e-5);
    if (look.z > 0.0) {
        // Without a depth image this reads the far end, and edges stay hard.
        float behind = viewDistance(texelFetch(depthMap,ivec2(gl_FragCoord.xy),0).r);
        a *= sat((behind-dot(off,u.view.forward.xyz))/look.z);
    }
    if (fx.params.x > 0.5) a *= besideFigures(flatView ? world-way*dot(off,way) : u.view.eye.xyz,way);
    vec3 base = color.rgb*texel.rgb;
    vec3 shown = base;
    if (look.y < 1.0) {
        // As if it were a ball: light comes round the side.
        vec3 n = normalize(normalize(u.view.right.xyz)*across.x-normalize(u.view.up.xyz)*across.y-way*1.2);
        float wrap = sat(0.5+0.5*dot(n,u.sun.direction.xyz));
        vec3 light = matteLight(n,world)+lamps.rgb+u.sun.light.rgb*(wrap*sunShadow(world,u.sun.direction.xyz)/PI);
        shown = mix(base*light,base,look.y);
    }
    result = foggedOver(shown*a,a,a*(1.0-look.y),distance,world);
}
