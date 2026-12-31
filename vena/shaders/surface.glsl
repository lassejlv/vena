// What a point on a surface looks like, after its material and any decals.
struct Surface {
    vec3 position;
    vec3 normal;
    vec3 face;          // the normal without any map, for shadows
    vec3 view;          // toward the camera
    float distance;     // to the camera
    vec3 base;
    vec3 f0;
    float roughness;
    float metallic;
    vec3 emission;
    float opacity;
};
