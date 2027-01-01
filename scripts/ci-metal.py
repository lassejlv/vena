"""Compile the checked-in Metal shaders with Apple's compiler.

The games compile the same text when they start and stop at the first mistake.
This names every shader that is refused, and needs only Xcode.
"""
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEXT = (ROOT / "vena/src/shaders.blood").read_text()

shaders = re.findall(r'priv fn msl_(\w+)\(\) -> str \{ r#"(.*?)"# \}', TEXT, re.S)
expected = int(re.search(r"SHADER_COUNT: u64 = (\d+)", TEXT).group(1))
if len(shaders) != expected:
    sys.exit(f"Found {len(shaders)} Metal shaders in shaders.blood, expected {expected}")
refused = 0
with tempfile.TemporaryDirectory() as folder:
    for name, text in shaders:
        source = pathlib.Path(folder, f"{name}.metal")
        source.write_text(text)
        done = subprocess.run(["xcrun", "-sdk", "macosx", "metal", "-std=macos-metal2.3", "-c", source,
                               "-o", source.with_suffix(".air")], capture_output=True, text=True)
        print(f"{'pass' if done.returncode == 0 else 'FAIL'}  {name}")
        if done.returncode != 0 or done.stderr:
            print(done.stderr.replace(folder + "/", ""))
        refused += done.returncode != 0
if refused:
    sys.exit(f"Apple's compiler refused {refused} of {len(shaders)} shaders")
print(f"Apple's compiler accepts all {len(shaders)} shaders")
