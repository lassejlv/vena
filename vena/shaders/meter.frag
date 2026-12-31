#version 450
// The scene's brightness for the eye. SMALL gathers it into a little image, as
// the logarithm of the light. Without it, one pixel takes that image and the
// eye's last state and says how much brighter to make the picture.
#include "bindings.glsl"
layout(location=0) in vec2 uv;
layout(location=0) out vec4 result;
layout(TEXTURE(0)) uniform sampler2D src;

#ifdef SMALL
void main() {
    // Sixteen readings of four pixels each, spread over this pixel's part.
    vec2 part = vec2(dFdx(uv.x),dFdy(uv.y));
    float sum = 0.0;
    for (int y=0;y<4;y++) for (int x=0;x<4;x++) {
        vec3 c = textureLod(src,uv+(vec2(x,y)-1.5)*0.25*part,0.0).rgb;
        sum += log2(max(dot(c,vec3(0.2126,0.7152,0.0722)),0.0005));
    }
    result = vec4(sum/16.0,0,0,1);
}
#else
layout(TEXTURE(1)) uniform sampler2D last;
layout(std140,FRAGMENT_UNIFORM(0)) uniform Eye {
    vec4 range;     // least and most, both as logarithms
    vec4 pace;      // x seconds since the last frame, y and z seconds to get used to more and less light, w 1 to start afresh
} eye;

float average(float low, float high) {
    ivec2 size = textureSize(src,0);
    vec2 sum = vec2(0);
    for (int y=0;y<size.y;y++) for (int x=0;x<size.x;x++) {
        // The middle of the picture counts four times as much as its corners.
        vec2 off = (vec2(x,y)+0.5)/vec2(size)*2.0-1.0;
        float weight = mix(1.0,0.25,clamp(dot(off,off)*0.5,0.0,1.0));
        sum += vec2(clamp(texelFetch(src,ivec2(x,y),0).r,low,high),1)*weight;
    }
    return sum.x/sum.y;
}

void main() {
    // A second look leaves out what is far from the average: a lamp, a flash or
    // a black corner must not decide for the whole picture.
    float middle = average(-20.0,20.0);
    middle = average(middle-2.5,middle+1.5);
    // Eyes make up for only a part, so a cellar stays dark and noon stays bright.
    float goal = clamp(0.75*(log2(0.22)-middle),eye.range.x,eye.range.y);
    if (eye.pace.w > 0.5) { result = vec4(exp2(goal),0,0,1); return; }
    float now = log2(max(texelFetch(last,ivec2(0),0).r,0.0001));
    float gap = goal-now;
    // Small differences hardly move the eye, so that a fight does not pump it.
    float pace = 3.0*smoothstep(0.0,0.7,abs(gap))+0.15;
    float seconds = max(gap < 0.0 ? eye.pace.y : eye.pace.z,0.01);
    result = vec4(exp2(now+gap*(1.0-exp(-pace*eye.pace.x/seconds))),0,0,1);
}
#endif
