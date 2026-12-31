// Cook-Torrance microfacet reflection. Perceptual roughness is squared for GGX.
vec3 shade(Surface s, vec3 l) {
    float nl = sat(dot(s.normal,l)), nv = max(0.001,dot(s.normal,s.view));
    vec3 h = normalize(s.view+l);
    float nh = sat(dot(s.normal,h));
    float a=s.roughness*s.roughness, a2=a*a;
    float d=nh*nh*(a2-1.0)+1.0;
    float D=a2/max(PI*d*d,1e-7);
    float gv=nl*sqrt(nv*nv*(1.0-a2)+a2);
    float gl=nv*sqrt(nl*nl*(1.0-a2)+a2);
    float vis=0.5/max(0.0001,gv+gl);
    vec3 F=s.f0+(1.0-s.f0)*pow5(1.0-sat(dot(h,s.view)));
    vec3 diffuse=(1.0-F)*(1.0-s.metallic)*s.base/PI;
    return (diffuse+F*D*vis)*nl;
}
