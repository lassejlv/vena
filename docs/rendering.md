# Rendering and assets

## Native path

[Vena’s desktop entry point](../vena/src/desktop.blood) selects a renderer when compiling for a target. The game, ECS, asset cache, animation, visibility tests, render lists and draw scheduling are shared Blood code. [Native bindings](../vena/src/platform.blood) declare the exact APIs, and the [package manifest](../vena/package.blood) lists the platform libraries.

- **macOS** uses AppKit and CAMetalLayer. The Metal device compiles the embedded [Metal text](../vena/src/shaders.blood) when opening the renderer.
- **Windows and Linux** use [SDL3 GPU and Vulkan](../vena/src/vulkan) with embedded SPIR-V. SDL3 supplies the window, native events, audio stream and graphics API.
- Both draw the same [list of passes](#the-frame) with the same [shaders](#shaders). They differ in [one small layer](../vena/src/frame/gfx.blood) and in how a frame begins and ends.
- Blood calls these APIs directly. There is no project C, Objective-C or Swift bridge. The [platform guide](desktop.md) lists installation and driver requirements.

- World space is right-handed and Y-up. Cameras look down local negative Z. Matrices are column-major. Clip depth is 0 to 1.
- `world.camera` is perspective by default. Give `ortho_height` a positive value to use an orthographic view. `camera.project` and `camera.ray` use normalized top-left screen coordinates.
- A local transform is translation, quaternion rotation and scale. Angles are in radians. Call `set_parent` to attach renderables, lights, and model nodes.
- A [render plan](../vena/src/render_plan.blood) tests transformed bounding spheres against the camera and light separately. Nonuniform parent scale and rotated children can introduce shear. The bound accounts for this.
- Meshes and images are uploaded once per asset store. Repeated instances share a draw when geometry, textures, winding, face mode and shader path agree. Per-instance color, roughness, metallic, emission and normal scale can vary within a batch.
- Each list that changes every frame (instances, joints, lamps, HUD quads) is a `Stream`. On Metal it owns one shared buffer for each of the three frames in flight, and a frame waits for its last command buffer before the CPU writes there again. SDL3 cycles its buffers itself. Static assets have separate buffers.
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

Colors supplied to `Material` and the HUD are linear. `vena.srgb(0xRRGGBB)` converts familiar display colors. Textures use top-down RGBA8 sRGB with generated mipmaps. Use `vena.decode_png(bytes)?` and `assets.add_texture(move image)` for a standalone texture. The material supports vertex colors, emission, alpha cutoff, double-sided rendering and the maps below.

### Maps

| `Material` field | Channels | Color space |
|---|---|---|
| `texture` | color, opacity for cutouts | sRGB |
| `normal_texture`, `normal_scale` | tangent-space normal, green up the image, as in glTF | data |
| `surface_texture` | roughness in green, metal in blue, multiplied by `roughness` and `metallic` | data |
| `emission_texture` | multiplied by `emission`, so set that above black | sRGB |

- You never choose a color space. It follows from the field, and a texture used both ways is uploaded twice.
- A normal map needs `Mesh.tangents`. The importer reads them from the file or works them out. For your own meshes the renderer works them out when they are first drawn with a normal map.
- Call `mesh.generate_tangents()` yourself when mirrored and unmirrored triangles share vertices. It doubles those vertices, so the mesh can grow.
- Mirrored UVs and mirrored objects (negative scale) both keep their relief the right way round.
- `blend: .Alpha` with `opacity` makes a [see-through material](effects.md#see-through-meshes).
- Materials without the three data and emission maps use the same shaders as before and cost the same.

`blood run gallery.main --release -- --scene surfaces` shows all of it: one relief lit from four sides, mirrored copies, and roughness from 0 to 1 with and without metal.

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
- Metallic and roughness factors, base-color factor, emission factor and strength (`KHR_materials_emissive_strength`), double-sided materials, OPAQUE, MASK and BLEND modes.
- Normal, metallic-roughness and emission maps on UV0. Tangents from the file, or worked out when a material has a normal map.
- For [custom renderers](#bring-your-own-renderer) only: clearcoat factors, a second UV set in `Mesh.uv1` and material names in `Prefab.material_names`. The built-in renderer ignores them.
- GPU linear blend skinning, inverse bind matrices, and translation, rotation, and scale channels. STEP, LINEAR and CUBICSPLINE interpolation. Pass `false` as the fourth argument of `Clip.apply` to clamp instead of looping. The fifth argument blends a clip into the current pose.
- Invalid references and truncated chunks return an error. Rejected geometry is rolled back from the destination assets.

[The glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) defines the format. This importer does not implement external resources, KTX images, sparse accessors, Draco or meshopt compression, required extensions or morph weights. A normal, metallic-roughness or emission map on another UV set is left out. Occlusion maps are ignored. Unsupported optional properties may be ignored. Use trusted development assets.

## Quality

`world.quality` says how much a frame may cost: `.Low`, `.Medium` or `.High`, which is the default. It can change while a game runs. `Quality.level()` returns the numbers. `Graphics` in `Window` still counts, and the smaller of the two wins.

| Setting | Low | Medium | High | In use |
|---|---|---|---|---|
| Samples per pixel | 1 | 4 | 4 | yes |
| Widest sun shadow map | 1024 | 2048 | 8192 | yes. `Graphics.shadow_size` is 2048 unless you raise it |
| Lamps in a frame | 64 | 128 | 256 | yes |
| Sun shadow cascades | 2 | 3 | 4 | yes, once the sun has a `shadow_distance` |
| Lamps with shadows | 1 | 3 | 6 | yes, for lamps that ask |
| Pixels across one of a lamp's six maps | 256 | 384 | 512 | yes |
| Width of reflected surroundings | 64 | 128 | 256 | when a game turns on [reflections](#light-from-all-sides) or has areas. 0.3, 1.2 and 4.7 MB |
| Smoothing over several frames | off | off | on | when a game sets [`picture.smooth`](#the-final-picture) |
| Share of particles | 0.35 | 0.7 | 1 | yes. See [effects](effects.md#what-it-costs) |
| Marks in view | 32 | 64 | 128 | yes |
| Particles fade at surfaces | off | on | on | yes. It takes the motion pass |

## Lamps and shadows

A game that sets nothing here looks as it did before. Everything below can be turned on by itself.

| To get | Set |
|---|---|
| Sun shadows that follow the camera, sharp up close and present far away | `world.sun.shadow_distance = 150.0` |
| The sun's shadow in one area you choose, as before | `shadow_center` and `shadow_extent`, with `shadow_distance` at 0 |
| A lamp with a shadow | `shadows: true` in its `PointLight`, or `"shadows": true` in a [level's](levels.md#the-file) `lamp` |
| A lamp that keeps its shadow when others compete | `priority` above 1 |
| A lamp on an entity you already have | `world.set_light(entity, vena.PointLight { .. })` |

**Lamps.** The view is split into 16 × 9 × 24 cells, and a pixel reads only the lamps of its cell. The result is the same light as from all of them. When more lamps reach the view than the quality allows, the least important fade out. Small ranges keep cells short, so give a lamp only the range it needs.

**Sun.** Each cascade is a square map around the camera, about 2.7 times wider than the one before at 150 m. The first covers 8 m. They blend over the last fifth of their reach, and the last one fades into full light. The maps are `Graphics.shadow_size` pixels across, within the limit of the quality. In an orthographic view they are centered on `camera.target`.

**Lamp shadows.** Importance is priority × range ÷ distance to the camera. It falls to zero for a lamp that leaves the view or goes dark. A lamp about to lose its shadow fades it first, so two lamps trade places without a jump. A few lamps of the same importance at the limit therefore all have weak shadows. Give one a higher priority.

- A lamp's own mesh does not block its light. Set `casts_shadow` to false on other parts of a lantern.
- Nothing closer to a lamp than 5 cm casts a shadow.
- A shadow is at best as fine as one texel. At 4 m from a lamp that is 16 mm on High.

What it costs, besides one depth draw for each caster in each map:

| | Low | Medium | High |
|---|---|---|---|
| Sun maps with cascades | 2 × 1024², 8 MB | 3 × 2048², 48 MB | 4 × 2048², 64 MB |
| Lamp maps, from the first lamp that asks | 6 × 256², 1.5 MB | 18 × 384², 10 MB | 36 × 512², 36 MB |
| Shadow reads for a pixel, at most | 18 for the sun and 9 for each shadowed lamp in reach | same | same |

The sun takes 9 reads, and 18 only where two cascades blend. Surfaces that face away from a light read none. Casters are drawn only into maps where their shadow could show in the picture, and a side of a lamp that the camera cannot see is skipped.

In the test vault, 53 lamps reach the view and a pixel goes through 6.4 of them on average, 13 at most. High draws 31 lamp maps with 118 draw calls there, and the 150 m court draws 4 sun maps with 31.

`vena --scene vault` and `--scene court` show both, with `--view 0`, `1` or `2`. **`vena --check-lights` measures them** on whatever GPU it runs on and fails if a number is out of bounds: cells against the loop over all lamps, edges while the camera moves, gaps, speckles, seams, thin bars and the shadow budget. `Graphics { lamp_cells: false }` turns the cells off to compare.

## Light from all sides

By default every surface gets the same broad studio lights, wherever it stands. A game can ask for its real surroundings:

```blood
w.environment.reflections = true                       // reflect the sky's three colors and be lit by them
w.environment.panorama = .Some(w.assets.add_texture(move sky))  // or an image, which also becomes the background
```

A panorama is a PNG twice as wide as high. Its middle is north (negative Z), and `environment.turn` turns it around Y. Roughness decides how sharp a reflection is. PNGs hold nothing brighter than white, so keep the sun in `w.sun`: it has its own highlight.

**Rooms** must not reflect the sky, so give them an `Area`. It works with or without `reflections`:

```blood
let vault = vena.Surroundings { horizon: vena.srgb(0x5a4632), zenith: vena.srgb(0x1c1815), ground: vena.srgb(0x4a3a28), light: 0.6 }
w.areas = [
    vena.Area { center: v3(0.0,1.6,-5.0), half: v3(4.0,1.6,5.0), around: vault },
    // Through the door: narrow, with a long fade along Z.
    vena.Area { center: v3(0.0,1.2,-0.5), half: v3(0.9,1.2,0.75), fade: v3(0.1,0.1,2.0), around: vault },
]
```

- Inside the box all light from all sides is the area's, and outside it fades over `fade` metres on each axis. Keep the fade shorter than the wall is thick, except through a door. The later area counts where two overlap.
- The blend is worked out for each pixel, so the floor in the doorway changes gradually and the far end of the room stays dark when seen from outside. Fog takes the area's horizon.
- Five areas can be in view at once. The ones furthest from the camera drop out. Areas with the same colors share their image, and changing only `light` is free.
- [Level files](levels.md) can have `areas` too.

## The final picture

`world.picture` holds the rest. The defaults change nothing.

| Field | What it does |
|---|---|
| `adapt: vena.Adaptation { on: true }` | The picture gets used to the light, like an eye. `least` and `most` limit how much darker or brighter it becomes (0.5 and 4), `to_light` and `to_dark` are seconds (1.5 and 3). `environment.exposure` still multiplies the result |
| `smooth` | Blends each frame with the ones before it. Steadies thin and shiny things. High quality only |
| `contrast`, `saturation` | 1 changes nothing |
| `warmth` | From -1, cold, to 1, warm |
| `show` | `.Motion` or `.Depth` instead of the picture, to look for mistakes |

- The eye makes up for three quarters of a difference in light, so a cellar stays darker than a yard. Small differences hardly move it, and a lamp or a flash counts for little.
- It runs on the app's clock. A first frame, `vena.snapshot`, and the frame after `w.cut()` start with an eye that is used to the light. Call `w.cut()` after a respawn or a camera cut. Loading or restoring a level does it for you.
- Smoothing knows how things moved, so it follows them. A surface that something just uncovered starts afresh, which leaves no trail but shows a few unsmoothed frames there. See-through things, particles and moving shadows have no motion vectors. They are held to the colors around them, so they blur a little and don't smear.
- The HUD is drawn afterwards and stays sharp.
- `vena.film` draws many frames of a running app with one renderer. Use it to capture anything that carries over from frame to frame.

```sh
blood run gallery.main --release -- --scene rooms --reflections --adapt     # from a vault into the sun
blood run gallery.main --release -- --scene moving --smooth --pan           # thin wires, a fast staff, a running figure
blood run gallery.main --release -- --check-picture                         # vectors, trails and the eye against known answers
```

### What it costs

| Feature | Extra work | Extra memory at 1920 x 1080 |
|---|---|---|
| Nothing turned on | one texture read per pixel in the last pass and in the first bloom pass | none |
| Reflections, areas | 3 texture reads per lit pixel, 6 where two surroundings blend. 6 small draws when surroundings change, with 96 readings per pixel in 5 of them | see the table above, and each panorama |
| `adapt` | 2 small passes: 2,304 pixels with 16 reads, and one pixel with 4,609 | 0.02 MB |
| `smooth` | all opaque meshes drawn once more with one sample, and one full-screen pass with 25 reads | 58 MB |
| Depth for shaders (`plan.wants_depth`) | the same extra draw, without the pass | 25 MB |
| Contrast, saturation, warmth | arithmetic only | none |

## The frame

[renderer.blood](../vena/src/renderer.blood) runs `FRAME_PASSES` in order. Each pass is one function, written once for both backends.

| Pass | File in `vena/src/frame` | What it does |
|---|---|---|
| `Reflections` | `surround.blood` | draws the surroundings that changed, sharp and blurred, into one image |
| `SunShadow` | `shadows.blood` | the one map that a game places, or up to four cascades in one image. Only squares in which something changed are drawn |
| `LampShadows` | `shadows.blood` | six squares for each lamp with a shadow, in one image. The same applies |
| `Motion` | `motion.blood` | motion vectors and a depth image that shaders can read, when something asks. When only the depth is wanted, only that is drawn. Set `plan.wants_depth` during `extract` and read it with [distance.glsl](../vena/shaders/distance.glsl) |
| `Scene` | `surfaces.blood` | the layers `Sky`, `Opaque`, `Decals` and `Transparent` in one multisampled pass. The last two are in `effects.blood`. `Transparent` holds see-through meshes, particles and trails in [one sorted list](effects.md) |
| `Exposure` | `picture.blood` | measures the scene's brightness and moves the eye, when `picture.adapt` is on |
| `Temporal` | `picture.blood` | blends with earlier frames, when `picture.smooth` is on |
| `Bloom` | `picture.blood` | bright pixels, blurred at quarter size |
| `Finish` | `picture.blood` | exposure and tone mapping, then the HUD from `overlay.blood` |

- **Between frames,** `objects.blood` keeps what the passes know of each object, `casters.blood` what each square of a shadow map holds, and `packs.blood` the buffers that meshes share when only their depth is drawn. See [performance](performance.md#what-the-renderer-does-not-do-again).
- **Frame data** is one block of `vec4` and `mat4`, in a part for each feature: [frame.glsl](../vena/shaders/frame.glsl) and [uniforms.blood](../vena/src/uniforms.blood). A test compares every offset. Keep it below 4096 bytes, and put lists into a `Stream`.
- **Everything that can fail** (pipelines, uploads) happens before the first pass begins, so an error never leaves a pass half recorded.
- **Slots** are fixed in [bindings.glsl](../vena/shaders/bindings.glsl). Free ones hold a white image or the lamp buffer.

## Shaders

GLSL in [vena/shaders](../vena/shaders) is the only source. `glslc` compiles it for Vulkan. For Metal, SPIRV-Cross translates the same file into readable Metal text. Both results are checked in, so a normal build needs no shader tools.

```sh
./scripts/shaders.sh           # after every change: check and regenerate
./scripts/shaders.sh --check   # before every push: check, and compare with what is checked in
```

You need `glslc`, `spirv-val`, `spirv-cross` and Python 3, and `clang` anywhere but on a Mac with Xcode. On Ubuntu 24.04: `glslc spirv-tools spirv-cross clang`.

- **To add a shader,** add a row to `SHADERS` in [shaders.py](../scripts/shaders.py) and use its name in a `PipeSpec`. The row says how many textures, buffers and uniforms it has. Both backends take the numbers from there.
- **What the check proves:** both versions compile and validate, every slot is one that the host binds, each fragment shader reads only what its vertex shader writes, and the Metal text is well formed. On a Mac with Xcode, Apple's compiler does the last part. Elsewhere clang checks syntax, names, types and address spaces against [a list of Metal's functions](../scripts/metal/metal_stdlib). If a shader needs a function that is missing there, add it with Apple's signature.
- **What it cannot prove without a Mac:** that Apple's compiler accepts the text and that the picture is right.
- **`METAL`** is defined only for the Metal version. Use it for real differences between the backends. Today that is the slot numbers and who encodes sRGB.
- If a shader fails on a Mac, the error names the shader and quotes the line.

## Bring your own renderer

**macOS only.** Vena can hand a game the window, the GPU, text and sound, and leave the drawing to the game. The [custom example](../examples/custom/src/main.blood) uses all four in one short file.

```sh
blood run custom.main --release
```

Stay with `vena.run` when the built-in materials, shadows, bloom and HUD are enough. It runs on all three desktop platforms and draws the ECS world for you. Use `open_canvas` when a game needs its own shaders or passes and can live without Windows and Linux for now. The built-in renderer does not run there: you get no world drawing, HUD, `world.audio` or level panel. The ECS, physics and importer still work, but you call them yourself.

On other platforms `open_gpu`, `open_canvas`, `load_typeface`, `system_typeface`, `open_studio` and `load_recording` return an `EngineError` that names the feature and the platform. The rest of the program still builds and links, so a game can catch the error and fall back to `vena.run`.

### The frame loop

The game owns the loop. In a function with `needs { vena.Platform }` and `fails { vena.EngineError }`:

```blood
let canvas = vena.open_canvas(vena.Window { title: "My game" }, shader_source)?
defer canvas.close()
while canvas.open {
    if !canvas.poll() { continue }
    simulate(canvas.input, canvas.delta)
    let .Some(screen) = canvas.target()? else {
        canvas.skip()
        continue
    }
    let work = canvas.gpu.work()
    let pass = work.pass(vena.PassSpec { color: .Some(screen) })
    // Set a pipeline, bind buffers and draw.
    pass.end()
    canvas.present(work)
}
```

- **Every `poll` that returns true needs one `present` or `skip`.** Each frame has its own autorelease pool, and those two calls drain it. Without them the pool leaks.
- `delta` is the unclamped time since the last frame. Limit it before you step a simulation.
- **Use one dynamic buffer per frame slot.** Up to three frames are in flight, so the GPU can still be reading the last two. Make three buffers, use the one at `canvas.slot`, and write to it after `target`, which waits until that slot is free. Data that never changes needs only one buffer.
- `capture(true)` hides and locks the pointer for mouse look. Movement still arrives in `input.dx` and `input.dy`. Release it when `input.focused` turns false.

### Who frees what

| Object | Released by |
|---|---|
| `Image`, `Buffer` | You. Call `free` exactly once on each. The GPU finishes using it first |
| `Pipeline`, `DepthState`, `Work`, `Pass` | The enclosing `Scope`, or `canvas.close` |
| `Typeface` | Nothing. It stays loaded until the app quits, so load each one once |
| `Studio` | `close` |

A command buffer keeps every texture it used alive. **Give each level a scope,** or those textures stay in memory until the game quits.

```blood
let level = vena.open_scope()
// Make pipelines, load images and play the level.
level.close()
```

Open and close scopes between frames, after `present` or `skip` and before the next `poll`. Close them all before `canvas.close`. `vena.open_gpu` gives the same `Gpu` without a window, for tools and tests. Open a scope around that too, and use `work.finish()` to wait for the result.

### Color, passes and images

- The window is an sRGB-tagged BGRA8 layer that shows values as they are written. Shaders do their own tone mapping and display encoding, and `Blend` works on the encoded values. For linear blending, draw to a `.Half4` image first and encode in a last pass.
- Metal shaders read `vena.Vertex` as `packed_float3 position, normal; float2 uv; float4 color;`. Clip depth is 0 to 1 and front faces wind counterclockwise.
- `clear: false` keeps the color image. Depth is always cleared, and multisampled values are not kept between passes, so finish everything that shares them in one pass. Set `keep_depth` to sample a depth image later.
- Only an image made with `shared: true` can use `write`, `read` and `png`. `png` expects `.Bgra8`.
- `vena.decode_image` reads PNG, JPEG and WebP on macOS and keeps the color under transparent pixels, so mipmaps of cutouts get no dark edges. On other platforms it reads PNG. PNGs with 16 bits per channel are refused.
- `gpu.texture(image, linear, flip)` uploads with mipmaps. Pass `true` as the second argument for normal and roughness maps.

### Text

`Typeface.line` shapes one line into a texture with letters in red and a soft shadow in green. Sizes are in pixels, so multiply by `canvas.scale`. It works on the CPU: keep the texture and call it again only when the words change.

### Sound

`open_studio(voices)` plays buffers with low latency through a limiter. `play` starts one now, `follow` queues a gapless loop behind it, and both take 48 kHz samples for the left and right channel.

- `start` returns false when there is no output device. `play` then returns `.None` and the game continues in silence.
- `pause` keeps every sound where it is, and `start` carries on from there. About 20 ms repeat.
- macOS stops the engine when the output device changes. `studio.running` turns false at the next call, and `start` turns sound back on. **Sounds that were playing are gone,** also when the device changed during a pause.
- `studio.live(take)` is true while a sound plays, loops or is held by a pause. It is false once the sound has finished, was stopped or replaced, or was lost with its device. **After `start`, ask it for each loop** and play the ones that are gone, as below.
- `load_recording` does not resample. Check `Recording.rate`, because `Studio` plays everything at 48 kHz.
- `load_recording` does not trim either. Apple's decoder leaves 576 extra samples at the start of mono MP3s. Drop them yourself if a loop or a cue must be exact, or use WAV.

```blood
// Every frame outside the pause menu. `music` is an Option<vena.Take>.
if studio.start() {
    let playing = if music is .Some(take) { studio.live(take) } else { false }
    if !playing { music = studio.play(left, right, true) }
}
```

## Other limits

- One camera, one sun and as many lamps as the [quality](#quality) allows. Lamps shine in every direction. There are no spotlights.
- Reflections show the sky or an area's surroundings. The renderer does not trace reflected geometry, so objects don't appear in each other.
- Meshes and textures you add yourself are append-only for the lifetime of the asset store. Assets that belong to a [level](levels.md) are released when it closes or is replaced. The renderer detects a new asset store on the next frame.
- The packaged targets are macOS arm64, Windows x64 and Linux x86-64. Shader changes require a rebuild. The Vulkan path requires the SDL3 Vulkan feature set.
