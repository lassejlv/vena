// Turns the interpolated vertex and the material's maps into a Surface.
// Color and emission textures are sRGB. Normal and surface maps hold data.
layout(location=0) in vec2 uv;
layout(location=1) in vec2 opacity;         // cutoff, opacity
layout(location=2) in vec3 world;
layout(location=3) in vec3 normal;
layout(location=4) in vec4 paint;           // rgb, roughness
layout(location=5) flat in vec4 emission;   // rgb, metallic
layout(TEXTURE(MAP_COLOR)) uniform sampler2D colorMap;
#ifdef MAPPED
layout(location=6) in vec4 tangent;         // xyz, handedness
layout(location=7) flat in float normalScale;
layout(TEXTURE(MAP_NORMAL)) uniform sampler2D normalMap;
layout(TEXTURE(MAP_SURFACE)) uniform sampler2D surfaceMap;
layout(TEXTURE(MAP_EMISSION)) uniform sampler2D emissionMap;

vec3 mappedNormal(vec3 n) {
    vec3 side = tangent.xyz-n*dot(n,tangent.xyz);
    float size = dot(side,side);
    if (size < 1e-12) return n;
    side *= inversesqrt(size);
    // The third component is worked out from the other two, so maps with only
    // two channels and maps blended by mipmaps both work.
    vec2 slope = texture(normalMap,uv).xy*2.0-1.0;
    float rise = sqrt(max(0.0,1.0-dot(slope,slope)));
    slope *= normalScale;
    vec3 bent = side*slope.x + cross(n,side)*(tangent.w*slope.y) + n*max(rise,1e-3);
    return normalize(bent);
}
#endif

Surface readMaterial() {
    vec4 texel = texture(colorMap,uv);
#ifdef MASKED
    if (texel.a*opacity.y < opacity.x) discard;
#endif
    Surface s;
    s.position = world;
    s.base = paint.rgb*texel.rgb;
    s.opacity = opacity.y*texel.a;
    s.normal = normalize(normal);
    s.emission = emission.rgb;
    float rough = paint.w;
    float metal = emission.w;
#ifdef MAPPED
    // glTF packs roughness in green and metallic in blue.
    vec4 data = texture(surfaceMap,uv);
    rough *= data.g;
    metal *= data.b;
    s.emission *= texture(emissionMap,uv).rgb;
    s.normal = mappedNormal(s.normal);
#endif
    s.roughness = clamp(rough,0.065,1.0);
    s.metallic = sat(metal);
    s.f0 = mix(vec3(0.04),s.base,s.metallic);
    vec3 eye = u.view.eye.xyz-world;
    s.distance = length(eye);
    s.view = u.view.forward.w>0.0 ? -u.view.forward.xyz : normalize(eye);
    return s;
}
