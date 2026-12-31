#version 450
// Draws one square of surround.glsl from a sky of three colors or a panorama.
#include "bindings.glsl"
#include "math.glsl"
#include "sky.glsl"
#include "surround.glsl"
layout(location=0) in vec2 uv;
layout(location=0) out vec4 result;
layout(TEXTURE(0)) uniform sampler2D panorama;
layout(std140,FRAGMENT_UNIFORM(0)) uniform Square {
    vec4 horizon;   // rgb, w which square
    vec4 zenith;    // rgb, w its width
    vec4 ground;    // rgb, w 1 for the panorama
    vec4 turn;      // cosine and sine
} q;

// `spread` is the solid angle that one reading stands for.
vec3 source(vec3 d, float spread) {
    if (q.ground.w < 0.5) return skyBetween(q.horizon.rgb,q.zenith.rgb,q.ground.rgb,d);
    vec2 size = vec2(textureSize(panorama,0));
    float level = 0.5*log2(max(1.0,spread*size.x*size.y*0.0795775));
    return textureLod(panorama,panoramaPlace(d,q.turn.xy,size.y),level).rgb;
}

void main() {
    int level = int(q.horizon.w);
    float width = q.zenith.w;
    vec3 n = unfolded((uv*width-1.0)/(width-2.0));
    if (level == 0) { result = vec4(source(n,4.0*PI/((width-2.0)*(width-2.0))),1); return; }
    vec3 side = normalize(cross(abs(n.y)<0.9?vec3(0,1,0):vec3(1,0,0),n));
    vec3 up = cross(n,side);
    const int COUNT = 96;
    float a = float(level)/ROUGH_STEPS;
    a *= a;
    vec3 sum = vec3(0);
    float total = 0.0;
    for (int i=0;i<COUNT;i++) {
        float x = (float(i)+0.5)/float(COUNT), turn = float(i)*2.39996323;
        vec2 ring = vec2(cos(turn),sin(turn));
        if (level == MATTE) {
            float c = sqrt(1.0-x);
            vec3 d = (side*ring.x+up*ring.y)*sqrt(x)+n*c;
            sum += source(d,PI/(float(COUNT)*max(c,0.05)));
            total += 1.0;
        } else {
            float c2 = (1.0-x)/(1.0+(a*a-1.0)*x);
            vec3 h = (side*ring.x+up*ring.y)*sqrt(1.0-c2)+n*sqrt(c2);
            vec3 d = 2.0*dot(n,h)*h-n;
            float nl = dot(n,d);
            if (nl <= 0.0) continue;
            float k = c2*(a*a-1.0)+1.0;
            sum += source(d,4.0*PI*k*k/(float(COUNT)*a*a))*nl;
            total += nl;
        }
    }
    result = vec4(sum/max(total,0.001),1);
}
