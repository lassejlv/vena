#version 450
// Blends this frame with the ones before it. Every frame is drawn a fraction of a
// pixel aside, so over time each pixel sees all of its area.
#include "bindings.glsl"
#define FRAME_SLOT FRAGMENT_UNIFORM(0)
#include "frame.glsl"
layout(location=0) in vec2 uv;
layout(location=0) out vec4 result;     // rgb light, a how far the surface moved by itself
layout(TEXTURE(0)) uniform sampler2D scene;
layout(TEXTURE(1)) uniform sampler2D history;
layout(TEXTURE(2)) uniform sampler2D motion;
layout(TEXTURE(3)) uniform sampler2D depth;

// Bright spots count for less, so that a single one does not flicker.
vec3 squeezed(vec3 c) {
    c /= 1.0+max(c.r,max(c.g,c.b));
    return vec3(dot(c,vec3(0.25,0.5,0.25)),0.5*(c.r-c.b),dot(c,vec3(-0.25,0.5,-0.25)));
}
vec3 released(vec3 c) {
    c = max(vec3(c.x+c.y-c.z,c.x+c.z,c.x-c.y-c.z),vec3(0));
    return c/max(1.0-max(c.r,max(c.g,c.b)),0.0005);
}

// Catmull-Rom from five readings, which stays sharp where a plain one blurs.
vec3 earlierColor(vec2 from, vec2 size) {
    vec2 p = from*size, middle = floor(p-0.5)+0.5, f = p-middle;
    vec2 w0 = f*(-0.5+f*(1.0-0.5*f)), w1 = 1.0+f*f*(-2.5+1.5*f);
    vec2 w2 = f*(0.5+f*(2.0-1.5*f)), w3 = f*f*(-0.5+0.5*f), w12 = w1+w2;
    vec2 a = (middle-1.0)/size, b = (middle+w2/w12)/size, c = (middle+2.0)/size;
    vec4 sum = vec4(0);
    sum += vec4(textureLod(history,vec2(b.x,a.y),0.0).rgb,1)*(w12.x*w0.y);
    sum += vec4(textureLod(history,vec2(a.x,b.y),0.0).rgb,1)*(w0.x*w12.y);
    sum += vec4(textureLod(history,b,0.0).rgb,1)*(w12.x*w12.y);
    sum += vec4(textureLod(history,vec2(c.x,b.y),0.0).rgb,1)*(w3.x*w12.y);
    sum += vec4(textureLod(history,vec2(b.x,c.y),0.0).rgb,1)*(w12.x*w3.y);
    return max(sum.rgb/sum.w,vec3(0));
}

void main() {
    ivec2 at = ivec2(gl_FragCoord.xy), last = textureSize(scene,0)-1, place = at;
    vec3 here = texelFetch(scene,at,0).rgb;
    float near = 1.0;
    vec3 sum = vec3(0), squares = vec3(0), low = vec3(9), high = vec3(-9);
    for (int y=-1;y<=1;y++) for (int x=-1;x<=1;x++) {
        ivec2 p = clamp(at+ivec2(x,y),ivec2(0),last);
        vec3 c = squeezed(texelFetch(scene,p,0).rgb);
        sum += c; squares += c*c; low = min(low,c); high = max(high,c);
        float d = texelFetch(depth,p,0).r;
        if (d < near) { near = d; place = p; }
    }
    vec3 moved = vec3(0);
    if (near < 1.0) moved = texelFetch(motion,place,0).xyz;
    else {
        // The sky moves only when the camera turns.
        vec2 xy = uv*vec2(2,-2)+vec2(-1,1);
        vec4 was = u.picture.before*vec4(u.view.forward.xyz+u.view.right.xyz*xy.x+u.view.up.xyz*xy.y,0);
        if (was.w > 0.0) moved.xy = (xy-was.xy/was.w)*vec2(0.5,-0.5);
    }
    vec2 size = vec2(last+1), from = uv-moved.xy;
    float share = u.picture.shift.z;
    if (share >= 1.0 || any(lessThan(from,vec2(0))) || any(greaterThan(from,vec2(1)))) {
        result = vec4(here,moved.z);
        return;
    }
    // What was here may have moved on, or something new came. Then the old light
    // belongs to another surface.
    float before = texelFetch(history,clamp(ivec2(from*size),ivec2(0),last),0).a;
    float other = abs(before-moved.z)-0.25*max(before,moved.z)-0.5;
    share = mix(share,1.0,clamp(other,0.0,1.0));

    vec3 mean = sum/9.0, spread = sqrt(max(squares/9.0-mean*mean,vec3(0)))*1.25;
    vec3 old = squeezed(earlierColor(from,size));
    old = clamp(old,max(low,mean-spread),min(high,mean+spread));
    result = vec4(released(mix(old,squeezed(here),share)),moved.z);
}
