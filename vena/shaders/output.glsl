// Metal's window and capture formats encode sRGB when a pixel is written.
// SDL's store it as it is, so the shader encodes.
vec3 displayColor(vec3 c) {
#ifdef METAL
    return c;
#else
    c = max(c,vec3(0));
    return mix(12.92*c,1.055*pow(c,vec3(1.0/2.4))-0.055,greaterThan(c,vec3(0.0031308)));
#endif
}
