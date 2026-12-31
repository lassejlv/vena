// Where every resource lives, on both backends. bind_frame and draw_list in
// vena/src/frame/surfaces.blood bind the surface slots in this order. Each
// shader's row in scripts/shaders.py says how many it has, and the script stops
// if a shader uses another one.
//
// SDL fixes the descriptor sets on Vulkan. In Metal the binding is the index
// itself, so uniforms start at 16 to stay clear of the storage buffers.
#ifdef METAL
#define VERTEX_BUFFER(n) set=0,binding=(n)
#define VERTEX_UNIFORM(n) set=1,binding=(16+(n))
#define TEXTURE(n) set=2,binding=(n)
#define FRAGMENT_BUFFER(n) set=3,binding=(n)
#define FRAGMENT_UNIFORM(n) set=4,binding=(16+(n))
#else
#define VERTEX_BUFFER(n) set=0,binding=(n)
#define VERTEX_UNIFORM(n) set=1,binding=(n)
#define TEXTURE(n) set=2,binding=(n)
#define FRAGMENT_BUFFER(n) set=2,binding=(SURFACE_TEXTURES+(n))
#define FRAGMENT_UNIFORM(n) set=3,binding=(n)
#endif

// Textures of the surface shaders. Unused slots are bound to a white texture,
// so taking one needs no other change to the numbering.
#define MAP_COLOR 0
#define MAP_NORMAL 1
#define MAP_SURFACE 2
#define MAP_EMISSION 3
#define MAP_SUN_SHADOW 4
#define MAP_LOCAL_SHADOW 5   // Lights: reserved
#define MAP_REFLECTION 6     // Image: reserved, prefiltered environment
#define MAP_REFLECTION_SCALE 7 // Image: reserved, split-sum table
#define MAP_DECAL 8          // Effects: reserved
#define MAP_DEPTH 9          // Image, Effects: reserved, depth of the opaque scene
#define SURFACE_TEXTURES 10

// Storage buffers of the surface shaders.
#define DATA_LIGHTS 0
#define DATA_CLUSTERS 1      // Lights: reserved, offset and count per cluster
#define DATA_LIGHT_ROWS 2    // Lights: reserved, rows of DATA_LIGHTS
#define DATA_DECALS 3        // Effects: reserved
