// What every pass can read about the frame. Each part has a struct of its own,
// repeated and filled by the file in vena/src that owns the feature. Uniforms in
// vena/src/uniforms.blood puts them together. Use only mat4 and vec4, so the
// host struct and both backends agree on the layout. Metal takes at most 4096
// bytes this way. Anything longer belongs in a storage buffer.

struct View {
    mat4 clip;      // world to clip space
    vec4 eye;       // xyz position
    vec4 right;     // xyz half the view's width at distance one
    vec4 up;        // xyz half the view's height at distance one
    vec4 forward;   // xyz direction, w orthographic height or 0
    vec4 screen;    // width, height, near, far
};

struct Air {
    vec4 horizon;   // rgb, w fog density
    vec4 zenith;    // rgb
    vec4 ground;    // rgb, w ambient strength
};

struct Sun {
    vec4 direction; // xyz toward the sun, w disk radius
    vec4 light;     // rgb
};

// Lights: shadow maps. Without cascades the first matrix covers Sun.shadow_extent.
#define CASCADES 4
struct Shadows {
    mat4 clip[CASCADES]; // world to clip space, or with cascades to a place and depth in the map
    vec4 splits;         // how far from `center` each cascade reaches
    vec4 sun;            // x 1 when the sun casts shadows, y cascades in use or 0
    vec4 center;         // xyz
    vec4 texels;         // width in the world of one texel of each cascade
    vec4 lamps;          // x share of a tile that its face fills, y texel width at distance one, z rows of tiles, w near
};

// Lights: the light list, and the cells that the view is split into.
struct Lights {
    vec4 count;     // x rows in the light buffer
    vec4 grid;      // xyz cells, w 1 when they are in use
    vec4 across;    // xyz from the eye to the right edge of the view, w scale of a slice
    vec4 upward;    // xyz the same to the top edge, w offset of a slice
};

// Image: a box with light of its own.
#define AREAS 5
struct Area {
    vec4 center;    // xyz, w cosine of its turn
    vec4 box;       // xyz half its size, w sine of its turn
    vec4 fade;      // xyz one over the metres of the fade, w row of its surroundings
    vec4 air;       // rgb color of the fog, w strength of the light
};

// Image: exposure, bloom, and what smoothing over several frames needs.
struct Picture {
    mat4 before;    // world to clip space in the last frame, without jitter
    vec4 tone;      // x exposure, y bloom strength, z which PictureView
    vec4 shift;     // xy this frame's jitter in clip space, z its share in the smoothed picture
    vec4 grade;     // x contrast, y saturation, z warmth, w 1 when any of them does something
    vec4 sky;       // x 1 when a panorama is the sky, yz cosine and sine of its turn
    vec4 around;    // x 1 when surfaces reflect the sky, y areas in use, z width of a row, w row of the sky
    Area areas[AREAS];
};

// Effects: whatever particles, trails and decals need from the frame.
struct Effects {
    vec4 clock;     // x seconds since the world started
};

layout(std140,FRAME_SLOT) uniform Frame {
    View view;
    Air air;
    Sun sun;
    Shadows shadows;
    Lights lights;
    Picture picture;
    Effects effects;
} u;
