"""Build every shader for both backends from vena/shaders.

GLSL is the only source. glslc makes the SPIR-V that Vulkan runs. For Metal the
same file is compiled again with METAL defined, and SPIRV-Cross writes it out as
Metal text. Both results are checked in, so a normal build needs no shader tools.

    ./scripts/shaders.sh           check everything and write the results
    ./scripts/shaders.sh --check   check everything, and that the results are current

Every shader goes through the same checks, and the first problem stops the run:
  1. glslc compiles it, and spirv-val accepts both versions.
  2. Its slots fit the row in SHADERS, which is what the host binds.
  3. A fragment shader reads only what its vertex shader writes.
  4. The Metal text uses exactly the slots the host binds.
  5. A compiler accepts the Metal text: Apple's where Xcode has it, otherwise
     clang with the declarations in scripts/metal.
"""
import base64
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCES = ROOT / "vena/shaders"
SPIRV_OUT = ROOT / "vena/src/vulkan/shaders.blood"
METAL_OUT = ROOT / "vena/src/shaders.blood"
UNIFORMS_AT = 16    # bindings.glsl: where Metal's uniform slots start
SURFACE_TEXTURES = 10

# name, file, defines, vertex shader it is used with, textures, storage buffers, uniforms
SHADERS = [
    ("surface_vs", "surface.vert", "", None, 0, 5, 2),
    ("surface_skinned_vs", "surface.vert", "SKINNED", None, 0, 5, 2),
    ("surface_mapped_vs", "surface.vert", "MAPPED", None, 0, 5, 2),
    ("surface_skinned_mapped_vs", "surface.vert", "SKINNED MAPPED", None, 0, 5, 2),
    ("surface_fs", "surface.frag", "", "surface_vs", SURFACE_TEXTURES, 4, 1),
    ("surface_masked_fs", "surface.frag", "MASKED", "surface_vs", SURFACE_TEXTURES, 4, 1),
    ("surface_mapped_fs", "surface.frag", "MAPPED", "surface_mapped_vs", SURFACE_TEXTURES, 4, 1),
    ("surface_masked_mapped_fs", "surface.frag", "MASKED MAPPED", "surface_mapped_vs", SURFACE_TEXTURES, 4, 1),
    ("depth_vs", "depth.vert", "", None, 0, 5, 2),
    ("depth_skinned_vs", "depth.vert", "SKINNED", None, 0, 5, 2),
    ("depth_masked_vs", "depth.vert", "SKINNED MASKED", None, 0, 5, 2),
    ("depth_packed_vs", "depth.vert", "PACKED", None, 0, 3, 1),
    ("depth_fs", "depth.frag", "", "depth_vs", 0, 0, 0),
    ("depth_masked_fs", "depth.frag", "MASKED", "depth_masked_vs", 1, 0, 0),
    ("motion_vs", "motion.vert", "", None, 0, 5, 2),
    ("motion_skinned_vs", "motion.vert", "SKINNED", None, 0, 5, 2),
    ("motion_fs", "motion.frag", "", "motion_vs", 0, 0, 1),
    ("motion_masked_fs", "motion.frag", "MASKED", "motion_vs", 1, 0, 1),
    ("screen_vs", "screen.vert", "", None, 0, 0, 0),
    ("sky_fs", "sky.frag", "", "screen_vs", 1, 0, 1),
    ("bright_fs", "bloom.frag", "BRIGHT", "screen_vs", 2, 0, 0),
    ("blur_x_fs", "bloom.frag", "HORIZONTAL", "screen_vs", 1, 0, 0),
    ("blur_y_fs", "bloom.frag", "VERTICAL", "screen_vs", 1, 0, 0),
    ("finish_fs", "finish.frag", "", "screen_vs", 5, 0, 1),
    ("surround_fs", "surround.frag", "", "screen_vs", 1, 0, 1),
    ("temporal_fs", "temporal.frag", "", "screen_vs", 4, 0, 1),
    ("meter_fs", "meter.frag", "SMALL", "screen_vs", 1, 0, 0),
    ("eye_fs", "meter.frag", "", "screen_vs", 2, 0, 1),
    ("glass_fs", "glass.frag", "", "surface_vs", SURFACE_TEXTURES, 4, 2),
    ("glass_mapped_fs", "glass.frag", "MAPPED", "surface_mapped_vs", SURFACE_TEXTURES, 4, 2),
    ("decal_vs", "decal.vert", "", None, 0, 1, 2),
    ("decal_fs", "glass.frag", "DECAL", "decal_vs", SURFACE_TEXTURES, 4, 2),
    ("particle_vs", "particle.vert", "", None, 0, 1, 2),
    ("particle_fs", "particle.frag", "", "particle_vs", SURFACE_TEXTURES, 0, 2),
    ("hud_vs", "hud.vert", "", None, 0, 1, 1),
    ("hud_fs", "hud.frag", "", "hud_vs", 1, 0, 0),
]


class Problem(Exception):
    pass


def run(*command):
    done = subprocess.run([str(c) for c in command], capture_output=True, text=True)
    if done.returncode != 0:
        raise Problem((done.stderr + done.stdout).strip())
    return done.stdout


def compile_glsl(file, defines, out, metal):
    flags = ["-D" + d for d in defines.split()]
    # Metal gets unoptimized SPIR-V, because the optimizer drops the names that
    # make the text readable. Apple's compiler optimizes it anyway.
    flags += ["-DMETAL", "-O0"] if metal else ["-O"]
    run("glslc", "--target-env=vulkan1.0", "-I", SOURCES, *flags, SOURCES / file, "-o", out)
    run("spirv-val", "--target-env", "vulkan1.0", out)


def slots(reflection, kind):
    return [(r["set"], r["binding"], r["name"]) for r in reflection.get(kind, [])]


def check_vulkan(reflection, stage, textures, buffers, uniforms):
    first = 0 if stage == "vert" else 2
    for kind, where, low, count in (("textures", first, 0, textures), ("ssbos", first, textures, buffers),
                                    ("ubos", first + 1, 0, uniforms)):
        for at, binding, name in slots(reflection, kind):
            if at != where or not low <= binding < low + count:
                raise Problem(f"{name} is at set {at}, binding {binding}. This row has {count} {kind} from binding {low} in set {where}")


def interface(reflection, side):
    return {v["location"]: (v["type"], v["name"]) for v in reflection.get(side, [])}


def check_metal(text, textures, buffers, uniforms):
    head = text[re.search(r"^(vertex|fragment) ", text, re.M).start():].split("\n{")[0]
    for kind, number in re.findall(r"\[\[(\w+)\((\d+)\)\]\]", head):
        n = int(number)
        good = n < textures if kind in ("texture", "sampler") else n < buffers or UNIFORMS_AT <= n < UNIFORMS_AT + uniforms
        if kind in ("texture", "sampler", "buffer") and not good:
            raise Problem(f"The Metal text uses {kind}({n}), which the host does not bind")


def metal_compiler():
    if shutil.which("xcrun") and subprocess.run(["xcrun", "-f", "metal"], capture_output=True).returncode == 0:
        return "Apple's Metal compiler"
    return "clang with scripts/metal"


def compile_metal(text, name, folder, compiler):
    source = folder / f"{name}.metal"
    if compiler.startswith("Apple"):
        source.write_text(text)
        run("xcrun", "-sdk", "macosx", "metal", "-std=macos-metal2.3", "-c", source, "-o", folder / f"{name}.air")
        return
    # See make_float3 in scripts/metal/metal_stdlib. Line numbers stay the same.
    source.write_text(re.sub(r"\b(float|int|uint)([234])\(", r"make_\1\2(", text))
    run("clang", "-xclcpp", "-cl-std=clc++2021", "-cl-no-stdinc", "-cl-single-precision-constant", "-fsyntax-only", "-Wno-everything", "-Werror=return-type",
        "-isystem", ROOT / "scripts/metal", source)


def struct_bytes(reflection, name):
    """Size of a struct made only of vec4 and mat4, and where each member starts."""
    sizes = {"vec4": 16, "mat4": 64, "uvec4": 16}
    # A struct that is also copied to a local variable appears a second time without offsets.
    found = [t for t in reflection["types"].values() if t["name"] == name and "offset" in t["members"][0]]
    if not found:
        raise Problem(f"No struct {name}")
    end, starts = 0, []
    for m in found[0]["members"]:
        inner = m["type"]
        size = sizes.get(inner) or struct_bytes(reflection, reflection["types"][inner]["name"])[0]
        for n in m.get("array", []):
            size *= n
        starts.append((m["name"], m["offset"]))
        end = m["offset"] + size
    return end, starts


def camel(name):
    return "".join(part.capitalize() for part in name.split("_"))


def build(folder):
    compiler = metal_compiler()
    outputs, spirv, metal, layouts = {}, {}, {}, {}
    for name, file, defines, partner, textures, buffers, uniforms in SHADERS:
        stage = file.split(".")[1]
        try:
            code, plain = folder / f"{name}.spv", folder / f"{name}.metal.spv"
            compile_glsl(file, defines, code, False)
            compile_glsl(file, defines, plain, True)
            seen = json.loads(run("spirv-cross", code, "--reflect"))
            check_vulkan(seen, stage, textures, buffers, uniforms)
            full = json.loads(run("spirv-cross", plain, "--reflect"))
            outputs[name] = interface(full, "outputs")
            if partner:
                for location, (kind, label) in interface(full, "inputs").items():
                    if outputs[partner].get(location, (None,))[0] != kind:
                        raise Problem(f"{partner} does not write {kind} {label} to location {location}")
            text = run("spirv-cross", plain, "--msl", "--msl-version", "20300", "--msl-decoration-binding",
                       "--rename-entry-point", "main", name, stage)
            text = text.replace('#pragma clang diagnostic ignored "-Wmissing-prototypes"\n\n', "").strip() + "\n"
            check_metal(text, textures, buffers, uniforms)
            compile_metal(text, name, folder, compiler)
            if name == "surface_mapped_vs":
                for struct in ("Frame", "Instance", "Vertex"):
                    layouts[struct] = struct_bytes(full, struct)
            if name == "surface_fs":
                layouts["Lamp"] = struct_bytes(full, "Lamp")
        except Problem as problem:
            raise Problem(f"{name} ({file}{' with ' + defines if defines else ''}):\n{problem}") from None
        spirv[name] = base64.b64encode(code.read_bytes()).decode()
        metal[name] = text
    return compiler, spirv, metal, layouts


def spirv_blood(spirv):
    out = ["namespace vena\n", "// Generated by scripts/shaders.sh from vena/shaders. Do not edit."]
    out.append("priv fn shader_spirv(s: Shader) -> str {\n    match s {")
    out += [f"        .{camel(name)} => spv_{name}()," for name in spirv]
    out.append("    }\n}\n")
    out += [f'priv fn spv_{name}() -> str {{ "{code}" }}' for name, code in spirv.items()]
    return "\n".join(out) + "\n"


def metal_blood(metal, layouts, tools):
    out = ["namespace vena\n", "// Generated by scripts/shaders.sh from vena/shaders. Do not edit.", f"// {tools}\n"]
    out.append("/// Every shader, under the name that errors and both backends use.")
    out.append("@derive(Copy, Eq, Show)\npriv enum Shader {")
    out += [f"    {camel(name)}," for name in metal]
    out.append("}\n")
    out.append(f"priv const SHADER_COUNT: u64 = {len(metal)}")
    out.append("priv const ALL_SHADERS: [Shader; %d] = [%s]\n" % (len(metal), ", ".join("." + camel(n) for n in metal)))
    out.append("@derive(Copy)\npriv struct ShaderSlots { vertex: bool, textures: u64, buffers: u64, uniforms: u64 }\n")
    out.append("priv fn shader_slots(s: Shader) -> ShaderSlots {\n    match s {")
    for name, file, _, _, textures, buffers, uniforms in SHADERS:
        vertex = "true" if file.endswith(".vert") else "false"
        out.append(f"        .{camel(name)} => ShaderSlots {{ vertex: {vertex}, textures: {textures}, buffers: {buffers}, uniforms: {uniforms} }},")
    out.append("    }\n}\n")
    out.append("priv fn shader_name(s: Shader) -> str {\n    match s {")
    out += [f'        .{camel(name)} => "{name}",' for name in metal]
    out.append("    }\n}\n")
    out.append("// Layouts as the shaders see them. Tests compare them with the host's structs.")
    for struct, (size, starts) in layouts.items():
        out.append(f"priv const SHADER_{struct.upper()}_BYTES: u64 = {size}")
        if struct == "Frame":
            out.append("priv const SHADER_FRAME_PARTS: [u64; %d] = [%s] // %s" % (
                len(starts), ", ".join(str(at) for _, at in starts), ", ".join(n for n, _ in starts)))
    out.append("\npriv fn shader_metal(s: Shader) -> str {\n    match s {")
    out += [f"        .{camel(name)} => msl_{name}()," for name in metal]
    out.append("    }\n}")
    out += [f'\npriv fn msl_{name}() -> str {{ r#"{text}"# }}' for name, text in metal.items()]
    return "\n".join(out) + "\n"


def tool_versions():
    glslc = run("glslc", "--version").splitlines()[0]
    cross = subprocess.run(["spirv-cross", "--version"], capture_output=True, text=True)
    version = re.search(r"Version: (\S+)", cross.stdout + cross.stderr)
    return f"{glslc}, SPIRV-Cross {version.group(1) if version else 'of unknown version'}"


def main():
    for tool in ("glslc", "spirv-val", "spirv-cross"):
        if not shutil.which(tool):
            raise Problem(f"{tool} is missing. Install glslc, spirv-tools and spirv-cross")
    with tempfile.TemporaryDirectory() as folder:
        compiler, spirv, metal, layouts = build(pathlib.Path(folder))
    results = {SPIRV_OUT: spirv_blood(spirv), METAL_OUT: metal_blood(metal, layouts, tool_versions())}
    if "--check" in sys.argv[1:] and tool_versions() not in METAL_OUT.read_text():
        print("Other tool versions wrote the checked-in results, so they were not compared.")
    elif "--check" in sys.argv[1:]:
        for path, text in results.items():
            if path.read_text() != text:
                raise Problem(f"{path.relative_to(ROOT)} is out of date. Run ./scripts/shaders.sh and commit it")
    else:
        for path, text in results.items():
            path.write_text(text)
    print(f"{len(spirv)} shaders passed for Vulkan and Metal. Metal text checked by {compiler}.")


try:
    main()
except Problem as problem:
    sys.exit(f"Shader check failed. {problem}")
