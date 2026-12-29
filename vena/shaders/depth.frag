#version 450
layout(location=0) in vec2 uv;
layout(location=1) in vec2 opacity;
layout(set=2,binding=0) uniform sampler2D albedo;
void main() {
    if (opacity.x > 0.0 && texture(albedo,uv).a*opacity.y < opacity.x) discard;
}
