// Image: from linear scene light to a value between 0 and 1.
vec3 exposed(vec3 c) { return c*u.picture.tone.x; }

// Warmth, saturation and contrast, in light that has its final exposure.
vec3 graded(vec3 c) {
    if (u.picture.grade.w < 0.5) return c;
    float warm = u.picture.grade.z;
    c *= vec3(1.0+0.25*warm,1.0,1.0-0.25*warm);
    float grey = dot(c,vec3(0.2126,0.7152,0.0722));
    c = max(mix(vec3(grey),c,u.picture.grade.y),vec3(0));
    return 0.18*pow(c/0.18,vec3(u.picture.grade.x));
}

vec3 toneMapped(vec3 c) {
    return clamp((c*(2.51*c+0.03))/(c*(2.43*c+0.59)+0.14),0.0,1.0);
}
