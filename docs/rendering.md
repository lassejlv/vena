# Rendering and assets

## Native path

[Vena’s desktop entry point](../vena/src/desktop.blood) selects a renderer when compiling for a target. The game, ECS, asset cache, animation, visibility tests, render lists and draw scheduling are shared Blood code. [Native bindings](../vena/src/platform.blood) declare the exact APIs, and the [package manifest](../vena/package.blood) lists the platform libraries.

- **macOS** uses AppKit, CAMetalLayer and [embedded Metal shaders](../vena/src/shaders.blood). The Metal device compiles MSL when opening the renderer.
- **Windows and Linux** use [SDL3 GPU and Vulkan](../vena/src/vulkan) with [GLSL](../vena/shaders) compiled to embedded SPIR-V. Run `./scripts/shaders.sh` after changing those shader sources. SDL3 supplies the window, native events, audio stream and graphics API.
- Blood calls these APIs directly. There is no project C, Objective-C or Swift bridge. The [platform guide](desktop.md) lists installation and driver requirements.

- World space is right-handed and Y-up. Cameras look down local negative Z. Matrices are column-major. Clip depth is 0 to 1.
- `world.camera` is perspective by default. Give `ortho_height` a positive value to use an orthographic view. `camera.project` and `camera.ray` use normalized top-left screen coordinates.
- A local transform is translation, quaternion rotation and scale. Angles are in radians. Call `set_parent` to attach renderables, lights, and model nodes.
- A [render plan](../vena/src/render_plan.blood) tests transformed bounding spheres against the camera and light separately. Nonuniform parent scale and rotated children can introduce shear. The bound accounts for this.
- Meshes and images are uploaded once per asset store. Repeated instances share a draw when geometry, texture, winding, face mode and shader path agree. Per-instance color, roughness, metallic and emission can vary within a batch.
- Three frame slots own shared Metal buffers for joint palettes, mesh instances and HUD quads. Each slot waits on its last command buffer before the CPU overwrites it. Static assets have separate buffers. Vulkan cycles upload and device buffers via SDL3 GPU and uses the same scene data layouts.
- The directional depth pass uses a 2048-square map by default. Opaque meshes need no shadow fragment shader. The main pass renders into RGBA16Float with optional 4× MSAA. The final passes extract and blur bright pixels at quarter resolution, combine bloom, tone-map to sRGB and draw the HUD.

## Create geometry

```blood
let id = world.assets.add_mesh(vena.cuboid(vena.v3(1.0, 0.6, 2.0), 0.06))
let paint = world.assets.add_material(vena.Material {
    color: vena.srgb(0xff7139),
    metallic: 0.42,
    roughness: 0.27,
})
let entity = world.spawn_mesh(id, paint, vena.at(0.0, 0.3, 0.0))
```

Built-ins include cuboids with optional rounded edges, cylinders, spheres, tori and surfaces of revolution. For custom meshes, populate positions and normals in `Mesh.vertices` and triangle indices in `Mesh.indices`. Winding is counterclockwise from the front. `mesh.generate_normals()` builds area-weighted normals from valid indices. Split vertices along hard edges and UV seams. Validate a generated mesh with `mesh.valid()` before `add_mesh`. See [Relay's custom hulls](../examples/relay/src/ship.blood).

Colors supplied to `Material` and the HUD are linear. `vena.srgb(0xRRGGBB)` converts familiar display colors. Textures use top-down RGBA8 sRGB with generated mipmaps. Use `vena.decode_png(bytes)?` and `assets.add_texture(move image)` for a standalone texture. The material supports an optional base-color texture, vertex colors, emission, alpha cutoff and double-sided rendering.

## Load a model

Use the viewer to inspect a GLB before integrating it into a game.

```sh
blood run gallery.main --release -- --model assets/beacon.glb --clip 0
```

Export Blender scenes as glTF 2.0 binary, Y-up, with normals and UVs, no compression, and textures stored as noninterlaced 8-bit PNGs. The Mac file loader also accepts JPEGs. For animated characters export the armature, at most four influences per vertex, and sampled animation. Start the clip at zero. [Beacon.blend](../assets/Beacon.blend) is the source for the included test asset.

Load into the same world in which the prefab will be used. Keep the prefab and instance in your game resource. The following lines belong in a function with `needs { std.sys.Fs, vena.Platform }` and `fails { vena.EngineError }`.

```blood
let model = vena.load_glb(mut world.assets, "assets/beacon.glb")?
let first = model.spawn(mut world)
let second = model.spawn(mut world, vena.at(3.0, 0.0, 0.0))
```

In an update system, apply a clip to a particular instance. Supply different times to animate two instances independently.

```blood
model.clips[0].apply(mut world, first.nodes, frame.time.elapsed)
model.clips[0].apply(mut world, second.nodes, frame.time.elapsed + 0.4)
```

If your game also ships as an app, use `vena.asset_path("assets/beacon.glb")` inside `provide { vena.Platform }` to find bundled resources. Run a CLI build from the folder containing the relative asset path. Model instances retain their own node handles. `vena.ModelInstance.despawn(move instance, mut world)` removes one hierarchy. Mesh, image, and material handles remain available in the asset store.

### Supported GLB features

- One embedded binary buffer. Indexed or non-indexed triangles, strided attributes, normals, vertex colors, UV0 and embedded PNG base color. The macOS file loader uses ImageIO for JPEGs. The in-memory `import_glb` path is pure Blood and expects PNGs.
- Scene roots, local TRS and decomposable node matrices. Shared mesh references and multiple primitives per mesh.
- Metallic and roughness factors, base-color factor, emission factor, double-sided materials, OPAQUE and MASK modes.
- GPU linear blend skinning, inverse bind matrices, and translation, rotation, and scale channels. STEP, LINEAR and CUBICSPLINE interpolation. Pass `false` as the fourth argument of `Clip.apply` to clamp instead of looping. The fifth argument blends a clip into the current pose.
- Invalid references and truncated chunks return an error. Rejected geometry is rolled back from the destination assets.

[The glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) defines the format. This importer does not implement external resources, KTX images, sparse accessors, Draco or meshopt compression, required extensions, morph weights, alpha blending or texture maps for normals and metallic roughness. Unsupported optional properties may be ignored. Use trusted development assets.

## Other limits

- One camera, one directional shadow map and up to four active point lights. Tune `shadow_center` and `shadow_extent` for the region that needs detail.
- Reflections use a procedural environment. The renderer does not trace reflected geometry.
- Meshes and textures you add yourself are append-only for the lifetime of the asset store. Assets that belong to a [level](levels.md) are released when it closes or is replaced. The renderer detects a new asset store on the next frame.
- The packaged targets are macOS arm64, Windows x64 and Linux x86-64. Shader changes require a rebuild. The Vulkan path requires the SDL3 Vulkan feature set.
