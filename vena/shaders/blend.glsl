// Fog for anything drawn over the finished scene. `color` is multiplied by its
// opacity, `cover` is that opacity, and `hides` is how much of what is behind
// goes away: the same for smoke, nothing for light that only adds. The fog
// itself is part of what is behind already.
vec4 foggedOver(vec3 color, float cover, float hides, float distance) {
    vec3 veil = fogged(vec3(0),distance);
    return vec4(clamp(fogged(color,distance)-veil+veil*hides,vec3(0),vec3(2000)),hides);
}
