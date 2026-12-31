// Image: the depth image in metres. Needs frame.glsl. Read the image itself with
// texelFetch(map,ivec2(gl_FragCoord.xy),0).r, because blending two depths gives a
// place where nothing is. Where it was not drawn it holds 1, the far end.
float viewDistance(float depth) {
    float near = u.view.screen.z, far = u.view.screen.w;
    if (u.view.forward.w > 0.0) return near+depth*(far-near);
    return near*far/(far-depth*(far-near));
}
