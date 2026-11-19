#!/bin/sh
# Render the horizon-arm launch film (1920x1080) and cut it to horizon-arm.mp4.
# Needs Blender 5.x: `blender` on PATH, or BLENDER=/path/to/blender (or
# BLENDER="flatpak run org.blender.Blender"). Stop any time; running it again
# resumes, then re-cuts (so it also picks up a new track in video/music/).
set -e
cd "$(dirname "$0")"
HERE="$PWD"
export HORIZON_FILM=launch  # the pack holds the launch film; the scripts' default is anatomy
BLENDER="${BLENDER:-blender}"
# Hybrid-graphics laptops: render on the NVIDIA GPU (NO_PRIME=1 turns this off).
if command -v nvidia-smi >/dev/null 2>&1 && [ -z "$NO_PRIME" ]; then
    export __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia __VK_LAYER_NV_optimus=NVIDIA_only
fi
$BLENDER -b --factory-startup --python "$HERE/video/blender/scene.py" -- \
    --quality final --out "$HERE/video/build/frames/final" --save
MUSIC=$(ls "$HERE"/video/music/* 2>/dev/null | grep -i -E '\.(mp3|wav|flac|ogg|m4a|aac)$' | head -n 1 || true)
$BLENDER -b --factory-startup --python "$HERE/video/blender/edit.py" -- \
    --frames "$HERE/video/build/frames/final" --titles "$HERE/video/build/titles/final" \
    --out "$HERE/horizon-arm.mp4" --fps 30 ${MUSIC:+--music "$MUSIC"}
echo "done: $HERE/horizon-arm.mp4"
