// The window and captures keep what a shader writes, so the last passes encode
// sRGB themselves. Blending then works on encoded colors, as in a design tool,
// and a see-through panel looks the same with Metal and Vulkan.
vec3 displayColor(vec3 c) {
    c = max(c,vec3(0));
    return mix(12.92*c,1.055*pow(c,vec3(1.0/2.4))-0.055,greaterThan(c,vec3(0.0031308)));
}
