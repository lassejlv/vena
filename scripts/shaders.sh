#!/bin/sh
# Check every shader for Vulkan and Metal and regenerate the checked-in results.
# With --check it only compares them. Run that before you push a shader change.
set -eu
exec python3 "$(dirname "$0")/shaders.py" "$@"
