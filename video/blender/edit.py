"""Cut the film: rendered frames + titles + music -> MP4, in Blender's sequencer.

    blender -b --factory-startup --python video/blender/edit.py -- \
        --frames DIR --titles DIR --out FILE.mp4 [--music FILE] [--fps 30]

make.py runs this for you. The frames and titles are display-ready PNGs, so the
edit uses the Standard view transform (no second tone mapping). The film fades
to black over its last second; the music, if given, is cut to the film's length
and faded out over its last two seconds.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy


def args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="edit.py")
    p.add_argument("--frames", required=True)
    p.add_argument("--titles", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--music")
    p.add_argument("--fps", type=int, default=30)
    return p.parse_args(argv)


def image_strip(strips, name, files, channel, start):
    strip = strips.new_image(name, str(files[0]), channel, start)
    for f in files[1:]:
        strip.elements.append(f.name)
    return strip


def main():
    a = args()
    frames = sorted(Path(a.frames).glob("[0-9][0-9][0-9][0-9].png"))
    if not frames:
        raise SystemExit(f"no frames in {a.frames}")
    n = len(frames)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = a.fps
    scene.frame_start, scene.frame_end = 1, n
    first = bpy.data.images.load(str(frames[0]))
    scene.render.resolution_x, scene.render.resolution_y = first.size
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    strips = scene.sequence_editor_create().strips

    image_strip(strips, "film", frames, 1, 1)
    titles = Path(a.titles)
    for i, t in enumerate(json.loads((titles / "index.json").read_text())):
        files = sorted((titles / t["dir"]).glob("*.png"))
        strip = image_strip(strips, t["dir"], files, 2 + i, t["start"])
        strip.blend_type = "ALPHA_OVER"

    top = 3 + len(json.loads((titles / "index.json").read_text()))
    fade = strips.new_effect("fade", "COLOR", top, frame_start=1, length=n)
    fade.color = (0, 0, 0)
    fade.blend_type = "ALPHA_OVER"
    for frame, alpha in ((1, 0.0), (n - a.fps, 0.0), (n, 1.0)):
        fade.blend_alpha = alpha
        fade.keyframe_insert("blend_alpha", frame=frame)

    ff = scene.render.ffmpeg
    if a.music:
        music = strips.new_sound("music", a.music, top + 1, 1)
        music.right_handle = min(music.right_handle, n + 1)  # frame_final_end before 5.x
        for frame, volume in ((1, 1.0), (n - 2 * a.fps, 1.0), (n, 0.0)):
            music.volume = volume
            music.keyframe_insert("volume", frame=frame)
        ff.audio_codec, ff.audio_bitrate, ff.audio_channels = "AAC", 256, "STEREO"
    ims = scene.render.image_settings
    ims.media_type = "VIDEO"
    ims.file_format = "FFMPEG"
    ff.format, ff.codec = "MPEG4", "H264"
    ff.constant_rate_factor, ff.ffmpeg_preset = "HIGH", "GOOD"
    if not a.music:
        ff.audio_codec = "NONE"
    scene.render.use_sequencer = True
    scene.render.use_compositing = False
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out)
    scene.render.use_file_extension = False
    bpy.ops.render.render(animation=True)
    print(f"wrote {out}")


main()
