// Lights: how much of each light reaches a point. Cascades choose their matrix
// here, and shadows of single lamps get MAP_LOCAL_SHADOW and lampShadow below.
layout(TEXTURE(MAP_SUN_SHADOW)) uniform sampler2DShadow sunShadowMap;

float sunShadow(vec3 p, vec3 n) {
    if (u.shadows.sun.x < 0.5) return 1.0;
    vec4 clip = u.shadows.clip[0] * vec4(p+n*0.002,1);
    vec3 q = clip.xyz/clip.w;
    vec2 st = q.xy * vec2(0.5,-0.5) + 0.5;
    if (any(lessThan(st,vec2(0))) || any(greaterThan(st,vec2(1))) || q.z<0.0 || q.z>1.0) return 1.0;
    float inv = 1.35/float(textureSize(sunShadowMap,0).x);
    float bias = 0.00008 + (1.0-sat(dot(n,u.sun.direction.xyz)))*0.00035;
    float value = 0.0;
    for (int j=-1;j<=1;j++) for(int i=-1;i<=1;i++)
        value += texture(sunShadowMap,vec3(st+vec2(i,j)*inv,q.z-bias));
    return mix(1.0,value/9.0,1.0-smoothstep(0.92,1.0,max(abs(q.x),abs(q.y))));
}

float lampShadow(int row, vec3 p, vec3 n) { return 1.0; }
