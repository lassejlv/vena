// Image: from linear scene light to a value between 0 and 1.
vec3 exposed(vec3 c) { return c*u.picture.tone.x; }
vec3 toneMapped(vec3 c) {
    return clamp((c*(2.51*c+0.03))/(c*(2.43*c+0.59)+0.14),0.0,1.0);
}
